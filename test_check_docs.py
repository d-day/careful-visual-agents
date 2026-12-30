import os
import tempfile
import unittest

from unittest import mock

import check_docs
from check_docs import check_file, repo_warnings, repo_warnings_from_texts


class CheckDocs(unittest.TestCase):
    def _check(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "doc.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            return check_file(p)

    def test_clean_doc(self):
        md = (
            "# Title\n\n"
            "Short opening sentence.\n\n"
            "## Section\n\n"
            "This section explains one thing clearly.\n\n"
            "| Name | Role |\n|---|---|\n| `a` | Runs checks |\n"
        )
        self.assertEqual(self._check(md), [])

    def test_opt_out(self):
        md = "<!-- docs-lint: off -->\n\nPlain English: ok here.\n"
        self.assertEqual(self._check(md), [])

    def test_plain_english_label(self):
        warns = self._check("Plain English: do not write this label.\n")
        self.assertTrue(any("Plain English:" in m for _, m in warns))

    def test_table_rules(self):
        md = "| A | B | C | D |\n|---|---|---|---|\n| 1 | 2 | 3 | 4 |\n"
        warns = self._check(md)
        self.assertTrue(any("4 columns" in m for _, m in warns))

        md2 = "| One two three | Role |\n|---|---|\n| a | b |\n"
        warns2 = self._check(md2)
        self.assertTrue(any("over 2 words" in m for _, m in warns2))

        md3 = "| Name | Note |\n|---|---|\n| a | one two three four five six seven |\n"
        warns3 = self._check(md3)
        self.assertTrue(any("over 6 words" in m for _, m in warns3))

    def test_section_without_prose(self):
        md = "## Empty lead\n\n- item one\n- item two\n"
        warns = self._check(md)
        self.assertTrue(any("opens without prose" in m for _, m in warns))

    def test_paragraph_caps(self):
        md = "One. Two. Three. Four.\n"
        warns = self._check(md)
        self.assertTrue(any("4 sentences" in m for _, m in warns))


AGENTS_OK = """# AGENTS.md

## Agent conduct

These rules control conduct.

- CONTEXT-COINS: Every rule costs coins.

## Model routing

These rules control routing.

Tiers:

- Wizards: up once, judgment.
- Stewards: orchestrate.
- Smiths: implement, down 1.
- Squires: mechanical, down 2.

Rules:

- ALPHA-RULE: Stewards delegate volume (x1, y2).
- BETA-RULE: Wizards advise, Stewards decide.

Long versions: `MODEL_ROUTING.md`.

- LOCAL-RULE: Not routed.
"""

ROUTING_OK = """# MODEL_ROUTING.md

## Tiers

These are the tiers.

| Tier | Job | Move |
|---|---|---|
| Wizards | Judgment | Up once |
| Stewards | Orchestrate | \u2014 |
| Smiths | Implement | Down 1 |
| Squires | Mechanical | Down 2 |

## Rules

These are the rules.

- `ALPHA-RULE`: Stewards delegate lots of it (x1, y2).\\
  More words.
- `BETA-RULE`: Wizards advise, Stewards decide; more words.
"""


class RepoChecks(unittest.TestCase):
    def run_checks(self, agents=AGENTS_OK, routing=ROUTING_OK, **extra):
        texts = {"AGENTS.md": agents, "MODEL_ROUTING.md": routing}
        texts.update(extra)
        return repo_warnings_from_texts(texts)

    def msgs(self, result, name):
        return [m for _, m in result[name]]

    def test_clean(self):
        self.assertEqual(self.run_checks(), {"AGENTS.md": [], "MODEL_ROUTING.md": []})

    def test_real_repo_is_clean(self):
        here = os.path.dirname(os.path.abspath(__file__))
        files = [os.path.join(here, n) for n in sorted(os.listdir(here)) if n.endswith(".md")]
        self.assertEqual({p: w for p, w in repo_warnings(files).items() if w}, {})

    def test_parity_missing_long_version(self):
        routing = ROUTING_OK.replace("- `BETA-RULE`: Wizards advise, Stewards decide; more words.\n", "")
        r = self.run_checks(routing=routing)
        self.assertTrue(any("BETA-RULE has no long version" in m for m in self.msgs(r, "AGENTS.md")))

    def test_parity_extra_long_version(self):
        r = self.run_checks(routing=ROUTING_OK + "- `GAMMA-RULE`: Extra.\n")
        self.assertTrue(any("GAMMA-RULE is not a rule" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_parity_duplicate_long_version(self):
        r = self.run_checks(routing=ROUTING_OK + "- `BETA-RULE`: Again.\n")
        self.assertTrue(any("defined twice" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_rules_after_pointer_need_no_long_version(self):
        r = self.run_checks()
        self.assertFalse(any("LOCAL-RULE" in m for m in self.msgs(r, "AGENTS.md")))

    def test_missing_pointer_line(self):
        r = self.run_checks(agents=AGENTS_OK.replace("Long versions: `MODEL_ROUTING.md`.\n", ""))
        self.assertTrue(any("no pointer line" in m for m in self.msgs(r, "AGENTS.md")))

    def test_short_form_fact_dropped_from_long_version(self):
        r = self.run_checks(routing=ROUTING_OK.replace("(x1, y2)", "(x1)"))
        self.assertTrue(any("'y2'" in m for m in self.msgs(r, "AGENTS.md")))

    def test_short_form_tier_phrase_dropped(self):
        r = self.run_checks(routing=ROUTING_OK.replace("Wizards advise, Stewards decide", "Wizards advise, Stewards approve"))
        self.assertTrue(any("'Stewards decide'" in m for m in self.msgs(r, "AGENTS.md")))

    def test_short_form_first_word_dropped(self):
        r = self.run_checks(routing=ROUTING_OK.replace("Stewards delegate lots", "Agents hand off lots"))
        self.assertTrue(any("'Stewards'" in m for m in self.msgs(r, "AGENTS.md")))

    def test_tier_table_missing_tier(self):
        r = self.run_checks(routing=ROUTING_OK.replace("| Squires | Mechanical | Down 2 |\n", ""))
        self.assertTrue(any("missing Squires" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_tier_table_unknown_tier(self):
        r = self.run_checks(routing=ROUTING_OK.replace("| Squires |", "| Pages |"))
        self.assertTrue(any("lists Pages" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_tier_table_absent(self):
        r = self.run_checks(routing="# MODEL_ROUTING.md\n\n- `ALPHA-RULE`: Stewards (x1, y2).\n")
        self.assertTrue(any("no tier table" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_blank_cell_must_be_dash(self):
        r = self.run_checks(routing=ROUTING_OK.replace("| \u2014 |", "|  |"))
        self.assertTrue(any("blank table cell" in m for m in self.msgs(r, "MODEL_ROUTING.md")))

    def test_orphan_labels(self):
        readme = "- `CONTEXT-COINS`: ok\n- `GHOST-RULE`: no\n- `PHANTOM`: no\nPlain GHOST-TWO text.\n"
        r = self.run_checks(**{"README.md": readme})
        msgs = self.msgs(r, "README.md")
        for name in ("GHOST-RULE", "PHANTOM", "GHOST-TWO"):
            self.assertTrue(any(m.startswith(name) for m in msgs), name)
        self.assertFalse(any(m.startswith("CONTEXT-COINS") for m in msgs))

    def test_orphan_ignores_code_blocks_and_plain_words(self):
        readme = "ISO 24495-1:2023 and UTF.\n\n```\nFAKE-LABEL\n```\n"
        self.assertEqual(self.run_checks(**{"README.md": readme})["README.md"], [])

    def test_budget_over_cap(self):
        with mock.patch.object(check_docs, "PRELOAD_TOKEN_CAP", 5):
            r = self.run_checks()
        self.assertTrue(any("over the cap of 5" in m for m in self.msgs(r, "AGENTS.md")))

    def test_budget_at_cap_passes_and_ignores_crlf(self):
        n = check_docs.est_tokens(AGENTS_OK)
        self.assertEqual(check_docs.est_tokens(AGENTS_OK.replace("\n", "\r\n")), n)
        with mock.patch.object(check_docs, "PRELOAD_TOKEN_CAP", n):
            self.assertEqual(self.run_checks()["AGENTS.md"], [])
        with mock.patch.object(check_docs, "PRELOAD_TOKEN_CAP", n - 1):
            self.assertTrue(self.run_checks()["AGENTS.md"])

    def test_opt_out_skips_repo_checks(self):
        r = self.run_checks(routing="<!-- docs-lint: off -->\n" + ROUTING_OK + "- `GAMMA-RULE`: Extra.\n")
        self.assertEqual(r["MODEL_ROUTING.md"], [])

    def test_no_agents_file_skips_repo_checks(self):
        r = repo_warnings_from_texts({"README.md": "- `GHOST-RULE`: no\n"})
        self.assertEqual(r, {"README.md": []})


if __name__ == "__main__":
    unittest.main()
