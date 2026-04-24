
from __future__ import annotations

from src.llm_services.knowledge_rag.chunker import TextChunker


def test_split_lines_non_string_returns_empty() -> None:
    c = TextChunker(chunk_size=50, overlap=10)
    assert c.split_lines(None) == []  # type: ignore[arg-type]


def test_split_lines_chunks_with_overlap() -> None:
    c = TextChunker(chunk_size=50, overlap=10)
    text = "\n".join([f"line {i}" for i in range(1, 11)])

    chunks = c.split_lines(text, lines_per_chunk=4, overlap_lines=1)

    # Expect chunks: [1-4], [4-7], [7-10] (line 4 overlaps, etc.)
    assert len(chunks) >= 2
    assert "line 1" in chunks[0]
    assert "line 4" in chunks[0]
    assert "line 4" in chunks[1]  # overlap
    assert "line 10" in chunks[-1]


def test_split_lines_overlap_guard_does_not_infinite_loop() -> None:
    c = TextChunker(chunk_size=50, overlap=10)
    text = "\n".join([f"L{i}" for i in range(1, 6)])

    # overlap_lines >= lines_per_chunk should be reduced internally
    chunks = c.split_lines(text, lines_per_chunk=2, overlap_lines=999)
    assert chunks  # still produces output
    assert len(chunks) <= 5  # sanity guard


def test_split_text_basic_and_end_conditions() -> None:
    c = TextChunker(chunk_size=10, overlap=3)
    text = "0123456789ABCDEFGHIJ"  # length 20

    chunks = c.split(text)
    assert chunks  # not empty
    # Should cover the text (roughly), without infinite loops
    assert "".join(chunks).replace(" ", "")  # ensure strings
    assert len(chunks) >= 2


def test_split_text_chunk_size_zero_returns_whole_text() -> None:
    c = TextChunker(chunk_size=0, overlap=0)
    assert c.split(" hello ") == ["hello"]
