"""Build the Excel Scrum workbook: backlog, sprint backlog, burndown table+chart.

Run with the DSH runtime interpreter (it has openpyxl installed):

    "C:\\Users\\tzh\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe" \
        tools/build_agile_xlsx.py

Output: agile/Scrum_Sprint1_Burndown.xlsx
"""

from __future__ import annotations

import sys
import pathlib

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agile"))

from sprint_data import BURNDOWN, PRODUCT_BACKLOG, SPRINT, SPRINT_BACKLOG  # noqa: E402

OUT = ROOT / "agile" / "Scrum_Sprint1_Burndown.xlsx"

HDR_FILL = PatternFill("solid", fgColor="1565C0")
HDR_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(bold=True, size=14, color="0D47A1")
SUB_FONT = Font(italic=True, size=9, color="555555")
THIN = Side(style="thin", color="BDBDBD")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
BAND = PatternFill("solid", fgColor="E3F2FD")


def style_header(ws, row: int, ncols: int) -> None:
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 30


def band(ws, first_row: int, last_row: int, ncols: int) -> None:
    for r in range(first_row, last_row + 1):
        if (r - first_row) % 2 == 1:
            for c in range(1, ncols + 1):
                ws.cell(row=r, column=c).fill = BAND
        for c in range(1, ncols + 1):
            ws.cell(row=r, column=c).border = BORDER


def set_widths(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


# ---------------------------------------------------------------------------
def sheet_overview(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "Sprint Overview"
    ws["A1"] = "Project Semester 3 - Agile planning workbook"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = SPRINT["project"]
    ws["A2"].font = Font(bold=True, size=11)

    rows = [
        ("Sprint", SPRINT["sprint_name"]),
        ("Duration", f"{SPRINT['start']} to {SPRINT['end']} (14 days)"),
        ("Team", SPRINT["team"]),
        ("Framework", "Scrum (single two-week Sprint, as required by the assignment)"),
        ("Sprint Goal", SPRINT["goal"]),
        ("Story points committed", SPRINT["total_points"]),
        ("Hours committed", SPRINT["total_hours"]),
        ("Tasks", SPRINT["tasks"]),
        ("Definition of Done", SPRINT["definition_of_done"]),
    ]
    r = 4
    for k, v in rows:
        ws.cell(row=r, column=1, value=k).font = Font(bold=True, size=10)
        cell = ws.cell(row=r, column=2, value=v)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        r += 1

    ws["A15"] = (
        "Scrum events: Sprint Planning (day 0), Daily Scrum (every working day, 15 min), "
        "Sprint Review (day 14), Sprint Retrospective (day 14)."
    )
    ws["A15"].alignment = Alignment(wrap_text=True)
    ws["A15"].font = SUB_FONT
    set_widths(ws, [26, 95])
    for i in range(4, 13):
        ws.row_dimensions[i].height = 34


def sheet_product_backlog(wb: Workbook) -> None:
    ws = wb.create_sheet("Product Backlog")
    headers = ["ID", "Epic", "User story (As a ... I want ... so that ...)",
               "Priority", "Story points", "Estimated hours", "Owner", "Acceptance criteria"]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for us in PRODUCT_BACKLOG:
        ws.append([us["id"], us["epic"], us["story"], us["priority"],
                   us["points"], us["hours"], us["owner"], us["acceptance"]])
    last = ws.max_row
    band(ws, 2, last, len(headers))
    ws.append([])
    ws.append(["", "", "TOTAL", "", SPRINT["total_points"], SPRINT["total_hours"], "", ""])
    tot = ws.max_row
    for c in range(1, len(headers) + 1):
        ws.cell(row=tot, column=c).font = Font(bold=True)
    set_widths(ws, [8, 22, 70, 10, 12, 15, 22, 60])
    for r in range(2, last + 1):
        ws.row_dimensions[r].height = 46
        for c in (3, 8):
            ws.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:H{last}"


def sheet_sprint_backlog(wb: Workbook) -> None:
    ws = wb.create_sheet("Sprint Backlog")
    headers = ["Task ID", "User story", "Task (<= 1 day)", "Estimated hours",
               "Planned sprint day", "Status"]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for tid, us, task, hours, day in SPRINT_BACKLOG:
        ws.append([tid, us, task, hours, day, "Done"])
    last = ws.max_row
    band(ws, 2, last, len(headers))
    ws.append([])
    ws.append(["", "", "TOTAL", SPRINT["task_hours"], "", ""])
    tot = ws.max_row
    for c in range(1, len(headers) + 1):
        ws.cell(row=tot, column=c).font = Font(bold=True)
    set_widths(ws, [10, 12, 74, 15, 17, 10])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{last}"


def sheet_burndown(wb: Workbook) -> None:
    ws = wb.create_sheet("Burndown")
    headers = ["Sprint day", "Date", "Ideal remaining (h)", "Actual remaining (h)",
               "Completed today (h)", "Cumulative completed (h)", "Note"]
    ws.append(headers)
    style_header(ws, 1, len(headers))

    total = BURNDOWN[0][2]
    days = SPRINT["working_days"]
    for day, date, remaining, note in BURNDOWN:
        ideal = total - total / days * day
        ws.append([day, date, round(ideal, 2), remaining, None, None, note])

    # completed-hour columns as live formulas
    for r in range(2, ws.max_row + 1):
        if r == 2:
            ws.cell(row=r, column=5, value=0)
            ws.cell(row=r, column=6, value=0)
        else:
            ws.cell(row=r, column=5, value=f"=D{r-1}-D{r}")
            ws.cell(row=r, column=6, value=f"=SUM($E$3:E{r})")

    band(ws, 2, ws.max_row, len(headers))
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=7).alignment = Alignment(wrap_text=True, vertical="top")

    ws.append([])
    ws.append(["", "TOTAL", "", "", SPRINT["task_hours"], "", "all 24 tasks completed"])
    tot = ws.max_row
    for c in range(1, len(headers) + 1):
        ws.cell(row=tot, column=c).font = Font(bold=True)

    set_widths(ws, [11, 13, 20, 21, 19, 24, 62])
    ws.freeze_panes = "A2"

    chart = LineChart()
    chart.title = "Sprint 1 burndown - estimated vs actual remaining effort (hours)"
    chart.y_axis.title = "Remaining effort (h)"
    chart.x_axis.title = "Sprint day"
    chart.height = 9.5
    chart.width = 22
    chart.style = 2
    data = Reference(ws, min_col=3, max_col=4, min_row=1, max_row=len(BURNDOWN) + 1)
    cats = Reference(ws, min_col=1, min_row=2, max_row=len(BURNDOWN) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.series[0].graphicalProperties.line.dashStyle = "dash"
    chart.series[0].graphicalProperties.line.width = 22000
    chart.series[1].graphicalProperties.line.width = 32000
    ws.add_chart(chart, "I3")


def main() -> None:
    wb = Workbook()
    sheet_overview(wb)
    sheet_product_backlog(wb)
    sheet_sprint_backlog(wb)
    sheet_burndown(wb)
    wb.save(OUT)
    print(f"[xlsx] wrote {OUT}")
    print(f"[xlsx] sheets: {wb.sheetnames}")


if __name__ == "__main__":
    main()
