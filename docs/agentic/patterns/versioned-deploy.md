---
type: pattern
tags: [pattern]
---
# Versioned deploy without mike

## Theory

Versioning is a plain directory layout any static host serves as-is — no
external tooling. `deploy()` generates into `site/<version>/`, maintains
`site/versions.json` (moving a `--alias` to the new version and off others), and
copies the build to each alias dir. The SPA's version switcher is gated on an
explicit `metadata.versioned` flag: `generate(versioned=False)` (the default,
plain-generate path) writes `False`, while `deploy()` passes `versioned=True`.
The service tier's `isVersioned()` returns that flag; `initVersions()` in ui.js
early-exits when it is falsy, so a `generate`'d site makes zero `versions.json`
requests (no 404 noise). A `deploy`'d site always has a sibling `versions.json`,
so the fetch is safe. `--push` is opt-in (off by default, outward-facing):
`gh_pages_checkout` (`dbdocs/site/gh_pages.py`) yields a temporary worktree of the
`gh-pages` branch, `deploy()` / `delete()` write into its root exactly as they would into the
output dir, and it commits and pushes, never forced, raising `DeployError` on a git failure.
Don't switch the caller's branch or force-push. Both
`deploy()` and `delete()` validate that `version` and every `alias` are safe
single path segments matching `^[A-Za-z0-9._-]+$` and are not `.` or `..`,
raising `DeployError` on violation — this includes aliases read back from
`versions.json` during deletion (preventing path traversal from a tampered index).

## Example

```python
# dbdocs/site/deploy.py — validate segments, then generate with versioned=True
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9._-]+$")

def _validate_segment(value: str, kind: str) -> None:
    if not _SAFE_SEGMENT.match(value) or value in {".", ".."}:
        raise DeployError(
            f"Invalid {kind} {value!r}: must match ^[A-Za-z0-9._-]+$ and not be '.' or '..'."
        )

# deploy():
_validate_segment(version, "version")
if alias is not None:
    _validate_segment(alias, "alias")
(builder or ReportBuilder(config)).generate(output_dir=str(version_dir), versioned=True)

# dbdocs/site/builder.py — generate() writes the flag into metadata
data["metadata"]["versioned"] = versioned   # False by default, True from deploy()
```

```javascript
// service.js — DOM-free accessor
export function isVersioned() { return !!DATA.metadata.versioned; }

// ui.js — initVersions() gates the fetch on the flag
function initVersions() {
  if (!svc.isVersioned()) return;
  fetch("../versions.json")...
}
```

- `dbdocs/site/deploy.py` — `def deploy`, `def _write_version`, `def _remove_version`, `def _upsert_version`, `def _validate_segment`
- `dbdocs/site/gh_pages.py` — `gh_pages_checkout`
- `dbdocs/site/builder.py` — `def generate` (`versioned` kwarg, `metadata["versioned"]`)
- `dbdocs/site/bundle/assets/js/service/service.js` — `isVersioned`
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `initVersions` (early-exit guard)
