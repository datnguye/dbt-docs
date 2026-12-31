# Configuration

All site settings live in an optional `dbdocs.yml` in your working directory.
Every key is optional — drop the file entirely to accept the defaults. Copy
[`dbdocs.yml.example`](https://github.com/datnguye/dbt-docs/blob/main/dbdocs.yml.example)
to `dbdocs.yml` and edit.

```bash
cp dbdocs.yml.example dbdocs.yml
```

## Site metadata

These keys control what's displayed in the generated site's header and footer.

| Key                   | Default                          | Purpose                                                   |
|-----------------------|----------------------------------|-----------------------------------------------------------|
| `site_name`           | `dbt docs`                       | Site title shown in the header.                           |
| `site_url`            | repo URL                         | Canonical site URL.                                       |
| `site_author`         | `Dat Nguyen`                     | Author metadata.                                          |
| `site_description`    | `Alternative dbt documentation site` | Site description metadata.                            |
| `repo_name`           | `datnguye/dbt-docs`              | Display name of the source repo.                          |
| `repo_url`            | repo URL                         | Link to the source repo.                                  |
| `project_name`        | `dbt docs`                       | dbt project display name.                                 |
| `show_buy_me_a_coffee`| `true`                           | Show the "Buy me a coffee" badge in the footer.           |
| `show_about`          | `true`                           | Show the pinned **About** link in the footer (routes to the `#/about` page). Set `false` to hide it. |
| `about_links`         | `[]`                             | Extra links rendered as CTA buttons on the About page. Each entry is a `{label, href}` pair. |
| `readme`              | `README.md`                      | Markdown file rendered on the overview, after the ERD. Set empty to omit; a missing file or a path that escapes the project directory is silently skipped. |
| `logo`                | bundled mark                     | Path to a custom header logo, copied into the site. Same fail-soft handling as `readme`. |
| `favicon`             | bundled icon                     | Path to a custom browser favicon. Same fail-soft handling as `readme`. |

## Build control

These keys control the generate/deploy pipeline rather than display.

| Key               | Default       | Purpose                                                          |
|-------------------|---------------|------------------------------------------------------------------|
| `target_dir`      | `target`      | Where dbt artifacts (`manifest.json` / `catalog.json`) are read from. |
| `output_dir`      | `target/site` | Where the generated site is written.                             |
| `dialect`         | adapter type  | SQL dialect override for column-level lineage parsing. Omit to derive from the artifact's `adapter_type` (snowflake, bigquery, postgres, …). |
| `default_version` | `latest`      | Alias the version switcher lands on.                             |
| `run_results`     | `<target_dir>/run_results.json` | Where per-test results are read from. Same as `--run-results`. |
| `info_schema`     | `false`       | Read dbt 2.0's parquet information schema as the base, with any JSON artifacts in `target_dir` as enrichment. Same as `--info-schema`; needs `pip install "dbdocs[info-schema]"`. Walkthrough: [dbt 2.0 & Info Schema](./dbt-2-info-schema.md). |
| `info_schema_dir` | `<target_dir>/info_schema/v1` | Where the parquet files live. Same as `--info-schema-dir`. |

!!! warning "Relative paths cannot escape the project directory"
    Relative `target_dir`, `output_dir` and `info_schema_dir` values that use `..`
    to climb above the working directory raise a `DbDocsConfigError`. Absolute paths (e.g.
    `/tmp/site`) are always accepted.

!!! note "`version` is not a config key"
    The deployed version is a `dbdocs deploy --version` argument, not a
    `dbdocs.yml` field. See [Versioned Deploy](./versioned-deploy.md).

## ERD options (dbterd passthrough)

dbdocs builds the ERD via the [dbterd](https://dbterd.datnguye.me/) Python API.
Anything you'd configure on `DbtErd` can go under a `dbterd:` block — using
**underscore** keys (not the kebab-case of a standalone `.dbterd.yml`). Omit the
block to use dbterd's defaults.

```yaml
dbterd:
  algo: model_contract          # FK detection: model contracts or relationship tests
  entity_name_format: model     # short node labels
  resource_type:
    - model
  select:
    - wildcard:model.my_project.mart_*
```

## Health Check rules

The Health Check runs the six
[dbt-project-evaluator](https://dbt-labs.github.io/dbt-project-evaluator/)
dimensions with its default thresholds. If your project has made peace with a
particular rule, say so under `health:`:

```yaml
health:
  thresholds:
    model_fanout: 5               # default 3: more direct model children is flagged
    too_many_joins: 10            # default 7: this many upstream dependencies is flagged
    chained_view_dependencies: 6  # default 4: a view chain this deep is flagged
    documentation_coverage: 80    # default 100: a lower % of documented models is flagged
  disable: [root_models]          # skip individual rules
  disable_dimensions: [governance]  # skip whole dimensions
  rules_module: my_project.dbdocs_health_rules  # load your own rules
```

A `rules_module` registers its rules with `register_rule("<dimension>", fn)` at
import time; installed packages can ship rules through the `dbdocs.health_rules`
entry-point group. Every built-in rule name is listed in
[`dbdocs.yml.example`](https://github.com/datnguye/dbt-docs/blob/main/dbdocs.yml.example).

## Full example

```yaml
# dbdocs.yml — site configuration for `dbdocs`.
# Every key is optional; omit the file entirely to accept all defaults.

# Site display metadata.
site_name: dbt docs
site_url: https://github.com/datnguye/dbt-docs
site_author: Dat Nguyen
site_description: Alternative dbt documentation site
repo_name: datnguye/dbt-docs
repo_url: https://github.com/datnguye/dbt-docs
project_name: dbt docs

# Footer "Buy me a coffee" badge. Set false to suppress.
show_buy_me_a_coffee: true

# Pinned About link in the footer. Set false to hide it.
show_about: true

# Extra CTA links on the About page. Each entry is a {label, href} pair.
# about_links:
#   - label: "Sponsor ♥"
#     href: "https://github.com/sponsors/datnguye"
#   - label: "Request a feature"
#     href: "https://www.linkedin.com/in/datnguye/"

# Custom header logo and favicon. Omit to keep the bundled defaults.
# logo: assets/my-logo.svg
# favicon: assets/my-favicon.png

# Project README rendered on the overview, after the ERD. Empty to omit.
readme: README.md

# dbt artifacts in / generated site out.
target_dir: target
output_dir: target/site

# SQL dialect for column-level lineage. Omit to derive from adapter_type.
# dialect: snowflake

# Default landing version for the switcher.
default_version: latest

# dbterd ERD options — passed straight to DbtErd (underscore keys).
# dbterd:
#   algo: model_contract
#   entity_name_format: model
#   resource_type:
#     - model
#   select:
#     - wildcard:model.my_project.mart_*
```
