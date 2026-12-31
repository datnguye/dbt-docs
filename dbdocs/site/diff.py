"""Compare two generated sites: what changed, and which columns downstream feel it.

Works on the ``dbdocs-data.json[.gz]`` payload every ``generate`` / ``deploy`` build
already carries, so any published site can serve as the base; no dbt run, git history
or warehouse is involved.
"""

import gzip
import json
import re
import zlib
from collections import defaultdict
from pathlib import Path

from dbdocs.core.exceptions import DiffError
from dbdocs.extract.column_lineage import column_expressions

#: GitHub refuses a comment body over 65,536 characters; the rest is room for a marker.
MAX_COMMENT_LENGTH = 65_000

PAYLOAD_NAMES = ("dbdocs-data.json.gz", "dbdocs-data.json")
_COMPARED_FIELDS = {
    "materialization": "materialization",
    "access": "access",
    "contract_enforced": "contract",
}
_CATALOGED_TYPES = ("model", "seed", "snapshot")
_MAX_ROWS = 50
_MAX_LISTED = 8
_CUT_NOTE = "\n… cut to fit a comment: run `dbdocs diff --format json` for all of it.\n"


def load_site(path: "str | Path") -> dict:
    """The data dict of a generated site, given its directory or payload file."""
    location = Path(path)
    if location.is_dir():
        found = [location / name for name in PAYLOAD_NAMES if (location / name).is_file()]
        if not found:
            raise DiffError(f"No {PAYLOAD_NAMES[0]} in {location}: is it a generated site?")
        location = found[0]
    try:
        raw = location.read_bytes()
        data = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    except (OSError, EOFError, zlib.error, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DiffError(f"Could not read site data from {location}: {exc}") from exc
    if not isinstance(data, dict) or "nodes" not in data:
        raise DiffError(f"{location} is not a dbdocs data payload.")
    return data


def compare(base: dict, head: dict) -> dict:
    """``{added, removed, modified, columns, unchecked}`` between two site data dicts.

    ``columns`` lists every column of a surviving node that was removed, retyped or
    recalculated, each with the downstream columns that (transitively) derive from it.
    ``unchecked`` lists the surviving nodes the warehouse catalog lacks on either side:
    their column list is incomplete, so only their calculations are compared.
    """
    base_nodes, head_nodes = base["nodes"], head["nodes"]
    surviving = sorted(set(base_nodes) & set(head_nodes))
    children = _children(base, head)
    schemas = _sql_schema(base_nodes), _sql_schema(head_nodes)
    modified, columns = [], []
    for node_id in surviving:
        before, after = base_nodes[node_id], head_nodes[node_id]
        changes = _node_changes(before, after)
        added, changed = _column_changes(node_id, base, head, schemas)
        if not (changes or added or changed):
            continue
        modified.append(
            {
                "id": node_id,
                "changes": changes,
                "columns_added": added,
                "downstream": len((head.get("lineage", {}).get("children") or {}).get(node_id, [])),
            }
        )
        columns += [
            {
                "node": node_id,
                "column": column,
                "change": change,
                "affects": _affected(node_id, column, children, head_nodes),
            }
            for column, change in changed
        ]
    return {
        "added": sorted(set(head_nodes) - set(base_nodes)),
        "removed": sorted(set(base_nodes) - set(head_nodes)),
        "modified": modified,
        "columns": columns,
        "unchecked": [
            node_id
            for node_id in surviving
            if head_nodes[node_id].get("resource_type") in _CATALOGED_TYPES
            and head_nodes[node_id].get("materialization") != "ephemeral"
            and not _cataloged(base_nodes[node_id], head_nodes[node_id])
        ],
    }


def to_markdown(diff: dict) -> str:
    """Render a ``compare`` result as a pull-request comment."""
    affected = {(ref["node"], ref["column"]) for c in diff["columns"] for ref in c["affects"]}
    lines = [
        "## dbdocs diff",
        "",
        f"**{len(diff['modified'])} changed** · {len(diff['added'])} added · "
        f"{len(diff['removed'])} removed · **{len(affected)} downstream columns affected**",
    ]
    if diff["unchecked"]:
        lines += [
            "",
            f"_{len(diff['unchecked'])} model(s) are missing from the warehouse catalog on one "
            "side, so removed, retyped and new columns can't be told there._",
        ]
    if diff["columns"]:
        lines += ["", "### Column impact", "", "| Column | Change | Affects |", "|---|---|---|"]
        ranked = sorted(diff["columns"], key=lambda c: -len(c["affects"]))
        lines += _capped([_column_row(c) for c in ranked], "| … | {} more | |")
    if diff["modified"]:
        lines += ["", "### Changed", ""]
        lines += _capped([_modified_row(m) for m in diff["modified"]], "- … {} more")
    for title in ("added", "removed"):
        if diff[title]:
            lines += ["", f"### {title.capitalize()}", ""]
            lines += _capped([f"- {_code(node_id)}" for node_id in diff[title]], "- … {} more")
    text = "\n".join(lines) + "\n"
    if len(text) <= MAX_COMMENT_LENGTH:
        return text
    return text[: text.rindex("\n", 0, MAX_COMMENT_LENGTH - len(_CUT_NOTE)) + 1] + _CUT_NOTE


def _cataloged(before: dict, after: dict) -> bool:
    return bool(before.get("in_catalog") and after.get("in_catalog"))


def _edited_macros(before: dict, after: dict) -> "list[str]":
    """Project macros the node calls whose code differs; package upgrades don't count."""
    old, new = (
        {m["name"]: m["sql"] for m in n.get("macros") or [] if m["package"] == n.get("package")}
        for n in (before, after)
    )
    return sorted(name for name in set(old) & set(new) if old[name] != new[name])


def _node_changes(before: dict, after: dict) -> "list[str]":
    changes = ["SQL"] if before.get("raw_code") != after.get("raw_code") else []
    for field, label in _COMPARED_FIELDS.items():
        old, new = before.get(field), after.get(field)
        if old != new:
            changes.append(f"{label} {old or 'none'} → {new or 'none'}")
    return changes + [f"macro {name}" for name in _edited_macros(before, after)]


def _column_changes(node_id: str, base: dict, head: dict, schemas: tuple) -> "tuple[list, list]":
    """Names of added columns, and ``(name, change)`` for removed / retyped / recalculated."""
    before, after = base["nodes"][node_id], head["nodes"][node_id]
    old = {c["name"].lower(): c for c in before.get("columns") or []}
    new = {c["name"].lower(): c for c in after.get("columns") or []}
    recalculated = _recalculated(node_id, base, head, schemas, sorted(set(old) & set(new)))
    if not _cataloged(before, after):
        return [], [(name, "calculation") for name in sorted(recalculated)]
    changed = []
    for name in sorted(old):
        if name not in new:
            changed.append((name, "removed"))
            continue
        old_type, new_type = old[name].get("type") or "", new[name].get("type") or ""
        if old_type and new_type and old_type.lower() != new_type.lower():
            changed.append((name, f"type {old_type} → {new_type}"))
        elif name in recalculated:
            changed.append((name, "calculation"))
    return sorted(set(new) - set(old)), changed


def _recalculated(
    node_id: str, base: dict, head: dict, schemas: tuple, names: "list[str]"
) -> "set[str]":
    """Columns whose expression chain differs; only parsed when the SQL or a macro was edited."""
    before, after = base["nodes"][node_id], head["nodes"][node_id]
    if before.get("raw_code") == after.get("raw_code") and not _edited_macros(before, after):
        return set()
    old, new = (
        column_expressions(
            site["nodes"][node_id].get("compiled_code") or "",
            names,
            schema,
            site.get("metadata", {}).get("dialect"),
        )
        for site, schema in zip((base, head), schemas, strict=True)
    )
    return {name for name in names if name in old and name in new and old[name] != new[name]}


def _sql_schema(nodes: dict) -> dict:
    """sqlglot's ``{database: {schema: {table: {column: type}}}}``, to expand ``select *``."""
    schema: dict = {}
    for node in nodes.values():
        table = (node.get("relation_name") or "").rsplit(".", 1)[-1].strip('"`[]')
        if table and node.get("columns"):
            tables = schema.setdefault(node["database"], {}).setdefault(node["schema"], {})
            tables[table] = {c["name"]: c.get("type") or "UNKNOWN" for c in node["columns"]}
    return schema


def _children(*sites: dict) -> dict:
    """``(node, column) → {(node, column), ...}`` downstream edges across the sites."""
    children: dict = defaultdict(set)
    for site in sites:
        for key, refs in (site.get("columnLineage") or {}).items():
            node, column = key.rsplit(".", 1)
            for ref in refs:
                children[ref["node"], ref["column"].lower()].add((node, column.lower()))
    return children


def _affected(node_id: str, column: str, children: dict, head_nodes: dict) -> "list[dict]":
    start = (node_id, column)
    seen, queue = {start}, [start]
    while queue:
        for child in children.get(queue.pop(), ()):
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return [
        {"node": node, "column": name}
        for node, name in sorted(seen - {start})
        if any(c["name"].lower() == name for c in head_nodes.get(node, {}).get("columns") or [])
    ]


def _capped(rows: "list[str]", overflow: str) -> "list[str]":
    hidden = len(rows) - _MAX_ROWS
    return rows if hidden <= 0 else [*rows[:_MAX_ROWS], overflow.format(hidden)]


def _code(text: str) -> str:
    one_line = " ".join(str(text).split()).replace("`", "'")
    return "`" + re.sub(r"\\*\|", r"\\|", one_line) + "`"


def _change(change: str) -> str:
    """Our own label as text, the value from the site as code: it is never trusted markup."""
    label, _, value = change.partition(" ")
    return f"{label} {_code(value)}" if value else label


def _listed(items: "list[str]") -> "list[str]":
    hidden = len(items) - _MAX_LISTED
    return items if hidden <= 0 else [*items[:_MAX_LISTED], f"+{hidden} more"]


def _column_label(ref: dict) -> str:
    return _code(f"{ref['node'].rsplit('.', 1)[-1]}.{ref['column']}")


def _column_row(column: dict) -> str:
    affects = ", ".join(_listed([_column_label(ref) for ref in column["affects"]]))
    change = _change(column["change"])
    return f"| {_column_label(column)} | {change} | {affects or 'nothing downstream'} |"


def _modified_row(node: dict) -> str:
    changes = _listed([_change(change) for change in node["changes"]])
    if node["columns_added"]:
        changes.append(
            "new columns " + ", ".join(_listed([_code(c) for c in node["columns_added"]]))
        )
    detail = "; ".join(changes) or "columns"
    downstream = f" ({node['downstream']} direct dependents)" if node["downstream"] else ""
    return f"- {_code(node['id'])}: {detail}{downstream}"
