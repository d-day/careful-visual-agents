import os
import tempfile
import unittest

from check_docs import check_file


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


if __name__ == "__main__":
    unittest.main()
