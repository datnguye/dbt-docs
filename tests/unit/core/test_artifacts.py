import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from dbdocs.core import artifacts
from dbdocs.core.exceptions import ArtifactError


def test_artifact_version_extracts_int(tmp_path):
    (tmp_path / "manifest.json").write_text(
        '{"metadata": {"dbt_schema_version": "https://schemas.getdbt.com/dbt/manifest/v12.json"}}',
        encoding="utf-8",
    )
    assert artifacts.artifact_version(str(tmp_path), "manifest") == 12


def test_artifact_version_none_when_unparseable(tmp_path):
    (tmp_path / "catalog.json").write_text('{"metadata": {}}', encoding="utf-8")
    assert artifacts.artifact_version(str(tmp_path), "catalog") is None


def test_artifact_version_none_when_file_missing(tmp_path):
    assert artifacts.artifact_version(str(tmp_path), "manifest") is None


def test_artifact_version_none_on_bad_json(tmp_path):
    (tmp_path / "manifest.json").write_text("{not json", encoding="utf-8")
    assert artifacts.artifact_version(str(tmp_path), "manifest") is None


def test_adapter_type_read(tmp_path):
    (tmp_path / "manifest.json").write_text(
        '{"metadata": {"adapter_type": "snowflake"}}', encoding="utf-8"
    )
    assert artifacts.adapter_type(str(tmp_path)) == "snowflake"


def test_adapter_type_none_on_missing(tmp_path):
    assert artifacts.adapter_type(str(tmp_path)) is None


def test_db_schema_reads_alias_not_method():
    # `schema` here is a callable (mimicking Pydantic's BaseModel.schema); the
    # value must come from `schema_`.
    entity = SimpleNamespace(database="DB", schema_="SCH", schema=lambda: "WRONG")
    assert artifacts.db_schema(entity) == ("DB", "SCH")


def test_db_schema_falls_back_to_unknown():
    entity = SimpleNamespace(database=None, schema_=None)
    assert artifacts.db_schema(entity) == (artifacts.UNKNOWN, artifacts.UNKNOWN)


def test_node_name():
    assert artifacts.node_name("model.shop.customers") == "customers"


def test_public_constants_exported():
    assert artifacts.CODE_ONLY_PREFIXES == ("analysis.", "operation.")
    assert "metric." in artifacts.COLLECTION_ATTRS
    assert artifacts.COLLECTION_ATTRS["metric."] == "metrics"


@pytest.fixture
def fake_dbterd(monkeypatch, tmp_path):
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(artifacts, "artifact_version", lambda path, artifact: 12)
    monkeypatch.setattr(artifacts.file, "read_manifest", lambda path, version: ("m", path, version))
    monkeypatch.setattr(artifacts.file, "read_catalog", lambda path, version: ("c", path, version))


def test_load_artifacts_uses_dbterd(fake_dbterd, tmp_path):
    (tmp_path / "catalog.json").write_text("{}", encoding="utf-8")
    manifest, catalog = artifacts.load_artifacts(str(tmp_path))
    assert manifest == ("m", str(tmp_path), 12)
    assert catalog == ("c", str(tmp_path), 12)


def test_load_artifacts_without_catalog_returns_none(fake_dbterd, tmp_path):
    manifest, catalog = artifacts.load_artifacts(str(tmp_path))
    assert manifest == ("m", str(tmp_path), 12)
    assert catalog is None


def test_load_artifacts_names_a_missing_manifest(tmp_path):
    with pytest.raises(ArtifactError, match=r"No manifest\.json in .*run dbt"):
        artifacts.load_artifacts(str(tmp_path))


@pytest.mark.parametrize("name", ["manifest", "catalog"])
@pytest.mark.parametrize(
    "body",
    [
        "{bad",
        "{}",
        "[]",
        '{"metadata": {"dbt_schema_version": null}}',
        '{"metadata": {"dbt_schema_version": "https://schemas.getdbt.com/dbt/manifest/v12.json"}}',
    ],
)
def test_load_artifacts_names_an_unreadable_artifact(monkeypatch, tmp_path, name, body):
    if name == "catalog":
        monkeypatch.setattr(artifacts.file, "read_manifest", lambda path, version: "m")
        (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    (tmp_path / f"{name}.json").write_text(body, encoding="utf-8")
    with pytest.raises(ArtifactError, match=rf"Could not read .*{name}\.json"):
        artifacts.load_artifacts(str(tmp_path))


def test_load_artifacts_names_the_invalid_field(tmp_path):
    source = Path(__file__).parents[2] / "fixtures/jaffle_shop/manifest.json"
    manifest = json.loads(source.read_text(encoding="utf-8"))
    manifest["nodes"]["model.jaffle_shop.orders"]["created_at"] = "soon"
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ArtifactError, match=r"model\.jaffle_shop\.orders.*valid number"):
        artifacts.load_artifacts(str(tmp_path))
