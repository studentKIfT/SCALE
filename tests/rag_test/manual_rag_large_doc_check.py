from __future__ import annotations

import shutil
import sys
from pathlib import Path

from pypdf import PdfReader

# ------------------------------------------------------------
# Make sure imports like "from src...." work when running file directly
# ------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.llm_services.knowledge_rag.chunker import TextChunker
from src.llm_services.knowledge_rag.embedding_controller import EmbeddingController
from src.llm_services.knowledge_rag.knowledge_service import KnowledgeRagService
from src.llm_services.knowledge_rag.vector_db import VectorDatabase


def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    Extract text from all pages of a PDF.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    pages_text = []

    for i, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        page_text = page_text.strip()
        if page_text:
            pages_text.append(page_text)

    full_text = "\n\n".join(pages_text).strip()

    if not full_text:
        raise ValueError(f"No text could be extracted from PDF: {pdf_path}")

    return full_text


def preview(text: str, max_len: int = 500) -> str:
    """
    Make output more readable in terminal.
    """
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    return clean[:max_len] + " ..."


def main() -> None:
    # ------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------
    pdf_path = PROJECT_ROOT / "data" / "knowledgebase" / "ngspice-45-manual.pdf"
    chroma_test_dir = PROJECT_ROOT / "tmp_rag_large_doc_test"

    # start clean each run
    if chroma_test_dir.exists():
        shutil.rmtree(chroma_test_dir, ignore_errors=True)

    print("=" * 80)
    print("RAG LARGE DOCUMENT CHECK")
    print("=" * 80)
    print(f"Project root : {PROJECT_ROOT}")
    print(f"PDF path     : {pdf_path}")
    print(f"Chroma path  : {chroma_test_dir}")
    print()

    # ------------------------------------------------------------
    # Read PDF
    # ------------------------------------------------------------
    print("[1] Extracting text from PDF...")
    full_text = extract_text_from_pdf(pdf_path)

    print(f"    Extracted characters : {len(full_text)}")
    print(f"    Extracted words      : {len(full_text.split())}")
    print()

    # ------------------------------------------------------------
    # Build real RAG components
    # ------------------------------------------------------------
    print("[2] Initializing real RAG components...")
    db = VectorDatabase(
        persist_dr=str(chroma_test_dir),
        collection_name="rag_large_doc_test_collection",
    )
    embedder = EmbeddingController()
    chunker = TextChunker()
    rag = KnowledgeRagService(db=db, embedder=embedder, chunker=chunker)

    print(f"    Chunk size : {chunker.chunk_size}")
    print(f"    Overlap    : {chunker.overlap}")
    print()

    # ------------------------------------------------------------
    # Ingest big document
    # ------------------------------------------------------------
    print("[3] Ingesting large PDF into RAG...")
    num_chunks = rag.ingest_document(
        doc_id="ngspice-45-manual.pdf",
        text=full_text,
        user_id="manual-test-user",
        extra_metadata={"source": "knowledgebase_pdf"},
    )

    print(f"    Created chunks : {num_chunks}")

    if num_chunks <= 0:
        raise RuntimeError("Ingestion failed: no chunks were created.")

    print()

    # ------------------------------------------------------------
    # Queries to test what RAG returns
    # ------------------------------------------------------------
    queries = [
        "How do I run transient analysis in ngspice?",
        "What does .tran mean in ngspice?",
        "How can I define a resistor in a SPICE netlist?",
        "What is DC analysis in ngspice?",
    ]

    print("[4] Running retrieval queries...")
    print()

    for query in queries:
        print("-" * 80)
        print(f"QUERY: {query}")
        print("-" * 80)

        results = rag.retrieve_context(
            query=query,
            k=5,
            user_id="manual-test-user",
        )

        print(f"Returned chunks: {len(results)}")

        if not results:
            print("No results returned.\n")
            continue

        for i, chunk in enumerate(results, start=1):
            print(f"\nResult #{i}")
            print(f"  doc_id      : {chunk.doc_id}")
            print(f"  chunk_index : {chunk.chunk_index}")
            print(f"  score       : {chunk.score}")
            print(f"  metadata    : {chunk.metadata}")
            print(f"  text        : {preview(chunk.text, 700)}")

        print()

    # ------------------------------------------------------------
    # Optional: test filter by wrong user_id
    # ------------------------------------------------------------
    print("=" * 80)
    print("[5] Checking user_id filtering...")
    wrong_user_results = rag.retrieve_context(
        query="How do I run transient analysis in ngspice?",
        k=5,
        user_id="some-other-user",
    )
    print(f"Results for wrong user_id: {len(wrong_user_results)}")
    print()

    # ------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------
    print("[6] Cleaning up temporary Chroma folder...")
    try:
        if hasattr(db, "close"):
            db.close()
    except Exception:
        pass

    shutil.rmtree(chroma_test_dir, ignore_errors=True)

    print("Done.")
    print("=" * 80)


if __name__ == "__main__":
    main()