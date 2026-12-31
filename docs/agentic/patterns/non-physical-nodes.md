---
type: pattern
tags: [pattern]
---
# First-class non-physical resource nodes

## Theory

Every dbt resource type that a user would want to navigate — metrics, semantic
models, saved queries, unit tests, exposures, analyses, and operations — is a
first-class entry in the `nodes` dict, not just a count. `build_nodes`
(`dbdocs/extract/nodes.py`) handles two categories:

**Physical resources** (models, seeds, snapshots, sources, analyses, operations)
are emitted through `_node_record`, which carries database/schema from the
manifest and the full column/code/stats envelope. Analyses and operations share
the same envelope but always receive `catalog_node=None` (they have no catalog
entry).

**Typeless resources** (metrics, semantic_models, saved_queries, unit_tests,
exposures) live in their own `manifest.<collection>` mappings and are emitted by
dedicated builder functions (`_metric_record`, `_semantic_model_record`,
`_saved_query_record`, `_unit_test_record`, `_exposure_record`). Each wraps
`_base_envelope` (id, name, label, resource_type, package, description, tags,
meta) and adds a type-specific payload sub-dict keyed by resource_type (e.g.
`metric: {type, label, filter, type_params}`, `exposure: {type, owner_name,
owner_email, maturity, url}`). Since they have no real database/schema they carry
`database=""` / `schema=""` and are **excluded from `build_tree`**. Navigation is
via a horizontal **resource-type tab strip** in the sidebar (not a fake db bucket).

**Sidebar 3-tab strip.** The sidebar mirrors the same three bands as the graph's
[Layer-band DAG filter](layer-bands.md) — `catalog`, `semantic` (the dbt Semantic Layer proper:
metrics/semantic models/saved queries), and `other` (typeless non-SL: unit
tests/exposures). `service.js` exposes `resourceTabs()` (up to 3 entries:
`{key:"catalog", ...}` always, plus `{key:"semantic", ...}` / `{key:"other", ...}`
each when its band has any node), `navSections(tabKey)` (ordered
`[{rtype, label, count, ids}]` for the non-empty types in that band), and
`tabForRtype(rtype)` (which band a resource type lives under). The band membership
lives once in `_SEMANTIC_TYPES`/`_OTHER_TYPES`/`_CATALOG_RTYPES` — **don't** put
unit_test/exposure under semantic. `ui.js` builds a `<div role="tablist">` with
`<button role="tab">` elements; the active tab is persisted via
`localStorage("dbdocs-nav-tab")` — valid values are `"catalog"`, `"semantic"`, and
`"other"` (`_NAV_TAB_KEYS`); any other stored value (e.g. an old per-type key)
falls back to `"catalog"`. The catalog tab renders the db→schema tree
(`_buildCatalogPanel`); a typeless tab renders one `<details open>` per section
(`_buildTypelessPanel(tabKey)`, same `nav-section nav-sl-section` idiom). On a
deep-link to a typeless node, `highlightNav` auto-switches to
`svc.tabForRtype(n.resource_type)` and force-opens the matching sub-section.
`filterNav` filters both the db-tree schema groups and the typeless sub-sections.

**`LineageGraph`** includes all surfaced types in its default node_ids so that
`parents`/`children` maps — consumed by `dependsOn`/`referencedBy` in the SPA —
resolve cross-type edges (e.g. metric → semantic_model → model). The visual DAG
is unchanged because the graph bundle's `data-rtype` filter drops non-physical
nodes from the rendered view. Macros are excluded from both nodes and the
lineage graph: a real project carries hundreds of package-vendor macros that
would flood the nav, and macros already render inline under models that depend on
them via `macros_used`.

**`service.js`** extends `RTYPE_ORDER` to rank the new types after physical ones
(analysis/operation before semantic-layer types), so `sortedNodeIds` never
returns `undefined`. Payload accessors (`metricPayload`, `semanticModelPayload`,
etc.) are DOM-free pure functions in the service tier.

**`ui.js renderNode`** dispatches by `resource_type` before the existing physical
branch: each new type gets a dedicated render function (`renderMetricNode`,
`renderSemanticModelNode`, `renderSavedQueryNode`, `renderUnitTestNode`,
`renderExposureNode`) plus a shared `renderCodeOnlyNode` for analysis/operation.
Physical resources (model, source, seed, snapshot) route to the renamed
`renderPhysicalNode` — behavior unchanged. New pages reuse `el`, `icon`,
`codeTabs`, and `nodeDepsBlock`; they do not render columns, tests, or an ERD
panel (types that have none of those). **Duplicate "Depends on" rule:** never call
`depChips(n.depends_on_nodes, …)` on typeless nodes — `nodeDepsBlock(n)` already
shows both upstream (`dependsOn`) and downstream (`referencedBy`) from the lineage
graph. Using both was a bug that rendered the section twice.

The `COLLECTION_ATTRS` dict (maps id-prefix → manifest attribute name, e.g.
`"saved_query." → "saved_queries"`) is the single authoritative mapping shared
between `nodes.py` (emit loop) and `graph.py` (default node_ids + _lookup).
It lives in `core/artifacts.py` alongside `NODE_PREFIXES` and `CODE_ONLY_PREFIXES`
so that both modules import it from `core` — never from each other. Don't derive
attribute names by string mutation — `saved_query.rstrip(".") + "s"` produces
`saved_querys`, not `saved_queries`.

## Example

```python
# dbdocs/core/artifacts.py — public constants shared across extract modules
CODE_ONLY_PREFIXES = ("analysis.", "operation.")
COLLECTION_ATTRS: "dict[str, str]" = {
    "metric.": "metrics",
    "semantic_model.": "semantic_models",
    "saved_query.": "saved_queries",
    "unit_test.": "unit_tests",
    "exposure.": "exposures",
}
```

```python
# dbdocs/extract/nodes.py — typeless resources carry empty database/schema; excluded from tree
_PHYSICAL_PREFIXES = NODE_PREFIXES + CODE_ONLY_PREFIXES + ("source.",)

# _metric_record — base envelope + type-specific payload; no synthetic db/schema
record = _base_envelope(unique_id, entity, "metric")
record["database"] = ""
record["schema"] = ""
record["metric"] = { "type": ..., "label": ..., "filter": ..., "type_params": ... }

# build_tree — skips any id not starting with a physical prefix
def build_tree(nodes):
    for unique_id, record in nodes.items():
        if not str(unique_id).startswith(_PHYSICAL_PREFIXES):
            continue
        # ... only physical nodes reach the db/schema grouping
```

```javascript
// service.js — resourceTabs for the sidebar 3-tab strip
export function resourceTabs() {
  // [{key:"catalog", label:"Catalog", count:N}, {key:"semantic", ...}, {key:"other", ...}]
  // semantic / other tabs are omitted when their band count == 0
}
export function navSections(tabKey) { /* [{rtype, label, count, ids}] for the band */ }
export function tabForRtype(rtype) { /* "semantic" | "other" | "catalog" */ }
export function isCatalogNode(id) { /* true for physical rtypes */ }

// ui.js — tab strip with keyboard nav + localStorage persistence
export function buildNav() {
  // ... nav-cta links (overview/dag/health) ...
  // tabStrip: role="tablist", each tab role="tab" aria-selected
  // renderSidebarBody(tabKey): catalog → db tree, else → _buildTypelessPanel(tabKey)
}
function highlightNav(r) {
  if (r.view === "node" && r.id && !svc.isCatalogNode(r.id)) {
    activateNavTab(svc.tabForRtype(n.resource_type)); // auto-switch to the node's band
  }
}
```

- `dbdocs/core/artifacts.py` — `CODE_ONLY_PREFIXES`, `COLLECTION_ATTRS` (public; both modules import from here)
- `dbdocs/extract/nodes.py` — `_PHYSICAL_PREFIXES`, `_COLLECTION_PREFIXES`, `_base_envelope`, `_metric_record`, `_metric_type_params`, `_semantic_model_record`, `_sm_items`, `_saved_query_record`, `_export_item`, `_fixture_rows` (unit-test given/expect data table, capped at `_FIXTURE_ROW_CAP` with the uncapped `total` kept), `_FIXTURE_ROW_CAP`, `_unit_test_given_item`, `_unit_test_record`, `_exposure_record`, `build_nodes` (extended), `build_tree` (physical-only)
- `dbdocs/extract/graph.py` — `_default_node_ids` (extended), `_lookup` (extended)
- `dbdocs/site/bundle/assets/js/service/service.js` — `RTYPE_ORDER` (extended), `_SEMANTIC_TYPES`/`_OTHER_TYPES`/`_TAB_TYPES`/`_CATALOG_RTYPES`, `resourceTabs`, `navSections`, `tabForRtype`, `isCatalogNode`, `metricPayload`, `semanticModelPayload`, `savedQueryPayload`, `unitTestPayload`, `exposurePayload`
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `buildNav` (3-tab strip), `_NAV_TAB_KEYS`, `activateNavTab`, `renderSidebarBody`, `_buildTypelessPanel`, `filterNav`, `highlightNav` (auto-switch via `tabForRtype` + force-open sub-section), `renderNode` (dispatch), `renderPhysicalNode`, `renderCodeOnlyNode`, `renderMetricNode`, `renderSemanticModelNode`, `renderSavedQueryNode`, `renderUnitTestNode` (given/expect data tables via `fixtureBody`), `renderExposureNode`
- `tests/conftest.py` — `metric_entity`, `semantic_model_entity`, `saved_query_entity`, `unit_test_entity`, `exposure_entity`
