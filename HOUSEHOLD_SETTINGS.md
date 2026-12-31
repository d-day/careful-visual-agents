# HOUSEHOLD_SETTINGS.md

This file records Drew's agent harness settings, so they can be restored or checked after a tool switch.\
A *harness* is the app that runs the agents; today it is T3/MT Code.\
Agents do not load this file, and the settings themselves live in the harness UI.

Dated 2026-12-30.\
Last verified: 2026-12-30, from the settings as Drew gave them.

When a setting changes in the harness, update this file in the same sitting.

## Settings

Each row is one harness setting, described by what it is for.\
The `Today` column names the model or value in use now.

| Setting | Value | Today |
|---|---|---|
| Default thread model | Steward tier, medium effort | Opus 5.6 medium |
| Fallback model | Steward tier, other column, medium | Neon medium |
| Text generation model | Squire tier, low | Luna Low · Standard |
| Suggest next prompt | On | — |
| Thread title instructions | Custom text, see below | — |
| Response streaming | Show finished paragraphs | — |
| Auto-compact window | 500K | — |
| Rule tally | Off, flag-file toggle | — |

An empty cell is written as —, never left blank.

## Details

These notes explain the rows above and the words they use.\
Tier names (Wizard, Steward, Smith, Squire) are defined in [`MODEL_ROUTING.md`](MODEL_ROUTING.md).

- *Effort*: how much thinking a model does before it answers.
- *Other column*: a different vendor's model from the default thread model.
- *Text generation model*: the model that writes thread titles and other small generated text.
- *Auto-compact window*: the conversation size at which the harness summarizes older messages.
- *Rule tally*: offline citation counts; see [`docs/RULE_TALLY.md`](docs/RULE_TALLY.md).
- Pisot work drops the default thread model to 5.5, as a safety fallback.

## Thread title instructions

This is the exact text for the thread title setting, so it can be pasted back.

```text
Keep titles to a few words. Lead with the main subject. Multi-PR features carry one catchy word first, e.g. [Flowline]. Use tier names (Wizard/Steward/Smith/Squire) not model names. No 'fix' without what broke.
```
