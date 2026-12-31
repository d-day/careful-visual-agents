# careful-visual-agents

This repo holds one set of rules for AI coding agents, meant to apply to every project.\
The rules make an agent ask before risky steps, report honestly and write documents that are easy to read.

An *agent* is an AI model that can read files and run commands for you.\
The rules live in [`AGENTS.md`](AGENTS.md), a file that many agent tools read for instructions.

## What is in here

These are the files in the repo, so you know which one to edit.

- [`AGENTS.md`](AGENTS.md): the rules; edit this file.
- [`WRITING.md`](WRITING.md): detailed rules for documentation files; agents open it only when writing docs.
- [`MODEL_ROUTING.md`](MODEL_ROUTING.md): long versions of the model routing rules; agents open it only when they plan, delegate or review work.
- [`HOUSEHOLD_SETTINGS.md`](HOUSEHOLD_SETTINGS.md): a record of the agent harness settings, for restoring them after a tool switch; agents do not load it.
- [`CLAUDE.md`](CLAUDE.md): one-line pointer that makes Claude Code read `AGENTS.md`.
- [`.gitattributes`](.gitattributes): Git setting that keeps line endings the same on Windows and Linux.
- [`check_docs.py`](check_docs.py): the check that CI runs on every Markdown file, including a size cap on how much `AGENTS.md` may load.
- `README.md`: this page.

## Use it in all your projects

Cloning this repo is not enough, because a tool only finds these files while you work inside it.\
These steps make the rules load everywhere.

First, clone the repo, which means downloading a copy with its history:

```sh
git clone https://github.com/d-day/careful-visual-agents.git ~/careful-visual-agents
```

Keep it in that folder, because `AGENTS.md` looks for `WRITING.md` and `MODEL_ROUTING.md` there.

Then connect each tool you use:

- **Claude Code:** in `~/.claude/CLAUDE.md`, add the line `@~/careful-visual-agents/AGENTS.md`.
- **Codex:** copy `AGENTS.md` to `~/.codex/AGENTS.md`, and copy it again after each change.

To check that it worked, start a new session in another project and ask the agent which rules it loaded.\
These setup steps were tested on Windows on 2026-12-23:

- Claude Code 2.1.353 loaded all 21 rules.
- Codex 0.179.0 loaded all 21 rules.

## The rules

Each rule has a short name, so you can point to it in a conversation.\
This is a summary, and [`AGENTS.md`](AGENTS.md) has the exact wording.

A project's own instructions override these rules, except four:

- `APPROVAL-GATE`
- `CARDS-IN-HAND`
- `SUBAGENTS-PLAN-ONLY`
- `NO-SECRETS`

### Asking first

These rules say when the agent must stop and check with you, so nothing risky happens by surprise.

- `ASK-ON-CONFLICT`: asks when instructions clash or an important detail is missing.
- `APPROVAL-GATE`: asks before risky actions such as deploying, spending or deleting.
- `CARDS-IN-HAND`: treats your OK as covering only what you were shown, and keeps approval cards short enough for one phone screen without blocking their text.
- `ONE-PURPOSE`: keeps each change to one purpose.

### Honesty

These rules keep reports trustworthy, so you can tell what was really checked.

- `HONEST-TESTS`: never weakens a test to make it pass.
- `HONEST-REPORT`: says what it checked, what it did not and what it guessed.
- `BREADCRUMBS`: reports progress and saves partial results during long work.
- `DIAGNOSE-FIRST`: states the cause of a problem before fixing it.
- `NO-WORKAROUND`: says when an agreed tool cannot do the job, instead of swapping it quietly.
- `UNTRUSTED-CONTENT`: does not take orders from web pages, downloads or tool output.
- `RULE-LOG`: logs each rule that changed what it did to `~/agent-rule-log.md`, so you can see which rules matter.

### Code and Git

These rules protect your code and your private information.\
Git is the tool that records the history of your files.

- `CODE-OVER-DOCS`: follows the habits of existing code and tells you where the documents differ.
- `BRANCH-FLOW`: works on a branch (a separate line of changes) when the project is shared online.
- `NO-SECRETS`: keeps passwords and personal data out of anything it records or sends.

### Writing and documents

These rules make answers and documents easy to scan.

- `CANARY`: opens each session with `🐤 with careful-visual-agents` and ends every chat reply with `🐤`, so you can see the rules are still loaded, and puts `🐤` ahead of any other canary.
- `PLAIN-FIRST`: starts with what changed and why, in plain English.
- `ISO`: writes replies in plain language as defined by ISO 24495-1:2023.
- `LAYOUT-CAPS`: keeps paragraphs short and uses lists and headings.
- `STRUCTURED`: lines up similar items on separate lines and prefers blocky structure over prose.
- `VISUAL-WRITING`: highlights exact names such as machines and files, and follows [`WRITING.md`](WRITING.md) when it writes documents.
- `TAKE-IT-OR-LEAVE-IT`: ends each chat reply with a ~15% random sample of rules (plus any with a comment), marked `✅` applied or `—` not in an evenly spaced block, with comments one line after.

### Handoffs and context

These rules keep a new session on track and keep the always-loaded rules cheap.\
*Context* is the text an agent holds in mind during a session.

- `BATON-PASS`: starts a continued session from a short, factual brief instead of exploring again.
- `CONTEXT-COINS`: keeps a rule loaded only if it changes behavior in the first ten minutes.

### Model routing

These rules manage cost and second opinions.\
A *model* is the AI doing the work, and a *subagent* is a helper agent that it starts.\
A *tier* is a job level: Wizards give judgment, Stewards orchestrate, Smiths implement and Squires do mechanical work.

The eight routing rules from `WIZARD-IS-A-JOB` to `DIAL-NOT-DEFAULT` have long versions in [`MODEL_ROUTING.md`](MODEL_ROUTING.md).

- `WIZARD-IS-A-JOB`: treats tiers as intent, not as particular models.
- `HANDS-OFF-HAMMER`: has Stewards delegate volume, subject to `GRADED-OR-GROUNDED`, except trivial edits.
- `GRADED-OR-GROUNDED`: uses a cheaper tier only when something other than a model grades the output.
- `FIND-DONT-FIX`: has a reviewer find problems in fresh context, without the author's conclusions, and never fix them.
- `FOREIGN-COURT`: takes the reviewer from another vendor when practical.
- `STEWARDS-ARE-SMARTER`: keeps final judgment with Stewards; Wizards advise.
- `TWO-DOWN-ONE-UP`: delegates down twice and up once.
- `DIAL-NOT-DEFAULT`: sets effort by tier.
- `NO-YOU-DO-IT`: lets a helper delegate one tier down, at most two levels deep, and do the work itself at the bottom.
- `COST-GUARD`: hands routine work on an expensive model to a cheaper subagent without asking, and checks the result against source, except trivial edits.
- `CHECK-DELEGATES`: briefs helpers fully and checks what they report.
- `SUBAGENTS-PLAN-ONLY`: lets helpers plan risky actions but never carry them out.
