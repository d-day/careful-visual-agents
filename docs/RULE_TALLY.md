# Rule tally

This page proposes counting how often each rule is cited, offline.
The counter is `rule_tally.py` in the repository root.
It reads transcript files that harnesses already write.

Agents do nothing new, so the tally costs no context.
There is no rule asking agents to cite or log rules.
That absence is the point: measurement must not tax the measured.

## Why count citations

CONTEXT-COINS says every always-loaded rule must earn its place.
Until now, earning was judged from memory and impressions.
Citation counts give that judgment a measured input.

A rule cited weekly is probably shaping behavior.
A rule never cited may still matter, or may be dead weight.
The tally cannot tell those apart alone; see the limits below.

## Turn it on or off

The toggle is one flag file, checked before any scanning.
Turning it off takes one command, and scans then exit quietly.
Turning it back on takes one command too.

```text
python rule_tally.py --disable
python rule_tally.py --enable
python rule_tally.py --status
```

One run can skip the tally without touching the flag.
Set the environment variable for that run only.

```text
RULE_TALLY=off python rule_tally.py
```

## Run a scan

A scan counts new transcript bytes since the last scan.
Re-running never double-counts old citations.
State lives in a small file beside the tally.

```text
python rule_tally.py
python rule_tally.py --summary
```

Default paths cover two known harness transcript folders.
Other harnesses keep transcripts elsewhere, or nowhere readable.
Pass paths explicitly, or set them once in the environment.

```text
python rule_tally.py ~/transcripts/claude ~/transcripts/other
RULE_TALLY_PATHS=~/a:~/b python rule_tally.py
```

In Claude and Codex transcripts, only text the agent wrote counts.
Loaded rules, prompts, tool calls and tool output are ignored.

Files in any other format are counted whole.
A reply copied into a second transcript still counts once.

Only labels defined in `AGENTS.md` are counted by default.
That keeps unrelated hyphenated capitals out of the numbers.
Point `--agents` at another file to count a different rule set.

Repeat `--agents` to count several rule files together.

Only hyphenated labels count, so `CANARY`, `ISO` and `TABLES` do not.

## The page

Every successful scan regenerates an HTML page.
The default page is `~/rule-tally.html`.
It is one self-contained file, readable at phone width.

Open it in any browser; nothing is published anywhere.

The page shows cited and changed bars per rule.
Blue is cited, green is changed action, same scale.

Rows sort by cited count, highest first.
Counts and last-fired date sit beside each pair of bars.

The header shows when the page was generated.
It also shows whether the tally is on or off.

Rules defined but never seen are listed at the bottom.
Those zero-count rules are the CONTEXT-COINS candidates.

An empty tally renders an honest empty state.
The page never shows illustrative numbers.
Every number comes from the tally file and `AGENTS.md`.

Regenerate the page without scanning at any time.
That rebuilds it from the existing tally file.

```text
python rule_tally.py --html
python rule_tally.py --html ~/pages/rule-tally.html
```

Move the page that scans regenerate with `--html-out`.
The scan then writes the page to the new location.

```text
python rule_tally.py --html-out ~/pages/rule-tally.html
```

The toggle still governs scans, not the page.
A disabled scan writes nothing, page included.
The page timestamp then honestly shows its staleness.

An explicit `--html` still regenerates on request.
That page header then shows the tally as off.

## What is stored

Each tally row is one rule in one scanned file on one day.
Rows are appended as JSON lines, one row per line.
Transcript text itself is never stored, only counts and metadata.

| Field | Meaning | Example |
|---|---|---|
| rule | label cited | COST-GUARD |
| count | citations found | 3 |
| date | date written | 2026-12-30 |
| outcome | cited or changed | cited |
| model | if named | opus |
| repo | if named | /work/repo |
| source | transcript path | ~/.../t.jsonl |

Model and repo appear only when a counted line names them.
Unknown stays absent, never guessed.
Date is the message's own date, or the scan date when it has none.

## Cited is not changed

A citation means an agent wrote the label.
It does not prove the rule changed any decision.
Agents also cite rules while discussing the rules themselves.

RULE-LOG lines are the stronger signal.
An agent writes one only when a rule changed what it did.
Ingest that file to record those as a separate outcome.

```text
python rule_tally.py --rule-log ~/agent-rule-log.md
```

Each log line is counted once, however often you run it.

Read the two outcomes side by side, never merged.
High cited and low changed suggests ceremony, not effect.
Low cited and steady changed suggests quiet, real influence.

## Which rule could make room

`MUSICAL-CHAIRS` uses this when you add a rule.

```text
python rule_tally.py --chairs
```

It names up to three rules, and only when all of these hold:

- **No effect:** `RULE-LOG` has never recorded the rule changing anything.
- **300 sessions** since the rule was added and logging began.
- **30 days** over the same period, because sessions in one week are alike.
- **Not a safety rule:** those matter even when they rarely fire.

No effect in 300 sessions means the rule acts in under 1% of them, with 95% confidence.
That treats sessions as independent and assumes agents log every effect.
Neither is fully true, so a named rule is a question for you, not a verdict.

## Limits

Ignored rules leave no trace in transcripts.
A rule that should have fired, but did not, is invisible here.
That gap needs review of outcomes, not counting.

Coverage is only as complete as the transcript paths given.
Harnesses without readable transcripts contribute nothing.
Compare counts across harnesses only with that caveat attached.

Counts also reward talkative sessions over quiet ones.
One long rules discussion can outscore a month of steady use.
Treat the tally as evidence for CONTEXT-COINS, not a verdict.

## Reading the tally

Start with rules at zero over a long window.
Each is a candidate to demote, merge, or delete.
Keep any whose rare firing prevents an expensive failure.

Then look at rules cited often but rarely changed.
Those may need shorter wording, or a mechanical check instead.
A check that runs itself earns coins without being cited.

Revisit after wording changes, using the same scan paths.
Same paths and same window make before and after comparable.
Changing paths mid-series breaks the comparison, so note it.
