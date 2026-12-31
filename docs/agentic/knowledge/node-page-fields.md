---
type: knowledge
tags: [knowledge]
---
# Fields of a node record

The general rule is in [node details](../patterns/node-details.md). To add a field from the manifest:

- Read it in `_node_record` with a defensive `getattr` and a safe empty value: sources, seeds and exposures lack most of them. `conftest.node()` takes the existing ones as arguments.
- For something per column, build one `{node_id: {column_lower: value}}` index at the start of `build_nodes`, like `build_column_tests_index`, and pass it down. Never rebuild it per node or per column.
- `manifest_test_node_metadata` is the one place that reads a test's type, node and column. Tests of a whole table have no column and stay out of the column index on purpose.
- Contract shows for models only, or where it is enforced: "not enforced" on every seed is noise.
