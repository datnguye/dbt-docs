---
type: pattern
tags: [pattern]
---
# Node detail fields + client-derived dependency lists

## Theory

Each node record in the data dict carries manifest-declared detail fields beyond
the core identity columns: **`materialization`** (from `config.materialized`),
**`meta`** (node-level, falling back to `config.meta`), **`access`**, **`group`**,
**`contract_enforced`** (from `contract.enforced`), **`version`** /
**`latest_version`**, **`owner`** (resolved to a display string: `name` then
`email`), **`original_file_path`**, **`patch_path`**, and **`stats`** (catalog
node stats filtered to `include=True` entries — warehouse statistics like row
count, last modified).

All reads are defensive (`getattr(..., None) or default`) so a missing attribute
on any node type (source, seed, snapshot, exposure) always returns a safe empty
value.

**Depends-on and Referenced-by are never re-shipped in the payload.** The lineage
graph (`DATA.lineage.parents` / `DATA.lineage.children`) is already in the data
dict. `service.js` exposes `dependsOn(id)` and `referencedBy(id)` that derive
these lists client-side — zero payload growth. `ui.js` renders them as chip lists
with resource-type color dots and deep links (`#/node/<id>`).

## Example

```python
# dbdocs/extract/nodes.py — defensive getattr reads; catalog stats filtered to include=True
def _catalog_stats(catalog_node: Any) -> dict:
    raw = getattr(catalog_node, "stats", {}) or {} if catalog_node else {}
    return {
        k: {"label": getattr(v, "label", k), "value": getattr(v, "value", None)}
        for k, v in raw.items()
        if getattr(v, "include", False)
    }

"materialization": getattr(config, "materialized", None) or "",
"meta": getattr(entity, "meta", None) or getattr(config, "meta", None) or {},
"contract_enforced": bool(getattr(contract, "enforced", False)),
"stats": _catalog_stats(catalog_node),
```

```javascript
// dbdocs/site/bundle/assets/js/service/service.js — derive deps from lineage, zero payload growth
export function dependsOn(id) {
  return resolveDeps((DATA.lineage.parents || {})[id]);
}
export function referencedBy(id) {
  return resolveDeps((DATA.lineage.children || {})[id]);
}
```

- `dbdocs/extract/nodes.py` — `_catalog_stats`, `_owner_string`, `_node_record` (all new detail fields)
- `dbdocs/site/bundle/assets/js/service/service.js` — `dependsOn`, `referencedBy`, `resolveDeps` (public — `ui.js` reads it cross-module)
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `nodeDetailsBlock`, `depChipList`, `_depSection` (wraps deps in nodeSection)
- `dbdocs/site/bundle/assets/css/style.css` — `.node-details`, `.dep-chips`, `.dep-chip`
