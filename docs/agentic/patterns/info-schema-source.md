---
type: pattern
tags: [pattern]
---
# Opt-in artifact-source plugin (info\_schema)

## Theory

dbt 2.0 writes a versioned parquet information schema (`target/info_schema/v1/*.parquet`,
public contract `dbt.*` + `dbt_rt.*`). `--info-schema` (or `info_schema: true`) makes it
the **base** artifact source, with any `manifest.json` / `catalog.json` /
`run_results.json` present as **enrichment**. The plugin does not add a second render
path: it synthesizes standard manifest v12 / catalog v1 / run_results v6 into a temp
staging dir and runs the **unchanged** `ReportBuilder.build_data` on it, so every
extractor, dbterd and the API tree stay untouched. `builder_for(config)`
(`dbdocs/sources/factory.py`) is the only switch: flag off returns a plain
`ReportBuilder` (same code path, same output); flag on loads
`dbdocs.sources.info_schema.builder` through `importlib.import_module`, so DuckDB stays an
optional extra (`dbdocs[info-schema]`) without an in-function import, and a
`ModuleNotFoundError` for `duckdb` (only — any other missing module re-raises)
becomes `DbDocsConfigError`. The CLI calls `builder_for` for both `generate` and
`deploy` and passes the result into `deploy(builder=...)`; `site/` never imports
`sources/`.

One merge rule, applied per record and field in `synth.py`: the parquet set decides
which records exist, a non-empty parquet value wins, and the matching JSON record fills
what parquet left empty. Column types are the exception: catalog.json type, then
`data_type_actual`, then the declared type, then `data_type_inferred` (Arrow form such as
`Int64`, weaker than a warehouse type). Staged unit-test checksums are flattened to a
string because v12 declares a string while dbt 2.0 emits an object. Parquet keeps run
history, so `build_run_results` takes the latest invocation that contains tests (chosen from
the result rows: dbt can omit a run from `dbt_rt.invocations`) rather than the last (possibly test-less) `run_results.json`.

`columnLineage` comes from `dbt.column_lineage` when it has value rows: the builder passes
it to `build_data(column_lineage)`, which then skips the CPU-heavy sqlglot pass entirely (parent to child, remapped to `{"node.col": [{node, column}]}`, deduplicated and sorted
by `(node, column)`); an empty table keeps the sqlglot result. Only **value lineage** is
kept: rows with `evolution = "scan"` (`_READ_ONLY_EVOLUTIONS` — a join, filter or grouping
key that is read but doesn't feed the column's value) are dropped, so the lineage means the
same thing as the sqlglot path's. Don't count `scan` rows as lineage. `metadata.artifact_source` is `"info_schema"`. `InfoSchemaReader.table`
drops `enabled = false` rows (the parquet lists disabled resources; the manifest doesn't), and
singular tests are staged with `meta.ignore_in_erd` because dbterd matches relationship tests by
name. An explicit opt-in with a
missing directory or an unsupported `dbt.project.schema_version` raises
`DbDocsConfigError` instead of silently falling back to JSON.

## Example

```python
# dbdocs/sources/factory.py
if not config.info_schema:
    return ReportBuilder(config)
module = importlib.import_module(INFO_SCHEMA_BUILDER_MODULE)
return module.InfoSchemaReportBuilder(config)

# dbdocs/sources/info_schema/builder.py
staged = ReportBuilder(replace(self.config, target_dir=staging, run_results=None))
data = staged.build_data(column_lineage)
```

- `dbdocs/sources/factory.py` — `builder_for`
- `dbdocs/sources/info_schema/builder.py` — `InfoSchemaReportBuilder`
- `dbdocs/sources/info_schema/reader.py` — `InfoSchemaReader`
- `dbdocs/sources/info_schema/synth.py` — `build_manifest`, `build_catalog`, `build_run_results`, `column_lineage`, `_READ_ONLY_EVOLUTIONS`, `_fill`; JSON-text columns decode through artifact-parser's `decode_json_column` (one definition — don't re-add a local copy)
- `dbdocs/core/config.py` — `info_schema`, `info_schema_dir`, `info_schema_path`
- `dbdocs/cli/main.py` — `info_schema_options`, `_apply_info_schema` (on `generate` and `deploy`), `builder_for(config)` passed as `deploy(builder=...)`
- `dbdocs/site/deploy.py` — `def deploy` (`builder` parameter, default `ReportBuilder(config)`)
- `tests/fixtures/jaffle_shop_v2/` — dbt Fusion 2.0.11 `--generate-info-schema` output (parquet + manifest + run_results, no catalog)
