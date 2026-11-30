# eurofilings

Income statement, balance sheet and cash flow of European listed companies as pandas DataFrames, straight from their official annual reports.

```python
import eurofilings as ef

lvmh = ef.Company("LVMH")
lvmh.income_statement()
```

## Why

For US companies there is [edgartools](https://github.com/dgunning/edgartools): one line of code and you have the statements from the SEC filings. For Europe I could not find the same. The data exists: since 2021 every company on a regulated EU market files its annual report in a tagged format (ESEF, IFRS), and [filings.xbrl.org](https://filings.xbrl.org) offers these reports through a free API. This package turns the roughly 600 tagged numbers of a report into three tables you can work with.

## Install

```
pip install eurofilings            # needs requests, pandas, numpy
pip install "eurofilings[excel]"   # adds openpyxl for the Excel export
```

If you only want the terminal command, or if pip stops with `externally-managed-environment` (Homebrew Python on a Mac does that), use pipx:

```
pipx install "eurofilings[excel]"
```

## Quickstart

```python
import eurofilings as ef

ef.set_identity("you@example.com")       # optional, tells the data provider who is calling

lvmh = ef.Company("LVMH")
lvmh.income_statement()                  # years as columns, positions as rows
lvmh.balance_sheet(year=2024)
lvmh.cash_flow()
lvmh.sources()                           # concept, period and filing behind every number
lvmh.to_excel("lvmh.xlsx")               # sheets: Income Statement, Balance Sheet, Cash Flow, Sources
```

`lvmh.income_statement().drop("eps_basic") / 1e6` gives (EUR million):

```
LVMH: balance sheet check ok for 4 years (2021-2024)
                     2021    2022    2023    2024
position
revenue            64,215  79,184  86,153  84,683
cost_of_sales     -20,355 -24,988 -26,876 -27,918
gross_profit       43,860  54,196  59,277  56,765
EBIT               17,155  21,001  22,560  18,907
finance_costs         NaN     NaN     NaN     NaN
profit_before_tax     NaN     NaN     NaN     NaN
income_tax         -4,510  -5,362  -5,673  -5,157
net_income         12,698  14,751  15,952  12,958
net_income_parent  12,036  14,084  15,174  12,550
```

An empty cell means the company does not report that line. Nothing is estimated.

From the terminal, without Python:

```
eurofilings export "LVMH" --format xlsx
eurofilings export --index SX5E --year 2024 --format csv
```

## What you get

| | Positions |
|---|---|
| Industrial companies (30) | revenue, cost_of_sales, gross_profit, EBIT, finance_costs, profit_before_tax, income_tax, net_income, net_income_parent, eps_basic, cash, inventories, current_assets, ppe, goodwill, noncurrent_assets, total_assets, current_liabilities, noncurrent_liabilities, total_liabilities, equity_parent, equity, CFO, d_and_a, taxes_paid, capex, CFI, dividends_paid, CFF, net_change_cash |
| Banks (21) | net_interest_income, fee_income, fee_expense, impairment_ifrs9, profit_before_tax, income_tax, net_income, net_income_parent, eps_basic, cash_central_banks, loans_customers, total_assets, deposits_customers, total_liabilities, equity_parent, equity, CFO, CFI, CFF, dividends_paid, net_change_cash |

- **Companies:** the 34 members of the EURO STOXX 50 outside Germany (September 2026). Any other name or LEI known to filings.xbrl.org also works, about 7,500 companies, but only with the general mapping and unchecked.
- **Units:** full currency units in the reporting currency, no conversion (TotalEnergies and AB InBev report in USD). The Excel export shows millions.
- **Signs:** costs and cash outflows are negative.
- **Years:** 2021 onward. A fiscal year that ends January to May counts for the year before (Inditex closes on January 31, 2025 and calls it 2024).
- **Restatements:** the newest report wins. `sources()` shows which filing a number comes from, `facts()` returns every version.
- **Group figures only.** Parent-only accounts are left out.

## How good is the data

Each time you load a company the package checks that total assets equal equity plus liabilities, that no year is missing, that the currency does not change, and that current plus non-current assets add up to total assets.

<!-- tables:start -->
- Fill rate industrial: 86.5% of 3,690 cells (26 companies).
- Fill rate bank: 86.5% of 651 cells (7 companies).
- Balance sheet check: ok in 159 of 159 company-years. Failed for: no company.
- 117 numbers from 5 annual reports compared with the PDF, largest difference 0.00 million:

| company         |   year | document                                                                   |   positions |   largest_difference |
|:----------------|-------:|:---------------------------------------------------------------------------|------------:|---------------------:|
| LVMH            |   2024 | Comptes consolides au 31 decembre 2024 (AMF filing)                        |          25 |                 0.00 |
| TotalEnergies   |   2024 | Financial statements fourth quarter and full year 2024 (unaudited release) |          21 |                 0.00 |
| Banco Santander |   2024 | Annual report 2024 as filed on Form 20-F                                   |          17 |                 0.00 |
| ASML            |   2024 | 2024 Annual Report based on IFRS                                           |          27 |                 0.00 |
| Inditex         |   2024 | Consolidated annual accounts 2024 (year ended 31 January 2025)             |          27 |                 0.00 |

Every company and every checked number: [docs/results.md](docs/results.md).
<!-- tables:end -->

The PDF numbers are stored with their page in [tests/pdf_values.csv](tests/pdf_values.csv) and run as tests. Each one was read twice, from the text of the PDF and from the rendered page. The allowed difference is 1 million. The five reports are special cases on purpose: many company-specific concepts (LVMH), IFRS next to US GAAP (ASML), USD (TotalEnergies), a fiscal year ending in January (Inditex), a bank (Santander).

## Not covered, and why

| Not covered | Why |
|---|---|
| **Germany.** The 16 German members of the index: adidas, Allianz, BASF, Bayer, BMW, Deutsche Bank, Deutsche Börse, DHL Group, Deutsche Telekom, Infineon, Mercedes-Benz, Munich Re, Rheinmetall, SAP, Siemens, Siemens Energy. Every other German company too. | filings.xbrl.org has 0 German reports. The official German register (Unternehmensregister) offers no API and puts a captcha in front of the downloads, so the reports cannot be fetched by a program. |
| **Ireland and Bulgaria** | Also 0 reports in the source. |
| **Switzerland, United States** and other countries outside the EU and EEA | Their companies do not file in ESEF. UK, Norway and Iceland are in the source. |
| **Companies that are not listed on a regulated market** (private companies, growth segments) | The ESEF duty only applies to regulated markets. |
| **Insurers** (AXA) | They only return raw facts with `facts()`. Their statements need a schema of their own, which does not exist yet. |
| **Half-year and quarterly figures** | ESEF covers the annual report only. |
| **Some years of some companies** | The source does not have every report: Intesa Sanpaolo has 2021 and 2022 only, Prosus ends in March 2024, and for Air Liquide, Danone, Enel, EssilorLuxottica and LVMH the 2025 report was not there yet in November 2026. |

Counts are from filings.xbrl.org in November 2026. The EU is building its own access point for these reports (ESAP), which has to be public by July 2027 and may close the German gap.

## Limits of what is covered

Read this before you put the numbers into a model.

- **Empty cells are common.** About 14% of the cells are empty because the company does not tag that line: total_liabilities for most industrial companies, cost_of_sales for companies that present costs by nature, net_change_cash when only the change before currency effects is tagged.
- **Some positions are not fully comparable.** capex is PP&E alone or PP&E plus intangibles, d_and_a includes impairment for nine companies, dividends_paid is the total or only the parent's part. `sources()` names the concept that was used.
- **Banks are thinner.** Santander does not tag loans and deposits, the Italian banks do not tag total equity. Only Santander is checked against a PDF.
- **The source can change.** filings.xbrl.org is free and has no service guarantee. The package downloads on request (one request per second, cached in `~/.eurofilings/cache`) and ships no report data.

## Contributing

The mapping from IFRS concepts to positions is one csv file, so adding a company or fixing a position is one row and needs no Python. See [CONTRIBUTING.md](CONTRIBUTING.md). The most valuable contribution is a report checked against its PDF.

## License

MIT. A private project, not connected to XBRL International, ESMA, STOXX or any of the companies. Not investment advice: check a number against the original report before you rely on it.
