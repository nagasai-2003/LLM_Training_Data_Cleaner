#!/usr/bin/env python3
"""
LLM Training Data Cleaner — CLI Entry Point
=============================================

Usage:
    python main.py
    python main.py --input raw_data/messy_llm_output.json
    python main.py --input data.json --output results/ --schema schemas/training_data_schema.json
"""

import argparse
import logging
import sys
import os

from src.pipeline import CleaningPipeline


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Clean, validate, and structure messy LLM training data.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py\n"
            "  python main.py --input raw_data/messy_llm_output.json\n"
            "  python main.py -i data.json -o results/ -v\n"
        ),
    )
    parser.add_argument(
        "-i", "--input",
        default="raw_data/messy_llm_output.json",
        help="Path to the raw input data file (default: raw_data/messy_llm_output.json)",
    )
    parser.add_argument(
        "-o", "--output",
        default="output",
        help="Output directory for clean data and reports (default: output/)",
    )
    parser.add_argument(
        "-s", "--schema",
        default="schemas/training_data_schema.json",
        help="Path to the JSON Schema file (default: schemas/training_data_schema.json)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose (DEBUG) logging.",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point."""
    args = parse_args()
    setup_logging(args.verbose)

    logger = logging.getLogger(__name__)

    print()
    print("=" * 60)
    print("  🧹 LLM TRAINING DATA CLEANER")
    print("=" * 60)
    print(f"  Input:  {args.input}")
    print(f"  Output: {args.output}")
    print(f"  Schema: {args.schema}")
    print("=" * 60)
    print()

    # Validate input file exists
    if not os.path.isfile(args.input):
        logger.error("Input file not found: %s", args.input)
        print(f"  ❌ ERROR: Input file not found: {args.input}")
        sys.exit(1)

    # Run the pipeline
    pipeline = CleaningPipeline(
        raw_path=args.input,
        output_dir=args.output,
        schema_path=args.schema,
    )

    stats = pipeline.run()

    # Print summary
    print()
    print("=" * 60)
    print("  📊 RESULTS SUMMARY")
    print("=" * 60)
    print(f"  Total raw records:     {stats.get('total_raw_records', 0)}")
    print(f"  Records cleaned:       {stats.get('records_cleaned', 0)}")
    print(f"  Records validated:     {stats.get('records_validated', 0)}")
    print(f"  Duplicates removed:    {stats.get('duplicates_removed', 0)}")
    print(f"  Final clean records:   {stats.get('final_clean_records', 0)}")
    print(f"  Records rejected:      {stats.get('records_rejected', 0)}")
    print(f"  Success rate:          {stats.get('success_rate_percent', 0)}%")
    print("=" * 60)
    print()
    print("  ✅ Output files:")
    print(f"     • {args.output}/clean_data.csv")
    print(f"     • {args.output}/clean_data.json")
    print(f"     • {args.output}/validation_report.txt")
    print(f"     • {args.output}/error_log.txt")
    print()


if __name__ == "__main__":
    main()
