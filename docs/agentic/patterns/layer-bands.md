---
type: pattern
tags: [pattern]
---
# Layer-band DAG filter (catalog / semantic / other / all)

## Theory

The DAG view filters in **two stages from a single layer source of truth**, never
with parallel rtype lists. A `DagLayer` (`"catalog" | "semantic" | "other" |
"all"`) picks a coarse band of resource types; an optional multi-select narrows
within it. The layer→types mapping lives **once** in `frontend/src/lib/data.ts`
as **three disjoint** `ReadonlySet`s:

- `CATALOG_RTYPES` — physical, database/schema-bearing: model/source/seed/
  snapshot/analysis/operation.
- `SEMANTIC_RTYPES` — the dbt **Semantic Layer proper**: metric/semantic_model/
  saved_query (and *only* these three — MetricFlow constructs).
- `OTHER_RTYPES` — typeless resources that are **not** Semantic Layer:
  unit_test/exposure.

`layerTypes(layer)` returns the matching band, or `ALL_RTYPES` (the union) for
`"all"`. The shell SPA's sidebar mirrors the **same** three bands
(`_SEMANTIC_TYPES`/`_OTHER_TYPES`/`_CATALOG_RTYPES` in `service.js`), so the graph
bundle and the sidebar agree on which resource type lands in which band without
duplicating membership. **Don't** lump unit_test/exposure under "semantic" — they
are the `"other"` band. Don't hardcode a layer's types at a call site; read
`layerTypes(layer)`.

`dagKeep` composes the filters in order: a **focused node wins** (its full
`neighborhood(data, focusId)` renders regardless of layer/type so cross-layer
edges stay visible); unfocused, it filters `data.nodes` by `layerTypes(layer)`
**first**, then the multi-select `rtype` Set (when non-empty), then `schema` —
still windowing before layout (over `MAX_UNFOCUSED_DAG_NODES` it returns an empty
Set and shows the placeholder, per [Windowed graph rendering](windowed-graphs.md)). The empty state
is split: `dagTooLarge` (more matches than the cap, the "focus a node" placeholder) vs
`dagFilterEmpty` (nothing matches, "clear the filter") — don't collapse the two.

The controls are real form elements: `LayerControl` is a segmented `<button>`
group of four bands (`aria-pressed`, `role="group"`); `RtypeDropdown` is a
`<button>`-triggered panel of `<label><input type="checkbox">` rows
(`aria-expanded`/`aria-controls`, Escape + click-outside close with focus restored
to the trigger). The `"all"` band renders three labelled groups
(Catalog/Semantic/Other via `CATALOG_ORDER`/`SEMANTIC_ORDER`/`OTHER_ORDER`); a
single band renders one flat list. `rtype` is a `Set<string>`, and
`buildDagHash(focus, rtype, schema, layer)` serializes it as a sorted comma list,
**omitting `layer` when it equals the `"catalog"` default** so common URLs stay
clean; the hash is written via `history.replaceState` (the no-`hashchange` remount
trick). Switching layer resets the `rtype` Set (a stale cross-band type can't
survive the band change), guarded by a mounted-ref so the reset doesn't fire on
initial mount.

Graph-UI changes need a Node rebuild (`task frontend:build`) of the committed
bundle.

## Example

```typescript
// frontend/src/lib/data.ts — one layer→types source of truth, three disjoint bands
export function layerTypes(layer: DagLayer): ReadonlySet<ResourceType> {
  if (layer === "semantic") return SEMANTIC_RTYPES;
  if (layer === "other") return OTHER_RTYPES;
  if (layer === "all") return ALL_RTYPES;
  return CATALOG_RTYPES;
}

// frontend/src/components/GraphApp.tsx — layer band first, then multi-select, then schema
const allowed = layerTypes(layer);
const ids = Object.keys(data.nodes ?? {}).filter((id) => {
  const rec = data.nodes[id];
  if (!allowed.has(rec.resource_type as ResourceType)) return false;
  if (rtype.size > 0 && !rtype.has(rec.resource_type)) return false;
  if (schema && rec.schema !== schema) return false;
  return true;
});
if (ids.length > MAX_UNFOCUSED_DAG_NODES) return new Set<string>();
```

- `frontend/src/lib/types.ts` — `DagLayer`, the extended `ResourceType` union
- `frontend/src/lib/data.ts` — `CATALOG_RTYPES`, `SEMANTIC_RTYPES`, `OTHER_RTYPES`, `layerTypes`, `buildDagFlow`
- `frontend/src/components/GraphApp.tsx` — `LayerControl` (4 bands), `RtypeDropdown`, `CATALOG_ORDER`/`SEMANTIC_ORDER`/`OTHER_ORDER`, `matching`, `dagKeep`, `dagFilterEmpty`/`dagTooLarge`, `buildDagHash`, `MAX_UNFOCUSED_DAG_NODES`
- `frontend/src/main.tsx` — `parseLayer`, `data-layer` dataset → `initialLayer`
- `dbdocs/site/bundle/assets/js/service/service.js` — `_SEMANTIC_TYPES`/`_OTHER_TYPES`/`_CATALOG_RTYPES`, `resourceTabs`, `navSections`, `tabForRtype` (the sidebar mirror)
- `frontend/test/unit/layerTypes.test.ts`, `frontend/test/unit/RtypeDropdown.test.tsx`
