---
name: spa-site
description: Use when changing how dbdocs assembles or presents the generated single-page-app — the project data dict, the external gzip payload (dbdocs-data.json.gz), the bundled 3-tier vanilla-JS SPA (index.html + assets/js,css,vendor), the React Flow graph bundle (frontend/), the vendored minisearch, or the versioned deploy layout.
---

# The generated single-page-app (SPA)

Read the notes for the part you change:

| Changing | Read |
|---|---|
| The data dict, the config, the payload | `docs/agentic/knowledge/site-payload.md`, `docs/agentic/patterns/one-data-dict.md` |
| The shell (`assets/js`, `assets/css`) | `docs/agentic/knowledge/site-bundle.md`, `docs/agentic/patterns/three-tier-shell.md` |
| A graph (`frontend/`) | `docs/agentic/knowledge/site-bundle.md`, `docs/agentic/patterns/windowed-graphs.md`, `docs/agentic/patterns/graph-layouts.md` |
| A node page | `docs/agentic/patterns/node-sections.md`, `docs/agentic/knowledge/node-page-fields.md` |
| The sidebar or the DAG's bands | `docs/agentic/knowledge/sidebar-and-bands.md` |
| Versions | `docs/agentic/patterns/versioned-deploy.md` |

What the site must do is in `docs/agentic/spec.md`.

## Rules

1. **The SPA owns presentation.** All HTML/CSS/JS lives in the bundle assets; the
   Python only assembles the data dict. Don't render markup in Python.
2. **One data dict.** Add new surface area by extending `build_data()`'s dict and
   reading it in the SPA — pure derivations go in the `service` tier, rendering in
   `ui`. Keep the producer (extract/builder) and the consumer (SPA) in sync, and
   prefer extending the dict over inventing a second hand-off channel.
3. **Graphs are React Flow.** ERDs and the DAG are rendered by the `frontend/`
   React Flow app via `window.dbdocsGraph.mount/unmount`; the data is the
   structured `erd` `{nodes, edges}` from `DbtErd(target="json")`. Don't
   render diagram markup in Python. When you change the
   graph UI, rebuild and **commit** the `assets/graph/` bundle (`task
   frontend:build`).
4. **Assets ship in the wheel.** Anything you add under `dbdocs/site/bundle/`
   (including the committed `assets/graph/` bundle and vendored JS) must be
   covered by the `artifacts` glob in `pyproject.toml`
   (`dbdocs/site/bundle/**/*`), or it won't be packaged.
5. **Escape multiline descriptions.** `nodes.py` replaces `\n` with `<br>` before
   they reach the SPA — preserve that when touching the node records.
6. **Keep the notes true.** A changed key, mode or file changes its note in the same
   change.

## Pulling current docs

Use the context7 MCP for up-to-date `dbterd` (ERD generation), `click` (CLI) and
`@xyflow/react` (React Flow graph) behavior, and for `sqlglot` lineage
internals, before non-trivial integration changes — prefer it over guessing from
training data.
