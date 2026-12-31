import subprocess
from functools import partial

import pytest
import spec_guard

CODE, TEST, SPEC = "dbdocs/site/diff.py", "tests/unit/test_a.py", "docs/agentic/spec.md"


def _fake_git(outputs, *args):
    return outputs.get(args[0], "")


def _status(*paths):
    return partial(
        _fake_git, {"status": "".join(f"?? {p}\0" for p in paths), "merge-base": "abc\n"}
    )


@pytest.mark.parametrize(
    ("files", "count"),
    [
        ([], 0),
        ([SPEC], 0),
        ([CODE, TEST, SPEC], 0),
        ([CODE, "frontend/test/unit/a.test.ts", "docs/agentic/proposals/x.md"], 0),
        ([CODE, TEST], 1),
        ([CODE, "docs/agentic/ontology.md"], 1),
        (["frontend/src/lib/a.ts"], 2),
        (["action.yml"], 2),
        (["dbdocs/site/bundle/assets/graph/index.js"], 0),
        (["docs/site/nav/guide/search.md", "uv.lock"], 0),
    ],
)
def test_problems(files, count):
    assert len(spec_guard.problems(set(files))) == count


def test_tests_only_does_not_ask_for_a_contract_change():
    assert spec_guard.problems({CODE, TEST}, tests_only=True) == []
    assert len(spec_guard.problems({CODE}, tests_only=True)) == 1


def test_changed_files_are_the_working_tree_and_everything_since_the_fork():
    git = partial(
        _fake_git,
        {
            "status": f"D  {CODE}\0 M {TEST}\0",
            "merge-base": "abc\n",
            "diff": f"{SPEC}\0",
        },
    )
    assert spec_guard.changed_files("main", git) == {CODE, TEST, SPEC}


@pytest.mark.parametrize(
    ("argv", "paths", "code"),
    [
        (["--hook"], [CODE], 2),
        ([], [CODE], 1),
        (["--base", "main"], [CODE, TEST, SPEC], 0),
        (["--tests-only"], [CODE, TEST], 0),
    ],
)
def test_main(argv, paths, code, capsys):
    assert spec_guard.main(argv, "{}", _status(*paths)) == code
    assert bool(capsys.readouterr().err) == bool(code)


def test_an_unknown_base_fails_the_cli_but_not_the_hook(capsys):
    assert spec_guard.main(["--base", "gone"], "", partial(_fake_git, {})) == 1
    assert "gone" in capsys.readouterr().err
    assert spec_guard.main(["--hook", "--base", "gone"], "{}", partial(_fake_git, {})) == 0


def test_the_stop_hook_never_blocks_twice():
    assert spec_guard.main(["--hook"], '{"stop_hook_active": true}', _status(CODE)) == 0


def test_run_git_is_empty_when_git_fails(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert spec_guard.run_git("rev-parse", "nope") == ""
    subprocess.run(["git", "init", "-q"], check=True)
    (tmp_path / "a").touch()
    assert spec_guard.run_git("status", "--porcelain") == "?? a\n"
