---
type: knowledge
tags: [knowledge]
---
# Sidebar tabs and DAG bands

Both show the same 3 bands: Catalog, Semantic, Other. The membership rule is in [layer bands](../patterns/layer-bands.md); these are the traps.

- Typeless nodes carry an empty `database` and `schema`. Don't invent a database such as "Semantic Layer" to place them in the tree: it ends up on their page as if it were real.
- One tab per resource type was tried and is too noisy for a project with a few of each. Types are sections inside a tab.
- `localStorage["dbdocs-nav-tab"]` may hold any old value; an unknown one means `catalog`.
- `renderSidebarBody` rebuilds the panel, so it marks the open node again (`markActiveNode`). Any new way to rebuild the panel must go through it.
- `layerMountedRef` in `GraphApp` keeps the effect that resets the type filter from running on mount, which would wipe the filter in the address.
- A `#/dag` address without `layer` means `catalog`, and `buildDagHash` leaves the default out.
- Nodes that aren't models carry a short badge (`LineageNode.tsx`), because a focused graph mixes bands.
