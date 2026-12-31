"""Publishing against a real (local, bare) git remote."""

import subprocess
from pathlib import Path

import pytest

from dbdocs.core.config import DbDocsConfig
from dbdocs.core.exceptions import DeployError
from dbdocs.site import deploy as deploy_mod
from dbdocs.site import gh_pages
from dbdocs.site.builder import ReportBuilder


def _git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def _fake_generate(self, output_dir=None, versioned=False):
    Path(output_dir).mkdir(parents=True)
    (Path(output_dir) / "index.html").write_text("<html></html>", encoding="utf-8")


@pytest.fixture
def remote(tmp_path):
    path = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", str(path))
    return path


@pytest.fixture
def project(tmp_path, remote, monkeypatch):
    """A repo on ``main`` with an uncommitted edit, a failing commit hook and a remote."""
    path = tmp_path / "project"
    path.mkdir()
    _git(path, "init", "-b", "main")
    for key, value in {"user.name": "t", "user.email": "t@example.com"}.items():
        _git(path, "config", key, value)
    _git(path, "remote", "add", "origin", "../remote.git")
    (path / "model.sql").write_text("select 1", encoding="utf-8")
    _git(path, "add", ".")
    _git(path, "commit", "-m", "init")
    (path / "model.sql").write_text("select 2", encoding="utf-8")
    hook = path / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    monkeypatch.chdir(path)
    monkeypatch.setattr(ReportBuilder, "generate", _fake_generate)
    return path


def _published(remote):
    return set(_git(remote, "ls-tree", "-r", "--name-only", "gh-pages").splitlines())


def test_push_adds_versions_side_by_side(project, remote):
    assert deploy_mod.deploy(DbDocsConfig(), "1.0", alias="latest", push=True) == "gh-pages:1.0"
    deploy_mod.deploy(DbDocsConfig(), "2.0", alias="latest", push=True)
    assert _published(remote) == {
        ".nojekyll",
        "index.html",
        "versions.json",
        "1.0/index.html",
        "2.0/index.html",
        "latest/index.html",
    }
    assert _git(remote, "rev-list", "--count", "gh-pages") == "3"


def test_push_leaves_the_caller_alone(project):
    deploy_mod.deploy(DbDocsConfig(), "1.0", push=True)
    assert _git(project, "branch", "--show-current") == "main"
    assert _git(project, "branch", "--list", "gh-pages") == ""
    assert _git(project, "status", "--porcelain") == "M model.sql"
    assert len(_git(project, "worktree", "list").splitlines()) == 1


def test_delete_with_push(project, remote):
    deploy_mod.deploy(DbDocsConfig(), "1.0", push=True)
    deploy_mod.deploy(DbDocsConfig(), "2.0", push=True)
    deploy_mod.delete(DbDocsConfig(), "1.0", push=True)
    assert "2.0/index.html" in _published(remote)
    assert "1.0/index.html" not in _published(remote)


def test_failed_build_publishes_nothing_and_cleans_up(project, remote):
    with pytest.raises(DeployError, match="not deployed"):
        deploy_mod.delete(DbDocsConfig(), "9.9", push=True)
    assert _git(remote, "branch", "--list") == ""
    assert len(_git(project, "worktree", "list").splitlines()) == 1


def test_git_failure_is_a_deploy_error(project):
    _git(project, "remote", "remove", "origin")
    with pytest.raises(DeployError, match="ls-remote"):
        deploy_mod.deploy(DbDocsConfig(), "1.0", push=True)


def test_missing_git_is_a_deploy_error(project, monkeypatch):
    monkeypatch.setenv("PATH", "")
    with pytest.raises(DeployError, match="failed"):
        gh_pages._git("status")


def test_first_publish_next_to_a_branch_with_a_similar_name(project, remote):
    _git(project, "push", "origin", "main:refs/heads/feature/gh-pages")
    deploy_mod.deploy(DbDocsConfig(), "1.0", push=True)
    assert "1.0/index.html" in _published(remote)


def test_push_from_a_sparse_checkout(project, remote):
    deploy_mod.deploy(DbDocsConfig(), "1.0", push=True)
    _git(project, "sparse-checkout", "set", "models")
    deploy_mod.deploy(DbDocsConfig(), "2.0", push=True)
    assert {"1.0/index.html", "2.0/index.html"} <= _published(remote)
    assert _git(project, "sparse-checkout", "list") == "models"
