#!/usr/bin/env python3
"""Check Markdown files against the mechanical AGENTS.md / WRITING.md rules.

Usage:
    python check_docs.py [--strict] FILE.md ...

Checked:
- Prose paragraphs over 3 sentences or 50 words (LAYOUT-CAPS).
- Tables over 3 columns, headers over 2 words, or cells over 6 words (TABLES).
- Sections (## and deeper) opening without prose (WRITING.md).
- 'Plain English:' label (PLAIN-FIRST).

Checked across files (run when AGENTS.md and MODEL_ROUTING.md are both given):
- Label parity: the rules in the AGENTS.md "Model routing" section above its
  pointer line to MODEL_ROUTING.md match the rules defined in MODEL_ROUTING.md.
- Short form kept: each short rule's checkable facts (parenthetical items,
  tier-name phrases, digits, first word) appear in its long version.
- Tier table: MODEL_ROUTING.md lists every tier from AGENTS.md; no blank cells.
- No orphan labels: every CAPS-LABEL named in any .md is defined in AGENTS.md.
- Preload budget: AGENTS.md is at most PRELOAD_TOKEN_CAP tokens (characters / 4).

Any file containing `<!-- docs-lint: off -->` is skipped.
Uses only the Python standard library.
"""
import argparse
import os
import re
import sys

MAX_SENTENCES, MAX_WORDS = 3, 50
# AGENTS.md is loaded in every session, so it has a size cap (CONTEXT-COINS).
# Estimated tokens are characters / 4. Raise the cap only on purpose, and say
# why in the pull request.
PRELOAD_TOKEN_CAP = 1951
AGENTS, ROUTING = "AGENTS.md", "MODEL_ROUTING.md"
LABEL = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*"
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


def est_tokens(text):
    """Estimate tokens as characters / 4, rounded up, with LF line endings."""
    return -(-len(text.replace("\r\n", "\n")) // 4)


def budget_warnings(agents, cap=None):
    cap = PRELOAD_TOKEN_CAP if cap is None else cap
    n = est_tokens(agents)
    if n <= cap:
        return []
    return [(1, f"preload is about {n} tokens (characters / 4), over the cap of {cap}; "
                f"cut words or move detail to an on-demand file (CONTEXT-COINS)")]


def section(text, title):
    """Return (heading_line_no, [(line_no, line)]) for '## title', or (None, [])."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == f"## {title}":
            body = []
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("## "):
                    break
                body.append((j + 1, lines[j]))
            return i + 1, body
    return None, []


def short_rules(body):
    """Rules written '- LABEL: text' in a section body -> [(line_no, label, text)]."""
    out = []
    for n, ln in body:
        m = re.match(rf"^- ({LABEL}): (.+)$", ln)
        if m:
            out.append((n, m.group(1), m.group(2).strip()))
    return out


def long_rules(text):
    """Rules written '- `LABEL`: text' with indented continuation lines."""
    out, cur = [], None
    for n, ln in enumerate(text.splitlines(), 1):
        m = re.match(rf"^- `?({LABEL})`?(?::| \u2014) (.*)$", ln)
        if m:
            cur = [n, m.group(1), [m.group(2)]]
            out.append(cur)
        elif cur and ln.startswith("  ") and ln.strip():
            cur[2].append(ln.strip())
        else:
            cur = None
    return [(n, lab, " ".join(re.sub(r"\\$", "", p.strip()) for p in parts).strip())
            for n, lab, parts in out]


def tier_names(body):
    """Tier names from the '- Name: ...' bullets under 'Tiers:' in a section body."""
    names, on = [], False
    for _, ln in body:
        if ln.strip() == "Tiers:":
            on = True
        elif on and re.match(r"^- [A-Z][a-z]+:", ln):
            names.append(ln[2:].split(":")[0])
        elif on and ln.strip():
            break
    return names


def _flat(s):
    return " ".join(s.lower().split())


def anchors(short):
    """Facts in a short rule that its long version must keep.

    Parenthetical items, tier-name phrases (a capital word after the first
    word, with the word that follows it), tokens with digits, and the first word.
    """
    items = [p.strip() for par in re.findall(r"\(([^)]*)\)", short)
             for p in par.split(",") if p.strip()]
    words = [w.strip(",;:.") for w in re.sub(r"\([^)]*\)", " ", short).split()]
    words = [w for w in words if w]
    if words:
        items.append(words[0])
    for i, w in enumerate(words[1:], 1):
        if w[0].isupper():
            nxt = words[i + 1] if i + 1 < len(words) else ""
            items.append((w + " " + nxt).strip())
        elif any(c.isdigit() for c in w):
            items.append(w)
    return items


def parity_warnings(agents, routing):
    """Label parity and short-form-kept checks. Returns {file: [(line, msg)]}."""
    out = {AGENTS: [], ROUTING: []}
    head, body = section(agents, "Model routing")
    if head is None:
        out[AGENTS].append((1, "no '## Model routing' section"))
        return out
    ptr = next((n for n, ln in body if ROUTING in ln), None)
    if ptr is None:
        out[AGENTS].append((head, f"Model routing has no pointer line naming {ROUTING}"))
    routed = [r for r in short_rules(body) if ptr is not None and r[0] < ptr]
    longs = long_rules(routing)
    long_by = {}
    for n, lab, txt in longs:
        if lab in long_by:
            out[ROUTING].append((n, f"{lab} is defined twice"))
        long_by.setdefault(lab, txt)
    routed_labels = {lab for _, lab, _ in routed}
    for n, lab, short in routed:
        if lab not in long_by:
            out[AGENTS].append((n, f"{lab} has no long version in {ROUTING}"))
            continue
        flat = _flat(long_by[lab])
        for a in anchors(short):
            if _flat(a) not in flat:
                out[AGENTS].append((n, f"{lab}: {a!r} from the short form is missing in {ROUTING}"))
    for n, lab, _ in longs:
        if lab not in routed_labels:
            out[ROUTING].append((n, f"{lab} is not a rule above the {ROUTING} pointer in AGENTS.md"))
    return out


def tier_warnings(agents, routing):
    """The tier table lists every tier; no table in ROUTING has a blank cell."""
    out = {AGENTS: [], ROUTING: []}
    head, body = section(agents, "Model routing")
    tiers = tier_names(body)
    if not tiers:
        out[AGENTS].append((head or 1, "no tier list under 'Tiers:' in Model routing"))
    found = False
    for start, rows in tables(routing):
        for k, row in enumerate(rows[2:], 2):
            if any(not c for c in _cells(row)):
                out[ROUTING].append((start + k, "blank table cell; write \u2014 when there is nothing to say"))
        if re.sub(r"[*`]", "", _cells(rows[0])[0]).strip().lower() == "tier":
            found = True
            names = [re.sub(r"[*`]", "", _cells(r)[0]).strip() for r in rows[2:]]
            for tier in tiers:
                if tier not in names:
                    out[ROUTING].append((start, f"tier table is missing {tier}"))
            for nm in names:
                if tiers and nm not in tiers:
                    out[ROUTING].append((start, f"tier table lists {nm}, which AGENTS.md does not define"))
    if not found:
        out[ROUTING].append((1, "no tier table (first column headed Tier)"))
    return out


def orphan_warnings(defined, text):
    """CAPS-LABELs named in text (hyphenated, or alone in backticks) but not in defined."""
    out, fence = [], False
    for n, ln in enumerate(text.splitlines(), 1):
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        refs = re.findall(r"(?<![A-Za-z0-9_-])([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)(?![A-Za-z0-9_-])", ln)
        refs += re.findall(rf"`({LABEL})`", ln)
        for r in dict.fromkeys(refs):
            if r not in defined:
                out.append((n, f"{r} is not defined in {AGENTS} (orphan label)"))
    return out


def repo_warnings_from_texts(texts):
    """Cross-file checks. texts: {path: text}. Returns {path: [(line, msg)]}."""
    out = {p: [] for p in texts}
    by_name = {os.path.basename(p): p for p in texts}
    texts = {p: t for p, t in texts.items() if OFF not in t}
    a, r = by_name.get(AGENTS), by_name.get(ROUTING)
    if a in texts:
        out[a] += budget_warnings(texts[a])
        defined = {m.group(1) for ln in texts[a].splitlines()
                   for m in [re.match(rf"^- ({LABEL}):", ln)] if m}
        for p, t in texts.items():
            out[p] += orphan_warnings(defined, t)
        if r in texts:
            for fn in (parity_warnings, tier_warnings):
                for name, ws in fn(texts[a], texts[r]).items():
                    out[by_name[name]] += ws
    return out


def repo_warnings(paths):
    texts = {}
    for p in paths:
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                texts[p] = f.read()
    return repo_warnings_from_texts(texts)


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
    for f, warns in repo_warnings(a.files).items():
        for line, msg in sorted(warns):
            n += 1
            print(f"{f}:{line}: warning: {msg}")
    print(f"docs lint: {n} warning(s) in {len(a.files)} file(s)")
    return 1 if (a.strict and n) else 0


if __name__ == "__main__":
    sys.exit(main())
