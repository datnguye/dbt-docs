# dbdocs

<p align="center">
  <img src="assets/logo.svg" alt="dbdocs logo" width="220" height="88">
</p>

<p align="center"><b>An alternative dbt docs site — catalog + ERD + column-level lineage + versioned deploys, all in one CLI.</b></p>

Turn your dbt artifacts into a docs site: a browsable catalog, an entity-relationship diagram, an interactive lineage DAG, and **column-level lineage** traced from your compiled SQL — all in one `dbdocs generate`. No database, no build step. Serve it with `dbdocs serve`, or deploy versioned builds anywhere a static host will take them.

[:rocket: Try the live demo](/latest/demo/latest/){ .md-button .md-button--primary target="_blank" }
[:elephant: Large dbt 2.0 demo](/latest/demo-tuva/latest/){ .md-button target="_blank" }
[Quickstart](./nav/guide/quickstart.md){ .md-button }

<a href="/latest/demo/latest/" target="_blank">
  <img src="assets/img/demo.gif" alt="dbdocs in 25 seconds: search for a column, follow its downstream impact, then browse the lineage DAG, ERD and Health Check">
</a>
<p align="center"><em>Search for a column, see what depends on it, then wander through the lineage DAG, the ERD, and the Health Check.</em></p>

The demo is a real dbdocs site built from the
[jaffle_shop](https://github.com/dbt-labs/jaffle-shop) dbt project. Jump straight
to the part you care about: the [lineage DAG](/latest/demo/latest/#/dag){ target="_blank" },
a [model page](/latest/demo/latest/#/node/model.jaffle_shop.orders){ target="_blank" } with
column-level lineage, the [ERD](/latest/demo/latest/#/erd){ target="_blank" }, or the
[Health Check](/latest/demo/latest/#/health){ target="_blank" }.

Fifteen models is a polite size for a demo, so there's also
[The Tuva Project](/latest/demo-tuva/latest/){ target="_blank" }: 570+ healthcare
models built with dbt Fusion and read entirely from the
[dbt 2.0 info schema](./nav/guide/dbt-2-info-schema.md), column lineage included.

---

## What you get

dbt's built-in docs stop short of telling you *which upstream column fed this downstream column*, *what breaks if you change it*, or *which tables relate to each other*. dbdocs fills those gaps — no documentation framework or separate ERD tool to install.

- **ERD + column-level lineage** — table relationships ([dbterd](https://github.com/datnguye/dbterd)) and column lineage from compiled SQL ([sqlglot](https://github.com/tobymao/sqlglot)).
- **Column impact analysis** — trace any column end to end on an interactive graph: everything it derives from, everything it feeds.
- **Deep-link URLs** for every node, column, and DAG view.
- **Any sqlglot dialect**, auto-detected from your manifest.
- **Scales to 1 000s of models** without freezing the browser.
- **Fail-soft** — an unparseable model is skipped, not fatal.
- **Project Health Check** across the six [dbt-project-evaluator](https://dbt-labs.github.io/dbt-project-evaluator/) dimensions.
- **Versioned deploys** with a built-in version switcher, no plugins.
- **Full-text search** across names, columns, descriptions, tags, and SQL — client-side, no backend — plus a <kbd>⌘K</kbd> / <kbd>Ctrl K</kbd> command palette.
- **Static REST API** (`api/v1/`) — addressable JSON for every node, lineage, and health, for headless / agent consumption, with an `llms.txt` guide for the agents.
- **dbt Semantic Layer included** — metrics, semantic models, and saved queries get their own pages, linked to the models behind them.
- **Dark / light theme.**

---

## Installation

!!! warning "Requires Python 3.10+"
    dbdocs leans on the dbt artifact parser and sqlglot, both of which long ago moved past Python 3.9 — so we did too. Upgrading your interpreter is the way forward (it's worth it).

<div class="termynal" data-termynal data-ty-typeDelay="40" data-ty-lineDelay="700">
    <span data-ty="input">pip install dbdocs --upgrade</span>
    <span data-ty="progress"></span>
    <span data-ty>Successfully installed dbdocs</span>
    <a href="#" data-terminal-control="">restart ↻</a>
</div>

Verify installation:

```bash
dbdocs --version
```

---

## Quickstart

First, produce dbt artifacts in your dbt project (the bit dbdocs reads):

```bash
dbt docs generate           # writes target/manifest.json + target/catalog.json
```

Then generate, serve, and open the site:

```bash
dbdocs generate             # builds target/site/ with index.html + dbdocs-data.json.gz
dbdocs serve                # static http server on http://127.0.0.1:8000
```

The site must be served over HTTP (not opened as a local file) because it fetches
the data payload at load time. `dbdocs serve` handles that locally; any static host
works for deployment.

Head to the [Quickstart guide](./nav/guide/quickstart.md) for the full walkthrough.

---

## Contributing

Contributions are welcome — bugs, features, docs, typos. See the
**[Contributing Guide](./nav/development/contributing-guide.md)**.

If dbdocs saves you some clicks, consider
[buying me a coffee](https://www.buymeacoffee.com/datnguye).

[![buy me a coffee](https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?logo=buy-me-a-coffee&logoColor=white&labelColor=ff813f&style=for-the-badge)](https://www.buymeacoffee.com/datnguye)

---

<div align="center">

**Made with ❤️ by Dat Nguyen**

</div>
