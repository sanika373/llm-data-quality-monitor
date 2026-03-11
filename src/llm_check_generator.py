"""
llm_check_generator.py
-----------------------
Sends table schema + sample rows to OpenAI GPT-4o.
Asks it to generate SQL-based data quality checks.
Parses the response into a structured list of checks.
"""

import os
import json
import openai
from dotenv import load_dotenv

load_dotenv()

openai.api_key = os.getenv("OPENAI_API_KEY")

SYSTEM_PROMPT = """You are a senior data engineer specializing in data quality.
Given a database table's schema, sample rows, and null counts, generate a list of
SQL-based data quality checks that should be run on this table.

Return ONLY valid JSON — no explanation, no markdown fences. Format:
{
  "checks": [
    {
      "check_name": "short_snake_case_name",
      "column": "column_name_or_null_if_table_level",
      "description": "What this check validates",
      "sql": "SELECT COUNT(*) AS failed_rows FROM {table} WHERE <condition that finds BAD rows>"
    }
  ]
}

Rules for the SQL:
- Always use {table} as a placeholder — it will be substituted at runtime
- The query must return a single integer: the number of failing rows
- A result of 0 means the check passed
- Generate 8-15 checks covering: nulls, formats, ranges, referential logic, duplicates, type validity
- Be specific to the actual columns and data you see in the samples
"""

def build_user_prompt(schema_info: dict) -> str:
    return f"""
Table: {schema_info['table']}
Total rows: {schema_info['row_count']:,}

Columns:
{json.dumps(schema_info['columns'], indent=2)}

Null counts per column:
{json.dumps(schema_info['null_counts'], indent=2)}

Sample rows (first 50):
{json.dumps(schema_info['sample_rows'][:50], indent=2, default=str)}

Generate data quality checks for this table.
"""

def generate_checks(schema_info: dict) -> list[dict]:
    """
    Calls OpenAI API and returns a list of DQ check dicts.
    Each dict has: check_name, column, description, sql
    """
    print("  Sending schema to LLM for check generation...")

    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_user_prompt(schema_info)},
        ],
        temperature=0.2,    # Low temperature = more consistent/deterministic output
        max_tokens=2000,
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown fences if model adds them despite instructions
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    parsed = json.loads(raw)
    checks = parsed.get("checks", [])

    print(f"  LLM generated {len(checks)} checks")
    return checks
