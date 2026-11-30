"""Numbers typed off the annual report PDFs, compared with what the library returns."""

from pathlib import Path

import pandas as pd
import pytest

from eurofilings.client import load_universe
from eurofilings.statements import STATEMENTS, build_statement, load_mapping, main_facts

TESTS = Path(__file__).parent
pdf_values = pd.read_csv(TESTS / "pdf_values.csv")


def statements_of(company, fxo_id):
    """All three statements of one company, built from the extract of one filing."""
    facts = pd.read_csv(TESTS / "fixtures" / f"{fxo_id}.csv", parse_dates=["period_start", "period_end"])
    facts["axes"] = facts["axes"].fillna("")
    universe = load_universe().set_index("name")
    schema = universe.loc[company, "schema"]
    main = main_facts(facts)
    tables = [build_statement(main, load_mapping(), schema, s, company)[0] for s in STATEMENTS]
    return pd.concat(tables)


@pytest.mark.parametrize("row", [r for _, r in pdf_values.iterrows()],
                         ids=lambda r: f"{r['company']}-{r['year']}-{r['position']}")
def test_value_matches_pdf(row):
    value = statements_of(row["company"], row["filing"]).loc[row["position"], row["year"]]

    # the PDFs report in millions, per-share values in currency units
    if row["position"].startswith("eps"):
        assert abs(value - row["pdf_value"]) <= 0.005
    else:
        assert abs(value / 1e6 - row["pdf_value"]) <= 1
