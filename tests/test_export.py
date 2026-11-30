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
    assert not sheet.sheet_view.showGridLines
    assert sheet["A1"].value == "Test Co: income statement"
    assert sheet["E2"].value == 2024                                     # navy header row with the years
    assert sheet["E2"].fill.fgColor.rgb == "FF10253F"
    assert sheet["B3"].value == "revenue"
    assert sheet["C3"].value == "EUR m"
    assert sheet["E3"].value == 84683                                    # statement sheets are in millions
    assert sheet["E3"].number_format.startswith("#,##0;")
    assert sheet["E3"].font.color.rgb == "FF0000FF"                      # numbers from a report are blue
    assert sheet["E3"].font.name == "Arial"
    assert sheet["C4"].value == "EUR"                                    # per-share value
    assert sheet["E4"].number_format == "0.00"
    assert book["Sources"]["B2"].value == "statement"
    assert book["Sources"]["E3"].value == 84.683e9                       # the source sheet keeps full units
