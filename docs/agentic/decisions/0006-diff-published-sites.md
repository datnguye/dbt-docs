---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0006. Compare published sites, not git revisions

## Context

To say what a pull request affects, dbdocs needs a before and an after. Rebuilding the before needs dbt, credentials and the old code.

## Decision

`diff` compares two payloads. Any published site can be the base. A column's calculation is compared by its parsed expression chain, never by compiled SQL, because a pull request usually builds into another schema.

## Consequences

No dbt run and no warehouse for the base. A model missing from the catalog has only its documented columns, so a removed column can't be told there and the diff says it didn't check. A changed join or filter can't be pinned to a column, and the diff says only that the SQL changed.

## Revisit when

dbt publishes a stable column-level diff of its own.
