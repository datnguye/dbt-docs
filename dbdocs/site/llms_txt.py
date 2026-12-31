"""``llms.txt``, the agent guide: how to answer questions from the ``api/v1/`` files.

Follows the format of https://llmstxt.org. Links are relative, so the file works under
any base path, one per version of a versioned deploy.
"""

#: Node-file fields the guide explains; a test holds them against a real node file.
NODE_FIELDS = (
    "columns",
    "depends_on",
    "referenced_by",
    "columnLineage",
    "column_referenced_by",
    "compiled_code",
)

_TEMPLATE = """\
# {title}

> Documentation of a dbt project as static JSON files: models, columns, tests, \
lineage and health. Built {generated_at}.{summary}

**How to answer a question**

1. Find the node in `api/v1/index.json` by `name` or `description`.
2. Open its `node_url` (relative to `api/v1/`). That one file answers most questions:
   - `columns`: names, types, descriptions and tests
   - `depends_on`, `referenced_by`: the nodes directly up- and downstream
   - `columnLineage`: which columns each of its columns is computed from
   - `column_referenced_by`: which columns are computed from each of its columns
   - `compiled_code`: the SQL that builds it

To see which columns are computed from a column, follow `column_referenced_by` from node to node.

**Good to know**

- Compare column names ignoring case: warehouses and dbt spell them differently.
- Column lineage covers values only. A column used just in a join, a filter or a grouping \
is not listed, so check `compiled_code` of the `referenced_by` nodes before calling a \
column unused or safe to change.
- Some models have no column lineage at all. An empty `columnLineage` on a node with \
`depends_on` means unknown, not unused: read its `compiled_code`.
- The whole-project files can be megabytes. Prefer node files.
- To show a person a node, link to `index.html#/node/<id>`.

## API

- [Index](api/v1/index.json): every node with its id, type, description and `node_url`
- [Lineage](api/v1/lineage.json): the whole graph of nodes
- [Column lineage](api/v1/column-lineage.json): the whole graph of columns, both directions
- [Health Check](api/v1/health.json): findings about the project, and test results
- [Node schema](api/v1/schema/node.schema.json): the main fields of a node file
"""


def render(metadata: dict) -> str:
    """The guide for one site, given its ``metadata``."""
    description = " ".join((metadata.get("site_description") or "").split())
    return _TEMPLATE.format(
        title=metadata["project_name"],
        summary=f" {description}" if description else "",
        generated_at=metadata["generated_at"],
    )
