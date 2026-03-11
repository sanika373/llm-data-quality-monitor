"""
report_generator.py
--------------------
Takes check results and generates:
  - dq_report.json  (machine-readable, good for CI/CD gates)
  - dq_report.html  (human-readable, can be shared with stakeholders)
"""

import json
from datetime import datetime, timezone
from pathlib import Path


def generate_report(results: list[dict], table: str, output_dir: str = ".") -> dict:
    timestamp   = datetime.now(timezone.utc).isoformat()
    passed      = sum(1 for r in results if r["status"] == "PASS")
    warned      = sum(1 for r in results if r["status"] == "WARN")
    failed      = sum(1 for r in results if r["status"] == "FAIL")
    errored     = sum(1 for r in results if r["status"] == "ERROR")
    total       = len(results)
    overall     = "PASS" if failed == 0 and errored == 0 else "FAIL"

    report = {
        "table":        table,
        "run_at":       timestamp,
        "overall":      overall,
        "summary": {
            "total":    total,
            "passed":   passed,
            "warned":   warned,
            "failed":   failed,
            "errored":  errored,
        },
        "checks": results,
    }

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # JSON report
    json_path = out / "dq_report.json"
    with open(json_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    # HTML report
    html_path = out / "dq_report.html"
    with open(html_path, "w") as f:
        f.write(_build_html(report))

    print(f"\n📄 Reports saved:")
    print(f"   {json_path}")
    print(f"   {html_path}")

    return report


def _status_color(status: str) -> str:
    return {"PASS": "#22c55e", "WARN": "#f59e0b", "FAIL": "#ef4444", "ERROR": "#6b7280"}.get(status, "#000")


def _build_html(report: dict) -> str:
    s = report["summary"]
    rows_html = ""
    for c in report["checks"]:
        color = _status_color(c["status"])
        icon  = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌", "ERROR": "💥"}.get(c["status"], "")
        failed_display = f"{c['failed_rows']:,}" if c["failed_rows"] is not None else "ERR"
        pct_display    = f"{c['failure_rate']}%" if c["failure_rate"] is not None else "—"
        rows_html += f"""
        <tr>
          <td style="color:{color};font-weight:bold">{icon} {c['status']}</td>
          <td>{c.get('column') or '—'}</td>
          <td>{c['check_name']}</td>
          <td>{c['description']}</td>
          <td style="text-align:right">{failed_display}</td>
          <td style="text-align:right">{pct_display}</td>
          <td><code style="font-size:11px">{c.get('sql_executed','')}</code></td>
        </tr>"""

    overall_color = _status_color(report["overall"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>DQ Report — {report['table']}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px; color: #1a1a1a; background: #f8fafc; }}
    h1   {{ color: #1f4e79; }}
    .badge {{ display:inline-block; padding:6px 16px; border-radius:20px; color:#fff;
              font-weight:bold; font-size:18px; background:{overall_color}; }}
    .stat {{ display:inline-block; margin:8px 16px 8px 0; padding:12px 20px;
             background:#fff; border-radius:8px; box-shadow:0 1px 4px rgba(0,0,0,.1); }}
    .stat span {{ font-size:28px; font-weight:bold; display:block; }}
    table {{ width:100%; border-collapse:collapse; background:#fff;
             border-radius:8px; overflow:hidden; box-shadow:0 1px 4px rgba(0,0,0,.1); }}
    th    {{ background:#1f4e79; color:#fff; padding:10px 12px; text-align:left; font-size:13px; }}
    td    {{ padding:9px 12px; border-bottom:1px solid #e2e8f0; font-size:13px; vertical-align:top; }}
    tr:last-child td {{ border-bottom:none; }}
    tr:hover td {{ background:#f1f5f9; }}
  </style>
</head>
<body>
  <h1>🔍 Data Quality Report</h1>
  <p><strong>Table:</strong> {report['table']} &nbsp;|&nbsp;
     <strong>Run at:</strong> {report['run_at']}</p>
  <p>Overall: <span class="badge">{report['overall']}</span></p>

  <div>
    <div class="stat">Total<span>{s['total']}</span></div>
    <div class="stat" style="color:#22c55e">Passed<span>{s['passed']}</span></div>
    <div class="stat" style="color:#f59e0b">Warned<span>{s['warned']}</span></div>
    <div class="stat" style="color:#ef4444">Failed<span>{s['failed']}</span></div>
    <div class="stat" style="color:#6b7280">Errors<span>{s['errored']}</span></div>
  </div>

  <h2>Check Results</h2>
  <table>
    <thead>
      <tr>
        <th>Status</th><th>Column</th><th>Check</th><th>Description</th>
        <th>Failed Rows</th><th>Failure %</th><th>SQL</th>
      </tr>
    </thead>
    <tbody>{rows_html}</tbody>
  </table>
</body>
</html>"""
