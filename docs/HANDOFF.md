# Session handoffs

This file holds the full format for `BATON-PASS` in [`AGENTS.md`](../AGENTS.md).\
Open it when you write a continuation brief for the next session.

## Format

A continuation brief gives the next agent everything it needs to resume without re-exploring the environment.\
Keep the brief factual and under 150 lines.

- Open with the exact line: `CONTINUATION — do not rediscover the environment`.
- List instruction files to read first, using exact paths.
- Name the exact working directories and git branches.
- State the current task status as verified facts only (under 150 lines).
- Give exact paths for every file or artifact the next session needs; do not make the next session walk the filesystem.
