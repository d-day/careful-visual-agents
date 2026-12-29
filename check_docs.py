#!/usr/bin/env python3
"""Check Markdown files against the mechanical AGENTS.md / WRITING.md rules.

Usage:
    python check_docs.py [--strict] FILE.md ...

Checked:
- Prose paragraphs over 3 sentences or 50 words (LAYOUT-CAPS).
- Tables over 3 columns, headers over 2 words, or cells over 6 words (TABLES).
- Sections (## and deeper) opening without prose (WRITING.md).
- 'Plain English:' label (PLAIN-FIRST).

Any file containing `<!-- docs-lint: off -->` is skipped.
Uses only the Python standard library.
"""
import argparse
import os
import re
import sys

MAX_SENTENCES, MAX_WORDS = 3, 50
OFF = "<!-- docs-lint: off -->"
ABBREV = re.compile(r"\b(?:e\.g|i\.e|etc|vs|cf|Fig|Eq|approx|al|resp|No|Dr|Mr|Ms)\.", re.I)


def paragraphs(text):
    """Yield (first_line_no, paragraph_text) for plain prose paragraphs."""
    buf, start, fence, math = [], 0, False, False
    for i, ln in enumerate(text.splitlines() + [""], 1):
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = not fence
            buf = []
            continue
        if s.startswith("$$"):
            math = not math if s.count("$$") == 1 else math
            buf = []
            continue
        if fence or math:
            continue
        prose = (
            s
            and not re.match(r"(#|[-*+] |\d+[.)] |\||>|<|!\[|\[\^)", s)
            and not ln.startswith(("    ", "\t"))
        )
        if prose:
            if not buf:
                start = i
            buf.append(s)
        else:
            if buf:
                yield start, " ".join(buf)
            buf = []


def measure(par):
    """Return (sentences, words) for a paragraph, ignoring code, links' URLs and math."""
    t = re.sub(r"`[^`]*`", "CODE", par)
    t = re.sub(r"\$[^$]+\$", "MATH", t)
    t = re.sub(r"\]\([^)]*\)", "]", t)
    t = ABBREV.sub("ABBR", t)
    t = re.sub(r"(\d)\.(\d)", r"\1\2", t)
    words = len(t.split())
    sentences = len(re.findall(r'[.?!](?:["\')*_]*)(?=\s|$)', t)) or 1
    return sentences, words


def _cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def tables(text):
    """Yield (first_line_no, rows) for Markdown tables outside code/math."""
    buf, start, fence, math = [], 0, False, False
    for i, ln in enumerate(text.splitlines() + [""], 1):
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = not fence
            buf = []
            continue
        if s.startswith("$$"):
            math = not math if s.count("$$") == 1 else math
            buf = []
            continue
        if not fence and not math and s.startswith("|"):
            if not buf:
                start = i
            buf.append(s)
        else:
            if len(buf) >= 2:
                yield start, buf
            buf = []


def table_warnings(text):
    out = []
    for line, rows in tables(text):
        header = _cells(rows[0])
        if len(header) > 3:
            out.append((line, f"table has {len(header)} columns (cap 3); split it or use a list (TABLES)"))
        for h in header:
            if len(re.sub(r"[*`]", "", h).split()) > 2:
                out.append((line, f"table header {h!r} over 2 words (TABLES)"))
        for row in rows[2:]:
            for c in _cells(row):
                if len(c.split()) > 6:
                    out.append((line, "table cell over 6 words; put details in bullets below (TABLES)"))
                    break
    return out


def section_warnings(text):
    """Sections (## and deeper) should open with prose, not a table or list."""
    out, fence = [], False
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        if fence or not re.match(r"^#{2,6}\s", ln):
            continue
        for nxt in lines[i + 1:]:
            s = nxt.strip()
            if not s:
                continue
            if s.startswith(("#", "|", "- ", "* ", ">")) or re.match(r"^\d+[.)]\s", s):
                out.append((i + 1, "section opens without prose; say what it means first (WRITING.md)"))
            break
    return out


def check_file(path):
    """Return [(line, message)] for one Markdown file."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if OFF in text:
        return []
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        if re.match(r"\s*(?:\*\*)?plain english\s*:", ln, re.I):
            out.append((i, "uses a 'Plain English:' label; write plainly, never label it (PLAIN-FIRST)"))
    out += table_warnings(text)
    out += section_warnings(text)
    for line, par in paragraphs(text):
        s, w = measure(par)
        if s > MAX_SENTENCES or w > MAX_WORDS:
            out.append((line, f"paragraph has {s} sentences / {w} words (cap {MAX_SENTENCES} / {MAX_WORDS}) (LAYOUT-CAPS)"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    n = 0
    for f in a.files:
        if not os.path.isfile(f):
            continue
        for line, msg in check_file(f):
            n += 1
            print(f"{f}:{line}: warning: {msg}")
    print(f"docs lint: {n} warning(s) in {len(a.files)} file(s)")
    return 1 if (a.strict and n) else 0


if __name__ == "__main__":
    sys.exit(main())
