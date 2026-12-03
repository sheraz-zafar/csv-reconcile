#!/usr/bin/env python3
"""Compare two keyed CSV exports without modifying either input."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys


def load(path, keys):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
            raise ValueError(f"{path}: expected a nonempty header with unique column names")
        missing = set(keys) - set(header)
        if missing:
            raise ValueError(f"{path}: missing key columns: {', '.join(sorted(missing))}")
        rows = {}
        for values in reader:
            if not values:
                continue
            if len(values) != len(header):
                raise ValueError(f"{path}:{reader.line_num}: expected {len(header)} fields, got {len(values)}")
            row = dict(zip(header, values))
            key = tuple(row[field] for field in keys)
            if any(not value.strip() for value in key):
                raise ValueError(f"{path}:{reader.line_num}: blank key component")
            if key in rows:
                raise ValueError(f"{path}:{reader.line_num}: duplicate key {key!r}")
            rows[key] = row
        return set(header), rows


def reconcile(before_path, after_path, keys, decimal_fields):
    before_header, before = load(before_path, keys)
    after_header, after = load(after_path, keys)
    if before_header != after_header:
        raise ValueError(
            f"column mismatch: before only {sorted(before_header - after_header)}; "
            f"after only {sorted(after_header - before_header)}"
        )
    fields = sorted(before_header - set(keys))
    invalid_fields = set(decimal_fields) - set(fields)
    if invalid_fields:
        raise ValueError(f"invalid decimal columns: {', '.join(sorted(invalid_fields))}")
    normalized = []
    for path, rows in [(before_path, before), (after_path, after)]:
        numbers = {}
        for key, row in rows.items():
            for field in decimal_fields:
                value = row[field]
                try:
                    number = Decimal(value) if value else None
                    if number is not None and not number.is_finite():
                        raise InvalidOperation
                except InvalidOperation as error:
                    raise ValueError(f"{path}: invalid decimal in {field!r} for key {key!r}: {value!r}") from error
                numbers[(key, field)] = number
        normalized.append(numbers)
    added = [after[key] for key in sorted(after.keys() - before.keys())]
    missing = [before[key] for key in sorted(before.keys() - after.keys())]
    changed = []
    for key in sorted(before.keys() & after.keys()):
        changes = {}
        for field in fields:
            old, new = before[key][field], after[key][field]
            if field in decimal_fields:
                equal = normalized[0][(key, field)] == normalized[1][(key, field)]
            else:
                equal = old == new
            if not equal:
                changes[field] = {"before": old, "after": new}
        if changes:
            changed.append({"key": dict(zip(keys, key)), "fields": changes})
    return {
        "summary": {"added": len(added), "missing": len(missing), "changed": len(changed),
                    "unchanged": len(before.keys() & after.keys()) - len(changed)},
        "added": added, "missing": missing, "changed": changed,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="baseline CSV")
    parser.add_argument("after", type=Path, help="candidate CSV")
    parser.add_argument("--key", required=True, action="append", help="key column; repeat for a composite key")
    parser.add_argument("--decimal", default=[], action="append", help="compare this column numerically; repeatable")
    parser.add_argument("--fail-on-diff", action="store_true", help="exit 1 when differences exist")
    args = parser.parse_args(argv)
    if len(args.key) != len(set(args.key)):
        parser.error("--key columns must be unique")
    try:
        result = reconcile(args.before, args.after, args.key, set(args.decimal))
    except (OSError, ValueError, csv.Error) as error:
        print(f"reconcile: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(args.fail_on_diff and any(result[k] for k in ("added", "missing", "changed")))


if __name__ == "__main__":
    sys.exit(main())
