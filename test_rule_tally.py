#!/usr/bin/env python3
"""Tests for rule_tally.py: extractor, toggle, incremental scan, HTML page."""
import datetime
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


class AgentTextTests(unittest.TestCase):
    """Only what an agent wrote counts in Claude and Codex transcripts."""

    def scan_lines(self, records, tail=""):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(r) + "\n" for r in records) + tail)
            rows, state = rule_tally.scan([path], today="2027-01-01")
            return [(r["rule"], r["count"], r["date"]) for r in rows], state[path]

    def test_claude_counts_only_assistant_text(self):
        ts = "2026-12-30T10:00:00Z"
        rows, _ = self.scan_lines([
            {"type": "user", "timestamp": ts, "message": {
                "role": "user", "content": "- COST-GUARD: rule text"}},
            {"type": "attachment", "timestamp": ts, "text": "COST-GUARD"},
            {"type": "user", "timestamp": ts, "message": {
                "role": "user", "content": [
                    {"type": "tool_result", "content": "COST-GUARD"}]}},
            {"type": "assistant", "timestamp": ts, "message": {
                "role": "assistant", "content": [
                    {"type": "thinking", "thinking": "COST-GUARD"},
                    {"type": "tool_use", "input": {"command": "COST-GUARD"}},
                    {"type": "text", "text": "HONEST-TESTS applied"}]}}])
        self.assertEqual(rows, [("HONEST-TESTS", 1, "2026-12-30")])

    def test_codex_counts_only_assistant_text(self):
        def item(role, kind, text):
            return {"type": "response_item", "timestamp": "2026-12-29T01:00:00Z",
                    "payload": {"type": "message", "role": role,
                                "content": [{"type": kind, "text": text}]}}
        rows, _ = self.scan_lines([
            item("developer", "input_text", "- COST-GUARD: rule text"),
            item("user", "input_text", "COST-GUARD"),
            {"type": "event_msg", "payload": {"message": "HONEST-TESTS"}},
            item("assistant", "output_text", "HONEST-TESTS applied")])
        self.assertEqual(rows, [("HONEST-TESTS", 1, "2026-12-29")])

    def test_unfinished_last_line_waits_for_the_next_scan(self):
        rec = json.dumps({"type": "assistant", "message": {
            "role": "assistant", "content": "COST-GUARD"}})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(rec[:-5])
            rows, state = rule_tally.scan([path])
            self.assertEqual(rows, [])
            with open(path, "a", encoding="utf-8") as f:
                f.write(rec[-5:] + "\n")
            rows, _state = rule_tally.scan([path], state=state)
            self.assertEqual([r["count"] for r in rows], [1])

    def test_reply_copied_to_another_file_counts_once(self):
        rec = json.dumps({"type": "assistant", "timestamp": "2026-12-30T10:00:00Z",
                          "message": {"role": "assistant", "content": "COST-GUARD"}})
        with tempfile.TemporaryDirectory() as d:
            for name in ("a.jsonl", "b.jsonl"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(rec + "\n")
            rows, state = rule_tally.scan([d])
            self.assertEqual(sum(r["count"] for r in rows), 1)
            with open(os.path.join(d, "c.jsonl"), "w", encoding="utf-8") as f:
                f.write(rec + "\n")
            rows, _state = rule_tally.scan([d], state=state)
            self.assertEqual(rows, [])

    def test_rule_log_is_not_counted_twice(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "log.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write("2026-12-30 repo COST-GUARD: asked first\n")
            state = {}
            rows = rule_tally.rule_log_rows(path, today="2027-01-01", state=state)
            self.assertEqual([(r["count"], r["date"]) for r in rows],
                             [(1, "2026-12-30")])
            self.assertEqual(rule_tally.rule_log_rows(path, state=state), [])

    def test_known_labels_from_several_files(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.md"), os.path.join(d, "b.md")
            with open(a, "w", encoding="utf-8") as f:
                f.write("- COST-GUARD: x\n")
            with open(b, "w", encoding="utf-8") as f:
                f.write("- **BLOB-DIET:** y\n")
            self.assertEqual(rule_tally.load_known([a, b, d + "/none.md"]),
                             {"COST-GUARD", "BLOB-DIET"})
            self.assertIsNone(rule_tally.load_known([d + "/none.md"]))


class ChairsTests(unittest.TestCase):
    """A rule is offered for a swap only with enough data and no effect."""
    OLD = datetime.date(2026, 12, 1)
    TODAY = datetime.date(2027, 2, 1)
    ROWS = [{"rule": "GOOD-RULE", "count": 1, "outcome": "changed",
             "date": "2026-12-01"},
            {"rule": "WEAK-RULE", "count": 9, "outcome": "cited"}]

    def chairs(self, rules, sessions=300, today=TODAY, rows=ROWS):
        days = [datetime.date(2026, 12, 20)] * sessions
        return rule_tally.chairs(rules, rows, days, today)

    def test_weakest_rule_first_and_used_rule_never(self):
        weak, waiting = self.chairs({"GOOD-RULE": self.OLD, "WEAK-RULE": self.OLD,
                                     "MUTE-RULE": self.OLD})
        self.assertEqual([w[0] for w in weak], ["MUTE-RULE", "WEAK-RULE"])
        self.assertLess(weak[0][2], 0.01)
        self.assertEqual(waiting, 0)

    def test_too_few_sessions_or_days_waits(self):
        rules = {"MUTE-RULE": self.OLD}
        self.assertEqual(self.chairs(rules, sessions=299), ([], 1))
        self.assertEqual(self.chairs(rules, today=datetime.date(2026, 12, 30)),
                         ([], 1))

    def test_sessions_before_the_rule_do_not_count(self):
        self.assertEqual(self.chairs({"MUTE-RULE": datetime.date(2026, 12, 25)}),
                         ([], 1))

    def test_safety_rules_unknown_dates_and_no_log_are_not_offered(self):
        self.assertEqual(self.chairs({"NO-SECRETS": self.OLD}), ([], 0))
        self.assertEqual(self.chairs({"MUTE-RULE": None}), ([], 1))
        self.assertEqual(self.chairs({"MUTE-RULE": self.OLD}, rows=[]), ([], 1))


class HtmlTests(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 31, 2, 28,
                            tzinfo=datetime.timezone.utc)
    ROWS = [
        {"rule": "COST-GUARD", "count": 2, "date": "2026-12-30",
         "outcome": "cited"},
        {"rule": "DIAGNOSE-FIRST", "count": 5, "date": "2026-12-31",
         "outcome": "cited"},
        {"rule": "DIAGNOSE-FIRST", "count": 3, "date": "2026-12-29",
         "outcome": "changed"},
        {"rule": "COST-GUARD", "count": 1, "date": "2026-12-28",
         "outcome": "changed"},
    ]
    KNOWN = {"COST-GUARD", "DIAGNOSE-FIRST", "POCKET-CARD"}

    def test_render_sorting_totals_never_fired(self):
        page = rule_tally.render_html(self.ROWS, known=self.KNOWN,
                                      enabled=True, now=self.NOW)
        self.assertLess(page.index("DIAGNOSE-FIRST"),
                        page.index("COST-GUARD"))
        self.assertIn("3 rules · 7 cited · 4 changed · 1 never fired", page)
        self.assertIn("5 / 3", page)
        self.assertIn("2 / 1", page)
        self.assertIn("today", page)
        self.assertIn("yesterday", page)
        self.assertIn("Never fired:</strong> POCKET-CARD", page)
        self.assertIn("tally <span class=\"status\">ON</span>", page)
        self.assertIn("#5b8def", page)
        self.assertIn("#2fbf71", page)
        self.assertIn("{rule, count, date, outcome: cited|changed, "
                      "model?, repo?}", page)

    def test_render_empty_state_is_honest(self):
        page = rule_tally.render_html([], known=self.KNOWN,
                                      enabled=False, now=self.NOW)
        self.assertIn("No tally rows yet", page)
        self.assertIn("3 rules · 0 cited · 0 changed · 3 never fired", page)
        self.assertIn("tally <span class=\"status\">OFF</span>", page)

    def test_render_escapes_rule_names(self):
        rows = [{"rule": "<script>alert(1)</script>", "count": 1,
                 "date": "2026-12-31", "outcome": "cited",
                 "model": "<b>x</b>", "repo": 'a"b'}]
        page = rule_tally.render_html(rows, known=set(), now=self.NOW)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_html_flag_regenerates_without_scanning(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "tally.jsonl")
            page_path = os.path.join(d, "page.html")
            agents = os.path.join(d, "AGENTS.md")
            with open(out, "w", encoding="utf-8") as f:
                for row in self.ROWS:
                    f.write(json.dumps(row) + "\n")
            with open(agents, "w", encoding="utf-8") as f:
                f.write("- COST-GUARD: x.\n- DIAGNOSE-FIRST: y.\n"
                        "- POCKET-CARD: z.\n")
            rc = rule_tally.main(["--out", out, "--agents", agents,
                                  "--flag", os.path.join(d, "off"),
                                  "--html", page_path])
            self.assertEqual(rc, 0)
            with open(page_path, encoding="utf-8") as f:
                self.assertIn("POCKET-CARD", f.read())

    def test_scan_regenerates_page(self):
        with tempfile.TemporaryDirectory() as d:
            transcript = os.path.join(d, "t.jsonl")
            page_path = os.path.join(d, "page.html")
            with open(transcript, "w", encoding="utf-8") as f:
                f.write("COST-GUARD\n")
            rc = rule_tally.main([
                "--flag", os.path.join(d, "off"),
                "--out", os.path.join(d, "tally.jsonl"),
                "--state", os.path.join(d, "s.json"),
                "--agents", os.path.join(d, "missing.md"),
                "--html-out", page_path, transcript])
            self.assertEqual(rc, 0)
            with open(page_path, encoding="utf-8") as f:
                self.assertIn("COST-GUARD", f.read())

    def test_disabled_scan_does_not_write_page(self):
        with tempfile.TemporaryDirectory() as d:
            flag = os.path.join(d, "off")
            page_path = os.path.join(d, "page.html")
            transcript = os.path.join(d, "t.jsonl")
            with open(transcript, "w", encoding="utf-8") as f:
                f.write("COST-GUARD\n")
            rule_tally.main(["--flag", flag, "--disable"])
            rc = rule_tally.main([
                "--flag", flag,
                "--out", os.path.join(d, "tally.jsonl"),
                "--state", os.path.join(d, "s.json"),
                "--agents", os.path.join(d, "missing.md"),
                "--html-out", page_path, transcript])
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(page_path))


if __name__ == "__main__":
    unittest.main()
