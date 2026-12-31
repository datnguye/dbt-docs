# GitHub Action & Diff

One action, two jobs: on a push it publishes your docs to GitHub Pages; on a pull
request it comments which columns changed and what they affect downstream. Better to
hear it from a bot on Tuesday than from finance on Friday.

## Set it up

dbdocs reads artifacts, so your workflow runs dbt first, however it already does:

```yaml
name: dbt docs
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: write        # publish to gh-pages
  pull-requests: write   # comment on the pull request

concurrency: dbt-docs-${{ github.ref }}

jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      # ...install dbt, set up your warehouse credentials, then:
      - run: dbt build && dbt docs generate
      - uses: datnguye/dbt-docs@main
```

Then, in the repository's **Settings → Pages**, serve the `gh-pages` branch from `/`.
The first merge publishes the docs; pull requests after that are compared with them.

Build before you generate: dbt's catalog only lists relations that exist in the warehouse.
For a model it doesn't list, the comment can't tell a removed or retyped column, and says so.

| Input               | Default             | Description                                            |
|---------------------|---------------------|--------------------------------------------------------|
| `version`           | branch or tag name  | Version label to publish. A name with a `/` needs an explicit label. |
| `alias`             | `latest`            | Moving alias to publish under, and to compare pull requests with. |
| `config`            | `dbdocs.yml` if present | Path to the config file, relative to `working-directory`. |
| `working-directory` | `.`                 | The dbt project directory.                             |
| `token`             | the workflow's token | Used to comment on the pull request.                  |

It runs on Linux and macOS runners. Pull requests from forks get a read-only token, so
their diff lands in the job summary instead of a comment.

## What the comment says

> **1 changed** · 0 added · 0 removed · **2 downstream columns affected**
>
> | Column | Change | Affects |
> |---|---|---|
> | `stg_orders.order_total` | removed | `orders.order_total`, `customers.lifetime_spend` |

A column is listed when it was **removed**, its **type** changed, or its
**calculation** changed. "Affects" follows column lineage all the way down, not just
one hop. Editing one of your own macros counts as a change to every model that calls it.
Building into a different schema on pull requests is fine: that alone is not
reported as a change.

!!! note "What it can't see"
    A changed join, filter or grouping can move every number in a model without
    touching a single column's expression. The model is still listed as `SQL` changed,
    with its number of direct dependents, but no column is singled out. A changed var, an
    upgraded package or a macro called only by another macro isn't noticed at all.

## Run it yourself

`dbdocs diff` compares any two generated sites, no GitHub required:

```bash
dbdocs diff path/to/old/site                    # against your current output_dir
dbdocs diff old/site new/site --format json     # for scripts
```

See the [CLI reference](./cli-references.md#dbdocs-diff) for the options.
