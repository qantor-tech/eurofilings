# Contributing

The easiest way to help is to add one row to the mapping table. You do not need to touch any Python code for that.

## How the mapping works

Everything lives in one file: [src/eurofilings/data/mapping.csv](src/eurofilings/data/mapping.csv).

| column | meaning |
|---|---|
| schema | `industrial` or `bank` |
| statement | `income_statement`, `balance_sheet` or `cash_flow` |
| position | our standard name, e.g. `revenue` or `capex` |
| concept | name of the concept in the report, without prefix (e.g. `Revenue`, not `ifrs-full:Revenue`) |
| priority | 1 is tried first, then 2, then 3 |
| company | empty = rule for every company. A name from `universe.csv` = rule only for this company, and it is tried before the general rules |
| sign | `1` keeps the reported sign, `-1` flips it. Costs and cash outflows are negative in our tables |

For each position and year the library takes the first concept in the list that has a number. If none has one, the cell stays empty. Nothing is estimated or derived.

## Add or fix a position for a company

1. Look at what the company reports:

   ```python
   import eurofilings as ef
   c = ef.Company("Danone")
   f = c.main                                   # group totals, one row per number
   print(f.loc[f["year"] == 2024, ["concept", "value"]].to_string())
   ```

2. Find the concept that matches the line in the annual report (PDF). Company-specific concepts have their own prefix, e.g. `LVM:ProfitFromRecurringOperations`.
3. Add a row to `mapping.csv` with the company name in the `company` column.
4. Open the PDF, compare the number, and write the page number in your pull request.

## Add a company

Add a row to [src/eurofilings/data/universe.csv](src/eurofilings/data/universe.csv) with name, ticker, LEI, country and schema. You find the LEI with `ef.client.find_entity("name")`. Then run the steps above for every position that is empty.

## Tests

```
pip install -e ".[excel]" pytest
pytest
```

The tests run offline on small extracts of real reports in `tests/fixtures/`. If you checked a report against the PDF, add your numbers to `tests/pdf_values.csv` with the page number. These rows are the most valuable part of the test suite.

## Style

Keep it simple. Plain functions, short names that a finance student would use (`revenue`, `capex`, `period_end`), one-line docstrings, a comment where the reason is not obvious. No new dependencies without a good reason.

## Where help is needed most

- Germany: filings.xbrl.org has no German reports. A loader that reads the ESEF packages from company websites would close the biggest gap.
- Insurers (AXA and others) need their own schema.
- More companies, one row at a time.
