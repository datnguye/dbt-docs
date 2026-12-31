---
type: pattern
tags: [pattern]
---
# Manifest-base columns, catalog-enriched

## Theory

A node's columns come from the **manifest** (the dbt YAML decides which columns
are documented and carries their description/tags/`data_type`); the **catalog**
only *enriches* — it supplies the warehouse-confirmed type and appends any
columns the manifest never documented. It never replaces the manifest, so a model
absent from a stale/partial `catalog.json` still renders every documented column
(just without a warehouse type). Manifest columns come first in manifest order;
catalog-only columns are appended. The catalog keys columns by the warehouse's
casing (Snowflake upper-cases them) while the manifest keeps the modeled casing,
so the type lookup is **case-insensitive** and the displayed name stays the
manifest's casing. Type falls back to the manifest `data_type` when the catalog
has no entry. Don't reintroduce a catalog-driven loop that drops manifest columns
when the catalog is empty.

Each column record also carries its **defined dbt data tests** (e.g.
`not_null`, `unique`, `accepted_values`) as a sorted `tests: [test_type, ...]`
list. The list is built once per `build_nodes` call by
`build_column_tests_index(manifest)` (in `dbdocs/extract/tests_index.py`), which
scans every `test.*` node that has both an `attached_node` and a `column_name`
and groups test types by column, lowercase. The same primitive,
`manifest_test_node_metadata(node)`, is shared with `HealthCheckExtractor` —
both consumers read `test_metadata.name`, `attached_node`, and `column_name`
from a manifest test node through this single helper. Table-level tests (no
`column_name`) are intentionally excluded from the per-column index.

A companion helper, `manifest_test_node_details(node)`, extracts the
`(description, kwargs)` the SPA shows on the per-model Tests table —
`description` is the test's YAML docstring and `kwargs` is the user-supplied
`test_metadata.kwargs` (e.g. `accepted_values: [...]`) minus the `_KWARGS_HIDE`
noise keys (model/column already shown, plus severity/where/limit/warn_if/
error_if). It is read by `HealthCheckExtractor._resolve_details` so the test
detail and the per-column index stay one definition.

## Example

```python
# dbdocs/extract/nodes.py — manifest-base columns, catalog type enriches (case-insensitive);
# column_tests (from build_column_tests_index) annotates each column with its defined tests
catalog_by_lower = {str(name).lower(): col for name, col in catalog_columns.items()}
columns = []
seen_lower = set()
for name, manifest_column in manifest_columns.items():
    lower = str(name).lower()
    seen_lower.add(lower)
    catalog_column = catalog_by_lower.get(lower)
    col_type = getattr(catalog_column, "type", None) or getattr(manifest_column, "data_type", None)
    columns.append(_column_entry(name, manifest_column, col_type or "", column_tests.get(lower, [])))
# ... catalog-only columns appended afterwards
```

- `dbdocs/extract/nodes.py` — `def _columns`, `def _column_entry`
- `dbdocs/extract/tests_index.py` — `def build_column_tests_index`, `def manifest_test_node_metadata`, `def manifest_test_node_details`
- `dbdocs/extract/health/extractor.py` — `_resolve_metadata` (imports `manifest_test_node_metadata` + `manifest_test_node_details`)
