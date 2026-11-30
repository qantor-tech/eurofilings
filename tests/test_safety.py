"""Data from the API is never trusted: no odd file names, no other hosts, no formulas in Excel."""

import pandas as pd
import pytest

from eurofilings import client, export
from eurofilings.statements import STATEMENTS


@pytest.mark.parametrize("bad", ["../../outside", "a/b", "x.csv", "", "id with space"])
def test_odd_ids_are_rejected(bad):
    with pytest.raises(ValueError):
        client.check_id(bad)


def test_normal_ids_pass():
    assert client.check_id("IOG4E947OATN0KJYSD45-2024-12-31-ESEF-FR-0") == "IOG4E947OATN0KJYSD45-2024-12-31-ESEF-FR-0"


def test_download_link_must_stay_on_the_same_host(tmp_path, monkeypatch):
    monkeypatch.setattr(client, "CACHE_DIR", tmp_path)
    # without the leading slash the address would read https://filings.xbrl.org@evil.example/...
    with pytest.raises(ValueError):
        client.load_facts("ABC-2024-12-31-ESEF-FR-0", "@evil.example/report.json")
    with pytest.raises(ValueError):
        client.load_facts("../../outside", "/report.json")


def test_text_from_a_report_is_never_an_excel_formula(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")

    class OddCompany:
        name = "=1+1"
        currency = "EUR"

        def statement(self, statement, year=None):
            table = pd.DataFrame({2024: [100e6]}, index=["revenue"])
            table.index.name = "position"
            return table

        def sources(self):
            return pd.DataFrame({"statement": STATEMENTS, "position": "revenue", "year": 2024, "value": 100e6,
                                 "concept": '=HYPERLINK("http://evil.example","click")'})

    export.to_excel(OddCompany(), tmp_path / "odd.xlsx")
    book = openpyxl.load_workbook(tmp_path / "odd.xlsx")
    assert book["Income Statement"]["A1"].data_type == "s"
    assert book["Sources"]["F3"].data_type == "s"
    assert book["Sources"]["F3"].value.startswith("=HYPERLINK")       # kept as plain text
