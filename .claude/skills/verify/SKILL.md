---
name: verify
description: Run every dbdocs check (lint, contract hygiene, spec guard, pytest at 100% coverage, vitest, Playwright, docs build) and fix failures until all pass. Use before declaring any change done.
---

# Verify

These don't depend on each other: run them at the same time.

1. `task lint`: formatting, ruff, and the contract's hygiene (proposal names, decision index, retired terms).
2. `task test`: pytest at 100% line and branch coverage of `dbdocs/` and `.claude/hooks/`.
3. `task spec-guard`: product code moved with its contract and tests.
4. When `dbdocs/` or `frontend/` changed: `task frontend:test` and `task frontend:e2e`. Coverage says nothing about the site; these do.
5. When `docs/` changed: `uv run --group docs mkdocs build --strict`.
6. When the site looks different: `task frontend:shots`, then open the pages you touched and walk `docs/agentic/practices/ui.md`.

Fix the cause of a failure; change a test only when the test is wrong; never lower the coverage bar. Report in one short block, with the output of anything still red.
