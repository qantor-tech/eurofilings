"""The Company class: one line of code from a company name to its statements."""

import pandas as pd

from . import export
from .client import find_entity, list_filings, load_facts
from .statements import STATEMENTS, build_statement, check_balance, group_reports, load_mapping, main_facts, print_checks


class Company:
    """A listed company and its standardized financial statements."""

    def __init__(self, name: str):
        entity = find_entity(name)
        self.name = entity["name"]
        self.lei = entity["lei"]
        self.schema = entity["schema"]

        # --- download all annual reports ----
        self.filings = list_filings(self.lei)
        if len(self.filings) == 0:
            raise ValueError(f"{self.name} has no reports on filings.xbrl.org. "
                             "German companies, for example, are missing there.")
        reports = [load_facts(f["fxo_id"], f["json_url"]) for _, f in self.filings.iterrows()]
        self.all_facts = group_reports(pd.concat(reports, ignore_index=True))

        # --- keep the group totals and check them ----
        self.main = main_facts(self.all_facts)
        assets = self.main.loc[self.main["name"] == "Assets"].sort_values("year")
        if len(assets) == 0:
            raise ValueError(f"The reports of {self.name} contain no balance sheet total, "
                             "only the raw numbers in .all_facts are available.")
        self.currency = assets["unit"].iloc[-1].split(":")[-1]
        self.years = list(check_balance(self.main).index)
        if self.schema == "industrial":
            print_checks(self.name, self.main, self.balance_sheet())
        else:
            print_checks(self.name, self.main)

    def facts(self) -> pd.DataFrame:
        """Every number from every report, including old values that were restated later."""
        return self.all_facts

    def statement(self, statement: str, year: int = None) -> pd.DataFrame:
        """One statement, positions as rows and years as columns."""
        if self.schema == "insurer":
            raise NotImplementedError(f"{self.name} is an insurer. Insurers have no standard statements "
                                      "in this version, use .facts() for the raw numbers.")
        table, sources = build_statement(self.main, load_mapping(), self.schema, statement, self.name)
        if year is not None:
            if year not in self.years:
                raise ValueError(f"{self.name} has no data for {year}. Available years: {self.years}")
            table = table[[year]]
        return table

    def income_statement(self, year: int = None) -> pd.DataFrame:
        return self.statement("income_statement", year)

    def balance_sheet(self, year: int = None) -> pd.DataFrame:
        return self.statement("balance_sheet", year)

    def cash_flow(self, year: int = None) -> pd.DataFrame:
        return self.statement("cash_flow", year)

    def sources(self) -> pd.DataFrame:
        """For every number: IFRS concept, period and the filing it comes from."""
        mapping = load_mapping()
        parts = [build_statement(self.main, mapping, self.schema, s, self.name)[1] for s in STATEMENTS]
        return pd.concat(parts, ignore_index=True)

    def balance_check(self) -> pd.DataFrame:
        """Total assets against equity plus liabilities, year by year."""
        return check_balance(self.main)

    def to_csv(self, path: str, year: int = None):
        export.to_csv(self, path, year)

    def to_excel(self, path: str, year: int = None):
        export.to_excel(self, path, year)
