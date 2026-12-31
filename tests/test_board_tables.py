from dataclasses import asdict
from pathlib import Path
import json
import subprocess
import sys
import unittest

from tools.board_tables import applications, cells, load_snapshot, stock_from, summary, tables

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = """## 示例基地

| Board Name | Config | Available Num | Total | Notes |
| --- | --- | --- | --- | --- |
"""
LEDGER = """| SN | nickname | give | get | board | progress | notes |
| --- | --- | --- | --- | --- | --- | --- |
| 0001 | A | | 1 | Small | Done | [details](#sn0001) |
| 0003 | A | | 1 | Small | Duplicate | [details](#sn0001) |

### SN0001
"""


class LedgerTests(unittest.TestCase):
    def test_escaped_separator_keeps_all_columns(self):
        self.assertEqual(cells(r"| Model \| 2 GB | ready | note |"), ["Model | 2 GB", "ready", "note"])
        self.assertEqual(cells(r"| literal\\|more"), ["literal\\\\", "more"])
        self.assertEqual(cells("| one | |"), ["one", ""])

    def test_optional_trailing_pipe(self):
        self.assertEqual(cells("| 01 | info"), cells("| 01 | info |"))

    def test_short_or_long_row_is_an_error(self):
        for row in ["| X | Y | 1 | 1 |", "| X | Y | 1 | 2 | Z | X |"]:
            with self.assertRaisesRegex(ValueError, "expected 5 cells"):
                stock_from(TEMPLATE + row)

    def test_reject_broken_headers(self):
        with self.assertRaises(ValueError):
            list(tables("| A | B |\n| --- |\n", "sample.md"))
        with self.assertRaises(ValueError):
            stock_from(TEMPLATE.replace("Total", "Unknown"))

    def test_unknowns_do_not_increase_totals(self):
        text = TEMPLATE + "| X | Fast | - | - | |\n| Y | Small | 2 | 4 | |\n| Z | - | 0 | 0 | |\n"
        rows = stock_from(text)
        self.assertIsNone(asdict(rows[0])["available"])
        self.assertEqual(summary(rows), {"rows": 3, "docks": 1, "unknown_rows": 1,
                                         "known_available": 2, "known_total": 4})

    def test_unreasonable_values_fail(self):
        for a, t in [("4", "3"), ("-1", "2"), ("-", "3"), ("n/a", "0")]:
            with self.assertRaises(ValueError):
                stock_from(TEMPLATE + f"| X | Y | {a} | {t} | |")

    def test_non_contiguous_ids_and_shared_links(self):
        self.assertEqual(applications(LEDGER), (2, 1))

    def test_repeated_ids_and_bad_links(self):
        for ledger in (LEDGER.replace("0003", "001"),
                       LEDGER.replace("#sn0001", "#sn0999"),
                       LEDGER + "\n### SN0003\n",
                       LEDGER + "\n### SN0001\n"):
            with self.assertRaises(ValueError):
                applications(ledger)

    def test_snapshot_and_cli_agree_without_personal_fields(self):
        rows, count, notes = load_snapshot(ROOT)
        args = [sys.executable, str(ROOT / "tools" / "board_tables.py"), "--json"]
        result = json.loads(subprocess.check_output(args))
        self.assertEqual(result, {"applications": count, "notes": notes, **summary(rows)})
        query = rows[0].model.swapcase()
        result = json.loads(subprocess.check_output([*args, "--find", query]))
        self.assertIn(asdict(rows[0]), result["matches"])
        self.assertFalse(set(result["matches"][0]) - {"model", "config", "dock", "total", "available"})

    def test_empty_result_and_unknown_stock_are_distinct(self):
        self.assertEqual(summary([])["rows"], 0)
        self.assertEqual(summary(stock_from(TEMPLATE + "| X | Y | - | - | |"))["unknown_rows"], 1)
