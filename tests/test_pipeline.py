"""Tests for the pipeline module — end-to-end integration tests."""

import json
import os
import tempfile
import pytest

from src.pipeline import CleaningPipeline


@pytest.fixture
def test_env():
    """Create a temporary environment with sample data, schema, and output dir."""
    with tempfile.TemporaryDirectory() as tmp:
        # Create raw data
        raw_dir = os.path.join(tmp, "raw_data")
        os.makedirs(raw_dir)
        raw_path = os.path.join(raw_dir, "test_data.json")

        data = [
            {"id": "1", "instruction": "What is AI?", "input": "", "output": "AI is artificial intelligence.", "category": "qa",
             "metadata": {"author_email": "test@test.com", "created_date": "2024-01-01", "phone": "555-123-4567", "source": "test", "quality_score": 0.9}},
            {"id": "2", "instruction": "What is ML?", "input": "", "output": "ML is machine learning.", "category": "qa",
             "metadata": {"author_email": "ml@test.com", "created_date": "2024-01-02", "phone": "555-234-5678", "source": "test", "quality_score": 0.85}},
            {"id": "1_dup", "instruction": "What is AI?", "input": "", "output": "AI is artificial intelligence.", "category": "qa",
             "metadata": {"author_email": "dup@test.com", "created_date": "2024-02-01", "phone": "555-999-0000", "source": "dup", "quality_score": 0.5}},
        ]
        with open(raw_path, "w") as f:
            json.dump(data, f)

        # Create schema
        schema_dir = os.path.join(tmp, "schemas")
        os.makedirs(schema_dir)
        schema_path = os.path.join(schema_dir, "schema.json")
        schema = {
            "type": "object",
            "required": ["instruction", "output"],
            "properties": {
                "id": {"type": "string"},
                "instruction": {"type": "string", "minLength": 5},
                "input": {"type": "string"},
                "output": {"type": "string", "minLength": 5},
                "category": {"type": "string"},
                "metadata": {"type": "object"},
            },
            "additionalProperties": False,
        }
        with open(schema_path, "w") as f:
            json.dump(schema, f)

        output_dir = os.path.join(tmp, "output")

        yield {
            "raw_path": raw_path,
            "schema_path": schema_path,
            "output_dir": output_dir,
            "tmp": tmp,
        }


class TestPipeline:
    def test_full_pipeline_with_sample_data(self, test_env):
        """Full pipeline should run without errors."""
        pipeline = CleaningPipeline(
            raw_path=test_env["raw_path"],
            output_dir=test_env["output_dir"],
            schema_path=test_env["schema_path"],
        )
        stats = pipeline.run()
        assert "error" not in stats
        assert stats["total_raw_records"] == 3
        assert stats["duplicates_removed"] == 1
        assert stats["final_clean_records"] == 2

    def test_output_files_created(self, test_env):
        """Pipeline should create all expected output files."""
        pipeline = CleaningPipeline(
            raw_path=test_env["raw_path"],
            output_dir=test_env["output_dir"],
            schema_path=test_env["schema_path"],
        )
        pipeline.run()
        assert os.path.isfile(os.path.join(test_env["output_dir"], "clean_data.csv"))
        assert os.path.isfile(os.path.join(test_env["output_dir"], "clean_data.json"))
        assert os.path.isfile(os.path.join(test_env["output_dir"], "validation_report.txt"))
        assert os.path.isfile(os.path.join(test_env["output_dir"], "error_log.txt"))

    def test_report_statistics(self, test_env):
        """Validation report should contain expected metrics."""
        pipeline = CleaningPipeline(
            raw_path=test_env["raw_path"],
            output_dir=test_env["output_dir"],
            schema_path=test_env["schema_path"],
        )
        stats = pipeline.run()
        report_path = os.path.join(test_env["output_dir"], "validation_report.txt")
        with open(report_path) as f:
            content = f.read()
        assert "SUCCESS RATE" in content
        assert str(stats["duplicates_removed"]) in content

    def test_pipeline_with_empty_input(self):
        """Pipeline should handle an empty input file gracefully."""
        with tempfile.TemporaryDirectory() as tmp:
            raw_path = os.path.join(tmp, "empty.json")
            with open(raw_path, "w") as f:
                f.write("[]")
            schema_path = os.path.join(tmp, "schema.json")
            with open(schema_path, "w") as f:
                json.dump({"type": "object"}, f)
            output_dir = os.path.join(tmp, "output")

            pipeline = CleaningPipeline(raw_path, output_dir, schema_path)
            stats = pipeline.run()
            assert stats["total_raw_records"] == 0

    def test_pipeline_error_log(self, test_env):
        """Error log should be created even when no errors occur."""
        pipeline = CleaningPipeline(
            raw_path=test_env["raw_path"],
            output_dir=test_env["output_dir"],
            schema_path=test_env["schema_path"],
        )
        pipeline.run()
        error_log = os.path.join(test_env["output_dir"], "error_log.txt")
        assert os.path.isfile(error_log)
