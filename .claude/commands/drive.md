---
description: Loop a proposal through delivery until it is ready to ship, reporting the open checklist every round
argument-hint: <proposal path>
---
Use `/loop` (no interval) with this prompt:

Continue delivering $ARGUMENTS with the `deliver` skill from wherever it stands. End every round with this checklist, each line ✅ / ⬜ / ❌ and a short note:

- spec accepted
- failing tests written
- code
- `/verify` green
- `/lazy:lazy-review` applied
- `spec-reviewer`: ALIGNED
- `code-reviewer`: APPROVE
- `ui-reviewer`: SHIP (when the site changed)
- committed

Then list the open rows of `temp/review-ledger.md` and any question for the user. Stop at a ❌ that needs the user. When every line is ✅, stop the loop and ask before pushing.
