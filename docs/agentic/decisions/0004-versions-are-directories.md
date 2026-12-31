---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0004. Version sites with plain directories

> Recorded after the fact; the decision is older.

## Context

Versioned docs usually bring a tool of their own, tied to one documentation framework.

## Decision

`deploy` writes `<version>/`, copies aliases and keeps a `versions.json`. Publishing works in a temporary worktree of `gh-pages` and never forces a push.

## Consequences

Any static host works. Aliases are copies, so each one costs the size of a site.

## Revisit when

Published sites grow large enough for the copies to matter.
