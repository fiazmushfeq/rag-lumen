"""Unit tests for the recursive chunker.

These tests are pure-Python with no I/O — they run in CI without any
external dependencies (no DB, no API keys).
"""

import pytest

from app.core.chunker import chunk_text


def test_empty_text_returns_empty():
    assert chunk_text("") == []


def test_whitespace_only_returns_empty():
    assert chunk_text("   \n\n  ") == []


def test_short_text_returns_single_chunk():
    text = "Hello, world."
    chunks = chunk_text(text, chunk_size=200, overlap=20)
    assert chunks == ["Hello, world."]


def test_paragraph_split():
    text = "First paragraph content.\n\nSecond paragraph content.\n\nThird paragraph content."
    chunks = chunk_text(text, chunk_size=40, overlap=0)
    assert len(chunks) > 1
    # Every piece that went into chunks should appear somewhere in the output
    joined = " ".join(chunks)
    assert "First" in joined
    assert "Second" in joined
    assert "Third" in joined


def test_chunks_respect_size_limit():
    # 200 words × ~5 chars each = ~1000 chars; chunk_size=100 should produce ~10+ chunks
    text = "word " * 200
    chunks = chunk_text(text, chunk_size=100, overlap=10)
    assert len(chunks) > 5
    # Allow slight overage from overlap seeding (up to chunk_size + overlap + 1)
    for chunk in chunks:
        assert len(chunk) <= 111, f"Chunk too long ({len(chunk)}): {chunk[:50]!r}"


def test_overlap_seeds_next_chunk():
    # With overlap=10, the start of chunk[1] should share characters with the end of chunk[0]
    text = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu"
    chunks = chunk_text(text, chunk_size=25, overlap=10)
    assert len(chunks) >= 2
    # The tail of chunk[0] should appear somewhere in chunk[1]
    tail = chunks[0][-10:]
    assert tail in chunks[1], f"Expected overlap tail {tail!r} in {chunks[1]!r}"


def test_no_overlap_produces_non_overlapping_chunks():
    text = "aaa bbb ccc ddd eee fff ggg hhh iii jjj kkk lll mmm nnn"
    chunks = chunk_text(text, chunk_size=15, overlap=0)
    assert len(chunks) >= 2
    # Without overlap, chunks should not have obvious repeated tails
    # (relaxed check — just ensure they are distinct)
    assert len(set(chunks)) == len(chunks)


def test_long_word_hard_cut():
    # A single token longer than chunk_size should still be returned
    long_word = "x" * 600
    chunks = chunk_text(long_word, chunk_size=200, overlap=0)
    assert len(chunks) >= 3
    total = "".join(chunks)
    assert "x" * 600 in total or len(total) >= 600
