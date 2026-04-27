"""Tests for the deduplicator module."""

import pytest
from src.deduplicator import compute_hash, deduplicate


class TestComputeHash:
    def test_same_content_same_hash(self):
        """Identical content should produce identical hashes."""
        r1 = {"instruction": "What is AI?", "output": "AI is artificial intelligence."}
        r2 = {"instruction": "What is AI?", "output": "AI is artificial intelligence."}
        assert compute_hash(r1) == compute_hash(r2)

    def test_different_content_different_hash(self):
        """Different content should produce different hashes."""
        r1 = {"instruction": "What is AI?", "output": "AI is artificial intelligence."}
        r2 = {"instruction": "What is ML?", "output": "ML is machine learning."}
        assert compute_hash(r1) != compute_hash(r2)

    def test_metadata_ignored(self):
        """Same content with different metadata should hash the same."""
        r1 = {"instruction": "Test", "output": "Result", "metadata": {"source": "a"}}
        r2 = {"instruction": "Test", "output": "Result", "metadata": {"source": "b"}}
        assert compute_hash(r1) == compute_hash(r2)


class TestDeduplicate:
    def test_no_duplicates(self):
        """All unique records should be kept."""
        records = [
            {"instruction": "A", "output": "1"},
            {"instruction": "B", "output": "2"},
            {"instruction": "C", "output": "3"},
        ]
        unique, removed = deduplicate(records)
        assert len(unique) == 3
        assert removed == 0

    def test_exact_duplicates(self):
        """Identical records should be removed."""
        records = [
            {"instruction": "A", "output": "1"},
            {"instruction": "A", "output": "1"},
            {"instruction": "A", "output": "1"},
        ]
        unique, removed = deduplicate(records)
        assert len(unique) == 1
        assert removed == 2

    def test_near_duplicates_different_metadata(self):
        """Same content but different metadata should still be deduped."""
        records = [
            {"instruction": "Test", "output": "Result", "id": "001"},
            {"instruction": "Test", "output": "Result", "id": "002"},
        ]
        unique, removed = deduplicate(records)
        assert len(unique) == 1
        assert removed == 1

    def test_empty_list(self):
        """Empty input should return empty output."""
        unique, removed = deduplicate([])
        assert unique == []
        assert removed == 0

    def test_single_record(self):
        """Single record should be returned unchanged."""
        records = [{"instruction": "Solo", "output": "One"}]
        unique, removed = deduplicate(records)
        assert len(unique) == 1
        assert removed == 0
