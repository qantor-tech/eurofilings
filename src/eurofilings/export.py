"""Write the statements of a company to csv or Excel."""

from pathlib import Path

import pandas as pd

from .client import VERSION, load_universe
from .statements import STATEMENTS

SHEETS = {"income_statement": "Income Statement", "balance_sheet": "Balance Sheet", "cash_flow": "Cash Flow"}


def to_csv(company, path: str, year: int = None):
    """All three statements below each other in one csv file, values in full currency units."""
    tables = []
    for statement in STATEMENTS:
        table = company.statement(statement, year)
        table.insert(0, "statement", statement)
        table.insert(1, "currency", company.currency)
        tables.append(table)
    pd.concat(tables).to_csv(path)


def to_excel(company, path: str, year: int = None):
    """One sheet per statement (in millions) plus a sheet with the source of every number (full units)."""
    try:
        from openpyxl import Workbook
    except ImportError:
        raise ImportError("to_excel needs openpyxl, install it with: pip install eurofilings[excel]")

    tables = {SHEETS[s]: company.statement(s, year) for s in STATEMENTS}
    sources = company.sources()
    if year is not None:
        sources = sources.loc[sources["year"] == year]

    book = Workbook()
    book.remove(book.active)
    book.properties.creator = f"eurofilings {VERSION}"
    for sheet, table in tables.items():
        write_statement(book.create_sheet(sheet), f"{company.name}: {sheet.lower()}", table, company.currency)
    write_sources(book.create_sheet("Sources"), f"{company.name}: source of every number", sources)
    book.save(path)


# --- Excel layout: Arial 10, navy header, blue numbers, lines at subtotals ----

NAVY, BLUE, GREY, WHITE = "FF10253F", "FF0000FF", "FF808080", "FFFFFFFF"

# a subtotal gets a thin line above, the final result of a statement also a double line below
SUBTOTALS = ["gross_profit", "EBIT", "profit_before_tax", "net_income", "current_assets", "noncurrent_assets",
             "current_liabilities", "noncurrent_liabilities", "total_liabilities", "CFO", "CFI", "CFF"]
RESULTS = ["net_income_parent", "total_assets", "equity", "net_change_cash"]


def write_header(ws, title, labels):
    """Title in row 1 and a navy header row with the column labels, starting in column B."""
    from openpyxl.styles import Alignment, Font, PatternFill

    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2.33
    ws.row_dimensions[1].height = 22
    ws.row_dimensions[2].height = 16
    ws["A1"] = title
    ws["A1"].data_type = "s"          # names come from the reports: always text, never a formula
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color=NAVY)
    for col, label in enumerate(labels, start=2):
        cell = ws.cell(row=2, column=col, value=label)
        cell.font = Font(name="Arial", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        # the first column reads left, everything else sits centred over its values
        cell.alignment = Alignment(horizontal="left" if col == 2 else "center")


def write_statement(ws, title, table, currency):
    """One statement: positions in column B, unit in C, one column per year from E on."""
    from openpyxl.styles import Alignment, Border, Font, Side
    from openpyxl.utils import get_column_letter

    years = list(table.columns)
    write_header(ws, title, ["Position", "Unit", ""] + years)
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 8
    ws.column_dimensions["D"].width = 1
    for col in range(5, 5 + len(years)):
        ws.column_dimensions[get_column_letter(col)].width = 12

    for row, position in enumerate(table.index, start=3):
        per_share = position.startswith("eps")
        bold = position in SUBTOTALS + RESULTS
        ws.cell(row=row, column=2, value=position).font = Font(name="Arial", size=10, bold=bold)
        unit = ws.cell(row=row, column=3, value=currency if per_share else f"{currency} m")
        unit.font = Font(name="Arial", size=10, color=GREY)
        unit.alignment = Alignment(horizontal="center")

        for col, year in enumerate(years, start=5):
            # the sheet is in millions (not every viewer can scale by number format), per-share values stay as they are
            value = table.loc[position, year] / (1 if per_share else 1e6)
            cell = ws.cell(row=row, column=col, value=None if pd.isna(value) else float(value))
            # every number comes straight from a report, so it is blue like any hardcoded input
            cell.font = Font(name="Arial", size=10, bold=bold, color=BLUE)
            cell.alignment = Alignment(horizontal="center")
            cell.number_format = "0.00" if per_share else '#,##0;\\(#,##0\\);"\u2013"'

        if bold:
            below = Side(style="double") if position in RESULTS else None
            for col in range(2, 5 + len(years)):
                ws.cell(row=row, column=col).border = Border(top=Side(style="thin"), bottom=below)


def write_sources(ws, title, sources):
    """The source table: one row per number with concept, period and filing."""
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    write_header(ws, title, list(sources.columns))
    widths = {"statement": 18, "position": 24, "concept": 60, "filing": 46}
    for col, name in enumerate(sources.columns, start=2):
        ws.column_dimensions[get_column_letter(col)].width = widths.get(name, 16)

    for row, (_, source) in enumerate(sources.iterrows(), start=3):
        for col, name in enumerate(sources.columns, start=2):
            value = source[name]
            is_text = isinstance(value, str)
            if pd.isna(value):
                value = None
            elif name in ["value", "decimals"]:
                value = float(value)
            elif name == "year":
                value = int(value)
            cell = ws.cell(row=row, column=col, value=value)
            if is_text:
                cell.data_type = "s"  # text from a report is never run as a formula
            cell.font = Font(name="Arial", size=10, color=BLUE if name == "value" else None)
            cell.alignment = Alignment(horizontal="left" if is_text else "center")
            if name == "value":
                cell.number_format = "#,##0.00"
            if name in ["period_start", "period_end"]:
                cell.number_format = "dd-mmm-yyyy"


def export_index(index: str, folder: str, fmt: str = "xlsx", year: int = None):
    """Export every company of an index into one folder, one file per company."""
    from .company import Company

    universe = load_universe()
    members = universe.loc[universe["index"] == index]
    if len(members) == 0:
        raise ValueError(f"Unknown index '{index}'. Available: {', '.join(universe['index'].unique())}")

    Path(folder).mkdir(parents=True, exist_ok=True)
    done = 0
    for _, member in members.iterrows():
        if member["schema"] == "insurer":
            print(f"{member['name']}: skipped, insurers have no standard statements in this version")
            continue
        company = Company(member["name"])
        if year is not None and year not in company.years:
            print(f"{member['name']}: skipped, no data for {year}")
            continue
        path = Path(folder) / f"{member['name'].lower().replace(' ', '_')}.{fmt}"
        if fmt == "xlsx":
            to_excel(company, path, year)
        else:
            to_csv(company, path, year)
        done += 1
    print(f"Exported {done} of {len(members)} companies to {folder}/")
