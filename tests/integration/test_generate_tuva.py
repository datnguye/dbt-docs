"""Integration: build the large dbt 2.0 project from its parquet info schema alone.

The ``tuva`` fixture has a singular test named ``test_snomed_relationship_references``,
which crashes dbterd's relationship algo unless it is kept out of the ERD.
"""

import re

from dbdocs.sources.factory import builder_for


def test_tuva_builds_from_parquet_alone(tuva_config, monkeypatch):
    monkeypatch.setattr("dbdocs.site.builder.ColumnLineageExtractor", None)
    data = builder_for(tuva_config).build_data()

    nodes = data["nodes"]
    assert data["metadata"]["counts"]["model"] == 571
    assert not any(node["schema"] == "data_quality" for node in nodes.values())
    assert len(data["erd"]["edges"]) == 7
    assert len(data["columnLineage"]) > 5000
    assert all(ref["node"] in nodes for refs in data["columnLineage"].values() for ref in refs)
    summary = data["health"]["testResults"]["summary"]
    assert (summary["pass"], summary["skipped"], summary["total"]) == (338, 0, 338)
    lineage_parents = data["lineage"]["parents"]
    unit_tests = [n for n in nodes if n.startswith("unit_test.")]
    assert unit_tests
    assert all(lineage_parents.get(unit_test) for unit_test in unit_tests)


def test_tuva_fixture_holds_no_local_paths(tuva_config):
    assert not re.search(r"/(Users|home|private)/", str(builder_for(tuva_config).build_data()))
