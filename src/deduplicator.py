"""
Deduplicator Module — Hash-Based Duplicate Removal
====================================================

Removes duplicate training records by computing a SHA-256 hash of each
record's *content* fields (``instruction`` + ``output``). Two records
with identical instruction and output text are considered duplicates
regardless of differences in metadata or formatting.

Why SHA-256?
    - Deterministic: same input always produces the same hash.
    - Fast: hashing is O(n) in the length of the input.
    - Collision-resistant: probability of two different inputs producing
      the same hash is astronomically low (~1 in 2^128).
"""

import hashlib
import json
import logging
from typing import Any

# ---------------------------------------------------------------------------
# Logger setup
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)


# =========================================================================
# Public API
# =========================================================================

def compute_hash(record: dict) -> str:
    """
    Compute a SHA-256 content hash for a training record.

    The hash is based on the ``instruction`` and ``output`` fields only,
    after normalizing whitespace. This means records with identical
    content but different metadata will hash to the same value.

    Args:
        record: A training data record dictionary.

    Returns:
        A hex-encoded SHA-256 hash string.
    """
    # Extract content fields, normalize whitespace
    instruction = _normalize_for_hash(record.get("instruction", ""))
    output_text = _normalize_for_hash(record.get("output", ""))

    # Build a canonical string for hashing
    canonical = json.dumps(
        {"instruction": instruction, "output": output_text},
        sort_keys=True,
        ensure_ascii=True,
    )

    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def deduplicate(records: list[dict]) -> tuple[list[dict], int]:
    """
    Remove duplicate records from a list using content hashing.

    The first occurrence of each unique record is kept; subsequent
    duplicates are discarded.

    Args:
        records: A list of training data record dictionaries.

    Returns:
        A tuple of ``(unique_records, num_duplicates_removed)``.
    """
    seen_hashes: set[str] = set()
    unique_records: list[dict] = []
    duplicates_removed: int = 0

    for record in records:
        record_hash = compute_hash(record)

        if record_hash in seen_hashes:
            duplicates_removed += 1
            logger.debug(
                "Duplicate removed (hash=%s…): instruction='%s'",
                record_hash[:12],
                str(record.get("instruction", ""))[:50],
            )
        else:
            seen_hashes.add(record_hash)
            unique_records.append(record)

    logger.info(
        "Deduplication complete: %d unique, %d duplicates removed.",
        len(unique_records),
        duplicates_removed,
    )

    return (unique_records, duplicates_removed)


# =========================================================================
# Private helpers
# =========================================================================

def _normalize_for_hash(text: Any) -> str:
    """
    Normalize a text value for consistent hashing.

    - Converts to string if necessary.
    - Strips leading/trailing whitespace.
    - Collapses multiple whitespace characters into single spaces.
    - Converts to lowercase for case-insensitive dedup.
    """
    if text is None:
        return ""
    text = str(text).strip()
    # Collapse whitespace
    text = " ".join(text.split())
    # Lowercase for consistent comparison
    text = text.lower()
    return text
