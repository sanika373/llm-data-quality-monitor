"""
check_runner.py
---------------
Executes each LLM-generated SQL check against the real database.
Returns pass/fail/warn status for each check.
"""

import os
import time
from typing import Literal
from schema_inspector import get_connection

# Threshold: warn if failure rate > 0.1%, fail if > 1%
WARN_THRESHOLD  = 0.001
FAIL_THRESHOLD  = 0.01

Status = Literal["PASS", "WARN", "FAIL", "ERROR"]


def run_checks(checks: list[dict], table: str, row_count: int, db_type="postgres") -> list[dict]:
    """
    Runs each check SQL against the DB.
    Returns enriched check dicts with: status, failed_rows, failure_rate, duration_ms
    """
    conn = get_connection(db_type)
    cursor = conn.cursor()
    results = []

    for check in checks:
        sql = check["sql"].replace("{table}", table)
        result = dict(check)  # copy

        start = time.time()
        try:
            cursor.execute(sql)
            failed_rows = cursor.fetchone()[0]
            duration_ms = round((time.time() - start) * 1000, 1)

            failure_rate = failed_rows / row_count if row_count > 0 else 0

            if failed_rows == 0:
                status: Status = "PASS"
            elif failure_rate <= WARN_THRESHOLD:
                status = "WARN"
            else:
                status = "FAIL"

            result.update({
                "status":       status,
                "failed_rows":  int(failed_rows),
                "total_rows":   row_count,
                "failure_rate": round(failure_rate * 100, 4),  # as percentage
                "duration_ms":  duration_ms,
                "error":        None,
                "sql_executed": sql,
            })

        except Exception as e:
            result.update({
                "status":       "ERROR",
                "failed_rows":  None,
                "total_rows":   row_count,
                "failure_rate": None,
                "duration_ms":  None,
                "error":        str(e),
                "sql_executed": sql,
            })

        icon = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌", "ERROR": "💥"}[result["status"]]
        print(f"  {icon} {result['status']:<5}  {check.get('column', 'table'):<25} "
              f"{check['check_name']:<30} "
              f"({result.get('failed_rows', 'ERR'):,} / {row_count:,} rows)")

        results.append(result)

    conn.close()
    return results
