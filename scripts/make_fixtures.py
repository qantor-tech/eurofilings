"""Cut small extracts out of cached filings for the offline tests (only the concepts the mapping uses)."""

import pandas as pd

from eurofilings import client
from eurofilings.statements import load_mapping

keep = set(load_mapping()["concept"]) | {"Assets", "EquityAndLiabilities", "Liabilities", "Equity"}
checked = pd.read_csv("tests/pdf_values.csv")

for fxo_id in checked["filing"].unique():
    facts = pd.read_csv(client.CACHE_DIR / f"{fxo_id}.csv")
    extract = facts.loc[facts["name"].isin(keep)]
    extract.to_csv(f"tests/fixtures/{fxo_id}.csv", index=False)
    print(f"{fxo_id}: {len(extract)} of {len(facts)} facts")
