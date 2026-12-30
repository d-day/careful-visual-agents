#!/usr/bin/env python3
"""Count CAPS-LABEL rule citations in agent transcripts, offline.

Usage:
    python rule_tally.py [PATH ...] [--out FILE] [--state FILE]
    python rule_tally.py --summary [--out FILE]
    python rule_tally.py --enable | --disable | --status

No agent cooperation and no per-harness hooks: this script greps transcript
files that harnesses already write, so it costs no agent context. It stores
counts and metadata only, never transcript text.

Toggle (quick on/off, checked before any scanning):
    python rule_tally.py --disable   # creates the flag file; scans exit 0
    python rule_tally.py --enable    # removes the flag file
    RULE_TALLY=off python rule_tally.py   # one-run off, flag untouched

Each scan is incremental: a state file remembers how many bytes of each
transcript were already counted, so re-running never double-counts.
See docs/RULE_TALLY.md for what the numbers can and cannot say.
Uses only the Python standard library.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

LABEL = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+"
LABEL_RE = re.compile(rf"(?<![A-Za-z0-9_-])({LABEL})(?![A-Za-z0-9_-])")
DEFINED_RE = re.compile(rf"^- ({LABEL}):", re.M)
OFF_VALUES = {"off", "0", "false", "no"}
DEFAULT_FLAG = os.path.expanduser("~/.rule-tally-off")
DEFAULT_OUT = os.path.expanduser("~/rule-tally.jsonl")
DEFAULT_STATE = os.path.expanduser("~/.rule-tally-state.json")
# Transcript locations harnesses already write. Override with PATH arguments
# or RULE_TALLY_PATHS (os.pathsep-separated). Missing paths are skipped.
DEFAULT_PATHS = [
    os.path.expanduser("~/.claude/projects"),
    os.path.expanduser("~/.codex/sessions"),
]
TEXT_SUFFIXES = (".jsonl", ".json", ".md", ".txt", ".log")


def is_enabled(env=None, flag=DEFAULT_FLAG):
    """Enabled unless RULE_TALLY says off or the flag file exists."""
    env = os.environ if env is None else env
    if env.get("RULE_TALLY", "").strip().lower() in OFF_VALUES:
        return False
    return not os.path.exists(flag)


def defined_labels(agents_text):
    """Rule labels defined as '- LABEL:' bullets in AGENTS.md text."""
    return set(DEFINED_RE.findall(agents_text))


def extract_counts(text, known=None):
    """Count CAPS-LABEL mentions in text.

    With `known` (labels defined in AGENTS.md), only those count, so
    unrelated hyphenated capitals in transcripts stay out of the tally.
    """
    counts = collections.Counter(LABEL_RE.findall(text))
    if known is not None:
        counts = collections.Counter({k: v for k, v in counts.items() if k in known})
    return counts


def line_metadata(line):
    """Best-effort model/repo from one transcript line; {} when unknown."""
    meta = {}
    for key, field in (("model", "model"), ("cwd", "repo"), ("project", "repo")):
        m = re.search(rf'"{key}"\s*:\s*"([^"]+)"', line)
        if m and field not in meta:
            meta[field] = m.group(1)
    return meta


def iter_transcripts(paths):
    """Yield transcript files under paths (files pass through as-is)."""
    for path in paths:
        path = os.path.expanduser(path)
        if os.path.isfile(path):
            yield path
        elif os.path.isdir(path):
            for root, _dirs, files in os.walk(path):
                for name in sorted(files):
                    if name.lower().endswith(TEXT_SUFFIXES):
                        yield os.path.join(root, name)


def load_state(state_path):
    try:
        with open(state_path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def scan(paths, known=None, state=None, today=None):
    """Scan new bytes of each transcript. Returns (rows, new_state).

    One row per (file, rule): rule, count, date, source, outcome, plus
    model/repo when a counted line names them. Outcome is "cited":
    a transcript mention, not proof the rule changed a decision.
    """
    state = dict(state or {})
    today = today or datetime.date.today().isoformat()
    rows = []
    for path in iter_transcripts(paths):
        try:
            size = os.path.getsize(path)
            offset = state.get(path, 0)
            if offset > size:  # truncated or rotated: start over
                offset = 0
            if offset == size:
                continue
            with open(path, "rb") as f:
                f.seek(offset)
                chunk = f.read()
        except OSError:
            continue
        state[path] = size
        text = chunk.decode("utf-8", errors="replace")
        counts = extract_counts(text, known)
        if not counts:
            continue
        meta = {}
        for line in text.splitlines():
            if LABEL_RE.search(line):
                meta.update({k: v for k, v in line_metadata(line).items()
                             if k not in meta})
            if len(meta) == 2:
                break
        for rule in sorted(counts):
            row = {"rule": rule, "count": counts[rule], "date": today,
                   "source": path, "outcome": "cited"}
            row.update(meta)
            rows.append(row)
    return rows, state


def rule_log_rows(path, known=None, today=None):
    """Rows from the RULE-LOG file (~/agent-rule-log.md by convention).

    Those lines are agent-written when a rule changed what it did, so
    their outcome is "changed", a stronger signal than "cited".
    """
    today = today or datetime.date.today().isoformat()
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    return [{"rule": rule, "count": n, "date": today,
             "source": os.path.expanduser(path), "outcome": "changed"}
            for rule, n in sorted(extract_counts(text, known).items())]


def summarize(out_path):
    """Totals by (rule, outcome) from the tally file."""
    totals = collections.Counter()
    try:
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                totals[(row.get("rule", "?"), row.get("outcome", "?"))] += row.get("count", 0)
    except OSError:
        return totals
    return totals


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", help="transcript files or folders")
    ap.add_argument("--out", default=DEFAULT_OUT, help="tally JSONL file")
    ap.add_argument("--state", default=DEFAULT_STATE, help="scan state file")
    ap.add_argument("--flag", default=DEFAULT_FLAG, help="off-flag file")
    ap.add_argument("--agents", default="AGENTS.md",
                    help="count only labels defined in this file, if present")
    ap.add_argument("--rule-log", default=None,
                    help="also ingest this RULE-LOG file as outcome=changed")
    ap.add_argument("--summary", action="store_true", help="print totals, scan nothing")
    ap.add_argument("--enable", action="store_true", help="turn the tally on")
    ap.add_argument("--disable", action="store_true", help="turn the tally off")
    ap.add_argument("--status", action="store_true", help="print on or off")
    a = ap.parse_args(argv)

    if a.disable:
        with open(a.flag, "w", encoding="utf-8") as f:
            f.write("rule tally off; delete this file or run --enable\n")
        print("rule tally: off")
        return 0
    if a.enable:
        try:
            os.remove(a.flag)
        except OSError:
            pass
        print("rule tally: on")
        return 0
    if a.status:
        print("rule tally:", "on" if is_enabled(flag=a.flag) else "off")
        return 0
    if a.summary:
        totals = summarize(a.out)
        for (rule, outcome), n in sorted(totals.items()):
            print(f"{rule} {outcome} {n}")
        if not totals:
            print("rule tally: no rows yet")
        return 0
    if not is_enabled(flag=a.flag):
        print("rule tally: off (run --enable to turn on)")
        return 0

    known = None
    try:
        with open(a.agents, encoding="utf-8") as f:
            known = defined_labels(f.read()) or None
    except OSError:
        pass
    paths = a.paths or os.environ.get("RULE_TALLY_PATHS", "").split(os.pathsep)
    paths = [p for p in paths if p] or DEFAULT_PATHS
    rows, state = scan(paths, known=known, state=load_state(a.state))
    if a.rule_log:
        rows += rule_log_rows(a.rule_log, known=known)
    if rows:
        with open(a.out, "a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, sort_keys=True) + "\n")
    with open(a.state, "w", encoding="utf-8") as f:
        json.dump(state, f, sort_keys=True)
    print(f"rule tally: {sum(r['count'] for r in rows)} citation(s) "
          f"in {len(rows)} row(s) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
