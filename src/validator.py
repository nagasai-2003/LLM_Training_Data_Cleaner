"""
Validator Module — Data Validation Engine
==========================================

Validates training data records against a JSON Schema and applies
regex-based validation for specific fields (email, date, phone).

The validator never raises exceptions for invalid data — instead it
returns structured error information so the pipeline can decide how
to handle each case.
"""

import re
import json
import logging
from datetime import datetime
from typing import Any

import jsonschema

# ---------------------------------------------------------------------------
# Logger setup
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Regex patterns (compiled once for performance)
# ---------------------------------------------------------------------------
EMAIL_PATTERN = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)

DATE_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}$"
)

PHONE_PATTERN = re.compile(
    r"^(\+?\d{1,3}[\s\-]?)?"          # Optional country code
    r"(\(?\d{2,4}\)?[\s\-]?)?"        # Optional area code
    r"\d{3,4}[\s\-]?\d{3,4}$"         # Main number
)


# =========================================================================
# Public API
# =========================================================================

def validate_record(record: dict, schema: dict) -> tuple[bool, list[str]]:
    """
    Validate a single record against a JSON Schema.

    Args:
        record: The data record to validate.
        schema: The JSON Schema to validate against.

    Returns:
        A tuple of ``(is_valid, errors)`` where *errors* is a list of
        human-readable error messages (empty if valid).
    """
    errors: list[str] = []

    try:
        jsonschema.validate(instance=record, schema=schema)
    except jsonschema.ValidationError as exc:
        # Collect all errors, not just the first
        validator = jsonschema.Draft7Validator(schema)
        for error in validator.iter_errors(record):
            path = " → ".join(str(p) for p in error.absolute_path) or "(root)"
            errors.append(f"Schema error at '{path}': {error.message}")
    except jsonschema.SchemaError as exc:
        errors.append(f"Invalid schema: {exc.message}")
        logger.error("Invalid schema provided: %s", exc.message)

    return (len(errors) == 0, errors)


def validate_email(email: str) -> bool:
    """
    Validate an email address using a regex pattern.

    Accepted format: ``user@domain.tld``

    Args:
        email: The email string to validate.

    Returns:
        ``True`` if the email matches the expected format.
    """
    if not isinstance(email, str):
        return False
    return bool(EMAIL_PATTERN.match(email.strip()))


def validate_date(date_str: str) -> bool:
    """
    Validate a date string in ``YYYY-MM-DD`` format.

    Checks both the format (via regex) **and** that the date is
    actually valid (e.g., rejects ``2024-13-45``).

    Args:
        date_str: The date string to validate.

    Returns:
        ``True`` if the string is a valid ``YYYY-MM-DD`` date.
    """
    if not isinstance(date_str, str):
        return False

    date_str = date_str.strip()

    # Step 1: Check format
    if not DATE_PATTERN.match(date_str):
        return False

    # Step 2: Check actual date validity
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_phone(phone: str) -> bool:
    """
    Validate a phone number against common formats.

    Supported formats:
        - ``+1-555-123-4567``
        - ``(555) 123-4567``
        - ``555-123-4567``
        - ``5551234567``
        - ``+91 9876543210``

    Args:
        phone: The phone number string to validate.

    Returns:
        ``True`` if the phone number matches an accepted pattern.
    """
    if not isinstance(phone, str):
        return False

    # Strip all non-essential characters for a secondary digit-count check
    cleaned = phone.strip()

    if not cleaned:
        return False

    # Check against the compiled pattern
    if PHONE_PATTERN.match(cleaned):
        return True

    # Fallback: if the string contains 7-15 digits total, accept it
    digits_only = re.sub(r"\D", "", cleaned)
    if 7 <= len(digits_only) <= 15:
        # Make sure the original doesn't contain letters
        if not re.search(r"[a-zA-Z]", cleaned):
            return True

    return False


def validate_all_fields(record: dict) -> tuple[bool, list[str]]:
    """
    Run all field-level validators on a record.

    Checks the ``metadata`` sub-object for ``author_email``,
    ``created_date``, and ``phone`` fields.

    Args:
        record: The data record to validate.

    Returns:
        A tuple of ``(all_valid, errors)`` where *errors* lists
        each field that failed validation.
    """
    errors: list[str] = []
    metadata: dict = record.get("metadata", {})

    if not isinstance(metadata, dict):
        errors.append("'metadata' is not a valid object.")
        return (False, errors)

    # --- Email validation ---
    email = metadata.get("author_email")
    if email is not None and email != "":
        if not validate_email(email):
            errors.append(
                f"Invalid email format: '{email}'. "
                f"Expected format: user@domain.tld"
            )

    # --- Date validation ---
    date_str = metadata.get("created_date")
    if date_str is not None and date_str != "":
        if not validate_date(date_str):
            errors.append(
                f"Invalid date format: '{date_str}'. "
                f"Expected format: YYYY-MM-DD"
            )

    # --- Phone validation ---
    phone = metadata.get("phone")
    if phone is not None and phone != "":
        if not validate_phone(phone):
            errors.append(
                f"Invalid phone format: '{phone}'. "
                f"Expected formats: +1-555-123-4567, (555) 123-4567, etc."
            )

    is_valid = len(errors) == 0
    return (is_valid, errors)


def load_schema(schema_path: str) -> dict:
    """
    Load a JSON Schema from a file.

    Args:
        schema_path: Path to the JSON Schema file.

    Returns:
        The parsed schema as a dictionary.

    Raises:
        FileNotFoundError: If the schema file doesn't exist.
        json.JSONDecodeError: If the schema file is not valid JSON.
    """
    try:
        with open(schema_path, "r", encoding="utf-8") as fh:
            schema = json.load(fh)
        logger.info("Schema loaded from %s", schema_path)
        return schema
    except FileNotFoundError:
        logger.error("Schema file not found: %s", schema_path)
        raise
    except json.JSONDecodeError as exc:
        logger.error("Invalid JSON in schema file %s: %s", schema_path, exc)
        raise
