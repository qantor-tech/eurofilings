"""Download filings from filings.xbrl.org and turn them into a table of facts."""

import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

VERSION = "0.1.0"
BASE_URL = "https://filings.xbrl.org"
CACHE_DIR = Path.home() / ".eurofilings" / "cache"
DATA_DIR = Path(__file__).parent / "data"

identity = None       # contact mail for the User-Agent
last_request = 0.0    # time of the last request, we send max 1 per second
hint_shown = False    # the reminder to set an identity is printed once


def set_identity(mail: str):
    """Set the contact mail that is sent with every request."""
    global identity
    identity = mail


# --- talk to the API ----

def get(url, params=None):
    """GET with a pause between requests and a few retries."""
    global last_request, hint_shown
    agent = f"eurofilings/{VERSION}"
    if identity:
        agent = f"eurofilings/{VERSION} ({identity})"
    elif not hint_shown:
        print('Tip: call ef.set_identity("you@example.com") so that filings.xbrl.org can reach you if needed.')
        hint_shown = True

    # the API answers with an empty body when we are too fast, so we wait and retry
    for wait in [0, 8, 16, 24]:
        time.sleep(wait)
        pause = 1 - (time.time() - last_request)
        if pause > 0:
            time.sleep(pause)
        last_request = time.time()
        try:
            r = requests.get(url, params=params, headers={"User-Agent": agent}, timeout=120)
        except requests.RequestException:
            continue
        if r.status_code == 200 and r.text.strip():
            return r
    raise ConnectionError(f"No answer from {url} after 4 tries. Check your connection or try again later.")


def check_id(text: str) -> str:
    """Ids from the API end up in file names and URLs, so only letters, digits and dashes may pass."""
    if not re.fullmatch("[A-Za-z0-9-]+", str(text)):
        raise ValueError(f"Unexpected id from filings.xbrl.org: {str(text)[:60]!r}")
    return str(text)


def load_universe() -> pd.DataFrame:
    """The companies that ship with the package (name, ticker, LEI, schema)."""
    return pd.read_csv(DATA_DIR / "universe.csv")


def find_entity(name: str) -> dict:
    """Find a company by name, ticker or LEI. Returns name, lei and schema."""
    universe = load_universe()
    key = name.strip().lower()
    for col in ["name", "ticker", "lei"]:
        hit = universe.loc[universe[col].str.lower() == key]
        if len(hit) == 1:
            return hit.iloc[0][["name", "lei", "schema"]].to_dict()

    # not in our list: ask the API, the mapping is then not checked for this company
    query = json.dumps([{"name": "name", "op": "ilike", "val": f"%{name.strip()}%"}])
    data = get(f"{BASE_URL}/api/entities", {"filter": query, "page[size]": 50}).json()["data"]
    found = pd.DataFrame([d["attributes"] for d in data])
    if len(found) == 0:
        raise ValueError(f"No company found for '{name}'.")
    exact = found.loc[found["name"].str.lower() == key]
    if len(exact) == 1:
        found = exact
    if len(found) > 1:
        names = "\n  ".join(found["name"].str[:60].head(10))
        raise ValueError(f"'{name}' matches {len(found)} companies, please use the full name, for example:\n  {names}")
    return {"name": found.iloc[0]["name"], "lei": found.iloc[0]["identifier"], "schema": "industrial"}


def list_filings(lei: str) -> pd.DataFrame:
    """All annual reports of one company, newest first (a year can have several filings)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"filings_{check_id(lei)}.csv"

    # the list of filings changes when a new report comes out, so it is only cached for a day
    if path.exists() and time.time() - path.stat().st_mtime < 24 * 3600:
        return pd.read_csv(path, parse_dates=["period_end"])

    params = {"page[size]": 100, "sort": "-period_end"}
    data = get(f"{BASE_URL}/api/entities/{lei}/filings", params).json()["data"]
    cols = ["fxo_id", "period_end", "country", "json_url", "date_added"]
    filings = pd.DataFrame([d["attributes"] for d in data], columns=cols)
    filings = filings.dropna(subset=["json_url"])
    filings["period_end"] = pd.to_datetime(filings["period_end"])
    filings = filings.sort_values("fxo_id", ascending=False).reset_index(drop=True)
    filings.to_csv(path, index=False)
    return filings


# --- read one report ----

def parse_facts(report: dict, fxo_id: str) -> pd.DataFrame:
    """Turn one xBRL-JSON report into a table with one row per number."""
    rows = []
    for fact in report["facts"].values():
        dim = fact["dimensions"]
        # facts without a unit are text (notes, names), we only keep numbers
        if "unit" not in dim or "period" not in dim or fact["value"] is None:
            continue
        period = dim["period"].split("/")
        axes = [f"{k}={v}" for k, v in dim.items()
                if k not in ["concept", "entity", "period", "unit", "language"]]
        rows.append({
            "concept": dim["concept"],
            "name": dim["concept"].split(":")[-1],
            "value": float(fact["value"]),
            "decimals": fact.get("decimals", np.nan),
            "unit": dim["unit"],
            "period_start": period[0] if len(period) == 2 else None,
            "period_end": period[-1],
            "axes": "; ".join(sorted(axes)),
            "filing": fxo_id,
        })
    facts = pd.DataFrame(rows)

    # the json writes the end of a period as midnight of the next day
    facts["period_end"] = pd.to_datetime(facts["period_end"]).dt.normalize() - pd.Timedelta(days=1)
    facts["period_start"] = pd.to_datetime(facts["period_start"]).dt.normalize()
    return facts


def load_facts(fxo_id: str, json_url: str) -> pd.DataFrame:
    """Facts of one filing, from the cache if we already have it."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{check_id(fxo_id)}.csv"

    # a filing never changes, so the cache file is kept forever
    if not path.exists():
        # the link must be a path on filings.xbrl.org, never another host
        if not str(json_url).startswith("/"):
            raise ValueError(f"Unexpected download link from filings.xbrl.org: {str(json_url)[:60]!r}")
        report = get(BASE_URL + json_url).json()
        parse_facts(report, fxo_id).to_csv(path, index=False)

    facts = pd.read_csv(path, parse_dates=["period_start", "period_end"])
    facts["axes"] = facts["axes"].fillna("")
    return facts
