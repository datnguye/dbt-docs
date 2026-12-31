---
type: map
tags: [decision]
---
# Decisions

Why dbdocs is built the way it is. A change that contradicts an accepted decision adds a new record that supersedes it. Copy [the template](templates/decision.md).

| # | Decision | Status |
|---|---|---|
| [0001](decisions/0001-spec-first.md) | Move the contract first, then the tests, then the code | Accepted |
| [0002](decisions/0002-one-external-payload.md) | Ship one external payload, not data inside the page | Accepted |
| [0003](decisions/0003-no-build-shell.md) | Keep the shell free of a build step, and commit the graph bundle | Accepted |
| [0004](decisions/0004-versions-are-directories.md) | Version sites with plain directories | Accepted |
| [0005](decisions/0005-stage-the-info-schema.md) | Read the info schema by staging ordinary artifacts | Accepted |
| [0006](decisions/0006-diff-published-sites.md) | Compare published sites, not git revisions | Accepted |
| [0007](decisions/0007-knowledge-in-a-vault.md) | Keep knowledge in one vault, not in the tools | Accepted |
