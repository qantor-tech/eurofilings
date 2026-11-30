"""Export to csv and Excel, with a small stand-in company (no download needed)."""

import pandas as pd
import pytest

from eurofilings import export
from eurofilings.statements import STATEMENTS


class FakeCompany:
    name = "Test Co"
    currency = "EUR"

    def statement(self, statement, year=None):
        table = pd.DataFrame({2023: [80e9, 0.5], 2024: [84.683e9, 0.61]}, index=["revenue", "eps_basic"])
        table.index.name = "position"
        return table if year is None else table[[year]]

    def sources(self):
        return pd.DataFrame({"statement": STATEMENTS, "position": "revenue", "year": 2024,
                             "value": 84.683e9, "concept": "ifrs-full:Revenue"})


def test_to_csv(tmp_path):
    export.to_csv(FakeCompany(), tmp_path / "test.csv")
    out = pd.read_csv(tmp_path / "test.csv")
    assert len(out) == 6                                                # 2 rows for each of the 3 statements
    assert out.loc[0, "2024"] == 84.683e9
    assert set(out["currency"]) == {"EUR"}


def test_to_excel(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    export.to_excel(FakeCompany(), tmp_path / "test.xlsx", year=2024)
    book = openpyxl.load_workbook(tmp_path / "test.xlsx")
    assert book.sheetnames == ["Income Statement", "Balance Sheet", "Cash Flow", "Sources"]
    sheet = book["Income Statement"]
    assert sheet["B3"].value == 84.683e9                                # full value in the cell
    assert sheet["B3"].number_format == "#,##0,,"                       # shown in millions
    assert sheet["B4"].number_format == "0.00"                          # per-share value
    assert sheet["B3"].font.name == "Arial"
    assert not sheet.sheet_view.showGridLines
