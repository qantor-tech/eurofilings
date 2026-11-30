"""Special cases: fiscal years, restatements, duplicates, signs, gaps, checks."""

import numpy as np
import pandas as pd

from eurofilings.client import parse_facts
from eurofilings.statements import build_statement, check_balance, group_reports, load_mapping, main_facts

LEI = "X" * 20


def fact(name, value, end, start=None, filing=f"{LEI}-2024-12-31-ESEF-FR-0", decimals=-6, axes=""):
    return {"concept": f"ifrs-full:{name}", "name": name, "value": value, "decimals": decimals,
            "unit": "iso4217:EUR", "period_start": pd.Timestamp(start) if start else pd.NaT,
            "period_end": pd.Timestamp(end), "axes": axes, "filing": filing}


def mapping_row(position, concept, priority=1, company="", sign=1, statement="income_statement"):
    return {"schema": "industrial", "statement": statement, "position": position, "concept": concept,
            "priority": priority, "company": company, "sign": sign}


def test_period_end_is_shifted_back_one_day():
    report = {"facts": {
        "f1": {"value": "100", "decimals": -6, "dimensions": {
            "concept": "ifrs-full:Revenue", "unit": "iso4217:EUR",
            "period": "2024-01-01T00:00:00/2025-01-01T00:00:00"}},
        "f2": {"value": "500", "decimals": -6, "dimensions": {
            "concept": "ifrs-full:Assets", "unit": "iso4217:EUR", "period": "2025-01-01T00:00:00"}},
        "f3": {"value": "some text", "dimensions": {
            "concept": "ifrs-full:NameOfReportingEntity", "period": "2024-01-01T00:00:00/2025-01-01T00:00:00"}},
    }}
    facts = parse_facts(report, "id").set_index("name")
    assert len(facts) == 2                                              # the text fact is dropped
    assert facts.loc["Revenue", "period_end"] == pd.Timestamp("2024-12-31")
    assert facts.loc["Revenue", "period_start"] == pd.Timestamp("2024-01-01")
    assert facts.loc["Assets", "period_end"] == pd.Timestamp("2024-12-31")


def test_fiscal_year_ending_in_january_belongs_to_the_year_before():
    facts = pd.DataFrame([
        fact("Assets", 100, "2025-01-31"),                              # Inditex style
        fact("Revenue", 50, "2025-01-31", "2024-02-01"),
        fact("Revenue", 40, "2023-12-31", "2023-01-02"),                # 52-week year
        fact("Assets", 90, "2023-01-01"),                               # balance sheet date January 1st
    ])
    main = main_facts(facts)
    assert set(main.loc[main["name"] == "Revenue", "year"]) == {2024, 2023}
    assert set(main.loc[main["name"] == "Assets", "year"]) == {2024, 2022}


def test_half_year_values_and_breakdowns_are_ignored():
    facts = pd.DataFrame([
        fact("Revenue", 100, "2024-12-31", "2024-01-01"),
        fact("Revenue", 45, "2024-06-30", "2024-01-01"),                # half year
        fact("Revenue", 30, "2024-12-31", "2024-01-01", axes="ifrs-full:SegmentsAxis=x:Europe"),
    ])
    main = main_facts(facts)
    assert list(main["value"]) == [100]


def test_restatement_newest_report_wins_and_old_value_stays_in_facts():
    old = f"{LEI}-2023-12-31-ESEF-FR-0"
    new = f"{LEI}-2024-12-31-ESEF-FR-0"
    facts = pd.DataFrame([
        fact("Revenue", 100, "2023-12-31", "2023-01-01", filing=old),
        fact("Revenue", 97, "2023-12-31", "2023-01-01", filing=new),    # restated one year later
    ])
    main = main_facts(facts)
    assert main["value"].iloc[0] == 97
    assert 100 in facts["value"].values


def test_same_fact_twice_the_more_precise_one_wins(capsys):
    facts = pd.DataFrame([
        fact("Revenue", 1_000_000_000, "2024-12-31", "2024-01-01", decimals=-9),
        fact("Revenue", 1_234_000_000, "2024-12-31", "2024-01-01", decimals=-6),
    ])
    main = main_facts(facts)
    assert main["value"].iloc[0] == 1_234_000_000
    assert "reported twice" not in capsys.readouterr().out             # a rounding difference is no conflict


def test_group_report_beats_parent_only_report():
    group = f"{LEI}-2021-12-31-ESEF-ES-0"
    parent = f"{LEI}-2021-12-31-ESEF-ES-1"
    facts = pd.DataFrame([
        fact("Assets", 662_885, "2021-12-31", filing=group),
        fact("Assets", 251_947, "2021-12-31", filing=parent),
        fact("Assets", 700_000, "2022-12-31", filing=f"{LEI}-2022-12-31-ESEF-ES-0"),
    ])
    kept = group_reports(facts)
    assert parent not in kept["filing"].values
    assert len(kept) == 2


def test_missing_position_stays_empty_and_says_so():
    facts = main_facts(pd.DataFrame([
        fact("Assets", 500, "2024-12-31"),
        fact("Revenue", 100, "2024-12-31", "2024-01-01"),
    ]))
    mapping = pd.DataFrame([mapping_row("revenue", "Revenue"),
                            mapping_row("EBIT", "ProfitLossFromOperatingActivities")])
    table, sources = build_statement(facts, mapping, "industrial", "income_statement", "Test Co")
    assert table.loc["revenue", 2024] == 100
    assert np.isnan(table.loc["EBIT", 2024])
    assert sources.set_index("position").loc["EBIT", "concept"] == "not reported"
    assert sources.set_index("position").loc["revenue", "filing"] == f"{LEI}-2024-12-31-ESEF-FR-0"


def test_sign_priority_and_company_rows():
    facts = main_facts(pd.DataFrame([
        fact("Assets", 500, "2024-12-31"),
        fact("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", 30, "2024-12-31", "2024-01-01"),
        fact("OperatingInvestments", 55, "2024-12-31", "2024-01-01"),
        fact("RevenueFromContractsWithCustomers", 100, "2024-12-31", "2024-01-01"),
    ]))
    mapping = pd.DataFrame([
        mapping_row("revenue", "Revenue", 1),
        mapping_row("revenue", "RevenueFromContractsWithCustomers", 2),
        mapping_row("capex", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", 1, sign=-1),
        mapping_row("capex", "OperatingInvestments", 1, company="Test Co", sign=-1),
    ])
    table, _ = build_statement(facts, mapping, "industrial", "income_statement", "Test Co")
    assert table.loc["revenue", 2024] == 100                            # second choice is used
    assert table.loc["capex", 2024] == -55                              # company row first, outflow negative

    other, _ = build_statement(facts, mapping, "industrial", "income_statement", "Other Co")
    assert other.loc["capex", 2024] == -30


def test_balance_check_passes_and_fails():
    facts = main_facts(pd.DataFrame([
        fact("Assets", 149_190e6, "2024-12-31"),
        fact("EquityAndLiabilities", 149_190e6, "2024-12-31"),
        fact("Assets", 143_694e6, "2023-12-31"),
        fact("Equity", 62_701e6, "2023-12-31"),
        fact("Liabilities", 80_000e6, "2023-12-31"),                    # does not add up
    ]))
    check = check_balance(facts)
    assert check.loc[2024, "ok"]
    assert not check.loc[2023, "ok"]


def test_mapping_file_is_clean():
    mapping = load_mapping()
    assert set(mapping["schema"]) == {"industrial", "bank"}
    assert set(mapping["sign"]) == {1, -1}
    assert not mapping.duplicated(["schema", "position", "concept", "company"]).any()
    assert not mapping["concept"].str.contains(":").any()               # concept names without prefix
    assert mapping.loc[mapping["schema"] == "industrial", "position"].nunique() == 30
