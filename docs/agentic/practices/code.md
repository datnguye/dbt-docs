---
type: practice
tags: [practice]
---
# Code practices

What a change to `dbdocs/`, `frontend/src/` or `.claude/hooks/` must get right. `code-reviewer` walks every item in order and cites its number. A review finding that teaches something new becomes an item here.

## Shape

1. **Extend the established pattern.** [The patterns](../patterns.md) has them all; a change that adds or removes one updates it. The cited symbol is authoritative, line numbers drift.
2. **Layers hold.** `core → extract → site`, with `sources/` wrapping `site/`; nothing imports upward. In the shell, `ui → service → data`: `service` never touches the DOM, only `ui` does.
3. **Python style.** One class per file (exceptions may share one), nothing nested, imports at the top and absolute, public names only across modules.
4. **No inline comments.** A name explains itself; the why goes in a docstring or `patterns.md`. What remains describes the present, never the history.
5. **Reuse first.** No copied block, no second constant for one concept, no value computed twice in a function.
6. **Nothing speculative.** No option nobody sets, no interface with 1 implementation, no compatibility shim.
7. **A new configuration key** is a field of `DbDocsConfig`, is in `_NON_METADATA_FIELDS` unless the site shows it, and is documented in `dbdocs.yml.example`.

## Behaviour

8. **Specific exceptions.** Never bare `except` or `except Exception`. Expected errors are `DbDocsError` subclasses the CLI turns into one line.
9. **One bad unit never sinks a build.** A model, rule or optional artifact that fails is logged through `dbdocs.core.log.logger`, skipped and counted.
10. **Artifacts load in one place.** Through `core/artifacts.py`, reading `schema_`, never `.schema`. The catalog may be `None`.
11. **Payload and shell move together.** A changed key changes `normalize()` in `data.js`, its reader, and `api_schema.py` when the API carries it.
12. **Untrusted input stays inside.** Path segments from users or files are validated before they touch the disk; workflow inputs reach a shell through `env` only.
13. **Output is reproducible.** Sorted keys, sorted lists, no timestamps besides `generated_at`.

## Scale

14. **Linear in the number of nodes.** Index once, then look up. State the cost of any new loop over nodes; a scan inside a scan is a finding.
15. **Graph walks don't recurse.** dbt DAGs run thousands deep: use a stack or a queue and a visited set.
16. **SQL is parsed once per model,** and across processes past `_PARALLEL_THRESHOLD`, with plain picklable arguments.
17. **Window before layout.** A graph never lays out every node of a large project, and says what it left out.

## Tests

18. **Test first.** Each new behaviour has a test that failed for the right reason before the code existed.
19. **The test bites.** Break the code on purpose; the test must go red.
20. **100% line and branch coverage** (`task test`). For an uncovered branch, first ask whether it can happen, and delete it if not. Vendored code is omitted, never excused with a pragma.
21. **What a person sees has a Playwright test** (`frontend/test/e2e/`); graph logic has a vitest one.
22. **DRY and hermetic.** Fixtures in `tests/conftest.py`, tables of cases over copies, no network, no writes outside `tmp_path`.
