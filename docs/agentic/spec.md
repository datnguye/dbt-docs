---
type: spec
tags: [contract]
---
# dbdocs: product spec

**dbdocs** is a Python CLI that turns the artifacts dbt already wrote into a documentation **site**: a catalog, an entity-relationship diagram, a lineage graph, column-level lineage and a Health Check. It never runs dbt and never connects to a warehouse.

This file is the contract. It says what dbdocs does, in the words of [ontology.md](ontology.md); why is in [decisions.md](decisions.md), how is in [patterns.md](patterns.md). A line marked *(not built yet)* is accepted design the code does not do. Everything else is true today.

- Package `dbdocs`, Python ≥ 3.10, command `dbdocs`. `dbdocs[info-schema]` adds DuckDB for the info schema.
- The site is static files with no remote assets, and works offline behind any static host. It must be served over HTTP: opened from disk it can't fetch its data.
- It stays usable on projects of thousands of models: a build walks the project a fixed number of times, never once per node, and no page draws every node at once. The exception is parsing SQL for column lineage: each model is qualified against the whole project's columns, in parallel past 500 models.

## Commands

| Command | What it does |
|---|---|
| `dbdocs generate` | Reads the artifacts and writes the site to the output directory, replacing what was there |
| `dbdocs serve` | Serves the output directory on `127.0.0.1` (port 8000 unless `--port`); no live reload |
| `dbdocs deploy --version <label>` | Builds one version beside the others (see **Versions**) |
| `dbdocs diff BASE [HEAD]` | Compares two generated sites (see **Diff**) |

- `-c, --config` names the configuration file; without it, `dbdocs.yml` in the working directory is used when present.
- An error dbdocs foresees is one readable line and a non-zero exit, never a traceback. A build that fails this way leaves the previous site alone.

## Configuration

- Every key of `dbdocs.yml` is optional. An unknown key or malformed YAML is an error that names it. `dbdocs.yml.example` lists every key with its default.
- A command-line option wins over the file.
- Relative `target_dir`, `output_dir` and `info_schema_dir` may not leave the working directory: that is an error. Absolute paths are accepted, and so is any path given to `--output-dir`.
- `readme`, `logo`, `favicon` and `run_results` are forgiving: a missing file means the site goes without it, and a path that leaves the working directory is treated as not set.

## Artifacts

- `manifest.json` is required. `catalog.json` and `run_results.json` are optional: without them the site has no warehouse types or statistics, and no test results.
- The manifest decides which columns a node has, in its order. The catalog adds warehouse types and appends columns the manifest doesn't document. Names match whatever their casing.
- **Info schema** (`info_schema: true` or `--info-schema`): dbt 2.0's parquet information schema becomes the base, and any JSON artifacts only fill what it leaves empty. Disabled resources are left out, and so are the unit tests of disabled models. A missing directory, an unsupported schema version or a missing DuckDB is an error, never a silent fall back to JSON.
- With the info schema, a column's type is the catalog's, else the actual, the declared, then the inferred one.
- The info schema keeps every run: test results come from the newest one that ran tests.

## Site

- `index.html` is a small shell; the data is a separate `dbdocs-data.json.gz`, with `dbdocs-data.json` beside it for people. The same artifacts give the same bytes, apart from the generated time.
- Every page, and every filter or focus on it, has an address that can be shared.
- Light and dark themes; the choice is remembered per browser.

| Address | Page |
|---|---|
| `#/` | **Overview**: counts, the ERD, the project's README; `erd_focus` and `erd_schema` filter the ERD |
| `#/node/<id>` | **Node page**; `?col=` goes to a column, `?sec=` to a section |
| `#/dag` | **DAG**; `focus`, `rtype`, `schema` and `layer` filter it |
| `#/erd` | The overview, scrolled to the ERD |
| `#/column/<id>?col=<name>` | **Column trace** |
| `#/health` | **Health Check**, linked once there are findings; `?d=` opens a dimension |
| `#/about` | About: the agent guide, the API's files and the configured links (`show_about: false` hides the link to it) |

### Sidebar and search

- Nodes are grouped in 3 **bands**: Catalog (models, sources, seeds, snapshots, analyses, operations) by database and schema, Semantic (metrics, semantic models, saved queries) and Other (unit tests, exposures). A band without nodes has no tab. Macros and disabled resources have no page.
- Past 200 nodes, schemas start closed. The open node's schema always opens, also after switching tabs or clearing the filter.
- Search covers names, columns, descriptions, tags, relations, packages, macros and SQL, and says why each result matched. Past 2,000 nodes SQL is left out. `type:` and `label:` narrow it. ⌘K / Ctrl K opens the same search with shortcuts to the pages.

### Node page

- Shows what dbt knows: details, columns, tests, the related ERD, dependencies in both directions, and the source and compiled SQL. Sections open and close, are remembered for the last 100 nodes, and each has a link.
- A column shows its type, tags, tests, description, and its direct upstream and downstream columns, 5 at a time.
- A file that belongs to an installed package has no repository link.
- Metrics, semantic models, saved queries, unit tests and exposures have pages of their own kind, linked to what they are built on.

### DAG

- Unfocused, it draws the chosen band; past 400 nodes it asks for a focus or a filter instead.
- Focused, it draws 2 hops each way, top to bottom. Past 25 nodes it opens centered on the focus at a readable zoom.
- A typed name that several nodes share picks the catalog node.

### ERD

- Relationships come from dbterd, by the algorithm in `dbterd.algo`: relationship tests by default, or model contracts.
- Every related table is drawn, with all its columns. Past 100 tables, those without a relationship are hidden, when any has one, and the page says how many; a focus or a schema filter shows them.
- Focusing a table draws its direct neighbors, with key columns only.

### Column lineage

- Lineage is **value lineage**: the columns a column's value is computed from. A column used only in a join, a filter or a grouping is not upstream.
- It comes from dbt when the info schema carries it, else from parsing the compiled SQL in the warehouse's dialect (`dialect` overrides it). A model that can't be parsed is skipped, logged and counted; the build goes on.
- The **column trace** draws everything a column derives from and feeds, one card per model with only the traced columns. Hops are added nearest first while it stays within 60 models; the first hop is always whole, and the page says how many models it left out. A column re-centers the trace, a model name opens its page. The drawing follows the keyboard focus.

### Health Check

- Scores the project on 6 dimensions (testing, modeling, documentation, structure, performance, governance) with the rules of dbt-project-evaluator, from the manifest alone.
- `health` in the configuration sets thresholds and turns off rules or dimensions. A project adds rules with `rules_module`, a package with the `dbdocs.health_rules` entry point. A rule that fails is skipped and logged.
- A rule's findings show 20 at a time. Test results from `run_results.json` show on each node page.

## API

`generate` writes the same data as JSON files under `api/v1/`: `index.json`, `nodes/<id>.json` (with its dependencies and column lineage in both directions), `lineage.json`, `column-lineage.json` and `health.json`. Each names its JSON Schema, which is published beside it.

Beside it, `llms.txt` is the **agent guide**: what the project is, how to answer common questions with the fewest and smallest files, and a relative link to each of them.

## Versions

- `deploy --version` writes `<output_dir>/<label>/` and updates `versions.json`; the site then shows a version switcher. `--alias` copies it to a name that moves, such as `latest`. A version deployed again keeps its aliases. `--delete` removes a version and its aliases. `--title` is the label people see.
- A label has letters, digits, dots, dashes and underscores only.
- The root redirects to the default alias, unless it already has an `index.html`.
- `--push` does the same in the root of the `gh-pages` branch and pushes it. It keeps the versions already there, never forces, and leaves the caller's branch, uncommitted work and output directory alone.

## Diff

- Compares two generated sites; `HEAD` defaults to the output directory. Lists added, removed and changed nodes, as Markdown or JSON (`--format`), to the screen or a file (`-o`).
- A node both sites have counts as changed when its SQL, materialization, access, contract or columns differ. Descriptions, tags and tests are not compared.
- A column of a node both sites have is listed when it was removed, its type changed, or its calculation changed, with every downstream column it reaches.
- An edited macro of the project itself is a change to every node that calls it directly. An upgraded package is not.
- Building into another database or schema is not a change. A comment or the layout of the SQL lists the node as `SQL` changed, but changes no column's calculation.
- For a node the catalog lacks on either side, removed, retyped and new columns are not reported, and the diff says how many models that is.
- As Markdown it fits in one pull-request comment, and names and values taken from a site never act as markup.
- A changed join, filter or grouping lists the model as `SQL` changed, without naming columns.

## GitHub Action

- Its Marketplace name is `dbdocs for dbt`: `dbdocs` belongs to another GitHub account, and the Marketplace refuses such names.
- `uses: datnguye/dbt-docs@<ref>` needs the dbt artifacts already built in the job. Its inputs are `version`, `alias`, `config`, `working-directory` and `token`; all have defaults.
- On a pull request it builds the site, compares it with the published alias, and writes the diff to the job summary and to one comment it keeps up to date. With nothing published yet, or no right to comment, it says so and passes. When the published site can't be fetched it fails.
- On any other event it publishes with `deploy --push`.
