import os
import re
from typing import Any, Dict
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from Utils.environment_config import Config


def _safe_slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_") or "report"


def create_branded_excel(data: Dict[str, Any], automation: Dict[str, Any]) -> str:
    """Generate a styled .xlsx report workbook and return its file path."""
    Config.TMP_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{_safe_slug(automation['name'])}_{data['date_to']}.xlsx"
    out_path = str(Config.TMP_DIR / filename)

    wb = Workbook()
    ws = wb.active
    ws.title = "Report"

    # Title Banner
    ws["A1"] = f"DeskFloow — {automation['name']}"
    ws["A1"].font = Font(size=14, bold=True, color="1E293B")
    ws["A2"] = f"Property: {data['outlet_name']}  |  Period: {data['date_from']} to {data['date_to']}"
    ws["A2"].font = Font(size=10, color="64748B")

    headers = ["Date"] + [m.replace("_", " ").title() for m in data["metrics"]]
    header_row = 4
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=10)

    for col_idx, title in enumerate(headers, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center" if col_idx > 1 else "left", vertical="center")

    for row_offset, row_data in enumerate(data["rows"], start=1):
        r = header_row + row_offset
        ws.cell(row=r, column=1, value=row_data["period"])
        for col_idx, metric_key in enumerate(data["metrics"], start=2):
            val = row_data.get(metric_key, 0)
            cell = ws.cell(row=r, column=col_idx, value=val)
            cell.alignment = Alignment(horizontal="right")

    # Auto-fit column widths
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 14), 36)

    wb.save(out_path)
    return out_path
