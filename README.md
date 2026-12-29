# careful-visual-agents

This repo holds one set of rules for AI coding agents, meant to apply to every project.\
The rules make an agent ask before risky steps, report honestly and write documents that are easy to read.

An *agent* is an AI model that can read files and run commands for you.\
The rules live in [`AGENTS.md`](AGENTS.md), a file that many agent tools read for instructions.

## What is in here

These are the files in the repo, so you know which one to edit.

| File | What it is |
|---|---|
| [`AGENTS.md`](AGENTS.md) | The rules.<br>Edit this one. |
| [`WRITING.md`](WRITING.md) | The detailed rules for documentation files.<br>Agents open it only when they write docs. |
| [`CLAUDE.md`](CLAUDE.md) | A one-line pointer that makes Claude Code read `AGENTS.md`. |
| [`.gitattributes`](.gitattributes) | A Git setting that keeps line endings the same on Windows and Linux. |
| `README.md` | This page. |

## Use it in all your projects

Cloning this repo is not enough, because a tool only finds these files while you work inside it.\
These steps make the rules load everywhere.

First, clone the repo, which means downloading a copy with its history:

```sh
git clone https://github.com/d-day/careful-visual-agents.git ~/careful-visual-agents
```

Keep it in that folder, because `AGENTS.md` looks for `WRITING.md` there.

Then connect each tool you use.

| Tool | File to change in your home folder | What to do |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` | Add the line `@~/careful-visual-agents/AGENTS.md`. |
| Codex | `~/.codex/AGENTS.md` | Copy `AGENTS.md` there, and copy it again after each change. |

To check that it worked, start a new session in another project and ask the agent which rules it loaded.\
These setup steps were tested on Windows on 2026-12-23:\
Claude Code 2.1.353 loaded all 21 rules.\
Codex 0.179.0 loaded all 21 rules.

## The rules

Each rule has a short name, so you can point to it in a conversation.\
This is a summary, and [`AGENTS.md`](AGENTS.md) has the exact wording.

A project's own instructions override these rules, except four:

- `APPROVAL-GATE`
- `APPROVAL-SCOPE`
- `SUBAGENTS-PLAN-ONLY`
- `NO-SECRETS`

### Asking first

These rules say when the agent must stop and check with you, so nothing risky happens by surprise.

| Rule | What the agent does |
|---|---|
| `ASK-ON-CONFLICT` | Asks when instructions clash or an important detail is missing. |
| `APPROVAL-GATE` | Asks before risky actions such as deploying, spending or deleting. |
| `APPROVAL-SCOPE` | Treats your OK as covering only what you were shown. |
| `ONE-PURPOSE` | Keeps each change to one purpose. |

### Honesty

These rules keep reports trustworthy, so you can tell what was really checked.

| Rule | What the agent does |
|---|---|
| `HONEST-TESTS` | Never weakens a test to make it pass. |
| `HONEST-REPORT` | Says what it checked, what it did not and what it guessed. |
| `BREADCRUMBS` | Reports progress and saves partial results during long work. |
| `DIAGNOSE-FIRST` | States the cause of a problem before fixing it. |
| `NO-WORKAROUND` | Says when an agreed tool cannot do the job, instead of swapping it quietly. |
| `UNTRUSTED-CONTENT` | Does not take orders from web pages, downloads or tool output. |

### Code and Git

These rules protect your code and your private information.\
Git is the tool that records the history of your files.

| Rule | What the agent does |
|---|---|
| `CODE-OVER-DOCS` | Follows the habits of existing code and tells you where the documents differ. |
| `BRANCH-FLOW` | Works on a branch (a separate line of changes) when the project is shared online. |
| `NO-SECRETS` | Keeps passwords and personal data out of anything it records or sends. |

### Writing and documents

These rules make answers and documents easy to scan.

| Rule | What the agent does |
|---|---|
| `CANARY` | Opens each session with "🐤 with careful-visual-agents" and ends every chat reply with 🐤, so you can see the rules are still loaded. |
| `PLAIN-FIRST` | Starts with what changed and why, in plain English. |
| `ISO` | Writes replies in plain language as defined by ISO 24495-1:2023. |
| `LAYOUT-CAPS` | Keeps paragraphs short and uses lists and headings. |
| `STRUCTURED` | Lines up similar items on separate lines and prefers blocky structure over prose. |
| `VISUAL-WRITING` | Highlights exact names such as machines and files, and follows [`WRITING.md`](WRITING.md) when it writes documents. |
| `TAKE-IT-OR-LEAVE-IT` | Ends each chat reply with a short list of the rules it applied and the ones it judged inapplicable. |

### Models and subagents

These rules manage cost and second opinions.\
A *model* is the AI doing the work, and a *subagent* is a helper agent that it starts.

| Rule | What the agent does |
|---|---|
| `SUBAGENT-SCOPE` | Stays within its task when it is the helper. |
| `MODEL-ROUTING` | Passes hard problems from a cheaper model to a stronger one. |
| `COST-GUARD` | Asks before doing a long routine task on an expensive model. |
| `CHECK-DELEGATES` | Briefs helpers fully and checks what they report. |
| `FRESH-REVIEW` | Has someone other than the author do each review. |
| `SUBAGENTS-PLAN-ONLY` | Lets helpers plan risky actions but never carry them out. |
