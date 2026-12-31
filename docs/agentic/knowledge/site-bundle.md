---
type: knowledge
tags: [knowledge]
---
# The bundle: shell and graph app

The rule for the shell is [three tiers](../patterns/three-tier-shell.md); this is where things live and how the shell and the React Flow app meet.

## Bundle layout

The SPA ships in the wheel under `dbdocs/site/bundle/`:

```
dbdocs/site/bundle/
├── index.html                    # the shell (<script type="module">), DBDOCS_DATA marker
└── assets/
    ├── favicon.svg               # dbt-style default favicon (loose; the only one)
    ├── js/                       # the 3-tier ES-module shell SPA (one-way data→service→ui)
    │   ├── app.js                #   thin entry (loose at root): load data → svc.init → ui.boot
    │   ├── data/                 #   tier 1 (foldered)
    │   │   └── data.js           #     fetch + normalize the payload (loadData)
    │   ├── service/              #   tier 2 (foldered)
    │   │   └── service.js        #     pure domain logic over the dict, ZERO DOM
    │   └── ui/                   #   tier 3 (foldered): all DOM rendering
    │       ├── ui.js             #     renderer (nav, search, node pages, drawer); boot/route
    │       ├── dom.js            #     shared DOM primitives (el/clear/icon/KNOWN_ICONS)
    │       └── overlays.js       #     command palette + toasts + shared MiniSearch index
    ├── css/
    │   ├── icons.css             #   the mask glyphs behind icon()
    │   └── style.css             #   dark/light styling + responsive (drawer, tables)
    ├── graph/                    # committed React Flow bundle (built from frontend/)
    │   ├── index.js              #   the @xyflow/react graph app
    │   └── index.css
    └── vendor/                   # committed UMD libs (offline, no CDN)
        ├── minisearch.min.js     #   client-side search index
        └── marked.min.js         #   README markdown rendering
```

`generate` removes the output dir first (`rmtree`) to guarantee a clean build
— no stale assets from a prior run — then `copytree`s this whole dir into
`output_dir`, strips the data marker from `index.html`, copies any custom
`logo`/`favicon` into `assets/`, and writes the external payload files. The shell
loads as `<script type="module" src="assets/js/app.js">`; keep the `service` tier
DOM-free and `ui` the only DOM toucher.

## The graph bundle (React Flow)

The interactive graphs are a separate compiled app under `frontend/` (React +
TypeScript, `@xyflow/react` + `@dagrejs/dagre` for layout), built by **Vite**
into the committed `dbdocs/site/bundle/assets/graph/` bundle.

The vanilla SPA owns navigation; this bundle only renders graphs. The hand-off
is a small global API the bundle exposes from `frontend/src/main.tsx`:

```js
window.dbdocsGraph.mount(el)    // render a React root into el
window.dbdocsGraph.unmount(el)  // tear it down
```

The `ui` tier creates the host element (via `graphMount`); the graph bundle reads
the project data from `window.dbdocsData` (set by `data.js`):

```html
<div id="graph-root" data-mode="dag|erd|erd-node|column" data-focus="<unique_id>">
```

Four **modes** (read from `el.dataset`):

| `data-mode` | Surface                                                   |
|-------------|-----------------------------------------------------------|
| `dag`       | full node-level lineage DAG (from `data.lineage`).        |
| `erd`       | global ERD — all entities + FK edges (from `data.erd`).   |
| `erd-node`  | per-node ERD focused on `data-focus` (table nodes with columns + PK/FK badges). |
| `column`    | one column's trace: `data-focus` is the node, `data-col` the column (from `data.columnLineage`). |

Building the bundle needs **Node** and is only required when you change the
graph UI:

```bash
task frontend:install   # npm install in frontend/
task frontend:build     # tsc + vite build → dbdocs/site/bundle/assets/graph/
```

The output is **committed** (and shipped in the wheel via the
`dbdocs/site/bundle/**/*` artifacts glob), so a plain `dbdocs generate` never
touches Node — it copies the prebuilt bundle like any other asset.

Anything added under `dbdocs/site/bundle/` ships in the wheel through the `dbdocs/site/bundle/**/*` artifacts glob in `pyproject.toml`; outside it, it doesn't.
