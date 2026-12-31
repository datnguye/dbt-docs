---
type: pattern
tags: [pattern]
---
# Bundled SPA directory resolution

## Theory

`ReportBuilder` resolves the bundled SPA dir relative to the package
(`dbdocs/site/bundle/`) from `__file__`, so the assets are found whether running
from source or an installed wheel. `generate()` removes the output dir first
(`rmtree`) before `copytree`ing the whole bundle (shell + `assets/` incl.
vendored UMD libs) — guaranteeing a clean build with no stale assets from a
prior run. This is why the `artifacts` glob in `pyproject.toml` must ship
`dbdocs/site/bundle/**/*`.

## Example

```python
# dbdocs/site/builder.py — bundle dir resolves from __file__; clean rmtree + copytree
BUNDLE_DIR = Path(__file__).resolve().parent / "bundle"

# generate():
out = Path(output_dir) if output_dir else Path(self.config.output_path)
if out.exists():
    rmtree(out)
out.mkdir(parents=True)
copytree(src=BUNDLE_DIR, dst=out, dirs_exist_ok=True)
```

- `dbdocs/site/builder.py` — `BUNDLE_DIR = Path(__file__).resolve().parent / "bundle"`, `def generate`
