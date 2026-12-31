---
description: Build the dbdocs site from the dbt artifacts.
---

Build the site:

```
uv run dbdocs generate                       # uses dbdocs.yml / defaults
uv run dbdocs generate --output-dir <dir>    # override output_dir
uv run dbdocs generate --dialect <dialect>   # override the SQL dialect
```

This loads `dbdocs.yml` (if present), reads the dbt artifacts from the
configured `target_dir`, builds the data dict and writes the site into
`output_dir` (default `target/site`). It does not serve — use `/docs` for that.
What is in the dict and the output: `docs/agentic/knowledge/site-payload.md`.

`--dialect` overrides the SQL dialect used for column-lineage parsing
(otherwise it follows the artifact's `adapter_type`).

After it runs, summarize what landed under `output_dir`:
- `index.html` and `dbdocs-data.json.gz`, the payload it fetches
- `dbdocs-data.json` (the same data, for debugging) and `api/v1/`
- the node count and the column-lineage edge count (the CLI logs both)

If it errors because artifacts are missing, tell the user to run `dbt docs
generate` in their dbt project first so `manifest.json` exists in the configured
`target_dir`; `catalog.json` is optional.
