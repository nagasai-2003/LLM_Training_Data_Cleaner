"""
Cleaner Module — Record Cleaning & Normalization
==================================================

Handles the "scrubbing" of individual training data records:
    - Fills missing optional fields with sensible defaults.
    - Flags missing required fields.
    - Normalizes whitespace, encoding quirks, and text formatting.
    - Maps free-form category strings to canonical enum values.
"""

import re
import uuid
import logging
from typing import Any

logger = logging.getLogger(__name__)

CATEGORY_MAP: dict[str, str] = {
    "qa": "qa", "q&a": "qa", "question_answer": "qa",
    "question-answer": "qa", "question answering": "qa",
    "summarization": "summarization", "summary": "summarization",
    "summarize": "summarization",
    "translation": "translation", "translate": "translation",
    "code": "code", "coding": "code", "code generation": "code",
    "programming": "code",
    "chat": "chat", "conversation": "chat", "dialogue": "chat",
    "dialog": "chat", "chatbot": "chat",
    "reasoning": "reasoning", "logic": "reasoning", "math": "reasoning",
    "creative_writing": "creative_writing", "creative writing": "creative_writing",
    "writing": "creative_writing", "story": "creative_writing",
    "classification": "classification", "classify": "classification",
    "sentiment": "classification",
    "extraction": "extraction", "extract": "extraction",
    "ner": "extraction",
}


def clean_record(record: dict) -> tuple[dict, list[str]]:
    """Apply all cleaning steps to a single training data record.

    Args:
        record: A raw training data record.

    Returns:
        Tuple of (cleaned_record, warnings).
    """
    warnings: list[str] = []
    cleaned = dict(record)

    cleaned, missing_warnings = handle_missing_values(cleaned)
    warnings.extend(missing_warnings)

    for field in ("instruction", "input", "output"):
        if field in cleaned and isinstance(cleaned[field], str):
            cleaned[field] = normalize_text(cleaned[field])

    if "category" in cleaned:
        cleaned["category"] = normalize_category(cleaned["category"])

    if not cleaned.get("id"):
        cleaned["id"] = str(uuid.uuid4())[:8]
        warnings.append("Generated missing 'id' field.")

    if "metadata" in cleaned and isinstance(cleaned["metadata"], dict):
        cleaned["metadata"] = _clean_metadata(cleaned["metadata"])

    return (cleaned, warnings)


def handle_missing_values(record: dict) -> tuple[dict, list[str]]:
    """Handle null and missing values in a training data record.

    Args:
        record: The record to process.

    Returns:
        Tuple of (processed_record, warnings).
    """
    warnings: list[str] = []
    processed = dict(record)

    for required_field in ("instruction", "output"):
        value = processed.get(required_field)
        if value is None or (isinstance(value, str) and not value.strip()):
            warnings.append(f"Missing required field: '{required_field}'.")
            if value is None:
                processed[required_field] = ""
        elif not isinstance(value, str):
            processed[required_field] = str(value)
            warnings.append(f"Field '{required_field}' converted to string.")

    if "input" not in processed or processed["input"] is None:
        processed["input"] = ""
    if "category" not in processed or processed["category"] is None:
        processed["category"] = "other"
    if "metadata" not in processed or processed["metadata"] is None:
        processed["metadata"] = {}
    if not isinstance(processed.get("input"), str):
        processed["input"] = str(processed["input"])

    return (processed, warnings)


def normalize_text(text: str) -> str:
    """Normalize a text string: strip whitespace, fix encoding artifacts.

    Args:
        text: The raw text to normalize.

    Returns:
        The cleaned text string.
    """
    if not isinstance(text, str):
        return str(text) if text is not None else ""

    text = text.strip()

    encoding_fixes = {
        "\u00e2\u0080\u0099": "'", "\u00e2\u0080\u009c": '"',
        "\u00e2\u0080\u009d": '"', "\u00e2\u0080\u0094": "—",
        "\x00": "", "\ufeff": "",
    }
    for bad, good in encoding_fixes.items():
        text = text.replace(bad, good)

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def normalize_category(category: Any) -> str:
    """Map a free-form category string to a canonical value.

    Args:
        category: The raw category value.

    Returns:
        A canonical category string from the allowed enum.
    """
    if not isinstance(category, str) or not category.strip():
        return "other"
    return CATEGORY_MAP.get(category.strip().lower(), "other")


def _clean_metadata(metadata: dict) -> dict:
    """Clean and normalize the metadata sub-object."""
    cleaned = dict(metadata)
    for str_field in ("author_email", "created_date", "phone", "source"):
        if str_field in cleaned and cleaned[str_field] is not None:
            cleaned[str_field] = str(cleaned[str_field]).strip()
    if "quality_score" in cleaned:
        try:
            score = float(cleaned["quality_score"])
            cleaned["quality_score"] = max(0.0, min(1.0, score))
        except (ValueError, TypeError):
            cleaned["quality_score"] = 0.0
    return cleaned
