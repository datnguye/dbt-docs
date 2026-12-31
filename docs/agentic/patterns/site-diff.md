---
type: pattern
tags: [pattern]
---
# Site diff from two payloads

## Theory

`dbdocs diff` compares two generated **payloads** (`dbdocs-data.json[.gz]`), never artifacts or
git revisions, so any published site can be the base. A column counts as changed when it was
removed, retyped or recalculated; "recalculated" compares `column_expressions` (the sqlglot
lineage chain) and is parsed only for models whose `raw_code` differs. Never compare
`compiled_code` directly: a CI build compiles into another schema, which is not a change.
Columns are compared only when both sides have the node `in_catalog`; the rest is listed as
`unchecked`, because a YAML-only column list would read as removals. Values from a site reach
the Markdown only through `_code`: they are untrusted. Impact walks `columnLineage`
transitively over the union of both sites, so a removed column still finds its former dependents. Column names compare case-insensitively.

`action.yml` is a thin wrapper: `deploy --push` on push, `.github/scripts/pr-diff.sh` on pull
requests, which finds its own comment by a marker line it adds itself. Inputs reach the shell through
`env`, never by `${{ }}` interpolation inside `run`.

## Example

```python
# dbdocs/cli/main.py
result = diff_module.compare(
    diff_module.load_site(base), diff_module.load_site(head or config.output_path)
)
```

- `dbdocs/site/diff.py` — `load_site`, `compare`, `to_markdown`, `_code`
- `dbdocs/extract/column_lineage.py` — `column_expressions`
- `action.yml`, `.github/scripts/pr-diff.sh`
