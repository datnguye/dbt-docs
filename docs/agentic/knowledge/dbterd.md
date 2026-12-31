---
type: knowledge
tags: [knowledge]
---
# dbterd as a library

`dbterd` turns dbt artifacts into ERDs. dbdocs calls its Python API, never its CLI. The two places that do: `dbdocs/core/artifacts.py` and `dbdocs/extract/erd.py`.

## Loading artifacts

`load_artifacts(target_path)` wraps `dbterd.helpers.file.read_manifest` / `read_catalog` and returns `(manifest, catalog)`. The manifest has `.nodes` and `.sources` keyed by `unique_id`, plus one mapping per other resource type (`COLLECTION_ATTRS`). See [artifact loading](../patterns/artifact-loading.md) for `schema_`.

- `catalog` is `None` when `catalog.json` is missing, and any node may be missing from a catalog that is there. Fall back to the manifest.
- Tell resource types apart by the prefix of the `unique_id` (`NODE_PREFIXES`).
- dbterd parses with `artifact_parser`, whose models are versioned by artifact schema. We pass the version read from the file (`artifact_version`). dbt 2.0 changes the JSON more than the version number says: see [dbt 2.0](dbt-2.md).
- Don't parse a manifest or a catalog by hand. The one exception reads two metadata fields from the raw JSON (`artifact_version`, `adapter_type`).

## ERDs

`build_erd` creates `DbtErd(target="json", **options)`, where the options are the `dbterd:` block of `dbdocs.yml` with underscore keys (`algo`, `entity_name_format`, `resource_type`, `select`, ...). There is no separate `.dbterd.yml`. `target` is always `json`: the site draws structured data, not diagram text. What we patch in its output: [ERD from dbterd](../patterns/erd-from-dbterd.md).

`algo` is `test_relationship` by default. It recognises relationship tests by name, so a singular test with "relationship" in its name crashes it: the info schema path marks singular tests `ignore_in_erd`, and `build_data` survives the crash with an empty ERD.

## Versions

The floor is in `pyproject.toml`. Before relying on a new symbol, check that it exists at that floor: context7 or the installed package, not memory. After a bump, run `task frontend:e2e`.
