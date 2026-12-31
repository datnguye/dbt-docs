---
name: dbterd-api
description: Use when reading dbt artifacts or generating ERDs inside dbdocs — loading manifest.json/catalog.json and building the ERD data through the dbterd Python API.
---

# Consuming dbterd in dbdocs

Read these notes first:

- `docs/agentic/knowledge/dbterd.md`: the API surfaces we use, options, versions
- `docs/agentic/patterns/artifact-loading.md` and `docs/agentic/patterns/erd-from-dbterd.md`: the rules
- `docs/agentic/knowledge/dbt-2.md`: when the artifacts come from dbt 2.0

## Rules

1. Go through `dbdocs/core/artifacts.py`. No hand-rolled manifest or catalog parsing, no `dbterd` CLI.
2. Guard a missing catalog and missing catalog nodes: default to the manifest.
3. `DbtErd` always runs with `target="json"`; every other option comes from the `dbterd:` block.
4. Confirm a new dbterd symbol at the floor in `pyproject.toml`, through context7 or the installed package.

Something new learned about dbterd goes into the note, not here.
