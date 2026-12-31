---
type: pattern
tags: [pattern]
---
# One data dict + external gzip payload

## Theory

There is exactly one renderer. `ReportBuilder.build_data()` assembles a single
dict (`metadata`, `nodes` keyed by unique_id, `lineage`, `columnLineage`, `erd`,
`tree.byDatabase`, `readme`). `generate()` stages the bundled SPA and writes the
dict as an **external** `dbdocs-data.json.gz` (plus a plain `dbdocs-data.json`
debug dump) — it is never inlined into `index.html`. The data dict stays tiny in
the HTML regardless of project size; the SPA fetches and decompresses the gzip
client-side via the browser-native `DecompressionStream`. `inject.strip_marker`
removes the `<!-- DBDOCS_DATA -->` placeholder from the staged HTML. The JSON is
serialized with `sort_keys=True` and gzipped with `mtime=0` for deterministic,
reproducible output. Because the data loads over HTTP, the site must be served
(`dbdocs serve` or any static host) — opening `index.html` from `file://` won't
fetch the payload. Do not reintroduce inlining or invent a second render path —
extend the data dict and the SPA that consumes it.

## Example

```python
# dbdocs/site/builder.py — generate(): external gzip payload, deterministic
index = out / "index.html"
index.write_text(strip_marker(index.read_text(encoding="utf-8")), encoding="utf-8")
payload = json.dumps(
    data, separators=(",", ":"), sort_keys=True, default=self._json_default
).encode("utf-8")
(out / "dbdocs-data.json").write_bytes(payload)
# mtime=0 keeps the gzip header byte-for-byte reproducible across runs.
(out / "dbdocs-data.json.gz").write_bytes(gzip.compress(payload, mtime=0))
```

- `dbdocs/site/builder.py` — `class ReportBuilder`, `def build_data`, `def generate`
- `dbdocs/site/inject.py` — `INJECT_MARKER`, `def strip_marker`
- SPA loader — `dbdocs/site/bundle/assets/js/data/data.js` (`loadData`)
