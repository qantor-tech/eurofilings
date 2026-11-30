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
    """One sheet per statement (shown in millions) plus a sheet with the source of every number."""
    try:
        from openpyxl.styles import Font
    except ImportError:
        raise ImportError("to_excel needs openpyxl, install it with: pip install eurofilings[excel]")

    tables = {SHEETS[s]: company.statement(s, year) for s in STATEMENTS}
    sources = company.sources()
    if year is not None:
        sources = sources.loc[sources["year"] == year]

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet, startrow=1)
        sources.to_excel(writer, sheet_name="Sources", index=False)

        # --- layout: plain, Arial 10, no gridlines ----
        writer.book.properties.creator = f"eurofilings {VERSION}"
        for ws in writer.book.worksheets:
            ws.sheet_view.showGridLines = False
            for row in ws.iter_rows():
                for cell in row:
                    cell.font = Font(name="Arial", size=10, bold=cell.font.bold)
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = 16
            ws.column_dimensions["A"].width = 26
            ws.column_dimensions["B"].width = 26 if ws.title == "Sources" else 16

        for sheet in SHEETS.values():
            ws = writer.book[sheet]
            ws["A1"] = f"{company.name}, in {company.currency} m (per-share values in {company.currency})"
            ws["A1"].font = Font(name="Arial", size=10, bold=True)
            ws.freeze_panes = "B3"
            for row in ws.iter_rows(min_row=3, min_col=2):
                for cell in row:
                    # the cell keeps the full value, the format only shows it in millions
                    cell.number_format = "#,##0,,"
                    if str(ws.cell(row=cell.row, column=1).value).startswith("eps"):
                        cell.number_format = "0.00"
        writer.book["Sources"].freeze_panes = "A2"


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
