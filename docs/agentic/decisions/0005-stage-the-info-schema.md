---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0005. Read the info schema by staging ordinary artifacts

> Recorded after the fact; the decision is older.

## Context

dbt 2.0 writes a parquet information schema and stops writing `catalog.json`. Every extractor, and dbterd, reads the JSON artifacts.

## Decision

The info schema source writes a standard manifest, catalog and run results to a temporary directory and runs the ordinary build on them. It is opt-in, and DuckDB stays an optional extra. Column lineage is the exception: when dbt supplies it, it is passed in and SQL is not parsed.

## Consequences

One build path to test. Anything the JSON artifacts can't express needs a parameter, as column lineage has.

## Revisit when

dbterd reads the info schema itself.
