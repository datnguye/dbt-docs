---
type: pattern
tags: [pattern]
---
# Static REST /api/v1 surface

## Theory

`generate()` writes a static, addressable JSON API tree under `<output_dir>/api/v1/`
from the **same `data` dict** assembled for the SPA payload — not a second render
path. It gives external consumers a stable, addressable JSON API: any static host
serves the files as-is, and AI agents / MCP servers can fetch them headless
without parsing HTML.

Layout:

- `api/v1/schema/` — four JSON Schema (draft 2020-12) files, one per doc type,
  written from the `SCHEMA_FILES` dict in `dbdocs/site/api_schema.py`. They are
  hand-authored module-level literals (not generated from runtime data) so they
  are the normative contract. Schemas use `additionalProperties: true` on
  extension points so per-resource-type sub-dicts and future fields never fail
  validation.
- `api/v1/index.json` — entry-point index: `{$schema, metadata, counts,
  generated_at, nodes: [{$schema, id, name, label, resource_type, database,
  schema, description, node_url}]}`. `node_url` is relative (`nodes/<id>.json`)
  so the tree works on any base path.
- `api/v1/nodes/<unique_id>.json` — one file per node: the full node record
  enriched with `depends_on` (the node's parents list from `lineage.parents`),
  `referenced_by` (children), `columnLineage` (this node's upstream columns slice
  of `data["columnLineage"]`), and `column_referenced_by` (this node's downstream
  columns slice — which other columns depend on this node's columns). Both slices
  are bucketed by node id **once** up front (reusing `_index_column_lineage` on
  the upstream map and on `_invert_column_lineage(...)` for the downstream map),
  keeping `_write_api` linear on a 3000-model project instead of O(N²).
  Self-contained for an agent: single fetch, both directions, no graph traversal.
- `api/v1/lineage.json` — `{$schema, ...data["lineage"]}` (edges, parents, children).
- `api/v1/health.json` — `{$schema, ...data["health"]}`.
- `api/v1/column-lineage.json` — whole-graph column lineage: `{$schema, skipped, edges, children}`.
  `edges` is the upstream map verbatim (each key lists what it derives from);
  `children` is its inversion built by `_invert_column_lineage` (each upstream
  column lists the downstream columns that depend on it — the impact-analysis
  direction, mirroring `lineage.children` at the node level). `skipped` is the
  count of models `ColumnLineageExtractor` could not parse, captured in
  `data["columnLineageMeta"]["skipped"]` — a sibling key of `data["columnLineage"]`
  (not inside it, since the flat map's keys are all `unique_id.column`; mixing in
  a meta key would corrupt per-node bucketing).

`_invert_column_lineage(flat_map)` is a module-level pure helper O(edges): for
every `src.col → [{node, column}...]`, it appends `{node: owner, column: col}` to
`children["<upstream_node>.<upstream_col>"]`. The SPA's `normalize()` ignores
`columnLineageMeta` (it's not in the normalized shape) without crashing.

Every emitted doc carries a **relative `$schema` self-pointer** (e.g.
`"schema/index.schema.json"` for index.json, `"../schema/node.schema.json"` for
per-node files) so any JSON-Schema-aware tool can validate docs without a
network round-trip and the pointers survive versioned/aliased deploy base paths.
All files use `_serialize()` — the same deterministic serialization (compact
separators, `sort_keys=True`, `_json_default`) as the main gzip payload, so
output is reproducible across runs. The api/ dir is created after the
`rmtree`+`copytree` bundle stage so it is never clobbered by re-runs; it is
generated at runtime, not shipped in the wheel (the `pyproject.toml` artifacts
glob covers only `dbdocs/site/bundle/**/*`). Unique_ids that contain `/` or `\`
are skipped with a warning — dbt unique_ids never contain them, but the guard
prevents any path-traversal write.

A **drift test** wired into the 100%-coverage gate validates that every emitted
doc passes `Draft202012Validator.validate()` against its schema, that each schema
is itself valid (`check_schema`), and that the `SCHEMA_FILES` constants exactly
match what was written on disk — so a data-dict shape change that breaks the
schema surfaces as a test failure before a release.

## Example

```python
# dbdocs/site/api_schema.py — hand-authored normative schema literals
COLUMN_LINEAGE_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "column-lineage.schema.json",
    "required": ["$schema", "skipped", "edges", "children"],
    # edges / children: additionalProperties → array of {node, column} items
}
SCHEMA_FILES: dict = {
    "index.schema.json": INDEX_SCHEMA,
    "node.schema.json": NODE_SCHEMA,
    "lineage.schema.json": LINEAGE_SCHEMA,
    "health.schema.json": HEALTH_SCHEMA,
    "column-lineage.schema.json": COLUMN_LINEAGE_SCHEMA,
}

# dbdocs/site/builder.py — _invert_column_lineage: O(edges) downstream map
def _invert_column_lineage(column_lineage: dict) -> dict:
    children: dict = {}
    for key, upstream_refs in column_lineage.items():
        owner_node, owner_col = str(key).rsplit(".", 1)
        for ref in upstream_refs:
            upstream_key = f"{ref['node']}.{ref['column']}"
            children.setdefault(upstream_key, []).append({"node": owner_node, "column": owner_col})
    return children

# build_data(): capture extractor instance to read .skipped after .extract()
cl_extractor = ColumnLineageExtractor(manifest, catalog, dialect=dialect)
column_lineage = cl_extractor.extract()
data["columnLineageMeta"] = {"skipped": cl_extractor.skipped}

# _write_api(): bucket both directions once; write column-lineage.json
inverted_column_lineage = _invert_column_lineage(raw_column_lineage)
column_referenced_by_node = _index_column_lineage(inverted_column_lineage)
# enriched["column_referenced_by"] = column_referenced_by_node.get(node_id, {})
column_lineage_doc = {
    "$schema": "schema/column-lineage.schema.json",
    "skipped": column_lineage_meta.get("skipped", 0),
    "edges": raw_column_lineage,
    "children": inverted_column_lineage,
}
```

- `dbdocs/site/llms_txt.py` — `render` writes `llms.txt`, the agent guide to this tree; `NODE_FIELDS` and its links are tested against a generated site, so a renamed field or file fails there
- `dbdocs/site/api_schema.py` — `INDEX_SCHEMA`, `NODE_SCHEMA` (`column_referenced_by`), `LINEAGE_SCHEMA`, `HEALTH_SCHEMA`, `_COLUMN_REF_ITEM`, `COLUMN_LINEAGE_SCHEMA`, `SCHEMA_FILES`
- `dbdocs/site/builder.py` — `_UNSAFE_ID_CHARS`, `def _index_column_lineage`, `def _invert_column_lineage`, `def _serialize`, `def _write_api`, `def generate`, `def build_data` (`cl_extractor`, `columnLineageMeta`)
- `pyproject.toml` — `jsonschema>=4.20` in the `dev` dependency group
- `tests/unit/site/test_builder.py` — `test_generate_writes_api_v1_files`, `test_api_index_lists_all_nodes`, `test_api_per_node_file_is_self_contained`, `test_api_output_is_deterministic`, `test_api_unsafe_id_skipped`, `test_api_schema_files_are_written`, `test_api_schema_files_are_valid_draft2020`, `test_api_doc_schema_pointer_exists`, `test_api_node_doc_schema_pointer_exists`, `test_api_doc_validates_against_schema`, `test_api_node_docs_validate_against_node_schema`, `test_api_schema_literals_match_emitted_files`, `test_invert_column_lineage_*`, `test_build_data_has_column_lineage_meta`, `test_generate_writes_column_lineage_json`, `test_column_lineage_json_*`, `test_api_per_node_has_column_referenced_by`, `test_api_per_node_column_referenced_by_slice`, `test_api_node_docs_with_column_referenced_by_validate_against_schema`
