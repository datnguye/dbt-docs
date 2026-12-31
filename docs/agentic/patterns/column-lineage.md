---
type: pattern
tags: [pattern]
---
# Fail-soft, parallel column-level lineage

## Theory

`ColumnLineageExtractor` parses each model's **compiled** SQL with sqlglot,
qualifies it against a schema built from the catalog (so `SELECT *` and
unqualified columns resolve), and traces each output column to its source
columns. The heavy lifting lives in a vendored, self-contained lineage module
(`_sqlglot_lineage.py`) so we don't depend on sqlglot's version-unstable internal
lineage API. **Per-model failures are caught, logged, and skipped** — one
unparseable model must never sink the whole `generate`; the run reports how many
were skipped via `self.skipped`.

**Scope is built once per model, not once per column.** Parse + qualify +
`build_scope` is the expensive half of lineage and is identical for every output
column of a model. `_extract_model_columns` calls `prepare_scope(compiled, …)`
once and passes the resulting `scope` to `lineage(column, …, scope=scope)` per
column — turning the per-model cost from `O(columns × parse)` into
`O(parse + columns)`.

**Parallel above a model-count threshold.** `extract()` builds a list of
**picklable** per-model work tuples (`unique_id`, compiled SQL, output columns,
schema dict, dialect, relation index) — never the Pydantic manifest/catalog. For
small projects it runs `_extract_model_task` serially; at or above
`_PARALLEL_THRESHOLD` models it fans the (CPU-bound) sqlglot work across a
`ProcessPoolExecutor`. Each worker gets its own pickled copy of the schema, so
sqlglot's in-place qualify mutations can't contaminate other workers — serial and
parallel results are identical. The leaf-mapping helpers (`_map_table`,
`_leaf_columns`) are module-level functions taking the relation index as an arg,
not instance methods, so they pickle cleanly. Don't reintroduce a per-column
re-parse, and don't pass manifest/catalog objects across the process boundary.

## Example

```python
# dbdocs/extract/column_lineage.py — serial under the threshold, pool above it
work = self._work_items()
if not work:
    return {}
if len(work) >= _PARALLEL_THRESHOLD:
    results = self._extract_parallel(work)
else:
    results = (_extract_model_task(item) for item in work)

# _extract_model_columns: scope built once, reused per column
scope = prepare_scope(compiled, schema=schema, dialect=dialect)
for column in output_columns:
    root = lineage(column, compiled, dialect=dialect, scope=scope)
    # ...
```

- `dbdocs/extract/column_lineage.py` — `class ColumnLineageExtractor`, `def extract`, `def _work_items`, `def _extract_parallel`, `_extract_model_task`, `_extract_model_columns`, `_PARALLEL_THRESHOLD`
- `dbdocs/extract/_sqlglot_lineage.py` — `def prepare_scope`, `def lineage`, `def to_node` (vendored; omitted from coverage)
