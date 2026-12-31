---
description: Review the current change against the contract and the practices, one round of a loop that shares its findings
argument-hint: [--fresh] [base ref, default origin/main]
---
Arguments: `$ARGUMENTS`. The base is the argument that isn't `--fresh` (`origin/main` when none).

1. **Open the ledger,** `temp/review-ledger.md` (gitignored). With `--fresh`, or when it belongs to another branch, start a new one:

   ```markdown
   # Review ledger
   Branch: <branch> · Base: <base> · Round: 0

   | Id | Reviewer | Severity | Where | Finding | Status |
   |---|---|---|---|---|---|
   ```

   `Status` is `open`, `fixed (round N)` or `dropped: <reason>`. Ids are `R<round>-<n>` and never reused.
2. **Run the reviewers in parallel** with the base and the ledger path: `spec-reviewer` and `code-reviewer`, plus `ui-reviewer` when `dbdocs/site/bundle/` or `frontend/src/` changed.
3. Run `/lazy:lazy-review` on the same diff, when the plugin is installed; its findings enter the ledger as `lazy`.
4. **Update the ledger:** next round, close the rows the reviewers confirmed, add new findings without duplicates.
5. **Report** the open rows by severity with `path:line` and the fix, what this round closed, and each verdict. Change no code.

The loop is done when no blocker or major is open and every verdict is clean.
