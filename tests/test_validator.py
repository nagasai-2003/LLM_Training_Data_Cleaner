"""Tests for the validator module."""

import pytest
from src.validator import validate_email, validate_date, validate_phone, validate_record, validate_all_fields


# =========================================================================
# Tests: validate_email
# =========================================================================

class TestValidateEmail:
    def test_valid_email(self):
        assert validate_email("user@example.com") is True

    def test_valid_email_with_dots(self):
        assert validate_email("first.last@domain.org") is True

    def test_invalid_email_no_at(self):
        assert validate_email("userexample.com") is False

    def test_invalid_email_no_domain(self):
        assert validate_email("user@") is False

    def test_invalid_email_at_start(self):
        assert validate_email("@domain.com") is False

    def test_invalid_email_non_string(self):
        assert validate_email(12345) is False
        assert validate_email(None) is False


# =========================================================================
# Tests: validate_date
# =========================================================================

class TestValidateDate:
    def test_valid_date(self):
        assert validate_date("2024-03-15") is True

    def test_invalid_date_wrong_format(self):
        assert validate_date("15/03/2024") is False
        assert validate_date("March 15, 2024") is False

    def test_invalid_date_impossible(self):
        assert validate_date("2024-13-45") is False

    def test_invalid_date_non_string(self):
        assert validate_date(20240315) is False


# =========================================================================
# Tests: validate_phone
# =========================================================================

class TestValidatePhone:
    def test_valid_phone_formats(self):
        assert validate_phone("+1-555-123-4567") is True
        assert validate_phone("555-123-4567") is True
        assert validate_phone("5551234567") is True

    def test_invalid_phone_with_letters(self):
        assert validate_phone("abc-def-ghij") is False
        assert validate_phone("phone_number_here") is False

    def test_invalid_phone_non_string(self):
        assert validate_phone(1234567890) is False


# =========================================================================
# Tests: validate_record (schema validation)
# =========================================================================

class TestValidateRecord:
    @pytest.fixture
    def schema(self):
        return {
            "type": "object",
            "required": ["instruction", "output"],
            "properties": {
                "instruction": {"type": "string", "minLength": 5},
                "output": {"type": "string", "minLength": 5},
            },
        }

    def test_schema_validation_pass(self, schema):
        record = {"instruction": "Explain ML", "output": "ML is a subset of AI"}
        is_valid, errors = validate_record(record, schema)
        assert is_valid is True
        assert errors == []

    def test_schema_validation_missing_required(self, schema):
        record = {"output": "Only output here"}
        is_valid, errors = validate_record(record, schema)
        assert is_valid is False
        assert len(errors) > 0

    def test_schema_validation_wrong_type(self, schema):
        record = {"instruction": 12345, "output": "Valid output text"}
        is_valid, errors = validate_record(record, schema)
        assert is_valid is False


# =========================================================================
# Tests: validate_all_fields
# =========================================================================

class TestValidateAllFields:
    def test_validate_all_fields_valid(self):
        record = {"metadata": {"author_email": "test@example.com", "created_date": "2024-01-01", "phone": "555-123-4567"}}
        is_valid, errors = validate_all_fields(record)
        assert is_valid is True

    def test_validate_all_fields_mixed(self):
        record = {"metadata": {"author_email": "not-valid", "created_date": "2024-01-01", "phone": "555-123-4567"}}
        is_valid, errors = validate_all_fields(record)
        assert is_valid is False
        assert any("email" in e.lower() for e in errors)

    def test_validate_no_metadata(self):
        record = {}
        is_valid, errors = validate_all_fields(record)
        assert is_valid is True  # No metadata means nothing to validate
