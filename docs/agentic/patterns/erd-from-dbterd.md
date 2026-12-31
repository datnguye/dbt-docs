---
type: pattern
tags: [pattern]
---
# ERD from dbterd's built-in json target

## Theory

The SPA renders its ERD with React Flow, which needs structured node/edge data
— not the diagram *text* dbterd's other targets emit. dbterd ≥ 1.28 ships a
**built-in, schema-validated `json` target** that emits `{nodes, edges,
metadata}`; `build_erd(target="json")` forces it, and `build_erd_data` maps that
into the SPA's `{nodes, edges}`. Do **not** reintroduce a custom
`@register_target("json")` adapter — dbterd owns this contract now. Two dbterd
quirks `build_erd_data` patches (verify after any dbterd bump with
`task frontend:e2e`):

1. **Short-name edge ids.** With `entity_name_format` configured, dbterd emits
   edge `from_id`/`to_id` as the *formatted entity name* (e.g. `orders`), not the
   full unique_id (e.g. `model.jaffle_shop.orders`). `_resolve_edge_id` resolves
   those back through a `name_to_id` map (built from each node's `name`) so the
   SPA's `source`/`target` always reference a valid node `id`. An id already in
   `node_ids` passes through untouched (the no-`entity_name_format` case).
2. **Missing FK flags.** Some algos (e.g. `model_contract`) don't set
   `is_foreign_key` on node columns even when those columns appear in FK edges.
   `_backfill_fk_flags` sets `is_foreign_key=True` on any column named in an
   edge's `from_columns` (the FK/child side), indexed by node id so it's O(1) per
   column per edge.

**Edge direction is dbterd-native, end to end.** `build_erd_data` carries
dbterd's own field names through unchanged — `from_id` (FK/child), `to_id`
(referenced/parent), `schema_name`, `data_type`, `relationship_type`,
`cardinality` — because that is exactly the `ErdPayload` contract
`@datnguye/erd-flow` renders. `ErdApp`'s `toErdPayload` only maps `label` →
`name` (and applies the schema filter); the package's edges anchor on each
FK column's rendered row and pick the card side from live node positions, so
this repo carries no handle-resolution layer of its own.

## Example

```python
# dbdocs/extract/erd.py — official {nodes, edges}; resolve short names + back-fill FK flags
payload = json.loads(erd.get_erd())
raw_nodes = payload.get("nodes", [])
nodes = [_build_node(n) for n in raw_nodes]
node_ids = {n["id"] for n in nodes}
name_to_id = {n.get("name"): n["id"] for n in raw_nodes if n.get("name")}
edges = [_build_edge(e, i, node_ids, name_to_id) for i, e in enumerate(payload.get("edges", []))]
_backfill_fk_flags(nodes, edges)
return {"nodes": nodes, "edges": edges}
```

- `dbdocs/extract/erd.py` — `def build_erd` (forces `target="json"`), `def build_erd_data`, `def _build_node`, `def _build_edge`, `def _resolve_edge_id`, `def _backfill_fk_flags`
- `frontend/src/components/ErdApp.tsx` — `toErdPayload` (label→`name` mapping + schema filter; the payload otherwise passes through dbterd-native)
- `pyproject.toml` — `dbterd>=1.28` (the built-in `json` target floor)
