"""Which company has a filing for which year? Downloads everything into the cache."""

import sys

import pandas as pd

from eurofilings import client

universe = client.load_universe()
rows = []
for _, co in universe.iterrows():
    filings = client.list_filings(co["lei"])
    for _, f in filings.iterrows():
        try:
            facts = client.load_facts(f["fxo_id"], f["json_url"])
        except Exception as e:
            print(f"  failed: {f['fxo_id']}  {e}")
            continue
        rows.append({"name": co["name"], "year": f["period_end"].year, "facts": len(facts)})
    print(f"{co['name']:<22} {len(filings)} filings", flush=True)

# 1: one row per company, one column per year, cell = number of facts
table = pd.DataFrame(rows).pivot_table(index="name", columns="year", values="facts", aggfunc="sum")
print(table.fillna(0).astype(int).to_string())
table.to_csv(sys.argv[1] if len(sys.argv) > 1 else "coverage.csv")
