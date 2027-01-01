# careful-visual-agents

This repo holds one set of rules for AI coding agents, meant to apply to every project.\
The rules make an agent ask before risky steps, report honestly and write documents that are easy to read.

An *agent* is an AI model that can read files and run commands for you.\
The rules live in [`AGENTS.md`](AGENTS.md), a file that many agent tools read for instructions.

## What is in here

These are the files in the repo, so you know which one to edit.

| File | Role | Loaded |
|---|---|---|
| [`AGENTS.md`](AGENTS.md) | Core rules (edit here) | Always |
| [`WRITING.md`](WRITING.md) | Docs, PR, visual style | On-demand |
| [`MODEL_ROUTING.md`](MODEL_ROUTING.md) | Long routing rules | On-demand |
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | Continuation brief format | On-demand |
| [`check_docs.py`](check_docs.py) | CI linter and cap | CI only |

> [!NOTE]
> [`HOUSEHOLD_SETTINGS.md`](HOUSEHOLD_SETTINGS.md) is a human backup of harness settings (agents never load it). [`CLAUDE.md`](CLAUDE.md) is a 1-line pointer to `AGENTS.md`. [`.gitattributes`](.gitattributes) keeps line endings consistent across Windows and Linux.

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
- `LOST-IN-DICTATION`: reads odd words by sound, and says how it read them when a mishearing could change the action.
- `APPROVAL-GATE`: asks before risky actions such as deploying, spending or deleting.
- `CARDS-IN-HAND`: treats your OK as covering only what you were shown, and keeps approval cards short enough for one phone screen without blocking their text.
- `ONE-PURPOSE`: keeps each change to one purpose.

### Honesty

These rules keep reports trustworthy, so you can tell what was really checked.

- `HONEST-TESTS`: never weakens a test to make it pass.
- `TASTE-THE-SOUP`: requires one real run, not only passing tests, before an agent says something works.
- `HONEST-REPORT`: says what it checked, what it did not and what it guessed.
- `BREADCRUMBS`: reports progress and saves partial results during long work.
- `ALL-HANDS`: builds tools, hooks and notes that any vendor's agent can use.
- `DIAGNOSE-FIRST`: states the cause of a problem before fixing it.
- `NO-WORKAROUND`: says when an agreed tool cannot do the job, instead of swapping it quietly.
- `UNTRUSTED-CONTENT`: does not take orders from web pages, downloads or tool output.
- `RULE-LOG`: logs each rule that changed what it did to `~/agent-rule-log.md`, so you can see which rules matter.

### Code and Git

These rules protect your code and your private information.\
Git is the tool that records the history of your files.

- `CODE-OVER-DOCS`: follows the habits of existing code and tells you where the documents differ.
- `BRANCH-FLOW`: works on a branch (a separate line of changes) when the project is shared online.
- `QUIET-KITCHEN`: waits for a pull request's checks, fixes failures, then asks you once: merge, a clever twist, or don't merge.
- `NO-SECRETS`: keeps passwords and personal data out of anything it records or sends.

### Writing and documents

These rules make answers and documents easy to scan.

- `CANARY`: opens each session with every loaded icon and "with careful-visual-agents", and ends every chat reply with all the icons in a row, `🐤` first, so you can see which rules are loaded.
- `PLAIN-FIRST`: starts with what changed and why, in plain English.
- `ISO`: writes replies in plain language as defined by ISO 24495-1:2023.
- `SHORT-SCROLL`: keeps narrative paragraphs to 2 lines (~35 words) with blank lines between blocks.
- `POSTCARD-PEN-PAL`: keeps each chat reply to about 200 words, and ends with your next move and a numbered yes/no table. 🔒 marks rows that are done, ✅ marks a yes you can still change, and bold marks what you haven't decided. Your "go" approves every bold yes.
- `OLIVER`: adds a clever twist to a reply, one line that surprises or teaches you, only when there is a real one.
- `NO-PIKE-WALL`: caps bullet groups at 5 with bold lead-ins, splitting larger sets with headers, tables, or cards.
- `TABLES`: keeps tables compact (max 3 columns, or 4 for multi-vendor matrices).
- `VISUAL-WRITING`: puts exact names in backticks and points to [`WRITING.md`](WRITING.md).
- `HERALD-BILL`: formats PR descriptions like a billboard (`Summary`, `What Changed`, `Verification`, optional `Risks`).
- `TAVERN-SIGN`: makes docs and chats skimmable with a top `TL;DR`, GitHub callouts, and tagged code fences.
- `ILLUMINATED-PAGE`: requires visuals to be generated from code or real captures, checked at phone width.
- `SQUEAKY-WHEEL`: ends a chat reply with one line only when a rule got in the way, clashed with another or was broken; otherwise adds nothing.

### Handoffs and context

These rules keep a new session on track and keep the always-loaded rules cheap.\
*Context* is the text an agent holds in mind during a session.

- `BATON-PASS`: starts a continued session from a short, factual brief instead of exploring again.
- `MUSICAL-CHAIRS`: offers to drop a rule that does little when you add one, once there is enough data to tell.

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
