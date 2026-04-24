import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from src.llm_services import ai_controller, rag
from src.orchestrator.db import chat_db_interactor, knowledge_db_interactor
from src.orchestrator.service.artifact_service import get_or_create_system_artifact
from src.validation import validation_controller
from src.visualization import visualization_controller
from src.validation.ValidationReport import ValidationReport
import time


# ---------------------------------------------------------------------------
# Report object — fields mirror the interaction_response API schema so the
# route can return it directly; internal fields (netlist, validation_result,
# success, attempts, elapsed, summary) are kept for diagnostics / test runs.
# ---------------------------------------------------------------------------

class MainFlowReport:
    """
    Result object returned by MainFlowController.attempt_generation.

    API fields (returned by as_interaction_response()):
        interaction_id    - UUID of the saved InteractionRecord; None in test runs.
        message           - dict snapshot of the user ChatMessage; None if no message_id.
        spice_output      - dict with the generated netlist and status; None if LLM failed.
        artifacts         - list of rendered schematic dicts (PNG, SVG, PDF); empty on failure.
        created_at        - ISO-8601 timestamp of the interaction (or current UTC if unsaved).

    Diagnostic fields (internal use / test runs only):
        success           - True if ngspice validated the netlist with return code 0.
        attempts          - Number of LLM generation calls made (including retries).
        elapsed           - Total wall-clock time in seconds.
        summary           - Human-readable timing + RAG context line.
        netlist           - Raw SpiceOutput object from the LLM service.
        validation_result - Raw ValidationReport from ngspice.
    """

    def __init__(
        self,
        *,
        # ---- interaction_response schema fields ----
        interaction_id: Optional[str] = None,
        message: Optional[dict] = None,
        spice_output: Optional[dict] = None,
        artifacts: Optional[List[dict]] = None,
        created_at: Optional[str] = None,
        # ---- internal / diagnostic fields ----
        validation_result: Optional[ValidationReport] = None,
        netlist=None,
        success: bool = False,
        attempts: int = 0,
        elapsed: float = 0.0,
        summary: Optional[str] = None,
    ):
        self.interaction_id = interaction_id
        self.message = message
        self.spice_output = spice_output
        self.artifacts = artifacts or []
        self.created_at = created_at
        self.validation_result = validation_result
        self.netlist = netlist
        self.success = success
        self.attempts = attempts
        self.elapsed = elapsed
        self.summary = summary

    def as_interaction_response(self) -> dict:
        """
        Serialize the API fields to a plain dict matching the
        ``interaction_response`` schema.

        Use this to return the report directly from a Flask-RESTX route::

            report = main_flow_control.attempt_generation(...)
            return report.as_interaction_response(), 201
        """
        return {
            'interaction_id': self.interaction_id,
            'message': self.message,
            'llm_response': self.summary,
            'spice_output': self.spice_output,
            'artifacts': self.artifacts,
            'created_at': self.created_at,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_duration(seconds: float) -> str:
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {secs}s" if secs else f"{minutes}m"
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins}m {secs}s" if secs else f"{hours}h {mins}m"


# ---------------------------------------------------------------------------
# Main controller
# ---------------------------------------------------------------------------

class MainFlowController:

    # ------------------------------------------------------------------
    # Document ingestion
    # ------------------------------------------------------------------

    def ingest_document_from_knowledgebase(self, filename: str, user_id: uuid.UUID) -> str:
        """
        Reads a file from data/knowledgebase, registers it in PostgreSQL,
        and ingests its text into the ChromaDB vector store.

        The doc_id passed to ChromaDB is the document_id UUID from the
        kb_document table, keeping both stores in sync.

        Returns the doc_id (str UUID) on success.
        Raises FileNotFoundError, ValueError, or RuntimeError on failure.
        """
        file_path = Path("data/knowledgebase") / filename
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = file_path.suffix.lower()
        source_type_map = {".pdf": "PDF", ".md": "MD", ".txt": "TXT"}
        source_type = source_type_map.get(suffix)
        if source_type is None:
            raise ValueError(f"Unsupported file type: '{suffix}'. Must be .pdf, .md, or .txt")

        # Compute SHA256 from raw bytes (same method used by create_document_record)
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        sha256 = h.hexdigest()

        # Check for any existing record with this sha256 + user (any status)
        existing = knowledge_db_interactor.find_document_by_sha256(sha256, user_id)

        if existing is not None:
            if existing.status == "ACTIVE":
                # Already fully ingested — nothing to do
                return str(existing.document_id)
            # PENDING or DEPRECATED: a previous run was interrupted.
            # Reuse the existing DB record and re-ingest into ChromaDB.
            existing_doc_id = str(existing.document_id)
            knowledge_db_interactor.update_document_status(existing.document_id, "PENDING")
        else:
            existing_doc_id = None

        if source_type == "PDF":
            from pypdf import PdfReader
            reader = PdfReader(str(file_path))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            text = file_path.read_text(encoding="utf-8")

        if not text.strip():
            raise ValueError(f"File '{filename}' is empty or text could not be extracted")

        if existing_doc_id is None:
            doc = knowledge_db_interactor.create_document_record(
                name=file_path.name,
                source_type=source_type,
                storage_uri=str(file_path),
                uploaded_by=user_id,
                sha256=sha256,
            )
            doc_id = str(doc.document_id)
            doc_uuid = doc.document_id
        else:
            doc_id = existing_doc_id
            doc_uuid = existing.document_id

        chunks_count = rag.ingest_document(
            doc_id=doc_id,
            text=text,
            user_id=str(user_id),
        )

        if chunks_count == 0:
            knowledge_db_interactor.update_document_status(doc_uuid, "DEPRECATED")
            raise RuntimeError(f"Ingestion of '{filename}' produced no chunks; document marked DEPRECATED")

        knowledge_db_interactor.update_document_status(doc_uuid, "ACTIVE")
        return doc_id

    # ------------------------------------------------------------------
    # Artifact registration helper
    # ------------------------------------------------------------------

    def _register_artifact(self, path: Path, artifact_type: str, mime_type: str) -> Optional[dict]:
        """
        Compute hash/size for a generated file and upsert it in system_artifact.
        Returns a dict with both the public fields (artifact_response shape) and
        a private '_id' key (UUID) used for DB linking. Returns None on failure.
        """
        try:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            sha256 = h.hexdigest()
            size_bytes = path.stat().st_size
            art_id = get_or_create_system_artifact(
                artifact_type=artifact_type,
                mime_type=mime_type,
                storage_uri=str(path.resolve()),
                sha256=sha256,
                size_bytes=size_bytes,
            )
            return {
                '_id': art_id,
                'artifact_id': str(art_id),
                'artifact_type': artifact_type,
                'mime_type': mime_type,
                'storage_uri': f"/files/artifacts/{art_id}",
                'size_bytes': size_bytes,
                'created_at': datetime.now(timezone.utc).isoformat(),
            }
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Generation (main flow)
    # ------------------------------------------------------------------

    GENERATION_TIMEOUT = 60  # seconds

    def attempt_generation(
        self,
        prompt: str,
        *,
        session_id=None,
        message_id=None,
        provider: str = None,
        model_override: str = None
    ) -> MainFlowReport:
        """
        Generate a SPICE netlist, validate it, and retry until either the
        netlist is error-free or the timeout is reached. Then optionally save
        all results to the database and render the schematic.

        Parameters
        ----------
        prompt      : user prompt text
        session_id  : ChatSession UUID — required to write an InteractionRecord
        message_id  : ChatMessage UUID — required to write SpiceOutput / link artifacts

        When session_id / message_id are omitted (e.g. in test runs) the method
        works the same but skips all DB writes.
        """
        if not prompt:
            return MainFlowReport(summary="Prompt is empty")

        _NOT_SPICE = "That request isn't connected with SPICE code"

        start_time = time.perf_counter()
        attempts = 0
        current_prompt = prompt
        generation_result = None
        validation_result = None
        _stop_reason: Optional[str] = None

        # ---- retry loop ------------------------------------------------
        while True:
            elapsed = time.perf_counter() - start_time
            if elapsed >= self.GENERATION_TIMEOUT:
                _stop_reason = "Generation timed out without a valid netlist"
                break
            attempts += 1

            # 1) LLM call — catch API / network errors
            try:
                generation_result = ai_controller.generate_spice(task=current_prompt, provider=provider, model_override=model_override)
            except Exception as exc:
                _stop_reason = f"LLM error: {exc}"
                break

            # 2) LLM explicitly rejected the request as non-SPICE
            if _NOT_SPICE in (generation_result.raw_text or ""):
                _stop_reason = _NOT_SPICE
                break

            # 3) Parser returned nothing usable
            if not generation_result.netlist:
                _stop_reason = "LLM returned an empty netlist"
                break

            # ngspice validation
            try:
                validation_result = validation_controller.check_integrity(generation_result)
            except Exception as exc:
                _stop_reason = f"Validation error: {exc}"
                break

            if validation_result.process_return_code == 0:
                break

            # Feed errors back to the LLM for self-correction
            current_prompt = (
                prompt
                + "\n\nPrevious attempt had the following ngspice errors — fix them:\n"
                + (validation_result.errors_warnings_text or validation_result.log_text)
            )

        elapsed = time.perf_counter() - start_time
        validated = (
            validation_result is not None
            and validation_result.process_return_code == 0
        )
        spice_text = "\n".join(generation_result.netlist) if generation_result else ""

        # ---- DB: SpiceOutput + ValidationReport + PromptSnapshot -------
        spice_record = None
        if message_id is not None and generation_result is not None:
            spice_record = chat_db_interactor.create_spice_output(
                message_id=message_id,
                spice_text=spice_text,
                status="GENERATED" if validated else "FAILED",
            )
            chat_db_interactor.log_validation_result(
                spice_id=spice_record.spice_id,
                is_valid=validated,
                simulator_output=(validation_result.log_text if validation_result else "") or "",
            )
            chat_db_interactor.snapshot_prompt(
                spice_id=spice_record.spice_id,
                prompt_text=prompt,
            )

        # ---- Render schematic + register artifacts ----------------------
        artifact_dicts: List[dict] = []
        if validated and generation_result is not None:
            artifact_paths = visualization_controller.render_schematic(generation_result)
            if artifact_paths:
                svg_path, png_path, pdf_path = artifact_paths
                for path, atype, mime in [
                    (png_path, "SCHEMATIC", "image/png"),
                    (svg_path, "SCHEMATIC", "image/svg+xml"),
                    (pdf_path, "DOCUMENT",  "application/pdf"),
                ]:
                    if path and path.exists():
                        art = self._register_artifact(path, atype, mime)
                        if art is not None:
                            artifact_dicts.append(art)

        # ---- DB: InteractionRecord + artifact links --------------------
        interaction_record = None
        if session_id is not None and message_id is not None:
            primary_art_id = next(
                (a['_id'] for a in artifact_dicts if a['artifact_type'] == "SCHEMATIC"),
                None,
            )
            interaction_record = chat_db_interactor.log_interaction(
                session_id=session_id,
                message_id=message_id,
                spice_id=spice_record.spice_id if spice_record else None,
                artifact_id=primary_art_id,
            )
            for art in artifact_dicts:
                try:
                    chat_db_interactor.link_artifact_to_interaction(
                        interaction_id=interaction_record.interaction_id,
                        artifact_id=art['_id'],
                        purpose=art['artifact_type'],
                    )
                except Exception:
                    pass

        # ---- Build message_response dict -------------------------------
        message_dict = None
        if message_id is not None:
            msg = chat_db_interactor.get_message_by_id(message_id)
            if msg is not None:
                message_dict = {
                    'message_id': str(msg.message_id),
                    'role': msg.role,
                    'text': msg.user_text,
                    'created_at': msg.created_at.isoformat(),
                    'has_spice': spice_record is not None,
                }

        # ---- Build spice_output_response dict --------------------------
        spice_output_dict = None
        if spice_record is not None:
            spice_output_dict = {
                'spice_id': str(spice_record.spice_id),
                'spice_text': spice_record.spice_text,
                'status': spice_record.status,
                'created_at': spice_record.created_at.isoformat(),
            }
        elif generation_result is not None:
            # No DB record (test run without message_id)
            spice_output_dict = {
                'spice_id': None,
                'spice_text': spice_text,
                'status': "GENERATED" if validated else "FAILED",
                'created_at': None,
            }

        # Strip internal '_id' key from public artifact dicts
        public_artifacts = [
            {k: v for k, v in a.items() if k != '_id'}
            for a in artifact_dicts
        ]

        now_iso = (
            interaction_record.created_at.isoformat()
            if interaction_record is not None
            else datetime.now(timezone.utc).isoformat()
        )

        # ---- Build human-readable summary ------------------------------
        if _stop_reason:
            summary = _stop_reason
        else:
            summary = f"Completed in {_format_duration(elapsed)} after {attempts} attempt(s)."
        if spice_output_dict.get('spice_text') and spice_output_dict.get('spice_text').startswith("That request isn't connected with SPICE code"):
            spice_output_dict['spice_text'] = spice_output_dict.get('spice_text')[:spice_output_dict.get('spice_text').index(".end")]
        return MainFlowReport(
            interaction_id=str(interaction_record.interaction_id) if interaction_record else None,
            message=message_dict,
            spice_output=spice_output_dict,
            artifacts=public_artifacts,
            created_at=now_iso,
            validation_result=validation_result,
            netlist=generation_result,
            success=validated,
            attempts=attempts,
            elapsed=elapsed,
            summary=summary,
        )
