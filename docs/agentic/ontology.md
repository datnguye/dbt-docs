---
type: ontology
tags: [contract]
---
# Ontology

One vocabulary for the spec, the code, the docs and the site. People read the Term, code uses the Identifier. If a word isn't here, it isn't a concept yet: propose it first.

| Term | Identifier | Definition |
|---|---|---|
| Artifact | `load_artifacts`, `target_dir` | A file dbt writes and dbdocs reads: `manifest.json`, `catalog.json`, `run_results.json` |
| Info schema | `info_schema`, `InfoSchemaReader` | dbt 2.0's parquet information schema, an alternative base to the JSON artifacts |
| Site | `ReportBuilder.generate`, `output_dir` | What a build writes: the shell, the payload and the API |
| Shell | `dbdocs/site/bundle/` | The site's own HTML, CSS and JavaScript, the same for every project |
| Payload | `build_data`, `dbdocs-data.json.gz` | The one data file the shell reads |
| API | `_write_api`, `api/v1/` | The payload as addressable JSON files, for programs |
| Agent guide | `llms_txt`, `llms.txt` | The page that tells an AI agent how to use the API |
| Node | `nodes`, `unique_id` | Anything of the project with a page of its own |
| Resource type | `resource_type`, `rtype` | A node's kind: model, source, seed, metric, … |
| Band | `DagLayer`, `layerTypes`, `resourceTabs` | A group of resource types: Catalog, Semantic or Other |
| DAG | `GraphApp`, `lineage` | The graph of which node depends on which |
| ERD | `ErdApp`, `build_erd_data` | The tables and the relationships between them |
| Focus | `focus`, `resolveFocus` | The node or column a graph is centered on |
| Column lineage | `columnLineage`, `ColumnLineageExtractor` | Which columns a column's value is computed from |
| Column trace | `traceColumn`, `ColumnLineageApp` | One column's lineage drawn in both directions |
| Health Check | `health`, `HealthCheckExtractor` | Findings about the project itself, by dimension |
| Dimension, Rule, Finding | `DIMENSION_RULES`, `register_rule`, `finding` | An area of the Health Check, one check in it, one thing it found |
| Version, Alias | `deploy`, `versions.json` | A published build, and a name that moves between versions |
| Diff | `compare`, `to_markdown` | What changed between two sites, and which columns it affects |
| Affected column | `affects` | A column downstream of a changed one, at any distance |
| Rule plugin | `rules_module`, `dbdocs.health_rules` | Rules a project or package adds to the Health Check |

## Retired terms

`repo_check.py` keeps these out of the product's code, the README, the published docs and `.claude/`.

| Retired | Use |
|---|---|
| `footer_links` | `about_links` |
| `Mermaid` | ERD |
