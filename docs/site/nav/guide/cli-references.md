# CLI Reference

dbdocs is a [click](https://click.palletsprojects.com/) group with four
sub-commands. Run `dbdocs --help` or `dbdocs <command> --help` for the canonical,
always-up-to-date option list.

```bash
dbdocs --version
dbdocs --help
```

## Global options

| Option              | Description                       |
|---------------------|-----------------------------------|
| `-c, --config PATH` | Path to `dbdocs.yml`.             |
| `--version`         | Show the dbdocs version and exit. |
| `-h, --help`        | Show help and exit.               |

## `dbdocs generate`

Build the site from your dbt artifacts.

```bash
dbdocs generate
dbdocs generate -o public --dialect snowflake
dbdocs generate --run-results target/run_results.json
dbdocs generate --info-schema
```

| Option               | Description                                            |
|----------------------|--------------------------------------------------------|
| `-o, --output-dir`   | Where to write the site (overrides config).            |
| `--dialect`          | SQL dialect for column lineage (overrides `adapter_type`). |
| `--run-results`      | Path to `run_results.json` for the Health Check (default `<target_dir>/run_results.json`). Absent or unparseable, the per-test results are skipped with a warning; the rest of the Health Check comes from the manifest. |
| `--info-schema / --no-info-schema` | Read dbt 2.0's parquet information schema as the base, with any JSON artifacts as enrichment (default off). Needs `pip install "dbdocs[info-schema]"` and a dbt run with `--generate-info-schema`. |
| `--info-schema-dir`  | The info-schema directory (default `<target_dir>/info_schema/v1`). |

To make it the default rather than a per-run flag, set `info_schema: true` in
`dbdocs.yml` — see [dbt 2.0 & Info Schema](./dbt-2-info-schema.md) for the full
walkthrough. With `--info-schema`, the parquet decides which resources exist and its values
win; `manifest.json` / `catalog.json` / `run_results.json`, when present, only
fill gaps. Column types prefer the warehouse type from `catalog.json`, then the
info schema's actual, declared, and inferred types. When the info schema carries
column lineage (dbt Fusion with `--static-analysis strict`), it replaces the
SQL-parsed lineage. Only the columns that feed a value count as upstream; join,
filter and grouping keys dbt marks as merely read are left out, just as the
SQL-parsed lineage leaves them out. The default JSON pipeline is untouched when
the flag is off.

Outputs the SPA shell `index.html`, the external `dbdocs-data.json.gz` payload it
fetches (plus a plain `dbdocs-data.json` debug dump), and a static
[`api/v1/`](./rest-api.md) JSON tree into the output directory,
with an `llms.txt` that tells AI agents how to read it. The site is
served, not opened off the filesystem — see [How It Works](./how-it-works.md).

## `dbdocs serve`

Serve the generated output directory over a static HTTP server. No live reload —
re-run `generate` and refresh.

```bash
dbdocs serve
dbdocs serve --port 9000
```

| Option         | Default | Description     |
|----------------|---------|-----------------|
| `-p, --port`   | `8000`  | Port to serve on. |

## `dbdocs deploy`

Generate a versioned build and maintain the version index. The result is a plain
directory layout any static host serves as-is — see
[Versioned Deploy](./versioned-deploy.md).

```bash
dbdocs deploy --version 1.2 --alias latest
dbdocs deploy --version 1.2 --delete
dbdocs deploy --version 1.2 --alias latest --push
```

| Option                | Default    | Description                                       |
|-----------------------|------------|---------------------------------------------------|
| `--version`           | *required* | Version label to deploy (e.g. `1.2`).             |
| `--alias`             | —          | Moving alias for this version (e.g. `latest`).    |
| `--title`             | the version| Display title for this version.                   |
| `--delete`            | off        | Delete this version instead of deploying it.      |
| `--push / --no-push`  | `--no-push`| Publish to the `gh-pages` branch (opt-in).        |
| `--info-schema / --no-info-schema` | off | Build from the dbt 2.0 info schema (see `generate`). |
| `--info-schema-dir`   | `<target_dir>/info_schema/v1` | The info-schema directory. |

`--version` and `--alias` must match `[A-Za-z0-9._-]+` and cannot be `.` or
`..` — no spaces, slashes, or path separators. Invalid values raise a
`DeployError` before any files are touched.

## `dbdocs diff`

Compare two generated sites: what was added, removed or changed, and which downstream
columns are affected. See [GitHub Action & Diff](./github-action.md) for how to read it.

```bash
dbdocs diff BASE [HEAD]
```

`BASE` and `HEAD` are site directories or their `dbdocs-data.json.gz`; `HEAD` defaults
to the configured `output_dir`.

| Option           | Default    | Description                                  |
|------------------|------------|----------------------------------------------|
| `--format`       | `markdown` | `markdown` (made for PR comments) or `json`. |
| `-o, --output`   | stdout     | Write the result to this file.               |
