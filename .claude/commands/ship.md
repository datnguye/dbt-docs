---
description: Final gate - verify, spec guard, one-line commit; push and open a pull request only on a yes
argument-hint: [commit subject]
---
1. Run `/verify`. Stop on red.
2. For a substantive change, run `/review` first if its ledger isn't clean. Commit with one conventional line ("$ARGUMENTS" when given), no body, no trailers.
3. Show `git log --oneline -3` and ask whether to push. On a yes, open the pull request with the `dbdocs-pr` skill.
