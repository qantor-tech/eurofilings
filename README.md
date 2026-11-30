# eurofilings

Income statement, balance sheet and cash flow of European listed companies as pandas DataFrames, straight from their official annual reports.

```python
import eurofilings as ef

lvmh = ef.Company("LVMH")
lvmh.income_statement()
```

## Why

For US companies there is [edgartools](https://github.com/dgunning/edgartools): one line of code and you have the financial statements from the SEC filings. For European companies I could not find anything like it. The usual ways are to copy numbers out of PDF annual reports by hand or to use a paid terminal.

The data exists. Since 2021 every company listed on a regulated EU market has to file its annual report in a machine-readable format called ESEF, with every number in the financial statements tagged with an IFRS concept. [filings.xbrl.org](https://filings.xbrl.org) collects these reports and offers them through a free API. What was missing is the step from about 600 tagged numbers per report to a table an analyst can use. This package does that step.

## Install

```
pip install eurofilings            # needs requests, pandas, numpy
pip install "eurofilings[excel]"   # adds openpyxl for the Excel export
```

## Quickstart

```python
import eurofilings as ef

ef.set_identity("you@example.com")       # optional, tells the data provider who is calling

lvmh = ef.Company("LVMH")
lvmh.income_statement()                  # years as columns, positions as rows
lvmh.balance_sheet(year=2024)
lvmh.cash_flow()
lvmh.to_excel("lvmh.xlsx")               # sheets: Income Statement, Balance Sheet, Cash Flow, Sources
```

Output of `lvmh.income_statement().drop("eps_basic") / 1e6` (EUR million):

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

The two empty rows are correct: LVMH does not show these two lines in its income statement. An empty cell always means "not reported". Nothing is estimated.

Without Python, from the terminal:

```
eurofilings export "LVMH" --format xlsx
eurofilings export --index SX5E --year 2024 --format csv
```

## Where does a number come from

Every number can be traced back to the report. `lvmh.sources()` and the Excel sheet "Sources" list, for each cell, the concept, the period and the filing:

```
position          EBIT
year              2024
value             18,907,000,000
concept           LVM:ProfitLossFromOperatingActivitiesAfterShareOfProfitLossOfAssociatesAndJointVentures
period_start      2024-01-01
period_end        2024-12-31
unit              iso4217:EUR
decimals          -6
filing            IOG4E947OATN0KJYSD45-2024-12-31-ESEF-FR-0
mapping_version   0.1.0
```

With the filing id you find the original report on filings.xbrl.org, where a viewer highlights the tagged number inside the document. `lvmh.facts()` returns every number of every report, including values that were restated later.

## What you get

**Industrial companies, 30 positions.** Income statement: revenue, cost_of_sales, gross_profit, EBIT, finance_costs, profit_before_tax, income_tax, net_income, net_income_parent, eps_basic. Balance sheet: cash, inventories, current_assets, ppe, goodwill, noncurrent_assets, total_assets, current_liabilities, noncurrent_liabilities, total_liabilities, equity_parent, equity. Cash flow: CFO, d_and_a, taxes_paid, capex, CFI, dividends_paid, CFF, net_change_cash.

**Banks, 21 positions.** net_interest_income, fee_income, fee_expense, impairment_ifrs9, profit_before_tax, income_tax, net_income, net_income_parent, eps_basic, cash_central_banks, loans_customers, total_assets, deposits_customers, total_liabilities, equity_parent, equity, CFO, CFI, CFF, dividends_paid, net_change_cash.

Conventions:

- Values are in full currency units, in the currency the company reports in (TotalEnergies and AB InBev report in USD). No conversion. The Excel export shows the statements in millions and says so in the unit column, the "Sources" sheet keeps full units.
- Costs and cash outflows are negative (cost_of_sales, income_tax, capex, dividends_paid).
- The fiscal year is the calendar year in which the period ends. A year that ends January to May counts for the calendar year before. Inditex closes on January 31, 2025 and calls that year 2024, and so does this package.
- Group figures only. If a company also filed its parent-only accounts, they are left out.
- If a later report restates an earlier year, the newer number wins. The "Sources" sheet shows which filing a number comes from.

The companies that ship with version 0.1 are the members of the EURO STOXX 50 as of September 2026, without the 16 German ones (see limits). `Company()` also accepts any other name or LEI that filings.xbrl.org knows, about 7,500 companies. For those the general IFRS mapping is used and nobody has checked the result.

## Checks

The package checks its own output each time you load a company and prints the result:

1. Total assets equal equity plus liabilities, within one unit of the precision the company reports in.
2. No year is missing between the first and the last one.
3. The reporting currency is the same in all years.
4. Revenue is positive (industrial companies).
5. Current plus non-current assets add up to total assets. This one fails for some companies and that is useful to know: they show assets held for sale on a separate line.

The tables below come from `scripts/make_readme_tables.py`. No number in them is typed by hand.

<!-- tables:start -->
### All companies

Fill rate industrial: 86.5% of 3,690 cells (26 companies).
Fill rate bank: 86.5% of 651 cells (7 companies).
Balance sheet check failed for: no company.

| company              | schema     | currency   | years     | balance check   | filled         |
|:---------------------|:-----------|:-----------|:----------|:----------------|:---------------|
| Adyen                | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| Ahold Delhaize       | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| Air Liquide          | industrial | EUR        | 2021-2024 | 4 of 4 years ok | 78%            |
| Airbus               | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 89%            |
| Anheuser-Busch InBev | industrial | USD        | 2021-2025 | 5 of 5 years ok | 93%            |
| Argenx               | industrial | USD        | 2021-2025 | 5 of 5 years ok | 79%            |
| ASML                 | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 90%            |
| AXA                  | insurer    | EUR        | 2021-2025 | 5 of 5 years ok | raw facts only |
| BBVA                 | bank       | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| Banco Santander      | bank       | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| BNP Paribas          | bank       | EUR        | 2021-2025 | 5 of 5 years ok | 90%            |
| Danone               | industrial | EUR        | 2021-2024 | 4 of 4 years ok | 86%            |
| Enel                 | industrial | EUR        | 2021-2024 | 4 of 4 years ok | 93%            |
| Engie                | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 83%            |
| Eni                  | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 90%            |
| EssilorLuxottica     | industrial | EUR        | 2021-2024 | 4 of 4 years ok | 87%            |
| Ferrari              | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| Hermes               | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 89%            |
| Iberdrola            | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 93%            |
| Inditex              | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 90%            |
| ING                  | bank       | EUR        | 2021-2025 | 5 of 5 years ok | 95%            |
| Intesa Sanpaolo      | bank       | EUR        | 2021-2022 | 2 of 2 years ok | 76%            |
| L'Oreal              | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 88%            |
| LVMH                 | industrial | EUR        | 2021-2024 | 4 of 4 years ok | 87%            |
| Nokia                | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 96%            |
| Nordea               | bank       | EUR        | 2021-2025 | 5 of 5 years ok | 87%            |
| Prosus               | industrial | USD        | 2021-2023 | 3 of 3 years ok | 86%            |
| Safran               | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 77%            |
| Saint-Gobain         | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 85%            |
| Sanofi               | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 90%            |
| Schneider Electric   | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 88%            |
| TotalEnergies        | industrial | USD        | 2021-2025 | 5 of 5 years ok | 70%            |
| UniCredit            | bank       | EUR        | 2021-2024 | 4 of 4 years ok | 75%            |
| Vinci                | industrial | EUR        | 2021-2025 | 5 of 5 years ok | 82%            |

### Reports checked against the PDF

| company         |   year | document                                                                   |   positions |   largest_difference |
|:----------------|-------:|:---------------------------------------------------------------------------|------------:|---------------------:|
| LVMH            |   2024 | Comptes consolides au 31 decembre 2024 (AMF filing)                        |          25 |                 0.00 |
| TotalEnergies   |   2024 | Financial statements fourth quarter and full year 2024 (unaudited release) |          21 |                 0.00 |
| Banco Santander |   2024 | Annual report 2024 as filed on Form 20-F                                   |          17 |                 0.00 |
| ASML            |   2024 | 2024 Annual Report based on IFRS                                           |          27 |                 0.00 |
| Inditex         |   2024 | Consolidated annual accounts 2024 (year ended 31 January 2025)             |          27 |                 0.00 |

<details><summary>Every checked number</summary>

| company         |   year | position               |          PDF |   eurofilings |   diff |   page |
|:----------------|-------:|:-----------------------|-------------:|--------------:|-------:|-------:|
| LVMH            |   2024 | revenue                |    84,683.00 |     84,683.00 |   0.00 |      4 |
| LVMH            |   2024 | cost_of_sales          |   -27,918.00 |    -27,918.00 |   0.00 |      4 |
| LVMH            |   2024 | gross_profit           |    56,765.00 |     56,765.00 |   0.00 |      4 |
| LVMH            |   2024 | EBIT                   |    18,907.00 |     18,907.00 |   0.00 |      4 |
| LVMH            |   2024 | income_tax             |    -5,157.00 |     -5,157.00 |   0.00 |      4 |
| LVMH            |   2024 | net_income             |    12,958.00 |     12,958.00 |   0.00 |      4 |
| LVMH            |   2024 | net_income_parent      |    12,550.00 |     12,550.00 |   0.00 |      4 |
| LVMH            |   2024 | eps_basic              |        25.13 |         25.13 |   0.00 |      4 |
| LVMH            |   2024 | cash                   |     9,631.00 |      9,631.00 |   0.00 |      6 |
| LVMH            |   2024 | current_assets         |    47,471.00 |     47,471.00 |   0.00 |      6 |
| LVMH            |   2024 | ppe                    |    29,886.00 |     29,886.00 |   0.00 |      6 |
| LVMH            |   2024 | goodwill               |    20,307.00 |     20,307.00 |   0.00 |      6 |
| LVMH            |   2024 | noncurrent_assets      |   101,719.00 |    101,719.00 |   0.00 |      6 |
| LVMH            |   2024 | total_assets           |   149,190.00 |    149,190.00 |   0.00 |      6 |
| LVMH            |   2024 | current_liabilities    |    33,696.00 |     33,696.00 |   0.00 |      6 |
| LVMH            |   2024 | noncurrent_liabilities |    46,207.00 |     46,207.00 |   0.00 |      6 |
| LVMH            |   2024 | equity_parent          |    67,517.00 |     67,517.00 |   0.00 |      6 |
| LVMH            |   2024 | equity                 |    69,287.00 |     69,287.00 |   0.00 |      6 |
| LVMH            |   2024 | CFO                    |    18,924.00 |     18,924.00 |   0.00 |      8 |
| LVMH            |   2024 | taxes_paid             |    -5,531.00 |     -5,531.00 |   0.00 |      8 |
| LVMH            |   2024 | capex                  |    -5,531.00 |     -5,531.00 |   0.00 |      8 |
| LVMH            |   2024 | CFI                    |    -6,539.00 |     -6,539.00 |   0.00 |      8 |
| LVMH            |   2024 | dividends_paid         |    -7,322.00 |     -7,322.00 |   0.00 |      8 |
| LVMH            |   2024 | CFF                    |   -10,716.00 |    -10,716.00 |   0.00 |      8 |
| LVMH            |   2024 | net_change_cash        |     1,749.00 |      1,749.00 |   0.00 |      8 |
| TotalEnergies   |   2024 | revenue                |   214,550.00 |    214,550.00 |   0.00 |      3 |
| TotalEnergies   |   2024 | income_tax             |   -10,775.00 |    -10,775.00 |   0.00 |      3 |
| TotalEnergies   |   2024 | net_income             |    16,031.00 |     16,031.00 |   0.00 |      3 |
| TotalEnergies   |   2024 | net_income_parent      |    15,758.00 |     15,758.00 |   0.00 |      3 |
| TotalEnergies   |   2024 | eps_basic              |         6.74 |          6.74 |   0.00 |      3 |
| TotalEnergies   |   2024 | cash                   |    25,844.00 |     25,844.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | inventories            |    18,868.00 |     18,868.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | current_assets         |    96,571.00 |     96,571.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | ppe                    |   109,095.00 |    109,095.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | noncurrent_assets      |   188,916.00 |    188,916.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | total_assets           |   285,487.00 |    285,487.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | current_liabilities    |    87,960.00 |     87,960.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | noncurrent_liabilities |    77,272.00 |     77,272.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | equity_parent          |   117,858.00 |    117,858.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | equity                 |   120,255.00 |    120,255.00 |   0.00 |      5 |
| TotalEnergies   |   2024 | CFO                    |    30,854.00 |     30,854.00 |   0.00 |      7 |
| TotalEnergies   |   2024 | d_and_a                |    13,107.00 |     13,107.00 |   0.00 |      7 |
| TotalEnergies   |   2024 | capex                  |   -14,909.00 |    -14,909.00 |   0.00 |      7 |
| TotalEnergies   |   2024 | CFI                    |   -17,332.00 |    -17,332.00 |   0.00 |      7 |
| TotalEnergies   |   2024 | dividends_paid         |    -7,717.00 |     -7,717.00 |   0.00 |      7 |
| TotalEnergies   |   2024 | CFF                    |   -14,425.00 |    -14,425.00 |   0.00 |      7 |
| Banco Santander |   2024 | total_assets           | 1,837,081.00 |  1,837,081.00 |   0.00 |    582 |
| Banco Santander |   2024 | total_liabilities      | 1,729,754.00 |  1,729,754.00 |   0.00 |    583 |
| Banco Santander |   2024 | equity                 |   107,327.00 |    107,327.00 |   0.00 |    584 |
| Banco Santander |   2024 | net_interest_income    |    46,668.00 |     46,668.00 |   0.00 |    585 |
| Banco Santander |   2024 | fee_income             |    17,602.00 |     17,602.00 |   0.00 |    585 |
| Banco Santander |   2024 | fee_expense            |    -4,592.00 |     -4,592.00 |   0.00 |    585 |
| Banco Santander |   2024 | impairment_ifrs9       |   -12,644.00 |    -12,644.00 |   0.00 |    586 |
| Banco Santander |   2024 | profit_before_tax      |    19,027.00 |     19,027.00 |   0.00 |    586 |
| Banco Santander |   2024 | income_tax             |    -5,283.00 |     -5,283.00 |   0.00 |    586 |
| Banco Santander |   2024 | net_income             |    13,744.00 |     13,744.00 |   0.00 |    586 |
| Banco Santander |   2024 | net_income_parent      |    12,574.00 |     12,574.00 |   0.00 |    586 |
| Banco Santander |   2024 | eps_basic              |         0.77 |          0.77 |   0.00 |    586 |
| Banco Santander |   2024 | CFO                    |   -24,155.00 |    -24,155.00 |   0.00 |    594 |
| Banco Santander |   2024 | CFI                    |    -3,712.00 |     -3,712.00 |   0.00 |    594 |
| Banco Santander |   2024 | CFF                    |    -5,510.00 |     -5,510.00 |   0.00 |    594 |
| Banco Santander |   2024 | dividends_paid         |    -3,017.00 |     -3,017.00 |   0.00 |    594 |
| Banco Santander |   2024 | net_change_cash        |   -28,134.00 |    -28,134.00 |   0.00 |    595 |
| ASML            |   2024 | revenue                |    28,262.90 |     28,262.90 |   0.00 |    328 |
| ASML            |   2024 | cost_of_sales          |   -13,979.10 |    -13,979.10 |   0.00 |    328 |
| ASML            |   2024 | gross_profit           |    14,283.80 |     14,283.80 |   0.00 |    328 |
| ASML            |   2024 | EBIT                   |     9,937.10 |      9,937.10 |   0.00 |    328 |
| ASML            |   2024 | finance_costs          |      -162.60 |       -162.60 |   0.00 |    328 |
| ASML            |   2024 | profit_before_tax      |     9,956.90 |      9,956.90 |   0.00 |    328 |
| ASML            |   2024 | income_tax             |    -1,817.70 |     -1,817.70 |   0.00 |    328 |
| ASML            |   2024 | net_income             |     8,349.00 |      8,349.00 |   0.00 |    328 |
| ASML            |   2024 | eps_basic              |        21.23 |         21.23 |   0.00 |    328 |
| ASML            |   2024 | cash                   |    12,735.90 |     12,735.90 |   0.00 |    330 |
| ASML            |   2024 | inventories            |    10,891.50 |     10,891.50 |   0.00 |    330 |
| ASML            |   2024 | current_assets         |    30,357.20 |     30,357.20 |   0.00 |    330 |
| ASML            |   2024 | ppe                    |     6,846.80 |      6,846.80 |   0.00 |    330 |
| ASML            |   2024 | goodwill               |     4,610.10 |      4,610.10 |   0.00 |    330 |
| ASML            |   2024 | noncurrent_assets      |    22,209.30 |     22,209.30 |   0.00 |    330 |
| ASML            |   2024 | total_assets           |    52,566.50 |     52,566.50 |   0.00 |    330 |
| ASML            |   2024 | current_liabilities    |    20,049.50 |     20,049.50 |   0.00 |    330 |
| ASML            |   2024 | noncurrent_liabilities |    10,495.10 |     10,495.10 |   0.00 |    330 |
| ASML            |   2024 | equity                 |    22,021.90 |     22,021.90 |   0.00 |    330 |
| ASML            |   2024 | CFO                    |    12,369.70 |     12,369.70 |   0.00 |    333 |
| ASML            |   2024 | d_and_a                |     1,200.10 |      1,200.10 |   0.00 |    333 |
| ASML            |   2024 | capex                  |    -2,067.20 |     -2,067.20 |   0.00 |    333 |
| ASML            |   2024 | CFI                    |    -3,731.80 |     -3,731.80 |   0.00 |    333 |
| ASML            |   2024 | dividends_paid         |    -2,452.90 |     -2,452.90 |   0.00 |    333 |
| ASML            |   2024 | CFF                    |    -2,913.10 |     -2,913.10 |   0.00 |    333 |
| ASML            |   2024 | net_change_cash        |     5,731.20 |      5,731.20 |   0.00 |    333 |
| ASML            |   2024 | taxes_paid             |    -1,098.00 |     -1,098.00 |   0.00 |    333 |
| Inditex         |   2024 | revenue                |    38,632.00 |     38,632.00 |   0.00 |     16 |
| Inditex         |   2024 | cost_of_sales          |   -16,288.00 |    -16,288.00 |   0.00 |     16 |
| Inditex         |   2024 | gross_profit           |    22,343.00 |     22,343.00 |   0.00 |     16 |
| Inditex         |   2024 | EBIT                   |     7,554.00 |      7,554.00 |   0.00 |     16 |
| Inditex         |   2024 | profit_before_tax      |     7,577.00 |      7,577.00 |   0.00 |     16 |
| Inditex         |   2024 | income_tax             |    -1,700.00 |     -1,700.00 |   0.00 |     16 |
| Inditex         |   2024 | net_income             |     5,877.00 |      5,877.00 |   0.00 |     16 |
| Inditex         |   2024 | net_income_parent      |     5,866.00 |      5,866.00 |   0.00 |     16 |
| Inditex         |   2024 | eps_basic              |         1.88 |          1.88 |   0.00 |     16 |
| Inditex         |   2024 | cash                   |     6,382.00 |      6,382.00 |   0.00 |     20 |
| Inditex         |   2024 | inventories            |     3,321.00 |      3,321.00 |   0.00 |     20 |
| Inditex         |   2024 | current_assets         |    16,356.00 |     16,356.00 |   0.00 |     20 |
| Inditex         |   2024 | ppe                    |    10,005.00 |     10,005.00 |   0.00 |     20 |
| Inditex         |   2024 | goodwill               |       196.00 |        196.00 |   0.00 |     20 |
| Inditex         |   2024 | noncurrent_assets      |    18,358.00 |     18,358.00 |   0.00 |     20 |
| Inditex         |   2024 | total_assets           |    34,714.00 |     34,714.00 |   0.00 |     20 |
| Inditex         |   2024 | current_liabilities    |    10,187.00 |     10,187.00 |   0.00 |     20 |
| Inditex         |   2024 | noncurrent_liabilities |     4,851.00 |      4,851.00 |   0.00 |     20 |
| Inditex         |   2024 | equity_parent          |    19,676.00 |     19,676.00 |   0.00 |     20 |
| Inditex         |   2024 | equity                 |    19,676.00 |     19,676.00 |   0.00 |     20 |
| Inditex         |   2024 | CFO                    |     9,288.00 |      9,288.00 |   0.00 |     22 |
| Inditex         |   2024 | d_and_a                |     3,174.00 |      3,174.00 |   0.00 |     22 |
| Inditex         |   2024 | taxes_paid             |    -1,539.00 |     -1,539.00 |   0.00 |     22 |
| Inditex         |   2024 | capex                  |    -2,207.00 |     -2,207.00 |   0.00 |     22 |
| Inditex         |   2024 | CFI                    |    -3,288.00 |     -3,288.00 |   0.00 |     22 |
| Inditex         |   2024 | dividends_paid         |    -4,797.00 |     -4,797.00 |   0.00 |     22 |
| Inditex         |   2024 | CFF                    |    -6,607.00 |     -6,607.00 |   0.00 |     22 |

</details>
<!-- tables:end -->

How the PDF check works: the numbers are taken from the published PDF of the annual report and stored in [tests/pdf_values.csv](tests/pdf_values.csv) with the page of the PDF file (the page number printed on the page can differ). Each number was read twice, once from the text of the PDF and once from the rendered page. A test compares each of them with the library. The allowed difference is 1 million, which is the unit the reports use. The comparison uses the numbers as first reported in that year's filing.

The five reports were picked because each one is a special case: LVMH uses many company-specific concepts, ASML reports to one decimal and publishes US GAAP figures next to IFRS, TotalEnergies reports in USD, Inditex closes its year on January 31, and Santander is a bank. Two notes on the documents: for TotalEnergies the PDF is the year-end financial statements release, which is marked unaudited, and for Santander the numbers come from the statutory statements in the annual report, not from the "underlying" tables in the management report.

## Limits

Please read this part before you put the numbers into a model.

- **No German companies.** filings.xbrl.org has no German reports (0 filings for SAP, Siemens, Allianz as of November 2026). That is the biggest gap.
- **No insurers.** AXA and other insurers only return raw facts. Their statements need their own schema.
- **Annual reports only.** No half-year or quarterly figures.
- **Only what the source has.** Some companies miss years: Intesa Sanpaolo has reports for 2021 and 2022 only, Prosus stops with the year ending March 2024 (shown as 2023), Saint-Gobain has no 2024 report (its 2024 numbers come from the comparative column of the 2025 report), and for Air Liquide, Danone, Enel, EssilorLuxottica and LVMH the 2025 report was not there yet in November 2026.
- **Empty cells.** Many companies do not report a line under a standard IFRS concept. total_liabilities is empty for most industrial companies because they do not tag that subtotal. cost_of_sales and gross_profit do not exist for companies that present costs by nature (Enel, Engie, Eni, Vinci, TotalEnergies). finance_costs and profit_before_tax are often replaced by company-specific lines. net_change_cash is empty when the company only tags the change before currency effects.
- **Positions that are not fully comparable.** The "Sources" sheet tells you which case you have.
  - capex is purchase of property, plant and equipment where the company tags it alone, and PP&E plus intangible assets where it only tags the sum.
  - d_and_a includes impairment losses for companies that only report the combined line (Ahold Delhaize, AB InBev, Danone, Enel, EssilorLuxottica, Hermes, Iberdrola, Saint-Gobain, TotalEnergies).
  - dividends_paid is the total paid, or the part paid to shareholders of the parent if only that is tagged.
  - current_assets and current_liabilities leave out assets and liabilities held for sale for some companies. Check 5 tells you when.
  - revenue for Sanofi is net sales without other revenues. For TotalEnergies it is sales including excise taxes.
- **Restatements change old years.** Santander's 2024 income statement differs from the 2024 annual report because the 2025 report restated it. Use `facts()` if you need the numbers as first reported.
- **Banks are thinner.** Santander does not tag loans and deposits on the face of the balance sheet, the Italian banks do not tag total equity and total liabilities. The bank mapping is checked against a PDF for Santander only.
- **Tagging errors in the source stay in.** The package reads what the company filed. Only years from 2021 on are shown, because the comparative columns of the first ESEF reports are thin and contain more mistakes.
- **The API can change.** filings.xbrl.org is free and has no service guarantee. The package only downloads on request and does not ship any report data. Downloads are cached in `~/.eurofilings/cache` and limited to one request per second.

## How it works

About 500 lines of Python in five files:

- `client.py` downloads the filing list and the xBRL-JSON of each report and keeps the numeric facts as one small csv per filing.
- `statements.py` keeps the group totals for full years, picks the newest value per concept and year, maps concepts to positions and runs the checks.
- `company.py` is the `Company` class, `export.py` writes csv and Excel, `cli.py` is the command line.
- `data/mapping.csv` says which concept feeds which position. It is one plain table with a priority column and optional rows per company.

## Contributing

The mapping is a csv file on purpose: adding a company or fixing a position is one row and needs no Python. See [CONTRIBUTING.md](CONTRIBUTING.md). The most valuable contribution is a report checked against its PDF.

## Not affiliated

This is a private open source project. It is not connected to XBRL International, ESMA, STOXX or any of the companies. The index list is only used to pick a first set of companies. The data belongs to the companies that filed it. Nothing here is investment advice, and you should check a number against the original report before you rely on it.

## License

MIT
