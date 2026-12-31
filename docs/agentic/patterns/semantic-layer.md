---
type: pattern
tags: [pattern]
---
# Semantic-layer enum + object cleanup and client-side cross-linking

## Theory

`artifact_parser` represents many semantic-layer fields as **Pydantic enums** and
**named sub-objects** rather than plain strings. Two module-level helpers in
`nodes.py` centralise the cleanup before any value lands in the data dict:

- **`_enum_value(val)`** — returns `val.value` when the value has a `value`
  attribute (a Pydantic enum), otherwise returns `val` as-is (plain strings pass
  through unchanged). Apply whenever you read a field that could be an enum:
  `metric.type`, `dimension.type`, `entity.type`, `measure.agg`,
  `exposure.type`/`maturity`, `export_config.export_as`.
- **`_object_name(val)`** — resolves a metric/measure/entity reference to a plain
  display name across the three shapes `artifact_parser` versions emit: an object
  with `.name` (a `Measure`/`MetricInput`) → `val.name`; a literal string repr
  like `Entity('customer')` / `Dimension("foo")` → the quoted inner name (matched
  by the module-level `_ENTITY_REPR` regex); a plain string → as-is. Apply
  whenever a `type_params` field might be a named object or such a repr rather than
  a plain string: `measure`, `numerator`, `denominator`, and items in `metrics` /
  `input_measures` / `group_by` / `where` lists.

The export config gotcha: dbt's `Config58` stores the target schema in
**`schema_name`**, not the `schema_`/`schema` aliases used by manifest nodes.
`_export_item` reads `schema_name` first, then falls back to `schema_` (the
manifest-node alias), so it works regardless of artifact version.

`_sm_items` applies `str(_enum_value(val))` to every extracted attribute, so all
dimension/entity/measure type enums are unwrapped in one place.

**Cross-linking is resolved client-side from the nodes dict, not pre-shipped.**
Three DOM-free accessors in `service.js` drive the linking:

- **`metricByName(name)`** — scans nodes for `resource_type === "metric"` with
  matching `name`; returns `{id, label}` or `null`. Used by the metric
  `type_params.metrics` list and the saved-query metrics list.
- **`semanticModelForMeasure(measureName)`** — scans nodes for
  `resource_type === "semantic_model"` that declares the named measure; returns
  `{id, label}` or `null`. Used by the metric `type_params.measure` /
  `numerator` / `denominator` / `input_measures` fields.
- **`metricsForSemanticModel(nodeId)`** — returns sorted `[{id, label}]` of all
  metrics whose `type_params.input_measures` overlap with the semantic model's
  declared measures (the reverse direction — "Metrics built on this model").

`input_measures` is the reliable cross-link key (Python always emits it from
`type_params.input_measures`; it's present even for simple/ratio/derived types and
lists every measure the metric touches, not just the primary one). `measure` /
`numerator` / `denominator` are the human-readable singular forms and link to the
owning semantic model.

**`ui.js`** renders the cross-links as `dep-chip` anchors with resource-type
color dots, consistent with the existing `depChips` style:

- `renderMetricNode` — `type_params.metrics` → `metricNameLink` chips (deep
  links to the referenced metric pages); `type_params.measure` / `numerator` /
  `denominator` / `input_measures` → `measureNameLink` chips (deep link to the
  owning semantic model, showing `<sm_label>.<measure_name>`).
- `renderSemanticModelNode` — "Metrics built on this model" section using
  `metricsForSemanticModel`.
- `renderSavedQueryNode` — metrics list → `metricNameLink` chips instead of plain
  `<code>` tags.

## Example

```python
# dbdocs/extract/nodes.py — enum + object cleanup helpers
def _enum_value(val: Any) -> Any:
    return val.value if hasattr(val, "value") else val

def _object_name(val: Any) -> str:
    name = getattr(val, "name", None)
    return str(name) if name is not None else str(val)

# _metric_type_params — extract .name from Measure/MetricInput objects
for attr in ("measure", "numerator", "denominator"):
    val = getattr(type_params, attr, None)
    if val is not None:
        result[attr] = _object_name(val)
for list_attr in ("metrics", "input_measures"):
    items = getattr(type_params, list_attr, None)
    if items:
        result[list_attr] = [_object_name(m) for m in items]

# _export_item — schema_name (Config58) not schema_ (manifest-node alias)
raw_schema = (
    getattr(config, "schema_name", None)
    or getattr(config, "schema_", None)
    or ""
)
raw_export_as = getattr(config, "export_as", None)
"export_as": str(_enum_value(raw_export_as)) if raw_export_as is not None else "",
```

```javascript
// dbdocs/site/bundle/assets/js/service/service.js — cross-link resolution, DOM-free
export function metricByName(name) { /* scan nodes, return {id, label} or null */ }
export function semanticModelForMeasure(measureName) { /* scan semantic_models for measure name */ }
export function metricsForSemanticModel(nodeId) {
  /* input_measures overlap: which metrics use this sm's measures? */
  var smMeasureNames = {};
  ((sm.semantic_model && sm.semantic_model.measures) || []).forEach(...);
  // key off input_measures — present for all metric types
  var inputMeasures = (n.metric && n.metric.type_params && n.metric.type_params.input_measures) || [];
  var linked = inputMeasures.some(function (name) { return smMeasureNames[name]; });
}
```

- `dbdocs/extract/nodes.py` — `_enum_value`, `_object_name`, `_ENTITY_REPR` (literal-repr fallback), `_metric_type_params` (`input_measures` added), `_sm_items` (uses `_enum_value`), `_export_item` (`schema_name`, enum `export_as`), `_exposure_record` (enum `type`/`maturity`)
- `dbdocs/site/bundle/assets/js/service/service.js` — `metricByName`, `semanticModelForMeasure`, `metricsForSemanticModel`
- `dbdocs/site/bundle/assets/js/ui/ui.js` — `metricNameLink`, `measureNameLink`, `renderMetricNode` (linked type_params), `renderSemanticModelNode` ("Metrics built on this model"), `renderSavedQueryNode` (metric deep links)
- `tests/unit/extract/test_nodes.py` — `_fake_enum`, `_fake_measure`, `test_enum_value_*`, `test_object_name_*`, `test_metric_type_is_unwrapped_from_enum`, `test_metric_type_params_*_object*`, `test_sm_items_enum_*`, `test_export_item_*`, `test_exposure_record_enum_*`
