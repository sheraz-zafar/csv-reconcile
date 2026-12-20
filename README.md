# CSV Reconcile

Compare two CSV exports by a stable business key instead of by row position. Useful after an inventory migration, scheduled import, or data handoff when you need a reproducible answer to one question: **what actually changed?**

## Quickstart

Requires Python 3.9+. No installation or external dependencies.

```sh
python3 reconcile.py before.csv after.csv --key warehouse --key sku --decimal price
```

The included synthetic warehouse exports produce one added row, one missing row, one change (the count for `north/A12`), and two unchanged rows. Decimal comparison treats `12.50` and `12.5` as equal. Without `--decimal`, non-key values are compared as exact strings.

## Put it in a data check

```sh
python3 reconcile.py baseline.csv export.csv --key external_id --fail-on-diff > report.json
```

- **Added**: full rows in the candidate only. **Missing**: full rows in the baseline only.
- **Changed**: the key and the before/after strings for each changed field.
- **Exit codes**: 0 for a successful report, 1 for differences with `--fail-on-diff`, and 2 for invalid arguments or input. Errors go to stderr.
- Both files must have the same unique column names, in any order. Rows may appear in any order. Duplicate keys, blank key components, and rows with the wrong number of fields fail rather than being silently reconciled.
- Repeat `--key` for composite keys and `--decimal` for more numeric columns. Empty numeric fields compare equal to other empty fields, never to zero. Non-finite values are rejected.

Inputs are UTF-8 CSVs (optional BOM). Both files are loaded into memory. The tool runs locally and does not modify either export. The JSON report contains raw data, so handle it as carefully as the source exports.

## Tests and contributions

Run `python3 -m unittest -v`. Bug reports and patches are welcome. Include a minimal synthetic CSV example instead of real customer or operational data.

MIT licensed.

## Optional PHP import preflight

[Check one incoming export before comparing](php-preflight/) without printing any CSV values.
