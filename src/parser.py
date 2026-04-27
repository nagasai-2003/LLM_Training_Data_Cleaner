"""
Parser Module — Messy JSON/Text Parsing
========================================

This module handles reading and parsing raw LLM output files that contain
a messy mix of valid JSON, malformed JSON, and freeform text. It applies
multiple strategies to extract and repair structured data.

Strategies applied (in order):
    1. Try parsing as a standard JSON array.
    2. Try parsing as newline-delimited JSON (JSONL).
    3. Extract JSON objects embedded in freeform text using regex.
    4. Attempt to repair common JSON malformations.
"""

import json
import re
import logging
from typing import Optional

# ---------------------------------------------------------------------------
# Logger setup
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)


# =========================================================================
# Public API
# =========================================================================

def parse_raw_file(filepath: str) -> list[dict]:
    """
    Read a raw LLM output file and return a list of parsed records.

    The function attempts multiple parsing strategies:
        1. Standard JSON array
        2. Newline-delimited JSON (JSONL)
        3. JSON objects embedded in freeform text
        4. Malformed JSON repair

    Args:
        filepath: Path to the raw data file.

    Returns:
        A list of parsed dictionaries. Returns an empty list if the
        file cannot be read or contains no recoverable data.
    """
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
            raw_content = fh.read()
    except FileNotFoundError:
        logger.error("File not found: %s", filepath)
        return []
    except PermissionError:
        logger.error("Permission denied: %s", filepath)
        return []
    except OSError as exc:
        logger.error("OS error reading %s: %s", filepath, exc)
        return []

    if not raw_content.strip():
        logger.warning("File is empty: %s", filepath)
        return []

    # Strategy 1: Try standard JSON array
    records = _try_json_array(raw_content)
    if records is not None:
        logger.info("Parsed %d records as JSON array.", len(records))
        return records

    # Strategy 2: Try JSONL (one JSON object per line)
    records = _try_jsonl(raw_content)
    if records:
        logger.info("Parsed %d records as JSONL.", len(records))
        return records

    # Strategy 3: Extract JSON objects from freeform text
    records = extract_json_from_text(raw_content)
    if records:
        logger.info("Extracted %d records from freeform text.", len(records))
        return records

    logger.warning("No records could be parsed from %s", filepath)
    return []


def extract_json_from_text(text: str) -> list[dict]:
    """
    Extract JSON objects embedded within freeform text.

    Uses a brace-matching algorithm to find top-level ``{...}`` blocks,
    then attempts to parse each one (with malformed-JSON repair as a
    fallback).

    Args:
        text: Raw text potentially containing embedded JSON objects.

    Returns:
        A list of successfully parsed dictionaries.
    """
    results: list[dict] = []
    candidates = _find_json_candidates(text)

    for candidate in candidates:
        # Try direct parse first
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                results.append(obj)
                continue
        except json.JSONDecodeError:
            pass

        # Fallback: attempt repair
        repaired = fix_malformed_json(candidate)
        if repaired is not None:
            results.append(repaired)

    return results


def fix_malformed_json(raw: str) -> Optional[dict]:
    """
    Attempt to repair common JSON malformations and parse the result.

    Repairs applied:
        - Remove trailing commas before ``}`` or ``]``.
        - Replace single quotes with double quotes.
        - Add quotes around unquoted keys.
        - Strip JavaScript-style comments.

    Args:
        raw: A raw string that is *almost* valid JSON.

    Returns:
        A parsed dictionary if repair succeeds, otherwise ``None``.
    """
    if not raw or not raw.strip():
        return None

    fixed = raw.strip()

    # Remove single-line comments (// ...)
    fixed = re.sub(r"//.*?$", "", fixed, flags=re.MULTILINE)

    # Remove multi-line comments (/* ... */)
    fixed = re.sub(r"/\*.*?\*/", "", fixed, flags=re.DOTALL)

    # Replace single quotes with double quotes (careful with apostrophes)
    fixed = _replace_single_quotes(fixed)

    # Add quotes around unquoted keys:  {key: "value"} → {"key": "value"}
    fixed = re.sub(
        r'(?<=[{,])\s*([a-zA-Z_]\w*)\s*:',
        r' "\1":',
        fixed,
    )

    # Remove trailing commas:  {"a": 1,} → {"a": 1}
    fixed = re.sub(r",\s*([}\]])", r"\1", fixed)

    # Attempt to parse
    try:
        obj = json.loads(fixed)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    return None


# =========================================================================
# Private helpers
# =========================================================================

def _try_json_array(content: str) -> Optional[list[dict]]:
    """Try parsing content as a JSON array of objects."""
    stripped = content.strip()

    # Quick check: must start with [
    if not stripped.startswith("["):
        return None

    try:
        data = json.loads(stripped)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    except json.JSONDecodeError:
        pass

    # Try with malformed-JSON repairs on the whole blob
    repaired = stripped
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    repaired = _replace_single_quotes(repaired)
    repaired = re.sub(
        r'(?<=[{,\[])\s*([a-zA-Z_]\w*)\s*:',
        r' "\1":',
        repaired,
    )

    try:
        data = json.loads(repaired)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    except json.JSONDecodeError:
        pass

    return None


def _try_jsonl(content: str) -> list[dict]:
    """Try parsing content as newline-delimited JSON."""
    records: list[dict] = []
    lines = content.strip().splitlines()

    for line in lines:
        line = line.strip()
        if not line:
            continue

        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                records.append(obj)
                continue
        except json.JSONDecodeError:
            pass

        # Attempt repair on individual lines
        repaired = fix_malformed_json(line)
        if repaired is not None:
            records.append(repaired)

    return records


def _find_json_candidates(text: str) -> list[str]:
    """
    Find top-level ``{...}`` blocks in text using brace-depth tracking.

    Returns a list of candidate JSON strings.
    """
    candidates: list[str] = []
    depth = 0
    start_idx = -1
    in_string = False
    escape_next = False

    for i, char in enumerate(text):
        if escape_next:
            escape_next = False
            continue

        if char == "\\":
            if in_string:
                escape_next = True
            continue

        if char == '"':
            in_string = not in_string
            continue

        if in_string:
            continue

        if char == "{":
            if depth == 0:
                start_idx = i
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0 and start_idx != -1:
                candidates.append(text[start_idx : i + 1])
                start_idx = -1

    return candidates


def _replace_single_quotes(text: str) -> str:
    """
    Replace single-quoted strings with double-quoted strings.

    This is a best-effort heuristic — it handles simple cases like
    ``{'key': 'value'}`` but may not handle all edge cases perfectly.
    """
    # Pattern: match 'content' where content doesn't contain unescaped '
    result = re.sub(
        r"(?<![a-zA-Z])'((?:[^'\\]|\\.)*?)'",
        r'"\1"',
        text,
    )
    return result
