---
type: pattern
tags: [pattern]
---
# Windowed graph rendering

## Theory

The React Flow graph app (`frontend/`, React+TS, built into the committed
`assets/graph/` bundle) keeps 1000s-of-models graphs from freezing the browser,
but the **DAG and ERD use different strategies** — don't conflate them:

- **DAG — window before layout.** The DAG renders only a focal node's bounded
  neighborhood (`neighborhood(data, focus, maxDepth)`) or the dropdown-filtered
  set; when unfocused and over `MAX_UNFOCUSED_DAG_NODES`, it shows a "focus a
  node" placeholder instead of laying out every node. `buildDagFlow(data,
  keepIds)` filters to the kept set up front, so dagre never sees the full graph.
- **ERD — render all related tables, lazily.** The ERD is rendered by the shared
  `@datnguye/erd-flow` package's `<ErdFlow>`, hosted by `ErdApp`
  (`frontend/src/components/ErdApp.tsx`), which owns the toolbar, lock button,
  hash sync, and empty states. The package installs from the npm registry
  (`"@datnguye/erd-flow": "^1.0.0"` in `frontend/package.json`). The overview
  ERD has **no cap on related tables**: it lays out every table that has an edge
  (`relatedOnly` hides the unrelated ones once there are more than
  `MAX_ERD_UNRELATED_NODES` tables, and says so in the toolbar; a schema filter or
  focus brings them back), and passes `onlyRenderVisibleElements={isErd}` so React Flow mounts
  just the nodes in the viewport — DOM cost is bounded by what's on screen, not
  by N. Removing that prop would regress this (each ERD card renders a row per
  column, so the lazy render is load-bearing). Focusing a table (search box)
  narrows to its FK neighborhood (`<ErdFlow focus focusDepth={1}>`); the
  per-node ERD (`erd-node`) shows a placeholder naming the configured dbterd
  `erd_algo` (with a docs link) when no relationships are detected.

**Compact only when focused.** `compact={isErd && !!erdFocusId}`: the
*unfocused* overview and the model-page ERD show **every** column; focusing a
table compacts each card to its PK/FK columns plus a passive italic "+N more
columns" row (the package's `hidden_column_count`), so the focused neighborhood
reads at a glance. `collapseColumns={false}` always — dbdocs has no interactive
column-collapse toggle. The layout box mirrors this via `erdEstimateSize`
(fixed 230px wide, `34 + rows×22` tall, the +N row counted). The unfocused-ERD
empty state is **split**: zero ERD nodes shows the `erd_algo` "no relationships
detected" placeholder (`erdNoTables`), while a schema filter that matched
nothing shows "clear the schema filter" (`erdFilterEmpty`) — don't collapse the
two.

**The dbdocs ERD identity is contract.** The theme rides two seams — `ERD_THEME`
maps the SPA's CSS vars onto the package's `--erd-*` tokens (PK pill = `--seed`
via a `.badge-pk` override, FK/focus/selection = `--accent`, edges stay React
Flow gray `#b1b1b7` width 1 / accent 2.5 selected), and `graph.css` restyles the
`.erd-*` card classes (resource-colored 3px top strip per `[data-resource]`,
schema in the header via `showSchema`, hidden icon, sans-serif card + monospace
column names). Edge behavior is pinned by props: `edgePath="smoothstep"`,
`compositeEdges="fan"` (one connector per column pair),
`animateEdge={(e) => e.cardinality === "n1"}`, and `dimOnSelect` (selection
dims everything else). Fit is `{padding: 0.08, maxZoom: 1}` full /
`{padding: 0.12, minZoom: 0.5, maxZoom: 1}` focused, with `refitKey={fullscreen}`
re-fitting after fullscreen toggles. These props and overrides *are* the dbdocs
ERD look — don't swap any of them for the package defaults (a different radial,
cubic edges, dbt-orange icons, an all-monospace card).

**Focused DAG — top-down + tighter fit.** A focused DAG (`isDag && focusId`)
overrides the default left-right dagre rank direction with `"TB"` (top-to-bottom)
via the layout registry's `opts.direction` (the `dagre` engine forwards it to
`rankdir`; the unfocused DAG ignores it), and uses the
tighter `DAG_FIT_FOCUSED` (`padding: 0.2`) for the initial / data-change /
fullscreen fit instead of the full-graph default. Past `MAX_LEGIBLE_FIT_NODES`
nodes `focusedFit` centers on the focus at a readable zoom instead of shrinking the
whole neighborhood to specks. Don't hardcode `rankdir` at the
call site — thread it through `opts.direction` so the engine stays the single
layout authority (see [Pluggable graph layout](graph-layouts.md)).

**`#/erd` jumps to the overview ERD.** The overview ERD lives on the
`renderOverview` page, but `#/erd` is a first-class hash route that renders that
page and then `_scrollToErd()`s the `#erd-heading` into view (and moves focus
there, `preventScroll`, for keyboard/AT users) — scroll target by element id, not
by matching the heading's English text. It carries the same `erd_focus`/
`erd_schema` query params as the overview default branch, so an ERD deep link
round-trips. Its producer is the command palette's "Entity-relationship diagram"
quick action (`action: "erd"`) — there is deliberately **no pinned nav CTA** for
it (the ERD lives on the overview page); `highlightNav` marks the **overview** nav
item active. Don't add a route branch without a producer — an orphaned `#/…` view
is dead UI.

Graph-UI changes need a Node rebuild (`task frontend:build`) of the committed
bundle.

## Example

```typescript
// frontend/src/components/GraphApp.tsx — window before layout; placeholder over the cap
const dagKeep = useMemo(() => {
  if (!isDag) return null;
  if (focusId) return neighborhood(data, focusId);
  const ids = Object.keys(data.nodes ?? {}).filter((id) => {
    const rec = data.nodes[id];
    if (rtype && rec.resource_type !== rtype) return false;
    if (schema && rec.schema !== schema) return false;
    return true;
  });
  if (ids.length > MAX_UNFOCUSED_DAG_NODES) return new Set<string>();
  return new Set(ids);
}, [isDag, focusId, data, rtype, schema]);
```

- `frontend/src/lib/data.ts` — `neighborhood`, `buildDagFlow`
- `frontend/src/components/ErdApp.tsx` — `toErdPayload` (schema filter), `erdEstimateSize`, `ERD_THEME`, `ERD_FIT_FOCUSED`/`ERD_FIT_FULL`, `erdNoTables`, `erdFilterEmpty`, `erdNodeEmpty`, the `<ErdFlow>` prop block (`compact`, `showSchema`, `edgePath`, `compositeEdges`, `animateEdge`, `dimOnSelect`, `onlyRenderVisibleElements`, `refitKey`)
- `frontend/src/graph.css` — the `.dbd-graph .erd-*` override block (top strip, badge pills, edge-hover `--erd-edge-width`)
- `frontend/src/components/GraphApp.tsx` — `MAX_UNFOCUSED_DAG_NODES` (DAG-only), `dagKeep`, `DAG_FIT_FOCUSED`, `dagFitOptions`, `direction: focusId ? "TB" : undefined`
- `frontend/src/lib/layout.ts` — `LayoutEngine` `opts.direction`, `layoutNodes(sized, edges, direction)` (`rankdir` override)
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `route()` `r.view === "erd"` branch, `_scrollToErd` (`#erd-heading` id + focus), `renderOverview` (`erd-heading` id)
- `dbdocs/site/bundle/assets/js/ui/overlays.js` — the "Entity-relationship diagram" quick action (`action: "erd"`) — the `#/erd` producer
- `dbdocs/site/builder.py` / `dbdocs/extract/erd.py` — `erd_algo` (metadata)

**Column lineage — bounded trace.** `#/column/<id>?col=<name>` mounts mode `column`
(`ColumnLineageApp`): one card per model holding only the traced columns, one edge per column
pair. `traceColumn` (`frontend/src/lib/columnLineage.ts`) adds whole hops, nearest first, while
the drawing stays within `MAX_COLUMN_LINEAGE_NODES`; the first hop is always complete and the
number of models left out is shown. It reads `columnLineage` from the payload as is, and compares
column names lower-cased because upstream refs carry the warehouse's casing. `ColumnCardNode`
pans the canvas to a link that gets keyboard focus.
