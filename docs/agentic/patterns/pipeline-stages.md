---
type: pattern
tags: [pattern]
---
# Pipeline-stage package layout

## Theory

The package is grouped by what each module does in the generate pipeline:
`core/` (shared foundation: config, artifact loading, exceptions, logging) →
`extract/` (derive the documentation data from artifacts: nodes, ERDs,
node-level graph, column-level lineage) → `site/` (assemble + publish: the data
dict builder, the external gzip payload, versioned deploy, and the bundled SPA).
`sources/` holds opt-in artifact sources (`--info-schema`) that wrap `site/`'s
`ReportBuilder` (see [Opt-in artifact-source plugin](info-schema-source.md)). The CLI (`cli/`) wires user
commands to `site/`: it picks the builder with `sources.factory.builder_for` and
hands it to `site.deploy.deploy(builder=...)`, so `site/` never imports `sources/`.
`extract/` and `site/` import from `core/`, never the reverse.

## Example

```python
# dbdocs/site/builder.py — site/ imports from core/ and extract/, never the reverse
from dbdocs.core.artifacts import adapter_type, load_artifacts
from dbdocs.core.config import DbDocsConfig, _resolve_within_cwd
from dbdocs.core.log import logger
from dbdocs.extract.column_lineage import ColumnLineageExtractor
from dbdocs.extract.erd import build_erd, build_erd_data, erd_algo
from dbdocs.extract.nodes import build_nodes, build_tree
from dbdocs.site.inject import strip_marker
```

- `dbdocs/core/` — `config.py`, `artifacts.py`, `exceptions.py`, `log.py`
- `dbdocs/extract/` — `nodes.py`, `erd.py`, `graph.py`, `column_lineage.py`
- `dbdocs/site/` — `builder.py`, `inject.py`, `deploy.py`, `bundle/` (the SPA:
  `index.html` + `assets/{js,css,vendor,graph}/`)
- `dbdocs/sources/` — `factory.py` (`builder_for`), `info_schema/`
  (`reader.py`, `synth.py`, `builder.py`)
- `frontend/` — the React Flow graph app (React+TS, Vite), built into the
  committed `dbdocs/site/bundle/assets/graph/`; `src/{components,lib}`,
  `test/{unit,e2e}`, `@/*`→`src/*` path alias
