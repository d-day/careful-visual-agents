#!/usr/bin/env python3
"""Tests for rule_tally.py: extractor, toggle, incremental scan."""
import json
import os
import tempfile
import unittest

import rule_tally


class ExtractTests(unittest.TestCase):
    def test_counts_hyphenated_labels(self):
        text = "DIAGNOSE-FIRST: named it. HONEST-TESTS and DIAGNOSE-FIRST again."
        self.assertEqual(rule_tally.extract_counts(text),
                         {"DIAGNOSE-FIRST": 2, "HONEST-TESTS": 1})

    def test_known_labels_filter_noise(self):
        text = "COST-GUARD fired; SOME-OTHER-THING is not a rule."
        self.assertEqual(rule_tally.extract_counts(text, known={"COST-GUARD"}),
                         {"COST-GUARD": 1})

    def test_no_partial_or_lowercase_matches(self):
        text = "xCOST-GUARD COST-GUARDx cost-guard COST_GUARD"
        self.assertEqual(rule_tally.extract_counts(text), {})

    def test_defined_labels_from_agents(self):
        agents = "- COST-GUARD: warn first.\n- CANARY: mark replies.\n"
        self.assertEqual(rule_tally.defined_labels(agents), {"COST-GUARD"})


class ToggleTests(unittest.TestCase):
    def test_env_off(self):
        self.assertFalse(rule_tally.is_enabled(env={"RULE_TALLY": "off"},
                                               flag="/nonexistent/flag"))
        self.assertTrue(rule_tally.is_enabled(env={}, flag="/nonexistent/flag"))

    def test_flag_file_off_and_enable(self):
        with tempfile.TemporaryDirectory() as d:
            flag = os.path.join(d, "off")
            self.assertEqual(rule_tally.main(["--flag", flag, "--disable"]), 0)
            self.assertFalse(rule_tally.is_enabled(env={}, flag=flag))
            self.assertEqual(rule_tally.main(["--flag", flag, "--enable"]), 0)
            self.assertTrue(rule_tally.is_enabled(env={}, flag=flag))

    def test_disabled_scan_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            flag = os.path.join(d, "off")
            out = os.path.join(d, "tally.jsonl")
            transcript = os.path.join(d, "t.jsonl")
            with open(transcript, "w", encoding="utf-8") as f:
                f.write("COST-GUARD\n")
            rule_tally.main(["--flag", flag, "--disable"])
            rc = rule_tally.main(["--flag", flag, "--out", out,
                                  "--state", os.path.join(d, "s.json"),
                                  "--agents", os.path.join(d, "missing.md"),
                                  transcript])
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(out))


class ScanTests(unittest.TestCase):
    def test_scan_rows_and_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write('{"model": "opus", "cwd": "/work/repo", '
                        '"text": "COST-GUARD: you named the model"}\n')
            rows, _state = rule_tally.scan([path], today="2026-12-30")
            self.assertEqual(rows, [{"rule": "COST-GUARD", "count": 1,
                                     "date": "2026-12-30", "source": path,
                                     "outcome": "cited", "model": "opus",
                                     "repo": "/work/repo"}])

    def test_incremental_no_double_count(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write("COST-GUARD\n")
            rows, state = rule_tally.scan([path])
            self.assertEqual(sum(r["count"] for r in rows), 1)
            rows, state = rule_tally.scan([path], state=state)
            self.assertEqual(rows, [])
            with open(path, "a", encoding="utf-8") as f:
                f.write("HONEST-TESTS HONEST-TESTS\n")
            rows, _state = rule_tally.scan([path], state=state)
            self.assertEqual([(r["rule"], r["count"]) for r in rows],
                             [("HONEST-TESTS", 2)])

    def test_truncated_file_rescans(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write("COST-GUARD COST-GUARD COST-GUARD\n")
            _rows, state = rule_tally.scan([path])
            with open(path, "w", encoding="utf-8") as f:
                f.write("HONEST-TESTS\n")
            rows, _state = rule_tally.scan([path], state=state)
            self.assertEqual([(r["rule"], r["count"]) for r in rows],
                             [("HONEST-TESTS", 1)])

    def test_missing_paths_skipped(self):
        rows, _state = rule_tally.scan(["/nonexistent/nowhere"])
        self.assertEqual(rows, [])

    def test_rule_log_outcome_changed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "agent-rule-log.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write("2026-12-30 pisot-search DIAGNOSE-FIRST named cause\n")
            rows = rule_tally.rule_log_rows(path, today="2026-12-30")
            self.assertEqual(rows[0]["outcome"], "changed")
            self.assertEqual(rows[0]["rule"], "DIAGNOSE-FIRST")

    def test_summary_totals(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "tally.jsonl")
            with open(out, "w", encoding="utf-8") as f:
                f.write(json.dumps({"rule": "COST-GUARD", "count": 2,
                                    "outcome": "cited"}) + "\n")
                f.write(json.dumps({"rule": "COST-GUARD", "count": 1,
                                    "outcome": "changed"}) + "\n")
            totals = rule_tally.summarize(out)
            self.assertEqual(totals[("COST-GUARD", "cited")], 2)
            self.assertEqual(totals[("COST-GUARD", "changed")], 1)


if __name__ == "__main__":
    unittest.main()
