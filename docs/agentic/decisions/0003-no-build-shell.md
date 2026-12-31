---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0003. Keep the shell free of a build step, and commit the graph bundle

> Recorded after the fact; the decision is older.

## Context

`pip install dbdocs` must be all a user needs. Interactive graphs need React Flow, which needs a bundler.

## Decision

The shell is plain ES modules in 3 one-way tiers (`ui → service → data`). The graphs are a separate React app in `frontend/`, whose built bundle is committed under `dbdocs/site/bundle/assets/graph/`. No CDN.

## Consequences

Building a site needs Python only. A change under `frontend/src/` must rebuild and commit the bundle.

## Revisit when

The shell grows past what plain modules keep readable.
