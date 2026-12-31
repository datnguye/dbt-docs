import json
from functools import partial

from click.testing import CliRunner

import dbdocs.cli.main as cli_main
from dbdocs.cli.main import dbdocs
from dbdocs.core.config import DbDocsConfig
from dbdocs.core.exceptions import DbDocsConfigError, DeployError, LineageError
from dbdocs.main import main
from dbdocs.site.builder import ReportBuilder


def _fake_deploy(seen, config, version, alias, push, title, builder):
    seen.update(version=version, alias=alias, push=push, title=title, builder=builder)
    return "/site/1.2"


def _failing_deploy(config, **kwargs):
    raise DeployError("push failed")


def _fake_builder_for(seen, config):
    seen["config"] = config
    seen["builder"] = ReportBuilder(config)
    return seen["builder"]


def test_version_flag_reports_version():
    result = CliRunner().invoke(dbdocs, ["--version"])
    assert result.exit_code == 0
    assert cli_main.__version__ in result.output


def test_no_args_shows_help():
    result = CliRunner().invoke(dbdocs, [])
    assert result.exit_code != 0
    assert "Usage" in result.output
    assert "generate" in result.output


def test_generate_builds_site(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        ReportBuilder,
        "generate",
        lambda self, output_dir: seen.setdefault("out", output_dir) or "/site",
    )
    result = CliRunner().invoke(dbdocs, ["generate"])
    assert result.exit_code == 0
    # The build was invoked; the builder itself logs the "Generated site at ..."
    # line, so the CLI no longer echoes a duplicate.
    assert "out" in seen


def test_generate_dialect_override(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        ReportBuilder,
        "generate",
        lambda self, output_dir: seen.setdefault("dialect", self.config.dialect) or "/site",
    )
    result = CliRunner().invoke(dbdocs, ["generate", "--dialect", "bigquery"])
    assert result.exit_code == 0
    assert seen["dialect"] == "bigquery"


def test_generate_run_results_override(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        ReportBuilder,
        "generate",
        lambda self, output_dir: seen.setdefault("run_results", self.config.run_results) or "/site",
    )
    result = CliRunner().invoke(dbdocs, ["generate", "--run-results", "/custom/run_results.json"])
    assert result.exit_code == 0
    assert seen["run_results"] == "/custom/run_results.json"


def test_generate_output_dir_override(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        ReportBuilder,
        "generate",
        lambda self, output_dir: seen.setdefault("out", output_dir) or "/x",
    )
    result = CliRunner().invoke(dbdocs, ["generate", "-o", "/custom"])
    assert result.exit_code == 0
    assert seen["out"] == "/custom"


def test_generate_dbdocs_error_is_clean(monkeypatch):
    def _boom(self, output_dir):
        raise LineageError("kaboom")

    monkeypatch.setattr(ReportBuilder, "generate", _boom)
    result = CliRunner().invoke(dbdocs, ["generate"])
    assert result.exit_code != 0
    assert "kaboom" in result.output


def test_serve_command(monkeypatch):
    served = {}

    class _FakeServer:
        def __init__(self, addr, handler):
            served["addr"] = addr

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def serve_forever(self):
            served["served"] = True

    monkeypatch.setattr(cli_main.socketserver, "ThreadingTCPServer", _FakeServer)
    result = CliRunner().invoke(dbdocs, ["serve", "--port", "9001"])
    assert result.exit_code == 0
    assert served["addr"] == ("127.0.0.1", 9001)
    assert served["served"] is True
    assert _FakeServer.request_queue_size == 128


def test_serve_suppresses_version_banner(monkeypatch):
    """`serve` is a long-running command — it should not log the version banner."""
    msgs = []
    monkeypatch.setattr(cli_main.logger, "info", lambda m, *a: msgs.append(m % a))
    monkeypatch.setattr(
        cli_main.socketserver,
        "ThreadingTCPServer",
        type(
            "_S",
            (),
            {
                "__init__": lambda self, addr, handler: None,
                "__enter__": lambda self: self,
                "__exit__": lambda self, *a: False,
                "serve_forever": lambda self: None,
            },
        ),
    )
    CliRunner().invoke(dbdocs, ["serve"])
    assert not any("Run with dbdocs" in m for m in msgs)


def test_generate_logs_version_banner(monkeypatch):
    """Build commands keep the version banner (it records the build version)."""
    msgs = []
    monkeypatch.setattr(cli_main.logger, "info", lambda m, *a: msgs.append(m % a))
    monkeypatch.setattr(ReportBuilder, "generate", lambda self, output_dir: "/site")
    CliRunner().invoke(dbdocs, ["generate"])
    assert any("Run with dbdocs" in m for m in msgs)


def test_deploy_command(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli_main.deploy_module, "deploy", partial(_fake_deploy, seen))
    result = CliRunner().invoke(
        dbdocs, ["deploy", "--version", "1.2", "--alias", "latest", "--title", "v1.2", "--push"]
    )
    assert result.exit_code == 0
    assert type(seen.pop("builder")) is ReportBuilder
    assert seen == {"version": "1.2", "alias": "latest", "push": True, "title": "v1.2"}
    assert "Deployed version 1.2" in result.output


def test_deploy_delete_command(monkeypatch):
    seen = {}

    def _delete(config, version, push):
        seen.update(version=version, push=push)

    monkeypatch.setattr(cli_main.deploy_module, "delete", _delete)
    result = CliRunner().invoke(dbdocs, ["deploy", "--version", "1.0", "--delete"])
    assert result.exit_code == 0
    assert seen == {"version": "1.0", "push": False}
    assert "Deleted version 1.0" in result.output


def test_deploy_dbdocs_error_is_clean(monkeypatch):
    monkeypatch.setattr(cli_main.deploy_module, "deploy", _failing_deploy)
    result = CliRunner().invoke(dbdocs, ["deploy", "--version", "1.0"])
    assert result.exit_code != 0
    assert "push failed" in result.output


def test_config_error_is_clean_error(monkeypatch):
    def _boom(path):
        raise DbDocsConfigError("bad yaml")

    monkeypatch.setattr(cli_main.DbDocsConfig, "load", staticmethod(_boom))
    result = CliRunner().invoke(dbdocs, ["generate"])
    assert result.exit_code != 0
    assert "bad yaml" in result.output


def test_group_config_option_flows_to_subcommand(monkeypatch, tmp_path):
    cfg_file = tmp_path / "dbdocs.yml"
    cfg_file.write_text("site_name: From File\n", encoding="utf-8")

    seen = {}
    monkeypatch.setattr(
        ReportBuilder,
        "generate",
        lambda self, output_dir: seen.setdefault("config", self.config) or "/s",
    )
    result = CliRunner().invoke(dbdocs, ["--config", str(cfg_file), "generate"])
    assert result.exit_code == 0
    assert isinstance(seen["config"], DbDocsConfig)
    assert seen["config"].site_name == "From File"


def test_main_entrypoint_invokes_cli(monkeypatch):
    called = []
    monkeypatch.setattr("dbdocs.main.cli.dbdocs", lambda: called.append(True))
    main()
    assert called == [True]


def _capture_builder(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli_main, "builder_for", partial(_fake_builder_for, seen))
    monkeypatch.setattr(ReportBuilder, "generate", lambda self, output_dir: "/s")
    return seen


def test_generate_info_schema_flags_flow_to_config(monkeypatch):
    seen = _capture_builder(monkeypatch)
    result = CliRunner().invoke(
        dbdocs, ["generate", "--info-schema", "--info-schema-dir", "some/dir"]
    )
    assert result.exit_code == 0
    assert seen["config"].info_schema is True
    assert seen["config"].info_schema_dir == "some/dir"


def test_generate_info_schema_defaults_off(monkeypatch):
    seen = _capture_builder(monkeypatch)
    CliRunner().invoke(dbdocs, ["generate"])
    assert seen["config"].info_schema is False
    assert seen["config"].info_schema_dir is None


def test_generate_no_info_schema_overrides_config(monkeypatch, tmp_path):
    cfg_file = tmp_path / "dbdocs.yml"
    cfg_file.write_text("info_schema: true\n", encoding="utf-8")
    seen = _capture_builder(monkeypatch)
    CliRunner().invoke(dbdocs, ["-c", str(cfg_file), "generate", "--no-info-schema"])
    assert seen["config"].info_schema is False


def test_deploy_info_schema_flags_flow_to_config(monkeypatch):
    seen = _capture_builder(monkeypatch)
    deployed = {}
    monkeypatch.setattr(cli_main.deploy_module, "deploy", partial(_fake_deploy, deployed))
    result = CliRunner().invoke(
        dbdocs, ["deploy", "--version", "1.0", "--info-schema", "--info-schema-dir", "d"]
    )
    assert result.exit_code == 0
    assert seen["config"].info_schema is True
    assert seen["config"].info_schema_dir == "d"
    assert deployed["builder"] is seen["builder"]


def _write_site(directory, *node_ids):
    directory.mkdir()
    nodes = {node_id: {"id": node_id} for node_id in node_ids}
    (directory / "dbdocs-data.json").write_text(json.dumps({"nodes": nodes}), encoding="utf-8")
    return str(directory)


def test_diff_prints_markdown_against_the_configured_output_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "dbdocs.yml").write_text("output_dir: head\n", encoding="utf-8")
    base = _write_site(tmp_path / "base", "model.s.a")
    _write_site(tmp_path / "head", "model.s.a", "model.s.b")
    result = CliRunner().invoke(dbdocs, ["diff", base])
    assert result.exit_code == 0
    assert "- `model.s.b`" in result.output


def test_diff_writes_json_to_a_file(tmp_path):
    base = _write_site(tmp_path / "base", "model.s.a")
    head = _write_site(tmp_path / "head")
    out = tmp_path / "diff.json"
    result = CliRunner().invoke(dbdocs, ["diff", base, head, "--format", "json", "-o", str(out)])
    assert result.exit_code == 0
    assert json.loads(out.read_text(encoding="utf-8"))["removed"] == ["model.s.a"]


def test_diff_error_is_clean(tmp_path):
    result = CliRunner().invoke(dbdocs, ["diff", str(tmp_path)])
    assert result.exit_code == 1
    assert "is it a generated site?" in result.output


def test_diff_into_a_missing_directory_is_clean(tmp_path):
    base = _write_site(tmp_path / "base", "model.s.a")
    out = str(tmp_path / "missing" / "diff.md")
    result = CliRunner().invoke(dbdocs, ["diff", base, base, "-o", out])
    assert result.exit_code == 1
    assert "Error" in result.output


def test_generate_without_artifacts_is_one_line_and_keeps_the_old_site(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    old = tmp_path / "target/site/index.html"
    old.parent.mkdir(parents=True)
    old.touch()
    result = CliRunner().invoke(dbdocs, ["generate"])
    assert result.output.startswith("Error: No manifest.json in ")
    assert old.exists()


def test_serve_reports_an_escaping_output_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "dbdocs.yml").write_text("output_dir: ../out", encoding="utf-8")
    result = CliRunner().invoke(dbdocs, ["serve"])
    assert result.output.startswith("Error: output_dir '../out' escapes")
