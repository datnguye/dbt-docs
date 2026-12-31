# Decisions

Why dbdocs is built the way it is. A change that contradicts an accepted decision adds a new record that supersedes it. Copy [0000-template.md](0000-template.md).

| # | Decision | Status |
|---|---|---|
| [0001](0001-spec-first.md) | Move the contract first, then the tests, then the code | Accepted |
| [0002](0002-one-external-payload.md) | Ship one external payload, not data inside the page | Accepted |
| [0003](0003-no-build-shell.md) | Keep the shell free of a build step, and commit the graph bundle | Accepted |
| [0004](0004-versions-are-directories.md) | Version sites with plain directories | Accepted |
| [0005](0005-stage-the-info-schema.md) | Read the info schema by staging ordinary artifacts | Accepted |
| [0006](0006-diff-published-sites.md) | Compare published sites, not git revisions | Accepted |
