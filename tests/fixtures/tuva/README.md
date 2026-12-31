# The Tuva Project, as seen by dbt 2.0

This is the dbt 2.0 information schema of [The Tuva Project](https://github.com/tuva-health/tuva)
and its standalone packages, an open-source healthcare data model by
[Tuva Health](https://www.tuvahealth.com/). dbt Fusion built it on DuckDB with strict
static analysis, using Tuva's synthetic data: no real patients were documented in the
making of this demo.

dbdocs is not affiliated with Tuva Health. Tuva's code is licensed under
[Apache 2.0](https://github.com/tuva-health/tuva/blob/main/LICENSE). Two small
changes were made so it passes strict static analysis on DuckDB, both in
[`build-artifacts.sh`](https://github.com/datnguye/dbt-docs/blob/main/docs/scripts/tuva-demo/build-artifacts.sh).
