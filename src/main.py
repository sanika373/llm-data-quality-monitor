"""
main.py
-------
Orchestrates the full DQ pipeline:
  1. Inspect table schema
  2. Generate SQL checks via LLM
  3. Run checks against real data
  4. Generate HTML + JSON report

Usage:
    python src/main.py --table orders --schema public --db postgres
    python src/main.py --table TAXI_TRIPS_RAW --schema RAW --db snowflake
"""

import argparse
import sys
import os

# Allow imports from src/
sys.path.insert(0, os.path.dirname(__file__))

from schema_inspector import inspect_table
from llm_check_generator import generate_checks
from check_runner import run_checks
from report_generator import generate_report


def main():
    parser = argparse.ArgumentParser(description="LLM-Powered Data Quality Monitor")
    parser.add_argument("--table",  required=True, help="Table name to inspect")
    parser.add_argument("--schema", default="public", help="Schema name (default: public)")
    parser.add_argument("--db",     default="postgres", choices=["postgres", "snowflake"],
                        help="Database type (default: postgres)")
    parser.add_argument("--output", default="reports", help="Output directory for reports")
    args = parser.parse_args()

    full_table = f"{args.schema}.{args.table}"
    print(f"\n🔍 Running DQ checks on: {full_table}")
    print("=" * 60)

    # Step 1: Inspect
    print("\n[1/4] Inspecting table schema...")
    schema_info = inspect_table(args.table, args.schema, args.db)
    print(f"  Found {len(schema_info['columns'])} columns, {schema_info['row_count']:,} rows")

    # Step 2: Generate checks via LLM
    print("\n[2/4] Generating checks via LLM...")
    checks = generate_checks(schema_info)

    # Step 3: Run checks
    print(f"\n[3/4] Running {len(checks)} checks against {full_table}...")
    results = run_checks(checks, full_table, schema_info["row_count"], args.db)

    # Step 4: Report
    print("\n[4/4] Generating report...")
    report = generate_report(results, full_table, args.output)

    # Summary
    s = report["summary"]
    print(f"\n{'='*60}")
    print(f"  Overall: {report['overall']}")
    print(f"  ✅ {s['passed']} passed  ⚠️  {s['warned']} warned  ❌ {s['failed']} failed  💥 {s['errored']} errors")
    print(f"{'='*60}\n")

    # Exit with error code if checks failed (useful for CI/CD)
    if report["overall"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()
