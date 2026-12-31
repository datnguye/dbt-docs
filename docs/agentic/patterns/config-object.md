---
type: pattern
tags: [pattern]
---
# Config object from dbdocs.yml

## Theory

Site metadata is a single `DbDocsConfig` dataclass loaded from an optional
`dbdocs.yml` (all fields default, so the file is optional). The builder pulls
display metadata from `config.render_context()` (which strips build-control
fields via `_NON_METADATA_FIELDS` — `target_dir`, `output_dir`, `dialect`,
`default_version`, `dbterd`, `readme`, plus `logo`/`favicon` which are *source*
paths, not display metadata) rather than hardcoding values. Unknown keys /
malformed YAML raise `DbDocsConfigError` — never a bare `Exception`. `target_path`
(artifacts in) and `output_path` (site out) resolve relative dirs against the cwd
at access time. Relative `target_dir`/`output_dir` values that escape the cwd via
`..` raise `DbDocsConfigError`; absolute paths are accepted as-is. The same
`..`-escape check applies to relative `readme`/`logo`/`favicon` paths — an
escaping path (or a missing file) is silently treated as absent (fail-soft). For
`logo`/`favicon`, `generate()` copies the resolved file into `assets/` and
injects its *deployed* URL into the metadata; the SPA swaps the header mark +
favicon, falling back to the bundled defaults when unset.

## Example

```python
# dbdocs/core/config.py — strip build-control fields from display metadata;
# reject relative paths that escape the cwd
def render_context(self) -> dict:
    context = asdict(self)
    for field_name in self._NON_METADATA_FIELDS:
        context.pop(field_name, None)
    return context

def _resolve_within_cwd(value: str, field_name: str) -> Path:
    base = Path.cwd().resolve()
    candidate = Path(value)
    resolved = (candidate if candidate.is_absolute() else (base / candidate)).resolve()
    if not candidate.is_absolute() and resolved != base and base not in resolved.parents:
        raise DbDocsConfigError(f"{field_name} {value!r} escapes the project directory ({base}).")
    return resolved
```

- `dbdocs/core/config.py` — `class DbDocsConfig`, `_NON_METADATA_FIELDS`, `def load`, `def render_context`, `def output_path`, `def _resolve_within_cwd`
- `dbdocs/site/builder.py` — `def _stage_branding`, `def _copy_branding_asset`
- `dbdocs/core/exceptions.py` — `DbDocsConfigError`, `LineageError`, `DeployError`
- `dbdocs/core/config.py` — `show_about` / `about_links` (display-metadata fields, *not* in `_NON_METADATA_FIELDS`, so they flow through `render_context()` → `metadata`); the distinction is the point — build-control fields are stripped, display-metadata like these is kept
- `dbdocs/site/bundle/assets/js/service/service.js` — `aboutLinks` (DOM-free accessor, guards `Array.isArray`)
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `renderAbout` (the `#/about` page: JSON API section + CTA links), `initFooter` (pinned About link gated by `show_about !== false`), route branch `r.view === "about"`
