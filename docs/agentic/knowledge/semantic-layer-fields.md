---
type: knowledge
tags: [knowledge]
---
# Semantic layer fields as they arrive

How we clean them: [semantic layer](../patterns/semantic-layer.md). What to expect from `artifact_parser`:

- Types and aggregations are enums. `str()` on one gives `Type13.derived`; `_enum_value` gives `derived`.
- Measures and metric inputs are objects. `str()` gives `name='...' filter=None`; `_object_name` gives the name.
- A saved query's `group_by` and `where` items are strings dbt already serialised: `"Entity('customer')"`, `"TimeDimension('metric_time', 'day')"`. `_object_name` unwraps the first form.
- An export's schema is `schema_name`. `schema_` exists on manifest nodes only, and `.schema` is a bound method everywhere.
- `input_measures` is there for every metric type, so it is the key to link a metric to its semantic model.
