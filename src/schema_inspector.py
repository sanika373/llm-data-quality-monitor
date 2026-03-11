"""
schema_inspector.py
-------------------
Connects to Postgres or Snowflake and pulls:
  - Column names, types, nullable flags
  - 50 sample rows (for the LLM to understand data shape)
  - Basic stats: row count, null counts per column
"""

import os
import json
import pandas as pd
from typing import Literal
from dotenv import load_dotenv

load_dotenv()

DbType = Literal["postgres", "snowflake"]


def get_connection(db_type: DbType):
    if db_type == "postgres":
        import psycopg2
        return psycopg2.connect(
            host=os.getenv("PG_HOST", "localhost"),
            port=os.getenv("PG_PORT", 5432),
            dbname=os.getenv("PG_DATABASE"),
            user=os.getenv("PG_USER"),
            password=os.getenv("PG_PASSWORD"),
        )
    elif db_type == "snowflake":
        import snowflake.connector
        return snowflake.connector.connect(
            user=os.getenv("SNOWFLAKE_USER"),
            password=os.getenv("SNOWFLAKE_PASSWORD"),
            account=os.getenv("SNOWFLAKE_ACCOUNT"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
            database=os.getenv("SNOWFLAKE_DATABASE"),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
        )
    else:
        raise ValueError(f"Unsupported db_type: {db_type}")


def inspect_table(table: str, schema: str = "public", db_type: DbType = "postgres") -> dict:
    """
    Returns a dict with:
      - columns: list of {name, type, nullable}
      - sample_rows: list of dicts (first 50 rows)
      - row_count: int
      - null_counts: dict of {column: null_count}
    """
    conn = get_connection(db_type)
    cursor = conn.cursor()

    full_table = f"{schema}.{table}"

    # 1. Schema
    if db_type == "postgres":
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
        """, (schema, table))
    else:  # snowflake
        cursor.execute(f"DESCRIBE TABLE {full_table}")

    columns_raw = cursor.fetchall()
    columns = [
        {"name": row[0], "type": row[1], "nullable": row[2] != "NO"}
        for row in columns_raw
    ]
    col_names = [c["name"] for c in columns]

    # 2. Sample rows
    cursor.execute(f"SELECT * FROM {full_table} LIMIT 50")
    rows = cursor.fetchall()
    sample_rows = [dict(zip(col_names, row)) for row in rows]

    # Serialize non-JSON-safe types (dates, decimals)
    sample_rows = json.loads(
        json.dumps(sample_rows, default=str)
    )

    # 3. Row count
    cursor.execute(f"SELECT COUNT(*) FROM {full_table}")
    row_count = cursor.fetchone()[0]

    # 4. Null counts
    null_sql = ", ".join([f"SUM(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END) AS {c}" for c in col_names])
    cursor.execute(f"SELECT {null_sql} FROM {full_table}")
    null_row = cursor.fetchone()
    null_counts = dict(zip(col_names, null_row))

    conn.close()

    return {
        "table": full_table,
        "row_count": row_count,
        "columns": columns,
        "sample_rows": sample_rows,
        "null_counts": null_counts,
    }
