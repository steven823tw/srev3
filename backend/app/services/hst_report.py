"""HST Report Generator — Excel and HTML report export."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

REPORTS_DIR = Path(__file__).parent.parent / "reports"


def ensure_reports_dir() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return REPORTS_DIR


def generate_excel_report(results: list[dict], summary: dict, output_path: str | None = None) -> str:
    """Generate Excel report from inspection results.

    Returns: path to the generated .xlsx file
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = Workbook()

    # ── Summary Sheet ──
    ws = wb.active
    ws.title = "Summary"
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(fgColor="2C3E50", fill_type="solid")
    pass_fill = PatternFill(fgColor="D5F5E3", fill_type="solid")
    warn_fill = PatternFill(fgColor="FCF3CF", fill_type="solid")
    fail_fill = PatternFill(fgColor="FADBD8", fill_type="solid")

    # Title
    ws.merge_cells("A1:F1")
    ws["A1"] = "SREv4 HST Health Check Report"
    ws["A1"].font = Font(bold=True, size=16)

    ws["A3"] = "Generated"
    ws["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ws["A4"] = "Total Checks"
    ws["B4"] = summary.get("total", 0)
    ws["A5"] = "Passed"
    ws["B5"] = summary.get("passed", 0)
    ws["A5"].fill = pass_fill
    ws["A6"] = "Warnings"
    ws["B6"] = summary.get("warnings", 0)
    ws["A6"].fill = warn_fill
    ws["A7"] = "Critical"
    ws["B7"] = summary.get("criticals", 0)
    ws["A7"].fill = fail_fill
    ws["A8"] = "Errors"
    ws["B8"] = summary.get("errors", 0)
    ws["A8"].fill = fail_fill
    ws["A9"] = "Health Score"
    ws["B9"] = f"{summary.get('health_score', 0)} / 100"

    # ── Findings Sheet ──
    ws2 = wb.create_sheet("Findings")
    headers = ["Check ID", "Check Name", "Target", "Status", "Severity", "Actual", "Expected", "Reason", "Fix Suggestion"]
    ws2.append(headers)
    for cell in ws2[1]:
        cell.font = header_font
        cell.fill = header_fill

    findings = [r for r in results if r.get("status") not in ("pass", "skipped")]
    for r in findings:
        row = [
            r.get("check_id", ""),
            r.get("check_name", ""),
            r.get("target", ""),
            r.get("status", ""),
            r.get("severity", ""),
            str(r.get("actual_value", "")),
            str(r.get("expected_value", "")),
            r.get("reason", ""),
            r.get("fix_suggestion", ""),
        ]
        ws2.append(row)
        row_idx = ws2.max_row
        if r.get("status") == "critical":
            for cell in ws2[row_idx]:
                cell.fill = fail_fill
        elif r.get("status") == "warning":
            for cell in ws2[row_idx]:
                cell.fill = warn_fill

    # Auto-fit columns
    for ws_sheet in [ws, ws2]:
        for col in ws_sheet.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws_sheet.column_dimensions[col[0].column_letter].width = min(max_len + 3, 50)

    # Save
    if not output_path:
        reports_dir = ensure_reports_dir()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(reports_dir / f"HST_Report_{timestamp}.xlsx")

    wb.save(output_path)
    logger.info("excel_report_generated", path=output_path)
    return output_path


def generate_html_report(results: list[dict], summary: dict, output_path: str | None = None) -> str:
    """Generate HTML report from inspection results.

    Returns: path to the generated .html file
    """
    findings = [r for r in results if r.get("status") not in ("pass", "skipped")]
    passed = [r for r in results if r.get("status") == "pass"]
    warnings = [r for r in results if r.get("status") == "warning"]
    criticals = [r for r in results if r.get("status") == "critical"]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>SREv4 HST Health Check Report</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 40px; color: #333; }}
h1 {{ color: #1a1a2e; border-bottom: 3px solid #2563eb; padding-bottom: 10px; }}
h2 {{ color: #1e40af; margin-top: 30px; }}
.summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 20px 0; }}
.card {{ padding: 20px; border-radius: 12px; text-align: center; }}
.card h3 {{ margin: 0; font-size: 2em; }}
.card p {{ margin: 5px 0 0; font-size: 0.9em; opacity: 0.8; }}
.pass {{ background: #d4edda; color: #155724; }}
.warn {{ background: #fff3cd; color: #856404; }}
.fail {{ background: #f8d7da; color: #721c24; }}
.info {{ background: #d1ecf1; color: #0c5460; }}
table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
th {{ background: #2c3e50; color: white; padding: 10px; text-align: left; }}
td {{ padding: 8px 10px; border-bottom: 1px solid #eee; }}
tr:hover {{ background: #f5f5f5; }}
.status-pass {{ color: #28a745; font-weight: bold; }}
.status-warning {{ color: #ffc107; font-weight: bold; }}
.status-critical {{ color: #dc3545; font-weight: bold; }}
.fix {{ background: #e8f4fd; padding: 8px; border-radius: 4px; margin-top: 4px; font-size: 0.85em; }}
</style>
</head>
<body>
<h1>SREv4 HST Health Check Report</h1>
<p>Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>

<h2>Overview</h2>
<div class="summary">
  <div class="card info"><h3>{summary.get('total', 0)}</h3><p>Total Checks</p></div>
  <div class="card pass"><h3>{summary.get('passed', 0)}</h3><p>Passed</p></div>
  <div class="card warn"><h3>{summary.get('warnings', 0)}</h3><p>Warnings</p></div>
  <div class="card fail"><h3>{summary.get('criticals', 0) + summary.get('errors', 0)}</h3><p>Critical / Errors</p></div>
</div>
<div class="card info" style="max-width:300px"><h3>{summary.get('health_score', 0)} / 100</h3><p>Health Score</p></div>

<h2>Anomaly Summary ({len(findings)} issues)</h2>
<table>
<tr><th>Check</th><th>Target</th><th>Status</th><th>Actual</th><th>Expected</th><th>Reason</th></tr>
"""

    for r in findings:
        status = r.get("status", "")
        css = "status-critical" if status in ("critical", "error") else "status-warning"
        fix = r.get("fix_suggestion", "")
        html += f"""<tr>
<td>{r.get('check_name', '')}</td>
<td>{r.get('target', '')}</td>
<td class="{css}">{status.upper()}</td>
<td>{r.get('actual_value', '')}</td>
<td>{r.get('expected_value', '')}</td>
<td>{r.get('reason', '')}</td>
</tr>"""
        if fix:
            html += f'<tr><td colspan="6"><div class="fix">Fix: {fix}</div></td></tr>'

    html += """</table>

<h2>Recommendations</h2>
<ul>
"""
    # Auto-generate recommendations from critical findings
    for r in criticals:
        fix = r.get("fix_suggestion", "")
        if fix:
            html += f"<li><b>{r.get('check_name', '')}</b> ({r.get('target', '')}): {fix}</li>\n"
    if not criticals:
        html += "<li>No critical issues found. System is healthy.</li>\n"

    html += """</ul>

<h2>All Results</h2>
<table>
<tr><th>Check ID</th><th>Check</th><th>Target</th><th>Status</th><th>Duration</th></tr>
"""
    for r in results:
        status = r.get("status", "")
        css = f"status-{status}"
        html += f'<tr><td>{r.get("check_id", "")}</td><td>{r.get("check_name", "")}</td><td>{r.get("target", "")}</td><td class="{css}">{status}</td><td>{r.get("duration_ms", 0)}ms</td></tr>\n'

    html += "</table>\n</body>\n</html>"

    if not output_path:
        reports_dir = ensure_reports_dir()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(reports_dir / f"HST_Report_{timestamp}.html")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info("html_report_generated", path=output_path)
    return output_path
