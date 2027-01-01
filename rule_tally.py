#!/usr/bin/env python3
"""Count CAPS-LABEL rule citations in agent transcripts, offline.

Usage:
    python rule_tally.py [PATH ...] [--out FILE] [--state FILE]
    python rule_tally.py --summary [--out FILE]
    python rule_tally.py --html [PAGE] [--out FILE]
    python rule_tally.py --enable | --disable | --status

Every successful scan also regenerates a self-contained HTML page
(default ~/rule-tally.html; --html-out PAGE to move it). --html
regenerates the page from the existing tally file without scanning.

No agent cooperation and no per-harness hooks: this script reads transcript
files that harnesses already write, so it costs no agent context. In Claude
and Codex transcripts it counts only text the agent wrote, not rule text a
session loaded. It stores counts and metadata only, never transcript text.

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
import hashlib
import html
import json
import os
import re
import subprocess
import sys

LABEL = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+"
LABEL_RE = re.compile(rf"(?<![A-Za-z0-9_-])({LABEL})(?![A-Za-z0-9_-])")
DEFINED_RE = re.compile(rf"^- (?:\*\*)?({LABEL}):", re.M)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
OFF_VALUES = {"off", "0", "false", "no"}
DEFAULT_FLAG = os.path.expanduser("~/.rule-tally-off")
DEFAULT_OUT = os.path.expanduser("~/rule-tally.jsonl")
DEFAULT_HTML = os.path.expanduser("~/rule-tally.html")
DEFAULT_STATE = os.path.expanduser("~/.rule-tally-state.json")
# Transcript locations harnesses already write. Override with PATH arguments
# or RULE_TALLY_PATHS (os.pathsep-separated). Missing paths are skipped.
DEFAULT_PATHS = [
    os.path.expanduser("~/.claude/projects"),
    os.path.expanduser("~/.codex/sessions"),
]
MIN_SESSIONS = 300  # no effect in 300 sessions: under 1% at 95% confidence
MIN_DAYS = 30
# Safety rules matter when they fire rarely, so --chairs never offers them.
PROTECTED = {"APPROVAL-GATE", "CARDS-IN-HAND", "SUBAGENTS-PLAN-ONLY",
             "NO-SECRETS", "UNTRUSTED-CONTENT", "HONEST-TESTS",
             "BIG-RED-BUTTON"}
SEEN = "#seen"  # state key: replies already counted, as short hashes
TEXT_SUFFIXES = (".jsonl", ".json", ".md", ".txt", ".log")


def is_enabled(env=None, flag=DEFAULT_FLAG):
    """Enabled unless RULE_TALLY says off or the flag file exists."""
    env = os.environ if env is None else env
    if env.get("RULE_TALLY", "").strip().lower() in OFF_VALUES:
        return False
    return not os.path.exists(flag)


def defined_labels(agents_text):
    """Rule labels defined as '- LABEL:' or '- **LABEL:**' bullets."""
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


def written_text(line):
    """Return (text, time) for what an agent wrote in one transcript line.

    Claude and Codex transcripts also hold loaded rules, prompts and tool
    output; those give "". A line in any other format counts as it is.
    Time is the message's own timestamp, or None.
    """
    if not line.lstrip().startswith("{"):
        return line, None
    try:
        rec = json.loads(line)
    except ValueError:
        return "", None
    if "type" not in rec:
        return line, None
    time = str(rec.get("timestamp") or "")
    time = time if DATE_RE.match(time) else None
    msg = rec.get("message") if rec["type"] == "assistant" else rec.get("payload")
    if (not isinstance(msg, dict) or msg.get("role") != "assistant"
            or rec["type"] not in ("assistant", "response_item")):
        return "", time
    content = msg.get("content")
    if isinstance(content, str):
        return content, time
    return "\n".join(b.get("text") or "" for b in content or []
                     if isinstance(b, dict)
                     and b.get("type") in ("text", "output_text")), time


def new_lines(path, state):
    """Yield lines added since the last scan, and move the saved position.

    An unfinished last line of a .jsonl file is left for the next scan.
    """
    size = os.path.getsize(path)
    offset = state.get(path, 0)
    if offset > size:  # truncated or rotated: start over
        offset = 0
    if offset < size:
        with open(path, "rb") as f:
            f.seek(offset)
            for raw in f:
                if path.lower().endswith(".jsonl") and not raw.endswith(b"\n"):
                    break
                offset += len(raw)
                yield raw.decode("utf-8", errors="replace")
    state[path] = offset


def scan(paths, known=None, state=None, today=None):
    """Scan new lines of each transcript. Returns (rows, new_state).

    One row per (file, rule, date): rule, count, date, source, outcome, plus
    model/repo when a counted line names them. Outcome is "cited":
    an agent's mention, not proof the rule changed a decision.

    Resuming or branching a session copies its old replies into a new file,
    so each timed reply counts once, in the first file that holds it.
    """
    state = dict(state or {})
    seen = set(state.get(SEEN, ()))
    today = today or datetime.date.today().isoformat()
    rows = []
    for path in iter_transcripts(paths):
        counts, meta = collections.Counter(), {}
        try:
            for line in new_lines(path, state):
                if line.startswith('{"') and '"assistant"' not in line \
                        and '"type"' in line:
                    continue  # quick skip: no agent wrote this line
                if not LABEL_RE.search(line):
                    continue
                text, time = written_text(line)
                found = extract_counts(text, known)
                if not found:
                    continue
                if time:
                    key = hashlib.sha256((time + text).encode()).hexdigest()[:16]
                    if key in seen:
                        continue
                    seen.add(key)
                date = time[:10] if time else None
                for rule, n in found.items():
                    counts[(rule, date or today)] += n
                for k, v in line_metadata(line).items():
                    meta.setdefault(k, v)
        except OSError:
            continue
        for (rule, date), n in sorted(counts.items()):
            rows.append({"rule": rule, "count": n, "date": date,
                         "source": path, "outcome": "cited", **meta})
    if seen:
        state[SEEN] = sorted(seen)
    return rows, state


def rule_log_rows(path, known=None, today=None, state=None):
    """Rows for new lines of the RULE-LOG file (~/agent-rule-log.md).

    Those lines are agent-written when a rule changed what it did, so
    their outcome is "changed", a stronger signal than "cited". `state` is
    updated in place, so a later run does not count the same lines again.
    """
    today = today or datetime.date.today().isoformat()
    path = os.path.expanduser(path)
    counts = collections.Counter()
    try:
        for line in new_lines(path, {} if state is None else state):
            m = DATE_RE.search(line[:20])
            for rule, n in extract_counts(line, known).items():
                counts[(rule, m.group() if m else today)] += n
    except OSError:
        return []
    return [{"rule": rule, "count": n, "date": date,
             "source": path, "outcome": "changed"}
            for (rule, date), n in sorted(counts.items())]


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


def load_rows(out_path):
    """All tally rows from the JSONL file; [] when missing or unreadable."""
    rows = []
    try:
        with open(os.path.expanduser(out_path), encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and row.get("rule"):
                    rows.append(row)
    except OSError:
        pass
    return rows


def load_known(agents_paths):
    """Labels defined in the given rule files, or None when there are none."""
    known = set()
    for path in agents_paths:
        try:
            with open(os.path.expanduser(path), encoding="utf-8") as f:
                known |= defined_labels(f.read())
        except OSError:
            continue
    return known or None


def session_days(paths):
    """Last-written day of each session transcript, subagents left out."""
    days = []
    for path in iter_transcripts(paths):
        if path.lower().endswith(".jsonl") and "subagents" not in path:
            try:
                days.append(datetime.date.fromtimestamp(os.path.getmtime(path)))
            except OSError:
                continue
    return days


def rule_added(rule, agents_path):
    """Day the rule's label first appeared in its file's Git history, or None."""
    folder, name = os.path.split(os.path.abspath(os.path.expanduser(agents_path)))
    try:
        r = subprocess.run(["git", "-C", folder, "log", "--reverse",
                            "--format=%cs", f"-S{rule}:", "--", name],
                           capture_output=True, text=True, timeout=30,
                           stdin=subprocess.DEVNULL)
        return datetime.date.fromisoformat(r.stdout.split()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def chairs(rules, rows, days, today):
    """Rules with enough sessions and no logged effect, weakest first.

    `rules` maps each label to the day it was added. Returns (weak, waiting):
    weak holds (rule, sessions, limit, cited), and waiting counts the rules
    that lack data. By the exact form of the "rule of three", no effect in n
    sessions means, with 95% confidence, an effect in under `limit` of them.
    Sessions in one week resemble each other, so a rule also needs MIN_DAYS.
    """
    changed, cited = set(), collections.Counter()
    log_days = []
    for row in rows:
        if row.get("outcome") == "changed":
            changed.add(row["rule"])
            log_days.append(str(row.get("date") or "")[:10])
        else:
            cited[row["rule"]] += row.get("count", 0)
    log_days = [d for d in log_days if DATE_RE.fullmatch(d)]
    if not log_days:
        return [], len(rules)
    log_start = datetime.date.fromisoformat(min(log_days))
    weak, waiting = [], 0
    for rule, added in rules.items():
        if rule in changed or rule in PROTECTED:
            continue
        start = max(added, log_start) if added else None
        n = sum(d > start for d in days) if start else 0
        if n < MIN_SESSIONS or (today - start).days < MIN_DAYS:
            waiting += 1
            continue
        weak.append((rule, n, 1 - 0.05 ** (1 / n), cited[rule]))
    return sorted(weak, key=lambda w: (w[3] / w[1], w[0])), waiting


def _last_fired(date_text, today):
    """Relative label for an ISO scan date: today, yesterday, Nd ago, date."""
    try:
        day = datetime.date.fromisoformat(str(date_text)[:10])
    except ValueError:
        return str(date_text or "")
    delta = (today - day).days
    if delta <= 0:
        return "today"
    if delta == 1:
        return "yesterday"
    if delta < 30:
        return f"{delta}d ago"
    return day.isoformat()


def render_html(rows, known=None, enabled=True, now=None):
    """Self-contained tally page: cited vs changed bars per rule.

    Real data only: rows come from the tally JSONL, zero-count rules are
    labels defined in AGENTS.md minus rules seen. An empty tally renders
    an honest empty state, never illustrative numbers.
    """
    now = now or datetime.datetime.now().astimezone()
    per_rule = {}
    for row in rows:
        entry = per_rule.setdefault(
            str(row["rule"]), {"cited": 0, "changed": 0, "last": ""})
        outcome = row.get("outcome")
        if outcome in ("cited", "changed"):
            try:
                entry[outcome] += int(row.get("count", 0))
            except (TypeError, ValueError):
                pass
        date = str(row.get("date", ""))
        if date > entry["last"]:
            entry["last"] = date
    seen = set(per_rule)
    never = sorted((known or set()) - seen)
    total_rules = len(known) if known else len(seen)
    cited_total = sum(e["cited"] for e in per_rule.values())
    changed_total = sum(e["changed"] for e in per_rule.values())
    ordered = sorted(per_rule.items(),
                       key=lambda kv: (-kv[1]["cited"], -kv[1]["changed"], kv[0]))
    scale = max((e["cited"] for e in per_rule.values()), default=0) or 1
    esc = html.escape

    body_rows = []
    for rule, entry in ordered:
        cited_pct = entry["cited"] / scale * 100
        changed_pct = entry["changed"] / scale * 100
        body_rows.append(
            '<div class="row">'
            f'<div class="rule" title="{esc(rule, quote=True)}">{esc(rule)}</div>'
            '<div class="bars">'
            f'<div class="track"><div class="bar cited" style="width:{cited_pct:.1f}%"></div></div>'
            f'<div class="track thin"><div class="bar changed" style="width:{changed_pct:.1f}%"></div></div>'
            '</div>'
            f'<div class="counts">{entry["cited"]} / {entry["changed"]}'
            f'<br><span class="last">{esc(_last_fired(entry["last"], now.date()))}</span></div>'
            '</div>')
    if not ordered:
        body_rows.append(
            '<p class="empty">No tally rows yet. Run a scan to populate '
            'this page; nothing here is illustrative.</p>')
    never_text = " · ".join(esc(r) for r in never) if never else "none"
    status = "ON" if enabled else "OFF"
    updated = now.strftime("%d %b %Y %H:%M %Z").strip()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rule tally</title>
<style>
:root {{ color-scheme: light dark; --bg:#ffffff; --text:#16181d; --muted:#5c6470;
  --border:#d8dce2; --track:#e8ebef; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#121418; --text:#eceef1; --muted:#9aa3ae; --border:#2c313a; --track:#262b33; }}
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding:16px; background:var(--bg); color:var(--text);
  font-family:system-ui,-apple-system,sans-serif; }}
main {{ max-width:720px; margin:0 auto; }}
header {{ display:flex; justify-content:space-between; align-items:baseline;
  gap:8px; flex-wrap:wrap; }}
h1 {{ font-size:20px; margin:0; }}
.meta {{ font-size:12px; color:var(--muted); }}
.status {{ font-weight:700; }}
.legend {{ display:flex; gap:14px; flex-wrap:wrap; margin:12px 0;
  font-size:12px; color:var(--muted); }}
.swatch {{ display:inline-block; width:10px; height:10px; border-radius:2px; }}
.row {{ display:grid; grid-template-columns:minmax(96px,150px) 1fr 70px;
  gap:8px; align-items:center; margin:6px 0; font-size:12px; }}
.rule {{ font-family:ui-monospace,SFMono-Regular,monospace; font-size:11px;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.track {{ height:9px; background:var(--track); border-radius:3px; overflow:hidden; }}
.track.thin {{ height:6px; margin-top:2px; }}
.bar {{ height:100%; }}
.bar.cited {{ background:#5b8def; }}
.bar.changed {{ background:#2fbf71; }}
.counts {{ text-align:right; color:var(--muted); }}
.last {{ font-size:11px; }}
.empty {{ color:var(--muted); font-size:14px; }}
footer {{ margin-top:14px; padding-top:10px; border-top:1px solid var(--border);
  font-size:12px; color:var(--muted); overflow-wrap:anywhere; }}
footer code {{ font-family:ui-monospace,SFMono-Regular,monospace; font-size:11px; }}
</style>
</head>
<body>
<main>
<header>
<h1>Rule tally</h1>
<div class="meta">updated {esc(updated)} · tally <span class="status">{status}</span></div>
</header>
<div class="legend">
<span><span class="swatch" style="background:#5b8def"></span> cited</span>
<span><span class="swatch" style="background:#2fbf71"></span> changed action</span>
<span>{total_rules} rules · {cited_total} cited · {changed_total} changed · {len(never)} never fired</span>
</div>
{''.join(body_rows)}
<footer>
<strong>Never fired:</strong> {never_text}<br>
<code>{{rule, count, date, outcome: cited|changed, model?, repo?}}</code>
— one JSONL row per scan, page regenerated from it.
</footer>
</main>
</body>
</html>
"""


def write_html(out_path, html_path, known=None, enabled=True, now=None):
    """Regenerate the tally page from the JSONL file. Returns the path."""
    page = render_html(load_rows(out_path), known=known,
                       enabled=enabled, now=now)
    html_path = os.path.expanduser(html_path)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    return html_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", help="transcript files or folders")
    ap.add_argument("--out", default=DEFAULT_OUT, help="tally JSONL file")
    ap.add_argument("--state", default=DEFAULT_STATE, help="scan state file")
    ap.add_argument("--flag", default=DEFAULT_FLAG, help="off-flag file")
    ap.add_argument("--agents", action="append", metavar="FILE",
                    help="count only labels defined in this file, if present; "
                         "repeat for more files (default: AGENTS.md)")
    ap.add_argument("--rule-log", default=None,
                    help="also ingest this RULE-LOG file as outcome=changed")
    ap.add_argument("--summary", action="store_true", help="print totals, scan nothing")
    ap.add_argument("--chairs", action="store_true",
                    help="list up to 3 rules with enough data and no logged "
                         "effect, or say there is not enough data")
    ap.add_argument("--html", nargs="?", const="", default=None, metavar="PAGE",
                    help="regenerate the HTML page from the tally file, "
                         "scan nothing (default page: --html-out value)")
    ap.add_argument("--html-out", default=DEFAULT_HTML,
                    help="HTML page regenerated after each scan")
    ap.add_argument("--enable", action="store_true", help="turn the tally on")
    ap.add_argument("--disable", action="store_true", help="turn the tally off")
    ap.add_argument("--status", action="store_true", help="print on or off")
    a = ap.parse_args(argv)
    a.agents = a.agents or ["AGENTS.md"]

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
    if a.chairs:
        rules = {}
        for path in a.agents:
            for rule in load_known([path]) or ():
                rules[rule] = rule_added(rule, path)
        weak, waiting = chairs(rules, load_rows(a.out),
                               session_days(a.paths or DEFAULT_PATHS),
                               datetime.date.today())
        for rule, n, limit, cited in weak[:3]:
            print(f"{rule}: no logged effect in {n} sessions (95% sure it acts "
                  f"in under {limit:.1%}), mentioned {cited} time(s)")
        if not weak:
            print(f"not enough data: {waiting} rule(s) still need "
                  f"{MIN_SESSIONS} sessions and {MIN_DAYS} days")
        return 0
    if a.html is not None:
        page = write_html(a.out, a.html or a.html_out,
                          known=load_known(a.agents),
                          enabled=is_enabled(flag=a.flag))
        print(f"rule tally: page -> {page}")
        return 0
    if not is_enabled(flag=a.flag):
        print("rule tally: off (run --enable to turn on)")
        return 0

    known = load_known(a.agents)
    paths = a.paths or os.environ.get("RULE_TALLY_PATHS", "").split(os.pathsep)
    paths = [p for p in paths if p] or DEFAULT_PATHS
    rows, state = scan(paths, known=known, state=load_state(a.state))
    if a.rule_log:
        rows += rule_log_rows(a.rule_log, known=known, state=state)
    if rows:
        with open(a.out, "a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, sort_keys=True) + "\n")
    with open(a.state, "w", encoding="utf-8") as f:
        json.dump(state, f, sort_keys=True)
    page = write_html(a.out, a.html_out, known=known, enabled=True)
    print(f"rule tally: {sum(r['count'] for r in rows)} citation(s) "
          f"in {len(rows)} row(s) -> {a.out}; page -> {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
