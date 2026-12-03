import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "reconcile.py"), *args],
                          capture_output=True, text=True, cwd=ROOT)


class ReconcileTest(unittest.TestCase):
    def test_documented_example(self):
        result = cli("before.csv", "after.csv", "--key", "warehouse", "--key", "sku", "--decimal", "price")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"], {"added": 1, "missing": 1, "changed": 1, "unchanged": 2})
        self.assertEqual(report["changed"], [{"key": {"warehouse": "north", "sku": "A12"},
                                              "fields": {"count": {"before": "5", "after": "6"}}}])
        self.assertEqual(report["added"][0]["sku"], "D99")
        self.assertEqual(report["missing"][0]["sku"], "B01")

    def test_fail_on_diff_and_exact_comparison(self):
        result = cli("before.csv", "after.csv", "--key", "warehouse", "--key", "sku", "--fail-on-diff")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["changed"], 3)

    def test_equal_is_success(self):
        result = cli("before.csv", "before.csv", "--key", "warehouse", "--key", "sku", "--fail-on-diff")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["unchanged"], 4)

    def test_bad_inputs_fail_without_partial_report(self):
        cases = [
            ("id,value\n1,a\n1,b\n", "duplicate key", []),
            ("id,value\n ,b\n", "blank key", []),
            ("id,value\n1\n", "expected 2 fields", []),
            ("id,value\n1,\"unterminated\n", "unexpected end of data", []),
            ("id,value,value\n1,a,b\n", "unique column names", []),
            ("id,other\n1,a\n", "column mismatch", []),
            ("id,value\n1,NaN\n", "invalid decimal", ["--decimal", "value"]),
        ]
        with TemporaryDirectory() as temp:
            before, after = Path(temp) / "before.csv", Path(temp) / "after.csv"
            before.write_text("id,value\n1,3\n", encoding="utf-8-sig")
            for content, message, flags in cases:
                with self.subTest(message=message):
                    after.write_text(content, encoding="utf-8")
                    result = cli(str(before), str(after), "--key", "id", *flags)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
