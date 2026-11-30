"""Map the facts of a company onto standard statements and check them."""

import numpy as np
import pandas as pd

from .client import DATA_DIR, VERSION

STATEMENTS = ["income_statement", "balance_sheet", "cash_flow"]
FIRST_YEAR = 2021


def load_mapping() -> pd.DataFrame:
    """The mapping table: which IFRS concept feeds which position."""
    mapping = pd.read_csv(DATA_DIR / "mapping.csv")
    mapping["company"] = mapping["company"].fillna("")
    return mapping


def group_reports(facts: pd.DataFrame) -> pd.DataFrame:
    """A year can have several filings (languages, parent-only accounts): keep the group report."""
    assets = facts.loc[(facts["name"] == "Assets") & (facts["axes"] == "")]
    size = assets.groupby("filing")["value"].max()

    # filing id = LEI-date-ESEF-country-number, the first 31 characters are LEI and date
    # the group is never smaller than the parent company, so the largest balance sheet wins
    best = size.groupby(size.index.str[:31]).idxmax()
    return facts.loc[facts["filing"].isin(best)].reset_index(drop=True)


def main_facts(facts: pd.DataFrame) -> pd.DataFrame:
    """Keep the numbers of the primary statements: group totals, full years, newest report wins."""
    # facts with an axis are breakdowns (segments, equity components), the totals have none
    df = facts.loc[facts["axes"] == ""].copy()

    # full years only, no half-year or quarter values (52/53-week years are fine)
    days = (df["period_end"] - df["period_start"]).dt.days + 1
    df = df.loc[days.isna() | days.between(350, 380)]

    # fiscal year: a year that ends January to May belongs to the calendar year before
    df["year"] = df["period_end"].dt.year - (df["period_end"].dt.month <= 5)

    # same number tagged twice in one report with different values: tell the user
    groups = df.groupby(["filing", "name", "period_start", "period_end"], dropna=False)
    spread = groups["value"].max() - groups["value"].min()
    tolerance = 10.0 ** (-groups["decimals"].min().fillna(0))
    conflicts = spread.loc[spread > tolerance]
    if len(conflicts) > 0:
        names = sorted(set(conflicts.index.get_level_values("name")))
        print(f"Warning: {len(conflicts)} facts are reported twice with different values, "
              f"the more precise one is used ({', '.join(names[:5])})")

    # one number per concept and fiscal year:
    # restatements: the newest report wins (filing ids sort by date)
    # opening balances tagged on January 1st: the year-end date wins
    # same number with different rounding: the more precise one wins
    df = df.sort_values(["filing", "period_end", "decimals"], ascending=[True, False, True])
    df = df.drop_duplicates(["name", "year"], keep="last")
    return df


def build_statement(facts: pd.DataFrame, mapping: pd.DataFrame, schema: str, statement: str, company: str):
    """One statement (positions as rows, years as columns) and the source of every number."""
    rows = mapping.loc[(mapping["schema"] == schema) & (mapping["statement"] == statement)]
    rows = rows.loc[rows["company"].isin(["", company])]
    positions = rows["position"].drop_duplicates()

    # a year counts when the balance sheet total is reported for it
    # ESEF started with fiscal year 2020, earlier years are only thin comparative columns
    years = sorted(facts.loc[(facts["name"] == "Assets") & (facts["year"] >= FIRST_YEAR), "year"].unique())

    sources = []
    for position in positions:
        # rows written for this company come first, then the general ones by priority
        candidates = rows.loc[rows["position"] == position]
        candidates = candidates.sort_values(["company", "priority"], ascending=[False, True])
        for year in years:
            source = {"statement": statement, "position": position, "year": year, "value": np.nan,
                      "concept": "not reported", "mapping_version": VERSION}
            for _, c in candidates.iterrows():
                hit = facts.loc[(facts["name"] == c["concept"]) & (facts["year"] == year)]
                if len(hit) > 0:
                    f = hit.iloc[-1]
                    source["value"] = c["sign"] * f["value"]
                    for col in ["concept", "period_start", "period_end", "unit", "decimals", "filing"]:
                        source[col] = f[col]
                    break
            sources.append(source)

    cols = ["statement", "position", "year", "value", "concept", "period_start", "period_end",
            "unit", "decimals", "filing", "mapping_version"]
    sources = pd.DataFrame(sources, columns=cols)
    table = sources.pivot(index="position", columns="year", values="value").loc[positions]
    table.columns.name = None
    return table, sources


# --- checks ("trust, but verify") ----

def check_balance(facts: pd.DataFrame) -> pd.DataFrame:
    """Total assets must equal equity plus liabilities in every year."""
    def series(name):
        return facts.loc[facts["name"] == name].set_index("year")["value"]

    check = pd.DataFrame({"assets": series("Assets"), "equity_and_liabilities": series("EquityAndLiabilities")})
    # some companies only tag equity and liabilities separately
    check["equity_and_liabilities"] = check["equity_and_liabilities"].fillna(series("Equity") + series("Liabilities"))
    check["diff"] = check["assets"] - check["equity_and_liabilities"]

    # allowed difference: one unit of the precision the company reports in (e.g. 1 million)
    decimals = facts.loc[facts["name"] == "Assets"].set_index("year")["decimals"].fillna(0)
    check["tolerance"] = 10.0 ** (-decimals)
    check["ok"] = check["diff"].abs() <= check["tolerance"]
    return check.loc[check.index >= FIRST_YEAR].sort_index()


def print_checks(name: str, facts: pd.DataFrame, balance_sheet: pd.DataFrame = None):
    """Print the plausibility checks for one company (balance_sheet only for industrial companies)."""
    balance = check_balance(facts)
    years = balance.index

    # 1: balance sheet identity
    failed = [str(y) for y in years[~balance["ok"]]]
    if len(failed) == 0:
        print(f"{name}: balance sheet check ok for {len(years)} years ({years.min()}-{years.max()})")
    else:
        print(f"{name}: balance sheet check FAILED or not possible for {', '.join(failed)}")

    # 2: no gap in the years
    missing = [str(y) for y in range(years.min(), years.max() + 1) if y not in years]
    if len(missing) > 0:
        print(f"{name}: no data for {', '.join(missing)}")

    # 3: one currency for all years
    units = facts.loc[facts["name"] == "Assets", "unit"].unique()
    if len(units) > 1:
        print(f"{name}: the reporting currency changes ({', '.join(units)}), years are not comparable")

    if balance_sheet is None:
        return

    # 4: revenue must be positive
    revenue = facts.loc[facts["name"].isin(["Revenue", "RevenueFromContractsWithCustomers"]), "value"]
    if len(revenue) > 0 and revenue.min() <= 0:
        print(f"{name}: revenue is not positive in every year, please check")

    # 5: current plus non-current assets must add up to total assets (0.01% for rounding)
    total = balance_sheet.loc["total_assets"]
    gap = balance_sheet.loc["current_assets"] + balance_sheet.loc["noncurrent_assets"] - total
    off = [str(y) for y in gap.index[gap.abs() > 0.0001 * total]]
    if len(off) > 0:
        print(f"{name}: current + non-current assets differ from total assets in {', '.join(off)} "
              "(often assets held for sale that are shown on a separate line)")
