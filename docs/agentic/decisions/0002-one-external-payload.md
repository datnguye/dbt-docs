---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0002. Ship one external payload, not data inside the page

> Recorded after the fact; the decision is older.

## Context

dbt's own docs put everything a browser needs through one page. Inlined data makes a large project's HTML megabytes long and slow to parse.

## Decision

A build assembles exactly one data dict and writes it once, as `dbdocs-data.json.gz` beside a small `index.html`. The API is cut from the same dict. There is no second renderer and no second channel to the page.

## Consequences

The shell weighs the same for 30 models or 3,000. The site must be served over HTTP; `file://` can't fetch the payload.

## Revisit when

Browsers let a page opened from disk read the files beside it.
