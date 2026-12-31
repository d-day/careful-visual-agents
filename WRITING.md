# WRITING.md

> [!NOTE]
> **TL;DR:** Make docs skimmable on a phone. Lead with plain English, cap bullet groups at 5, use GitHub callouts, and check the rendered page.

These are the detailed rules for documentation, PRs, and visuals. The `VISUAL-WRITING` rule in `AGENTS.md` points here.

## Page rhythm (`SHORT-SCROLL` & `NO-PIKE-WALL`)

Keep every page airy so a reader can scan it without hitting a wall of text.

- **One sentence per line:** Start each sentence on a new rendered line, except in proofs and derivations.
- **Tiny paragraphs:** Cap narrative paragraphs at 2 lines (~35 words) and leave one blank line between every heading, paragraph, list, code block, and table.
- **Aligned series:** Give each item in a pair or series (versions, files, cases) its own lined-up line, even if words repeat.
- **Bullet-wall cap:** Cap any bullet group at 5 items with bold lead-ins; split larger sets with `###` headers, a compact table, or cards.
- **Matching sections:** Format sibling sections the same way — all tables or all lists.

## Tables & visuals (`TABLES` & `ILLUMINATED-PAGE`)

Keep tables tight and back every visual with real code or captures.

- **One kind per column:** Match every cell to its 1–2 word heading.
- **Short cells:** Put labels, numbers, and short names in cells; move explanations and full paths below.
- **Column cap:** Max 3 columns by default; 4 columns are allowed for multi-vendor matrices.
- **Generated visuals only:** Generate every chart, diagram, or UI comparison from code or a real screenshot/GIF (never hand-drawn ASCII art or unbacked numbers), and check HTML renders at phone width (~390px).

## Plain language & skimming (`TAVERN-SIGN`)

Write in ISO plain English so a cold reader understands the page immediately.

- **Section openers:** Open each section with 1–2 plain-English sentences saying what its title means and why it matters, without new jargon.
- **Jargon on first use:** Explain each domain term in a short plain sentence where it first appears — in `.md` docs, PR descriptions, and chat summaries alike. Never guess a meaning.
- **Top `Terms` list:** When a document introduces 4 or more domain terms, put a short `Terms` list at the top instead of scattering inline parentheticals.
- **Callouts & fences:** Put a `TL;DR` at the top of docs, use GitHub alerts (`> [!NOTE]` through `> [!CAUTION]`) for gotchas, and tag every code fence with its language.

## Pull requests (`HERALD-BILL`)

Format every PR description like a billboard so a reviewer can scan it in ten seconds.

- **`## Summary`:** 2–3 bullets max stating what changed and why.
- **`## What Changed`:** Grouped by area or file, using backticked paths and bold lead-ins.
- **`## Verification`:** Exact commands run plus pass/fail counts, noting anything skipped.
- **`## Risks / Follow-ups`:** Include only when non-obvious; omit if empty.

> [!TIP]
> Always inspect the rendered page, not just the Markdown source.
