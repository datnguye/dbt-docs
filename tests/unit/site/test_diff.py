import gzip
import json

import pytest

from dbdocs.core.exceptions import DiffError
from dbdocs.site import diff

STG, ORDERS, MART = "model.s.stg", "model.s.orders", "model.s.mart"


def _node(node_id, sql, columns, schema="prod", **fields):
    name = node_id.rsplit(".", 1)[-1]
    return {
        "id": node_id,
        "resource_type": "model",
        "package": "s",
        "in_catalog": True,
        "database": "db",
        "schema": schema,
        "relation_name": f'"db"."{schema}"."{name}"',
        "raw_code": sql,
        "compiled_code": sql.format(schema=f"db.{schema}"),
        "columns": [{"name": c, "type": t} for c, t in columns.items()],
        **fields,
    }


def _site(schema="prod", stg_columns=None, orders_sql=None, **orders_fields):
    orders_sql = orders_sql or (
        "with s as (select * from {schema}.stg) select id, amount * 2 as total from s"
    )
    nodes = [
        _node(STG, "select 1", stg_columns or {"ID": "int", "AMOUNT": "int"}, schema),
        _node(ORDERS, orders_sql, {"id": "int", "total": "int"}, schema, **orders_fields),
        _node(MART, "select total as revenue from {schema}.orders", {"revenue": "int"}, schema),
    ]
    return {
        "metadata": {"dialect": "duckdb"},
        "nodes": {n["id"]: n for n in nodes},
        "lineage": {"children": {STG: [ORDERS], ORDERS: [MART]}},
        "columnLineage": {
            f"{ORDERS}.id": [{"node": STG, "column": "ID"}],
            f"{ORDERS}.total": [{"node": STG, "column": "AMOUNT"}],
            f"{MART}.revenue": [{"node": ORDERS, "column": "total"}],
        },
    }


def _changes(result):
    return {(c["node"], c["column"]): c["change"] for c in result["columns"]}


def test_identical_sites_have_no_diff():
    assert diff.compare(_site(), _site()) == {
        "added": [],
        "removed": [],
        "modified": [],
        "columns": [],
        "unchecked": [],
    }


def test_another_target_schema_is_not_a_change():
    assert diff.compare(_site(), _site(schema="pr_7"))["modified"] == []


def test_only_the_recalculated_column_is_reported_across_schemas():
    edited = "with s as (select * from {schema}.stg) select id, amount * 3 as total from s"
    result = diff.compare(_site(), _site(schema="pr_7", orders_sql=edited))
    assert _changes(result) == {(ORDERS, "total"): "calculation"}
    assert result["columns"][0]["affects"] == [{"node": MART, "column": "revenue"}]
    assert result["modified"] == [
        {"id": ORDERS, "changes": ["SQL"], "columns_added": [], "downstream": 1}
    ]


def test_removed_column_reaches_transitive_dependents_case_insensitively():
    result = diff.compare(_site(), _site(stg_columns={"id": "int", "note": "text"}))
    assert _changes(result) == {(STG, "amount"): "removed"}
    assert result["modified"][0]["columns_added"] == ["note"]
    assert result["columns"][0]["affects"] == [
        {"node": MART, "column": "revenue"},
        {"node": ORDERS, "column": "total"},
    ]


def test_shared_dependents_are_listed_once():
    head = _site(stg_columns={"ID": "int"})
    head["columnLineage"][f"{MART}.revenue"].append({"node": STG, "column": "AMOUNT"})
    assert len(diff.compare(_site(), head)["columns"][0]["affects"]) == 2


def test_markdown_without_column_changes_has_no_impact_table():
    text = diff.to_markdown(diff.compare(_site(), _site(access="public")))
    assert "Column impact" not in text
    assert "access `none → public`" in text


def test_retyped_column_and_config_changes():
    head = _site(stg_columns={"ID": "INT", "AMOUNT": "text"}, materialization="table")
    result = diff.compare(_site(), head)
    assert _changes(result) == {(STG, "amount"): "type int → text"}
    assert result["modified"][0]["changes"] == ["materialization none → table"]


def test_a_lineage_cycle_terminates():
    head = _site(stg_columns={"ID": "int"})
    head["columnLineage"][f"{STG}.AMOUNT"] = [{"node": MART, "column": "revenue"}]
    assert len(diff.compare(_site(), head)["columns"][0]["affects"]) == 2


@pytest.mark.parametrize("sql", ["not ( sql", "select other from {schema}.stg"])
def test_unparseable_sql_still_reports_the_model(sql):
    result = diff.compare(_site(), _site(orders_sql=sql))
    assert result["columns"] == []
    assert result["modified"][0]["changes"] == ["SQL"]


def test_markdown_ranks_by_impact_and_escapes():
    head = _site(stg_columns={"AMOUNT": "a|b", "extra": "int"})
    head["nodes"]["model.s.new"] = _node("model.s.new", "select 1", {})
    del head["nodes"][MART]
    text = diff.to_markdown(diff.compare(_site(), head))
    assert text.startswith("## dbdocs diff")
    assert "**1 changed** · 1 added · 1 removed · **2 downstream columns affected**" in text
    assert "| `stg.amount` | type `int → a\\|b` | `orders.total` |" in text
    assert "- `model.s.stg`: new columns `extra` (1 direct dependents)" in text
    assert "### Added\n\n- `model.s.new`" in text
    assert "### Removed\n\n- `model.s.mart`" in text


def test_markdown_caps_long_lists():
    refs = [{"node": "model.s.m", "column": f"c{i}"} for i in range(10)]
    column = {"node": STG, "column": "id", "change": "removed", "affects": refs}
    text = diff.to_markdown(
        {
            "added": [f"model.s.m{i}" for i in range(60)],
            "removed": [],
            "modified": [],
            "columns": [column, {**column, "affects": []}],
            "unchecked": [],
        }
    )
    assert "+2 more" in text
    assert "nothing downstream" in text
    assert "- … 10 more" in text


@pytest.mark.parametrize("name", diff.PAYLOAD_NAMES)
def test_load_site_from_directory_or_file(tmp_path, name):
    raw = json.dumps(_site()).encode()
    (tmp_path / name).write_bytes(gzip.compress(raw) if name.endswith(".gz") else raw)
    assert diff.load_site(tmp_path) == diff.load_site(tmp_path / name) == _site()


@pytest.mark.parametrize("content", [b"nope", b"\x1f\x8bnope", b"[]", b"{}"])
def test_load_site_rejects_other_files(tmp_path, content):
    path = tmp_path / "x.json"
    path.write_bytes(content)
    with pytest.raises(DiffError):
        diff.load_site(path)


def test_load_site_rejects_an_empty_directory(tmp_path):
    with pytest.raises(DiffError, match="generated site"):
        diff.load_site(tmp_path)


@pytest.mark.parametrize("side", ["base", "head"])
def test_columns_are_not_compared_when_the_catalog_lacks_the_model(side):
    sites = {"base": _site(), "head": _site()}
    stg = sites[side]["nodes"][STG]
    stg.update(in_catalog=False, columns=[{"name": "ID", "type": "integer"}])
    result = diff.compare(**sites)
    assert result["modified"] == result["columns"] == []
    assert result["unchecked"] == [STG]
    assert "1 model" in diff.to_markdown(result)


def test_ephemeral_models_are_never_expected_in_the_catalog():
    site = _site(in_catalog=False, materialization="ephemeral")
    assert diff.compare(site, site)["unchecked"] == []


def _macro(sql, package="s"):
    return {"name": "money", "package": package, "sql": sql}


def test_an_edited_project_macro_counts_as_a_change():
    base, head = _site(macros=[_macro("x * 2")]), _site(macros=[_macro("x * 3")])
    orders = head["nodes"][ORDERS]
    orders["compiled_code"] = orders["compiled_code"].replace("* 2", "* 3")
    result = diff.compare(base, head)
    assert result["modified"][0]["changes"] == ["macro money"]
    assert _changes(result) == {(ORDERS, "total"): "calculation"}


def test_an_upgraded_package_macro_is_not_a_change():
    base, head = (_site(macros=[_macro(sql, "dbt_utils")]) for sql in ("a", "b"))
    assert diff.compare(base, head)["modified"] == []


def test_site_values_cannot_break_out_of_the_comment():
    hostile = "x\\|`\r\n\r\n# hi <img src=x> @org/team"
    head = _site(stg_columns={"ID": "int", "AMOUNT": hostile}, materialization=hostile)
    text = diff.to_markdown(diff.compare(_site(), head))
    quoted = "x\\|' # hi <img src=x> @org/team`"
    assert f"| type `int → {quoted} |" in text
    assert f"materialization `none → {quoted}" in text


def test_a_wide_change_still_fits_in_a_comment():
    wide = {f"a_rather_long_column_name_{i}": "int" for i in range(1000)}
    text = diff.to_markdown(diff.compare(_site(), _site(stg_columns=wide)))
    assert "+992 more" in text


def test_markdown_never_exceeds_the_comment_limit():
    result = diff.compare(_site(), _site())
    result["added"] = [f"model.s.{'m' * 3000}{i}" for i in range(50)]
    text = diff.to_markdown(result)
    assert len(text) <= diff.MAX_COMMENT_LENGTH
    assert text.endswith("--format json` for all of it.\n")


@pytest.mark.parametrize(
    "edited",
    [
        "with s as (select * from {schema}.stg) select id, amount * 2 /* cents */ as total from s",
        "with s as (select * from {schema}.stg)\nselect id, amount * 2 as total from s",
    ],
)
def test_comments_and_layout_are_not_a_calculation(edited):
    assert diff.compare(_site(), _site(orders_sql=edited))["columns"] == []


def test_a_subquery_in_another_schema_is_not_a_calculation():
    sql = "select id, (select max(amount) from {schema}.stg) as total from {schema}.stg"
    head = _site(schema="pr_7", orders_sql=sql + " where id > 0")
    assert diff.compare(_site(orders_sql=sql), head)["columns"] == []
