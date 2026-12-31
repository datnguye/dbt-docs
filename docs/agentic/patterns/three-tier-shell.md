---
type: pattern
tags: [pattern]
---
# SPA 3-tier ES modules (data → service → ui)

## Theory

The bundled shell SPA (vanilla JS, no build step) is split into native ES modules
under `dbdocs/site/bundle/assets/js/`, with a strict one-way dependency
`ui → service → data` (mirroring the Python `core → extract → site` flow):
the data tier loads + normalizes the payload, the service tier is pure domain
logic over the data dict (zero DOM), the ui tier is all DOM rendering, and
`app.js` is the thin entry that wires the three. **Each tier lives in its own
folder** under `assets/js/` — `data/`, `service/`, `ui/` — so the tier boundary is
a directory boundary even when a tier is a single file; only the entry (`app.js`)
sits loose at the `assets/js/` root:

- `data/data.js` — loads + normalizes the payload, re-exposes it on `window.dbdocsData`.
- `service/service.js` — DOM-free domain logic over the data dict.
- `ui/ui.js` (the renderer), `ui/dom.js` (shared DOM primitives:
  `el`/`clear`/`icon`/`KNOWN_ICONS`), `ui/overlays.js` (command palette + toasts +
  the shared MiniSearch index).

Cross-tier imports cross a folder: `app.js` imports `./data/data.js`,
`./service/service.js`, `./ui/ui.js`; the ui-folder files import service as
`../service/service.js` and each other as `./`. Within a tier, add new modules to
that tier's folder (e.g. a new ui module imports its siblings with `./`), not a new
top-level file. `index.html` loads the entry as `<script type="module"
src="assets/js/app.js">`. The vendored UMD libs (`assets/vendor/`, e.g.
minisearch/marked) and the React Flow graph bundle (`assets/graph/`) stay classic
scripts setting globals (`MiniSearch`, `marked`, `window.dbdocsGraph`) that the
modules read directly — and `data/data.js` re-exposes the fetched payload on
`window.dbdocsData` so the graph bundle (a separate app) can read it. Keep the
service tier DOM-free and the ui tier the only DOM toucher; no bundler for the
shell. CSS lives under `assets/css/`; only `favicon.svg` sits loose in `assets/`.

## Example

```javascript
// dbdocs/site/bundle/assets/js/app.js — the entry wires the three tiers
import { loadData } from "./data/data.js";
import * as svc from "./service/service.js";
import { boot } from "./ui/ui.js";

loadData().then(function (data) {
  svc.init(data);
  boot();
});
```

- `dbdocs/site/bundle/assets/js/app.js` — the entry (loose at root)
- `dbdocs/site/bundle/assets/js/data/` — `data.js` (data tier)
- `dbdocs/site/bundle/assets/js/service/` — `service.js` (service tier)
- `dbdocs/site/bundle/assets/js/ui/` — `ui.js`, `dom.js`, `overlays.js` (ui tier)
- `dbdocs/site/bundle/index.html` — `<script type="module">` entry
