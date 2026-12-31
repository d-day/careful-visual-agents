# MODEL_ROUTING.md

This file holds the long versions of the model routing rules in [`AGENTS.md`](AGENTS.md).\
`AGENTS.md` carries the short versions, because every session loads them.\
Open this file when you plan, delegate or review work.

## Tiers

A *tier* is a job level for an agent, from judgment down to mechanical work.\
Each tier moves a set number of steps from the Steward, the agent that starts and runs the work.

| Tier | Job | Move |
|---|---|---|
| Wizards | Judgment | Up once |
| Stewards | Orchestrate | — |
| Smiths | Implement | Down 1 |
| Squires | Mechanical | Down 2 |

The Steward is the starting point, so its move is empty.\
An empty table cell is written as —, never left blank.

## Terms

These are plain meanings for words the rules use, in the order they first appear.

- *Matrix*: a project's own table that maps each tier to concrete models, one column per vendor. This repo holds none, because it is each project's data.
- *Hash-pin*: a stored fingerprint of a file, so a check fails when the file changes.
- *Mutation gate*: a check that breaks the code on purpose and passes only if the tests notice.
- *Verifier*: the agent that checks work; the *producer* is the agent that made it.
- *Column*: one vendor's line of models across the tiers.

## Rules

Each rule has the same name as its short form in `AGENTS.md`.\
The short form is what every session loads, and the long form here is for planning and review.

- `WIZARD-IS-A-JOB`: Tiers state intent, not models.\
  Even the top tier is a job description, not a name; when models rotate, update the matrix snapshot, not the rules.
- `HANDS-OFF-HAMMER`: Stewards delegate as much as they can to Smiths, who delegate further to Squires, subject to GRADED-OR-GROUNDED.\
  GRADED-OR-GROUNDED trivial edits excepted (≤3 files, ≤60 lines); ungraded volume does not delegate.\
  The Steward's job is decomposition, judgment, review, integration — not volume work.
- `GRADED-OR-GROUNDED`: A cheaper tier is safe only when something other than a model grades the output: tests, hash-pin, mutation gate, dashboard.\
  Ungraded work doesn't go down.
- `FIND-DONT-FIX`: Reviewer reports findings, never fixes.\
  Verifier never shares context with the producer, and never receives the author's conclusions.
- `FOREIGN-COURT`: Reviewer from a different vendor column than the Smith who built it, when practical.
- `STEWARDS-ARE-SMARTER`: Final judgment never delegates.\
  Wizards advise, Stewards decide; synthesis and verdict stay with the Steward.
- `TWO-DOWN-ONE-UP`: Delegate down twice (Steward → Smith → Squire), up once (Steward → Wizard).\
  Depth two, deliberately; most systems stop at one.
- `DIAL-NOT-DEFAULT`: Effort is a dial, not a default: Squires low, Smiths medium, Stewards high only for judgment.\
  Raising effort above tier default needs a stated reason.
