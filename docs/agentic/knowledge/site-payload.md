---
type: knowledge
tags: [knowledge]
---
# The payload: config in, one dict out

The rule is [one data dict](../patterns/one-data-dict.md); this is its shape.

## Config

Site metadata comes from `DbDocsConfig` (`dbdocs/core/config.py`), loaded from an
optional `dbdocs.yml` in the cwd (see `dbdocs.yml.example`). The data dict's
`metadata` pulls from `config.render_context()` — never hardcode `site_name`
etc. `config.target_path` is where artifacts are read; `config.output_path` is
where the site is written. `version` is **not** config — it's a `deploy
--version` argument.

dbterd ERD options come from a nested **`dbterd:` block** inside `dbdocs.yml`
(`DbDocsConfig.dbterd`), **not** a separate `.dbterd.yml`. Use underscore keys
(`algo`, `entity_name_format`, `resource_type`, `select`, …) — they are passed
straight through to `DbtErd`.

## The single data dict

`ReportBuilder.build_data()` returns one dict — the single source of truth the
SPA loads (via `data.js`, which fetches `dbdocs-data.json.gz` and exposes it on
`window.dbdocsData` for the graph bundle):

```
{
  "metadata":     { ...render_context(), generated_at, adapter_type, dialect,
                    erd_algo, counts, logo?, favicon? },
  "nodes":        { "<unique_id>": { id, name, label, resource_type, database, schema,
                                     package, description, tags, relation_name,
                                     columns:[{name,type,tags,description,tests}],
                                     in_catalog,
                                     language, raw_code, compiled_code,
                                     macros:[{name,package,sql}],
                                     ...details (see node-page-fields.md) }, ... },
  "lineage":      { edges:[{source,target}], parents:{id:[...]}, children:{id:[...]} },
  "columnLineage":{ "<unique_id>.<column>": [{node, column}, ...], ... },
  "erd":          { nodes:[{id,label,database,schema_name,resource_type,
                            columns:[{name,data_type,is_primary_key,is_foreign_key,description}]}],
                    edges:[{id,from_id,to_id,from_columns,to_columns,label,
                            relationship_type,cardinality}] },
  "tree":         { byDatabase: { db: { schema: [ids...] } } },
  "health":       { enabled, dimensions, testResults, note? },
  "columnLineageMeta": { skipped },
  "readme":       "<markdown rendered on the overview, or ''>"
}
```

- `metadata.erd_algo` is the dbterd algorithm used for ERD detection (the demo's
  `model_contract`, else dbterd's default `test_relationship`); the graph app
  shows it when a per-node ERD has no relationships. `metadata.logo`/`favicon` are
  deployed asset URLs, present only when overridden in `dbdocs.yml`.

- `nodes` is keyed by dbt `unique_id` and covers every resource type but
  macros — `dbdocs/extract/nodes.py` (`build_nodes`).
- `tree.byDatabase` is the `database → schema → [ids]` nav tree
  (`build_tree`).
- `lineage` is the node-level DAG over surfaced nodes —
  `dbdocs/extract/graph.py` (`LineageGraph`).
- `columnLineage` comes from `dbt.column_lineage` with the info schema, when dbt wrote
  rows. Otherwise it is built per model from its **compiled** SQL via sqlglot —
  `dbdocs/extract/column_lineage.py` (`ColumnLineageExtractor`), with the
  vendored lineage engine in `dbdocs/extract/_sqlglot_lineage.py`. The dialect
  defaults to the artifact's `adapter_type` (override via `--dialect` /
  `dbdocs.yml`). Extraction is fail-soft: a model that won't parse is skipped
  and logged, not fatal. The SPA shows it as the upstream and downstream columns of
  a node's Columns table, and as a graph on `#/column`. `columnLineageMeta.skipped`
  counts what sqlglot could not parse; it is 0 when the lineage is dbt's own, which can
  miss models too.
- `erd` is structured `{nodes, edges}` carrying dbterd's own field names
  (`schema_name`, `data_type`, `from_id`/`to_id`, `relationship_type`,
  `cardinality`). `nodes` are entities with their columns (`is_primary_key` /
  `is_foreign_key` flags), `edges` are foreign-key relationships — `from_id` is
  the FK/child side, `to_id` the referenced/parent side, both keyed by dbt
  `unique_id`. Built by `dbdocs/extract/erd.py` (`build_erd` /
  `build_erd_data`), which runs dbterd's built-in `json` target (emits
  `{nodes, edges, metadata}`). The React Flow bundle derives the DAG from
  `lineage` and both ERD surfaces (overview + per-node) from `erd` via
  `@datnguye/erd-flow`'s `ErdPayload` contract.

## Payload (external gzip — `dbdocs/site/inject.py` + `builder.generate`)

The data dict is **never inlined**. `generate` serializes it once (`sort_keys=True`,
compact) and writes two files: `dbdocs-data.json.gz` (the gzipped payload the SPA
fetches, written with `gzip.compress(payload, mtime=0)` so the bytes are
reproducible) and `dbdocs-data.json` (the plain debug dump — pipe through `jq`).
`inject.strip_marker` removes the `<!-- DBDOCS_DATA -->` placeholder from the
staged `index.html`. The SPA's `data.js` (`loadData`) resolves the payload in
order: `dbdocs-data.json.gz` (decompressed via the browser-native
`DecompressionStream`) → plain `dbdocs-data.json` fallback; it then sets
`window.dbdocsData` so the React Flow graph bundle (a separate app) can read it.
Because the data loads over HTTP, the site must be **served** — `file://` won't
fetch it.

## Escaping

dbt column descriptions can hold newlines. `_column_entry` in `nodes.py` turns `\n` into `<br>` before they reach the site: keep that when you touch node records.
