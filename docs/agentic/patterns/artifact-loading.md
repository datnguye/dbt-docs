---
type: pattern
tags: [pattern]
---
# Centralized artifact loading + the schema\_ gotcha

## Theory

All dbt-artifact access goes through `dbdocs/core/artifacts.py`: `load_artifacts`
returns dbterd-parsed `(manifest, catalog)` with schema-version relaxation;
`adapter_type` reads the warehouse from metadata (the default sqlglot dialect).
`catalog.json` is **optional** — dbt 2.0's `docs generate` doesn't write it — so
a missing file yields `catalog=None` (with a warning) and every consumer reads it
defensively (`getattr(catalog, "nodes", {}) or {}`), falling back to the manifest
per [Manifest-base columns, catalog-enriched](manifest-base-columns.md). Don't make a catalog-only code
path that dereferences it unguarded. **Critical:** `artifact_parser` aliases the `schema` field to `schema_` to
avoid clobbering Pydantic's `BaseModel.schema()`, so `entity.schema` is a *bound
method*, not the value. Always read `schema_`; `db_schema(entity)` centralizes
that with safe `_unknown` fallbacks. Never read `.schema` off a parsed node.

## Example

```python
# dbdocs/core/artifacts.py — read schema_ (the alias), not .schema (a bound method)
def db_schema(entity: Any) -> "tuple[str, str]":
    database = getattr(entity, "database", None) or UNKNOWN
    schema = getattr(entity, "schema_", None) or UNKNOWN
    return str(database), str(schema)


def load_artifacts(target_path: str) -> "tuple[Any, Any]":
    manifest = file.read_manifest(
        path=target_path, version=artifact_version(target_path, "manifest")
    )
    catalog = file.read_catalog(path=target_path, version=artifact_version(target_path, "catalog"))
    return manifest, catalog
```

- `dbdocs/core/artifacts.py` — `def load_artifacts`, `def adapter_type`, `def db_schema`, `NODE_PREFIXES`
