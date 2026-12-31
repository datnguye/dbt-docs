---
type: knowledge
tags: [knowledge]
---
# dbt 2.0

What dbt 2.0 (Fusion) writes, checked on the fixtures `tests/fixtures/jaffle_shop_v2` and `tests/fixtures/tuva`. How we read it: [info schema source](../patterns/info-schema-source.md).

- `docs generate` writes no `catalog.json`. The JSON path works from the manifest alone and knows no warehouse types.
- The manifest says v12, but a unit test's `checksum` is an object where v12 declares a string. Parsing it strictly fails; staging flattens it.
- `target/info_schema/v1/*.parquet` is the versioned contract: `dbt.*` for the project, `dbt_rt.*` for runs. `dbt.project.schema_version` tells the version.
- The tables list disabled resources with `enabled = false`. `dbt.unit_tests` has no such column, so the unit tests of a disabled model look alive.
- Run history accumulates in `dbt_rt.run_results`. The newest run can be missing from `dbt_rt.invocations`: pick a run from the result rows, by `created_at`.
- `dbt.column_lineage` also lists columns that are only read (`evolution = "scan"`: joins, filters, groupings). They aren't value lineage.
- `data_type_inferred` is an Arrow type such as `Int64`, not a warehouse type.
