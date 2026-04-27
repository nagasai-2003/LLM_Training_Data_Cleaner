"""
LLM Training Data Cleaner — Source Package
===========================================

A professional-grade toolkit for cleaning, validating, and structuring
messy LLM-generated training data.

Modules:
    parser        — Parse raw, messy LLM output into structured dicts.
    validator     — Validate records against schemas and regex patterns.
    deduplicator  — Remove duplicate records using content hashing.
    cleaner       — Clean and normalize individual records.
    pipeline      — Orchestrate the full cleaning workflow.
"""

from src.parser import parse_raw_file, extract_json_from_text, fix_malformed_json
from src.validator import (
    validate_record,
    validate_email,
    validate_date,
    validate_phone,
    validate_all_fields,
)
from src.deduplicator import compute_hash, deduplicate
from src.cleaner import clean_record, handle_missing_values, normalize_text
from src.pipeline import CleaningPipeline

__version__ = "1.0.0"
__author__ = "DJSAI"
