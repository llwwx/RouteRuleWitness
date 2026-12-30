"""Regression cases for priority."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import routerulewitness as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="priority"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class PriorityTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("priority.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "priority.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_priority_delta(self):
        result = check()
        self.assertEqual(result["summary"]["mismatches"], 0)
        self.assertEqual(result["summary"]["candidate_mismatches"], 1)
        self.assertEqual(result["summary"]["route_changes"], 1)
        self.assertEqual([x["route_changed"] for x in result["details"]["records"]], [True, False])

    def test_same_route_different_winner(self):
        rules = load()["rules"]
        rules[0]["route"] = "answer"
        records = load()["records"]
        records[0]["observed_route"] = "answer"
        result = check(rules=rules, records=records)
        self.assertTrue(result["ok"])
        self.assertEqual(result["summary"]["winner_changes"], 1)
        self.assertEqual(result["summary"]["route_changes"], 0)

    def test_no_hits_and_bad_baseline(self):
        result = check(rules=[], candidate_order=[])
        self.assertFalse(result["ok"])
        self.assertIsNone(result["details"]["records"][0]["candidate_rule"])
        self.assertEqual(result["summary"]["route_changes"], 0)

    def test_permutation_contract(self):
        for candidate in (None, ["r"], ["r", "r"], ["r", "missing"], ["r", []]):
            with self.assertRaisesRegex(ValueError, "candidate_order"):
                check(candidate_order=candidate)
