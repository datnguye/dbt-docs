"""The pull-request half of the GitHub Action, with git, gh and dbdocs stubbed."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github/scripts/pr-diff.sh"
MARKER = "<!-- dbdocs-diff: latest . -->"
PUBLISHED = {"LS_REMOTE": "abc refs/heads/gh-pages"}
STUBS = {
    "bin/git": """
case "$1" in
  ls-remote) echo "${LS_REMOTE:-}" ;;
  fetch) exit "${FETCH_EXIT:-0}" ;;
  show) echo payload; exit "${SHOW_EXIT:-0}" ;;
esac
""",
    "bin/gh": """
echo "$@" >> "$CALLS"
[ -z "${GH_EXIT:-}" ] || exit "$GH_EXIT"
case "$*" in *--paginate*) echo "${COMMENT_ID:-}" ;; esac
""",
    "dbdocs/bin/dbdocs": """
case "$*" in *diff*) echo "the diff" ;; esac
""",
}

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the Action runs on Linux")


@pytest.fixture
def action(tmp_path):
    for name, body in STUBS.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"#!/usr/bin/env bash{body}", encoding="utf-8")
        path.chmod(0o755)
    return tmp_path


def _run(folder, **env):
    summary, calls = folder / "summary.md", folder / "calls.txt"
    summary.touch()
    calls.touch()
    fixed = {
        "PATH": f"{folder / 'bin'}{os.pathsep}{os.environ['PATH']}",
        "RUNNER_TEMP": str(folder),
        "GITHUB_REPOSITORY": "o/r",
        "GITHUB_STEP_SUMMARY": str(summary),
        "ALIAS": "latest",
        "PR": "7",
        "CALLS": str(calls),
    }
    result = subprocess.run(
        ["bash", str(SCRIPT)], env={**fixed, **env}, capture_output=True, text=True, check=False
    )
    return result, summary.read_text(encoding="utf-8"), calls.read_text(encoding="utf-8")


@pytest.mark.parametrize("env", [{}, {**PUBLISHED, "SHOW_EXIT": "1"}])
def test_nothing_published_yet_says_so_and_passes(action, env):
    result, summary, calls = _run(action, **env)
    assert result.returncode == 0
    assert "nothing to compare with" in result.stdout
    assert (summary, calls) == ("", "")


def test_a_published_site_that_cannot_be_fetched_fails(action):
    assert _run(action, **PUBLISHED, FETCH_EXIT="3")[0].returncode == 3


@pytest.mark.parametrize(
    ("comment", "call"),
    [("", "POST repos/o/r/issues/7/comments"), ("42", "PATCH repos/o/r/issues/comments/42")],
)
def test_the_diff_goes_to_the_summary_and_one_comment(action, comment, call):
    result, summary, calls = _run(action, **PUBLISHED, COMMENT_ID=comment)
    assert result.returncode == 0
    assert summary == f"{MARKER}\nthe diff\n"
    assert len(calls.splitlines()) == 2
    assert call in calls


def test_no_right_to_comment_warns_and_passes(action):
    result, summary, _ = _run(action, **PUBLISHED, GH_EXIT="1")
    assert result.returncode == 0
    assert "::warning::Could not comment" in result.stdout
    assert "the diff" in summary
