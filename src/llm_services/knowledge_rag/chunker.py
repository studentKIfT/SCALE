from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


@dataclass
class TextChunker:
    chunk_size: int = 1000
    overlap: int = 150

    def split(self, text: str) -> List[str]:
        if not isinstance(text, str):
            return []

        text = text.replace("\r\n", "\n").strip()
        if not text:
            return []

        if self.chunk_size <= 0:
            return [text]

        if self.overlap < 0:
            self.overlap = 0
        if self.overlap >= self.chunk_size:
            self.overlap = max(0, self.chunk_size // 4)

        paragraphs = self._split_into_paragraphs(text)
        if not paragraphs:
            return []

        chunks: List[str] = []
        current_parts: List[str] = []
        current_len = 0

        for para in paragraphs:
            para_len = len(para)

            if para_len > self.chunk_size:
                if current_parts:
                    chunks.append("\n\n".join(current_parts).strip())
                    current_parts = []
                    current_len = 0

                long_parts = self._split_long_paragraph(para)
                chunks.extend(long_parts)
                continue

            add_len = para_len + (2 if current_parts else 0)

            if current_len + add_len <= self.chunk_size:
                current_parts.append(para)
                current_len += add_len
            else:
                if current_parts:
                    chunks.append("\n\n".join(current_parts).strip())

                current_parts = [para]
                current_len = para_len

        if current_parts:
            chunks.append("\n\n".join(current_parts).strip())

        return self._apply_overlap(chunks)

    def _split_into_paragraphs(self, text: str) -> List[str]:
        raw_parts = re.split(r"\n\s*\n+", text)
        raw_parts = [p.strip() for p in raw_parts if p.strip()]

        merged: List[str] = []
        i = 0

        while i < len(raw_parts):
            current = raw_parts[i]

            if self._looks_like_heading(current) and i + 1 < len(raw_parts):
                merged.append((current + "\n\n" + raw_parts[i + 1]).strip())
                i += 2
            else:
                merged.append(current)
                i += 1

        return merged

    def _looks_like_heading(self, text: str) -> bool:
        one_line = " ".join(text.split())

        if len(one_line) > 120:
            return False

        patterns = [
            r"^\d+(\.\d+)*\s+.+",              # 11.3.10 .TRAN: Transient Analysis
            r"^[A-Z][A-Za-z0-9 .:_()/+-]{3,80}$",
            r"^\.?[A-Z][A-Z0-9._:-]+\s*:.*$",
        ]

        return any(re.match(p, one_line) for p in patterns)

    def _split_long_paragraph(self, para: str) -> List[str]:
        words = para.split()
        if not words:
            return []

        chunks: List[str] = []
        current_words: List[str] = []
        current_len = 0

        for word in words:
            add_len = len(word) + (1 if current_words else 0)

            if current_len + add_len <= self.chunk_size:
                current_words.append(word)
                current_len += add_len
            else:
                chunks.append(" ".join(current_words).strip())
                current_words = [word]
                current_len = len(word)

        if current_words:
            chunks.append(" ".join(current_words).strip())

        return chunks

    def split_lines(
        self,
        text: str,
        *,
        lines_per_chunk: int = 80,
        overlap_lines: int = 15,
    ) -> List[str]:
        """Split text by line count — suited for structured files like netlists."""
        if not isinstance(text, str):
            return []

        lines = text.splitlines()
        if not lines:
            return []

        if lines_per_chunk <= 0:
            lines_per_chunk = 1

        # Guard: overlap must be strictly less than chunk size to avoid infinite loop
        if overlap_lines >= lines_per_chunk:
            overlap_lines = max(0, lines_per_chunk - 1)

        chunks: List[str] = []
        i = 0
        while i < len(lines):
            chunks.append("\n".join(lines[i: i + lines_per_chunk]))
            i += lines_per_chunk - overlap_lines

        return chunks

    def _apply_overlap(self, chunks: List[str]) -> List[str]:
        if not chunks or self.overlap <= 0:
            return chunks

        out: List[str] = []
        previous_tail = ""

        for i, chunk in enumerate(chunks):
            if i == 0:
                out.append(chunk)
            else:
                combined = (previous_tail + "\n\n" + chunk).strip()
                out.append(combined)

            previous_tail = chunk[-self.overlap:] if len(chunk) > self.overlap else chunk

        return out