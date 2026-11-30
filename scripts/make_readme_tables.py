"""Build the result tables of README and docs/results.md from real runs (no number is typed by hand)."""

import contextlib
import io
from pathlib import Path

import pandas as pd

import eurofilings as ef
from eurofilings.statements import STATEMENTS

universe = ef.client.load_universe()
pdf_values = pd.read_csv("tests/pdf_values.csv")

# --- 1: every company: years, balance check, fill rate ----
rows = []
for _, co in universe.iterrows():
    with contextlib.redirect_stdout(io.StringIO()):
        company = ef.Company(co["name"])
    check = company.balance_check()
    row = {"company": co["name"], "schema": co["schema"], "currency": company.currency,
           "years": f"{check.index.min()}-{check.index.max()}",
           "balance check": f"{check['ok'].sum()} of {len(check)} years ok", "filled": "raw facts only",
           "failed years": len(check) - check["ok"].sum()}
    if co["schema"] != "insurer":
        tables = pd.concat([company.statement(s) for s in STATEMENTS])
        row["filled"] = f"{tables.notna().sum().sum() / tables.size:.0%}"
        row["cells"] = tables.size
        row["cells filled"] = tables.notna().sum().sum()
    rows.append(row)
companies = pd.DataFrame(rows)

# --- README: the short version ----
lines = []
for schema in ["industrial", "bank"]:
    part = companies.loc[companies["schema"] == schema]
    lines.append(f"- Fill rate {schema}: {part['cells filled'].sum() / part['cells'].sum():.1%} "
                 f"of {part['cells'].sum():,.0f} cells ({len(part)} companies).")
failed = companies.loc[companies["failed years"] > 0]
years = companies["balance check"].str.split().str[2].astype(int).sum()
lines.append(f"- Balance sheet check: ok in {years - companies['failed years'].sum()} of {years} company-years. "
             f"Failed for: {', '.join(failed['company']) if len(failed) > 0 else 'no company'}.")

# --- the reports checked against the PDF ----
rows = []
for (name, filing), part in pdf_values.groupby(["company", "filing"], sort=False):
    with contextlib.redirect_stdout(io.StringIO()):
        company = ef.Company(name)
    # the check uses the numbers as first reported, so only the facts of that one filing
    facts = company.facts()
    main = ef.statements.main_facts(facts.loc[facts["filing"] == filing])
    mapping = ef.statements.load_mapping()
    table = pd.concat([ef.statements.build_statement(main, mapping, company.schema, s, name)[0] for s in STATEMENTS])
    for _, r in part.iterrows():
        scale = 1 if r["position"].startswith("eps") else 1e6
        ours = table.loc[r["position"], r["year"]] / scale
        rows.append({"company": name, "year": r["year"], "position": r["position"], "PDF": r["pdf_value"],
                     "eurofilings": ours, "diff": ours - r["pdf_value"], "page": r["page"], "document": r["document"]})
checked = pd.DataFrame(rows)
summary = checked.groupby(["company", "year", "document"], sort=False).agg(
    positions=("position", "count"), largest_difference=("diff", lambda d: d.abs().max())).reset_index()
lines.append(f"- {len(checked)} numbers from {len(summary)} annual reports compared with the PDF, "
             f"largest difference {checked['diff'].abs().max():.2f} million:")
lines += ["", summary.to_markdown(index=False, floatfmt=",.2f"), "",
          "Every company and every checked number: [docs/results.md](docs/results.md)."]

# --- docs/results.md: the long tables ----
long = ["# Results", "", "Built by `scripts/make_readme_tables.py`. No number here is typed by hand.", "",
        "## All companies", "",
        companies[["company", "schema", "currency", "years", "balance check", "filled"]].to_markdown(index=False), "",
        "## Every number checked against the PDF", "", "Values in millions, per-share values in currency units.", "",
        checked.drop(columns="document").to_markdown(index=False, floatfmt=",.2f"), ""]
Path("docs").mkdir(exist_ok=True)
Path("docs/results.md").write_text("\n".join(long))

# --- write the short version between the two markers in the README ----
readme = Path("README.md").read_text()
start, end = "<!-- tables:start -->", "<!-- tables:end -->"
head, rest = readme.split(start)
tail = rest.split(end)[1]
Path("README.md").write_text(head + start + "\n" + "\n".join(lines) + "\n" + end + tail)
print("\n".join(lines))
