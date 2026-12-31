---
type: map
tags: [pattern]
---
# Design patterns

The load-bearing patterns of `dbdocs`, one note each. Extend the established pattern instead of inventing a parallel one. Each line is the rule; open the note before you change code it covers.

- [Pipeline-stage package layout](patterns/pipeline-stages.md): `core/` → `extract/` → `site/`, one way; `sources/` wraps `site/`, never the reverse.
- [One data dict + external gzip payload](patterns/one-data-dict.md): Extend `build_data()`'s single dict; never inline the payload or add a second channel.
- [SPA 3-tier ES modules (data → service → ui)](patterns/three-tier-shell.md): `ui → service → data`; `service` has no DOM, only `ui` touches it; no bundler.
- [Config object from dbdocs.yml](patterns/config-object.md): Settings are fields of `DbDocsConfig`; build-control ones go in `_NON_METADATA_FIELDS`.
- [Centralized artifact loading + the schema_ gotcha](patterns/artifact-loading.md): Read artifacts through `core/artifacts.py`; read `schema_`, never `.schema`; the catalog may be `None`.
- [Manifest-base columns, catalog-enriched](patterns/manifest-base-columns.md): The manifest decides the columns, the catalog only enriches, whatever the casing.
- [Fail-soft, parallel column-level lineage](patterns/column-lineage.md): One scope per model; a failing model is skipped; only picklable work crosses processes.
- [Windowed graph rendering](patterns/windowed-graphs.md): Bound what is laid out (DAG, column trace) or mounted (ERD); the ERD's look is a contract.
- [Pluggable graph layout (dagre / radial registry)](patterns/graph-layouts.md): Register a layout by name in the right registry; no `if` at the call site.
- [Layer-band DAG filter (catalog / semantic / other / all)](patterns/layer-bands.md): Three disjoint bands, defined once per app; unit tests and exposures are Other.
- [ERD from dbterd's built-in json target](patterns/erd-from-dbterd.md): dbterd owns the `{nodes, edges}` contract; we only resolve ids and back-fill FK flags.
- [Bundled SPA directory resolution](patterns/bundle-directory.md): The bundle resolves from `__file__`; every build starts from a clean directory.
- [Versioned deploy without mike](patterns/versioned-deploy.md): Plain directories and `versions.json`; labels are validated; a push is never forced.
- [Site diff from two payloads](patterns/site-diff.md): Compare payloads, never compiled SQL; values from a site are untrusted in Markdown.
- [Click group entrypoint](patterns/click-group.md): Commands hang off one group; dbdocs errors become `ClickException`.
- [Singleton colored logger](patterns/logger.md): Import `dbdocs.core.log.logger`; never create another.
- [Always-built artifact-derived data-dict section (Health Check)](patterns/health-section.md): Always built, empty when the artifact is missing; rules are a pluggable registry.
- [Node detail fields + client-derived dependency lists](patterns/node-details.md): Defensive reads; dependencies derive from the lineage in the browser, not in the payload.
- [Static REST /api/v1 surface](patterns/static-api.md): Written from the same dict; schemas are the contract and a drift test holds them.
- [First-class non-physical resource nodes](patterns/non-physical-nodes.md): Every resource type but macros has a page; `COLLECTION_ATTRS` is the one mapping.
- [Semantic-layer enum + object cleanup and client-side cross-linking](patterns/semantic-layer.md): Unwrap enums and named objects on extraction; resolve links in `service.js`.
- [Collapsible node-page sections (`nodeSection`)](patterns/node-sections.md): Every section comes from `nodeSection`; the ERD mounts on its first open, the SQL starts closed.
- [Opt-in artifact-source plugin (info_schema)](patterns/info-schema-source.md): Stage ordinary artifacts and run the unchanged builder; DuckDB stays optional.

In a note, line numbers drift: the cited **symbol** is authoritative, grep it. Adding or removing a pattern adds or removes its note and its line here, in the same change.
