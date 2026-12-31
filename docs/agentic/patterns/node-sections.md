---
type: pattern
tags: [pattern]
---
# Collapsible node-page sections (`nodeSection`)

## Theory

Every section on every node page is a native `<details class="node-section">` block returned by `nodeSection(opts)`. The pattern:

- `nodeSection({ id, title, count, defaultOpen, actions, body, nodeId })` returns a `<details id="node-sec-{id}">` whose `<summary>` shows the section title (at h3 visual weight), an optional muted count badge, and any action buttons right-aligned via `margin-left: auto`. Clicking an action stops propagation so it doesn't toggle the section.
- **Per-section copy-link anchor** — when both `nodeId` and `id` are present, `nodeSection` always prepends a `sectionLinkButton(nodeId, id)` to the actions slot (so *every* node-page section gets one, with no per-renderer wiring). It copies a `#/node/<id>?sec=<sectionId>` deep link (the same `?sec=` `focusSection` resolves), is icon-only (the `link` icon), and `.section-link-btn` CSS fades it in on summary hover/focus (always visible while `.copied` or print-hidden).
- **State persistence** — on each `toggle` event, `_setSectionOpen(nodeId, sectionId, open)` writes to `localStorage("dbdocs-node-sections")`: `{ [nodeId]: { [sectionId]: bool }, _order: [nodeId,…] }`, capped at 100 most-recently-touched node ids (LRU by `_order`). On render, `_getSectionOpen(nodeId, sectionId, defaultOpen)` restores the stored state or falls back to the render-time default.
- **Expand all / Collapse all** — `expandCollapseBtn()` queries all `.node-section` elements on the page; if any is closed it sets all open; if all are open it closes all. Added to the badges row in `nodePageHeader`. It registers a single capturing `app` `toggle` listener tracked at module scope (`expandCollapseRefresh`); each render and every non-node `route()` removes the prior listener before attaching a new one, so navigating between node pages never leaks accumulating `refresh` closures on the persistent `app` element. The button label (`Expand all`/`Collapse all`) is its own accessible name — no aggregate `aria-expanded` (each `<details>` already exposes its own open state to AT).
- **Deep-link `?sec=<suffix>`** — `route()` calls `focusSection(sec)` which forces `node-sec-{sec}` open and scrolls it into view after layout. `?col=` deep-links also force `node-sec-columns` open via `_forceNodeSectionOpen`.
- **Lazy ERD mount** — the Related ERD section starts open; its `<details>` `toggle` listener mounts the React Flow bundle on the first open and reuses the host thereafter. Navigation away cleans up via the existing `unmountGraph()` at the top of `route()`.
- **Long lists are capped, not dropped** — health rule rows (`HEALTH_ROWS_SHOWN`) and a
  column's lineage chips (`LINEAGE_CHIPS_SHOWN`) end in a `showMoreButton` that appends the
  rest and moves focus to the first revealed link. Sidebar schemas start closed past
  `NAV_OPEN_SCHEMAS_MAX` nodes; `highlightNav` opens the active node's schema.
- **Heavy sections mount or start late** — Related ERD mounts on its first open, Transformation logic starts closed; all data-bearing sections (Details, Depends on, Referenced by, Columns, Tests) start open when non-empty.
- **Scroll-spy active section** — on a node page, `_initSectionObserver()` wires an `IntersectionObserver` (rooted on `app`) over each open `details.node-section > summary`; the section currently in view carries `section-in-view`, which tints its summary with `--accent` (CSS `details.node-section.section-in-view > summary`). A capturing `toggle` listener (`sectionObserverRefresh`) re-observes summaries as sections open. Both the observer and that listener are torn down at the top of `route()` (alongside `expandCollapseRefresh`) so navigating between node pages never leaks observers or listeners on the persistent `app`. Guarded behind `window.IntersectionObserver` (no-op when absent).

## Example

```javascript
// dbdocs/site/bundle/assets/js/ui/ui.js — nodeSection factory; state persistence
function nodeSection(opts) {
  var isOpen = _getSectionOpen(opts.nodeId, opts.id, !!opts.defaultOpen);
  var summary = el("summary", { class: "node-section-summary" }, [
    el("span", { class: "node-section-title" }, [opts.title]),
    /* count badge, actions (stopPropagation-guarded) */
  ]);
  var details = el("details", { class: "node-section", id: "node-sec-" + opts.id, ...(isOpen ? {open:""} : {}) }, [summary, body]);
  details.addEventListener("toggle", function () {
    _setSectionOpen(opts.nodeId, opts.id, details.open);
  });
  return details;
}

// _erdSection: lazy mount (mount on first open)
function _erdSection(n) {
  var host = el("div", { class: "erd-section-host" });
  var mounted = false;
  var sec = nodeSection({ nodeId: n.id, id: "erd", title: "Related ERD", defaultOpen: true, body: host });
  sec.addEventListener("toggle", function () {
    if (sec.open && !mounted) { mounted = true; host.appendChild(graphMount("erd-node", n.id)); }
  });
  return sec;
}
```

**`renderPhysicalNode` section order and defaults:**

| Section id | Title | Default | Count |
|---|---|---|---|
| `details` | Details | open | — |
| `columns` | Columns | open | `columnCount(n)` |
| `tests` | Tests | open if non-empty | `testResultsForNode(id).summary.total` |
| `erd` | Related ERD | open | — |
| `depends-on` | Depends on | open if non-empty | N upstream |
| `referenced-by` | Referenced by | open if non-empty | N downstream |
| `sql` | Transformation logic | **closed** | — |
| (inside sql) `macros` | Macros used | **closed** | `macroCount(n)` |

The dependency sections (`depends-on` / `referenced-by`, via `_appendDepsSections`) sit **after** the ERD and **just before** Transformation logic — the columns/tests/ERD detail leads, the graph-derived dependency chip lists trail. Other renderer types (no SQL section) keep deps wherever `_appendDepsSections` is called in their renderer.

All other renderer types follow the same open-if-non-empty / always-open-for-primary defaults; none have heavy ERD/SQL sections.

- `dbdocs/site/bundle/assets/js/ui/ui.js` — `nodeSection`, `sectionLinkButton`, `_getSectionOpen`, `_setSectionOpen`, `_loadSectionState`, `_saveSectionState`, `expandCollapseBtn`, `focusSection`, `_forceNodeSectionOpen`, `_initSectionObserver` (scroll-spy + `sectionObserverRefresh`), `_depSection`, `_appendDepsSections`, `_physicalDetailsSection`, `_columnsSection`, `_testsSection`, `_erdSection`, `_sqlSection`, `renderPhysicalNode`, `renderCodeOnlyNode`, `renderMetricNode`, `renderSemanticModelNode`, `renderSavedQueryNode`, `renderUnitTestNode`, `renderExposureNode`
- `dbdocs/site/bundle/assets/js/service/service.js` — `columnCount`, `macroCount`
- `dbdocs/site/bundle/assets/css/style.css` — `details.node-section`, `.node-section-summary`, `.node-section-title`, `.node-section-count`, `.node-section-summary-actions`, `.section-link-btn`, `.section-in-view`, `.node-section-body`, `.expand-collapse-btn`, `.erd-section-host`, `@media print`
