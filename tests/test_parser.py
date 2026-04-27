"""Tests for the parser module."""

import json
import os
import tempfile
import pytest

from src.parser import parse_raw_file, extract_json_from_text, fix_malformed_json


# =========================================================================
# Fixtures
# =========================================================================

@pytest.fixture
def tmp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as d:
        yield d


def _write_tmp(tmp_dir: str, content: str, name: str = "test.json") -> str:
    """Helper to write content to a temp file and return its path."""
    path = os.path.join(tmp_dir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


# =========================================================================
# Tests: parse_raw_file
# =========================================================================

class TestParseRawFile:
    """Tests for parse_raw_file function."""

    def test_parse_valid_json_array(self, tmp_dir):
        """Standard JSON array should be parsed correctly."""
        data = [{"instruction": "Test", "output": "Result"}]
        path = _write_tmp(tmp_dir, json.dumps(data))
        result = parse_raw_file(path)
        assert len(result) == 1
        assert result[0]["instruction"] == "Test"

    def test_parse_jsonl_format(self, tmp_dir):
        """Newline-delimited JSON should be parsed correctly."""
        lines = '{"instruction": "A", "output": "1"}\n{"instruction": "B", "output": "2"}\n'
        path = _write_tmp(tmp_dir, lines)
        result = parse_raw_file(path)
        assert len(result) == 2
        assert result[0]["instruction"] == "A"
        assert result[1]["instruction"] == "B"

    def test_parse_mixed_text_and_json(self, tmp_dir):
        """JSON objects embedded in freeform text should be extracted."""
        content = 'Here is some text\n{"instruction": "Mixed", "output": "Test"}\nMore text here'
        path = _write_tmp(tmp_dir, content)
        result = parse_raw_file(path)
        assert len(result) >= 1
        assert result[0]["instruction"] == "Mixed"

    def test_handle_empty_file(self, tmp_dir):
        """Empty file should return an empty list."""
        path = _write_tmp(tmp_dir, "")
        result = parse_raw_file(path)
        assert result == []

    def test_handle_completely_invalid(self, tmp_dir):
        """Completely invalid content should return empty list."""
        path = _write_tmp(tmp_dir, "This is just plain text with no JSON at all.")
        result = parse_raw_file(path)
        assert result == []

    def test_file_not_found(self):
        """Non-existent file should return empty list."""
        result = parse_raw_file("/nonexistent/path/file.json")
        assert result == []

    def test_parse_nested_json(self, tmp_dir):
        """Deeply nested JSON structures should parse correctly."""
        data = [{"instruction": "Nest", "output": "OK", "metadata": {"nested": {"deep": True}}}]
        path = _write_tmp(tmp_dir, json.dumps(data))
        result = parse_raw_file(path)
        assert len(result) == 1
        assert result[0]["metadata"]["nested"]["deep"] is True


# =========================================================================
# Tests: extract_json_from_text
# =========================================================================

class TestExtractJsonFromText:
    """Tests for extract_json_from_text function."""

    def test_extract_multiple_json_objects(self):
        """Multiple JSON objects in text should all be extracted."""
        text = 'Start {"a": 1} middle {"b": 2} end'
        result = extract_json_from_text(text)
        assert len(result) == 2

    def test_extract_no_json(self):
        """Text with no JSON should return empty list."""
        result = extract_json_from_text("No JSON here at all.")
        assert result == []


# =========================================================================
# Tests: fix_malformed_json
# =========================================================================

class TestFixMalformedJson:
    """Tests for fix_malformed_json function."""

    def test_fix_trailing_commas(self):
        """Trailing commas should be removed."""
        raw = '{"key": "value", "num": 42,}'
        result = fix_malformed_json(raw)
        assert result is not None
        assert result["key"] == "value"

    def test_fix_single_quotes(self):
        """Single-quoted strings should be converted to double quotes."""
        raw = "{'key': 'value'}"
        result = fix_malformed_json(raw)
        assert result is not None
        assert result["key"] == "value"

    def test_fix_unquoted_keys(self):
        """Unquoted keys should be quoted."""
        raw = '{key: "value", num: 42}'
        result = fix_malformed_json(raw)
        assert result is not None
        assert result["key"] == "value"

    def test_handle_empty_string(self):
        """Empty string should return None."""
        assert fix_malformed_json("") is None
        assert fix_malformed_json("   ") is None

    def test_handle_none(self):
        """None input should return None."""
        assert fix_malformed_json(None) is None
