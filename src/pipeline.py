"""
Pipeline Module — Orchestrates the Full Cleaning Workflow
==========================================================

The CleaningPipeline class ties together all modules (parser, cleaner,
validator, deduplicator) into a single, easy-to-run workflow that reads
raw data, processes it, and produces clean output files with reports.
"""

import json
import os
import logging
from datetime import datetime
from typing import Any

import pandas as pd

from src.parser import parse_raw_file
from src.cleaner import clean_record
from src.validator import validate_record, validate_all_fields, load_schema
from src.deduplicator import deduplicate

logger = logging.getLogger(__name__)


class CleaningPipeline:
    """Orchestrates the full data cleaning workflow.

    Attributes:
        raw_path: Path to the raw input data file.
        output_dir: Directory where output files will be written.
        schema_path: Path to the JSON Schema file.
    """

    def __init__(self, raw_path: str, output_dir: str, schema_path: str) -> None:
        self.raw_path = raw_path
        self.output_dir = output_dir
        self.schema_path = schema_path
        self._errors: list[dict] = []

    def run(self) -> dict:
        """Execute the full cleaning pipeline.

        Returns:
            A stats dictionary with counts and success rate.
        """
        os.makedirs(self.output_dir, exist_ok=True)

        # Load schema
        try:
            schema = load_schema(self.schema_path)
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            logger.error("Failed to load schema: %s", exc)
            return {"error": str(exc)}

        # Step 1: Parse raw data
        logger.info("=== Step 1: Parsing raw data ===")
        raw_records = parse_raw_file(self.raw_path)
        total_raw = len(raw_records)
        logger.info("Parsed %d raw records.", total_raw)

        if total_raw == 0:
            logger.warning("No records found. Aborting pipeline.")
            stats = self._build_stats(0, 0, 0, 0, 0)
            self._generate_report(stats)
            self._generate_error_log()
            return stats

        # Step 2: Clean records
        logger.info("=== Step 2: Cleaning records ===")
        cleaned_records: list[dict] = []
        records_with_warnings = 0

        for i, record in enumerate(raw_records):
            try:
                cleaned, warnings = clean_record(record)
                cleaned_records.append(cleaned)
                if warnings:
                    records_with_warnings += 1
                    for w in warnings:
                        self._log_error(i, record, f"Cleaning warning: {w}")
            except Exception as exc:
                self._log_error(i, record, f"Cleaning failed: {exc}")
                logger.error("Record %d cleaning failed: %s", i, exc)

        # Step 3: Validate records
        logger.info("=== Step 3: Validating records ===")
        valid_records: list[dict] = []
        validation_failures = 0

        for i, record in enumerate(cleaned_records):
            try:
                # Schema validation
                schema_ok, schema_errors = validate_record(record, schema)

                # Field-level validation
                fields_ok, field_errors = validate_all_fields(record)

                all_errors = schema_errors + field_errors

                if all_errors:
                    validation_failures += 1
                    for err in all_errors:
                        self._log_error(i, record, f"Validation: {err}")

                # Keep the record even with field validation issues,
                # but flag schema failures
                if schema_ok:
                    valid_records.append(record)
                else:
                    # Still include but log — only reject truly broken records
                    if record.get("instruction") and record.get("output"):
                        valid_records.append(record)
                    else:
                        self._log_error(
                            i, record,
                            "Record rejected: missing required fields."
                        )
            except Exception as exc:
                self._log_error(i, record, f"Validation crashed: {exc}")
                logger.error("Record %d validation failed: %s", i, exc)

        # Step 4: Deduplicate
        logger.info("=== Step 4: Deduplicating records ===")
        unique_records, dupes_removed = deduplicate(valid_records)

        # Step 5: Export
        logger.info("=== Step 5: Exporting results ===")
        csv_path = os.path.join(self.output_dir, "clean_data.csv")
        json_path = os.path.join(self.output_dir, "clean_data.json")

        self.export_csv(unique_records, csv_path)
        self.export_json(unique_records, json_path)

        # Step 6: Generate reports
        stats = self._build_stats(
            total_raw=total_raw,
            total_cleaned=len(cleaned_records),
            total_valid=len(valid_records),
            duplicates_removed=dupes_removed,
            final_count=len(unique_records),
        )

        report_path = os.path.join(self.output_dir, "validation_report.txt")
        error_log_path = os.path.join(self.output_dir, "error_log.txt")

        self._generate_report(stats, report_path)
        self._generate_error_log(error_log_path)

        logger.info("=== Pipeline complete ===")
        logger.info("Final: %d clean records.", len(unique_records))

        return stats

    def export_csv(self, records: list[dict], filepath: str) -> None:
        """Export records to a CSV file using pandas.

        Args:
            records: List of clean record dicts.
            filepath: Output CSV file path.
        """
        try:
            if not records:
                pd.DataFrame().to_csv(filepath, index=False)
                return

            # Flatten metadata into top-level columns
            flat_records = []
            for rec in records:
                flat = {
                    k: v for k, v in rec.items() if k != "metadata"
                }
                metadata = rec.get("metadata", {})
                if isinstance(metadata, dict):
                    for mk, mv in metadata.items():
                        flat[f"metadata_{mk}"] = mv
                flat_records.append(flat)

            df = pd.DataFrame(flat_records)
            df.to_csv(filepath, index=False, encoding="utf-8")
            logger.info("CSV exported to %s (%d records).", filepath, len(records))
        except Exception as exc:
            logger.error("Failed to export CSV: %s", exc)

    def export_json(self, records: list[dict], filepath: str) -> None:
        """Export records to a JSON file.

        Args:
            records: List of clean record dicts.
            filepath: Output JSON file path.
        """
        try:
            with open(filepath, "w", encoding="utf-8") as fh:
                json.dump(records, fh, indent=2, ensure_ascii=False)
            logger.info("JSON exported to %s (%d records).", filepath, len(records))
        except Exception as exc:
            logger.error("Failed to export JSON: %s", exc)

    def _build_stats(
        self,
        total_raw: int,
        total_cleaned: int,
        total_valid: int,
        duplicates_removed: int,
        final_count: int,
    ) -> dict:
        """Build the statistics dictionary."""
        success_rate = (final_count / total_raw * 100) if total_raw > 0 else 0.0
        return {
            "total_raw_records": total_raw,
            "records_cleaned": total_cleaned,
            "records_validated": total_valid,
            "duplicates_removed": duplicates_removed,
            "final_clean_records": final_count,
            "records_rejected": total_raw - final_count,
            "success_rate_percent": round(success_rate, 2),
        }

    def _generate_report(
        self, stats: dict, filepath: str = "output/validation_report.txt"
    ) -> None:
        """Generate the validation report text file."""
        try:
            report_lines = [
                "=" * 60,
                "  LLM TRAINING DATA CLEANER — VALIDATION REPORT",
                "=" * 60,
                f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "-" * 60,
                "",
                f"  Total raw records processed:  {stats.get('total_raw_records', 0)}",
                f"  Records successfully cleaned: {stats.get('records_cleaned', 0)}",
                f"  Records passing validation:   {stats.get('records_validated', 0)}",
                f"  Duplicates removed:           {stats.get('duplicates_removed', 0)}",
                f"  Final clean records:          {stats.get('final_clean_records', 0)}",
                f"  Records rejected:             {stats.get('records_rejected', 0)}",
                "",
                "-" * 60,
                f"  SUCCESS RATE: {stats.get('success_rate_percent', 0)}%",
                "=" * 60,
                "",
                "  Output files:",
                "    - clean_data.csv",
                "    - clean_data.json",
                "    - error_log.txt (detailed error information)",
                "",
                "=" * 60,
            ]

            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write("\n".join(report_lines))

            logger.info("Validation report written to %s", filepath)
        except Exception as exc:
            logger.error("Failed to write report: %s", exc)

    def _generate_error_log(
        self, filepath: str = "output/error_log.txt"
    ) -> None:
        """Generate detailed error log for failed records."""
        try:
            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write("=" * 60 + "\n")
                fh.write("  LLM TRAINING DATA CLEANER — ERROR LOG\n")
                fh.write("=" * 60 + "\n")
                fh.write(
                    f"  Generated: "
                    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                )
                fh.write(f"  Total errors logged: {len(self._errors)}\n")
                fh.write("=" * 60 + "\n\n")

                if not self._errors:
                    fh.write("  No errors encountered. All records processed.\n")
                else:
                    for i, err in enumerate(self._errors, 1):
                        fh.write(f"--- Error #{i} ---\n")
                        fh.write(f"  Record index: {err['index']}\n")
                        fh.write(f"  Error: {err['message']}\n")
                        preview = str(err.get("record_preview", "N/A"))[:200]
                        fh.write(f"  Record preview: {preview}\n")
                        fh.write("\n")

            logger.info("Error log written to %s", filepath)
        except Exception as exc:
            logger.error("Failed to write error log: %s", exc)

    def _log_error(self, index: int, record: dict, message: str) -> None:
        """Add an error entry to the internal error list."""
        self._errors.append({
            "index": index,
            "message": message,
            "record_preview": {
                k: str(v)[:100] for k, v in record.items()
            } if record else {},
        })
