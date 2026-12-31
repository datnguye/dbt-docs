---
type: pattern
tags: [pattern]
---
# Pluggable graph layout (dagre / radial registry)

## Theory

Both graph surfaces pick a layout **by name from a registry**, not with a
hardcoded `if` — but they use **two registries**, one per app:

- **DAG (local registry).** `frontend/src/lib/layout.ts` defines a
  `LayoutEngine` type (`(sized, edges, opts?{centerId, direction}) =>
  Positions`), a name→engine map, and `registerLayout(name, engine)` /
  `resolveLayout(name)` (falls back to `dagre` for an unknown name). `GraphApp`
  resolves `"dagre"` (hierarchical LR; `opts.direction` flips a focused DAG to
  `"TB"`). The DAG stays dagre — flow direction matters.
- **ERD (erd-flow's registry).** `@datnguye/erd-flow` exposes the same
  `registerLayout(name, engine)` seam; its engines receive **pre-sized** nodes
  (`SizedErdNode`) plus `opts.centerId` and return `LaidOutNode[]`. `ErdApp`
  registers **`"snowflake"`** at module load — an adapter over this repo's
  `radialLayout` (focus/hub at the center, FK neighbors on concentric BFS
  rings) centering on the explicit focus or, unfocused, on `mostConnected(...)`
  — and selects it with `<ErdFlow layout="snowflake">`. The node sizes the
  engine sees come from the `estimateSize` prop (`erdEstimateSize`), so the
  ring math runs on the same fixed 230×(34+22·rows) boxes it always has.

Add a new layout by registering it in the right registry — don't fork the
selection logic, and don't let the ERD fall back to the package's built-in
`radial` (a different, per-component hub-wedge algorithm).

Radial sizing keeps a tall fact table from overlapping a small focus: ring radius
clears the **larger of the neighbor's width/height** half-extent, and the
alternating half-slot angle offset is suppressed for rings of ≤2 (it would stack
the pair vertically over the center).

## Example

```typescript
// frontend/src/lib/layout.ts — DAG engines register by name; resolve picks one
registerLayout("dagre", (sized, edges, opts) => layoutNodes(sized, edges, opts?.direction));

// frontend/src/components/ErdApp.tsx — the ERD snowflake registers into
// erd-flow's registry and is selected by name on the component
const snowflakeEngine: LayoutEngine = (sized, edges, opts) => {
  const center = opts.centerId ?? mostConnected(boxes, layoutEdges);
  const positions = center ? radialLayout(center, boxes, layoutEdges) : new Map();
  // ...project back to LaidOutNode[]
};
registerLayout("snowflake", snowflakeEngine);
<ErdFlow layout="snowflake" estimateSize={erdEstimateSize} ... />
```

- `frontend/src/lib/layout.ts` — `LayoutEngine`, `registerLayout`, `resolveLayout`, `mostConnected`, `radialLayout`, `layoutNodes`
- `frontend/src/components/GraphApp.tsx` — `resolveLayout("dagre")`
- `frontend/src/components/ErdApp.tsx` — `snowflakeEngine`, `registerLayout("snowflake", ...)`, `erdEstimateSize`
