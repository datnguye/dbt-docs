"""A throwaway checkout of the ``gh-pages`` branch to deploy into.

The branch is checked out in a temporary git worktree, so publishing never switches
the caller's branch, touches their working tree or rewrites the published history.
"""

import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from dbdocs.core.exceptions import DeployError
from dbdocs.core.log import logger

BRANCH = "gh-pages"


def _git(*args: str, cwd: "Path | None" = None) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError as exc:
        raise DeployError(f"`git {' '.join(args)}` failed: {exc.stderr.strip()}") from exc
    except OSError as exc:
        raise DeployError(f"`git {' '.join(args)}` failed: {exc}") from exc
    return result.stdout.strip()


def _start_point() -> str:
    """The published ``gh-pages`` commit, or a new empty one when there is none yet."""
    if _git("ls-remote", "origin", f"refs/heads/{BRANCH}"):
        _git("fetch", "origin", BRANCH)
        return _git("rev-parse", "FETCH_HEAD")
    return _git("commit-tree", _git("mktree"), "-m", f"start {BRANCH}")


@contextmanager
def gh_pages_checkout(message: str) -> Iterator[Path]:
    """Yield the branch's root directory; commit and push whatever the caller leaves in it.

    Raises :class:`DeployError` when git fails, including when someone else published
    in the meantime: the push is never forced.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / BRANCH
        _git("worktree", "add", "--detach", str(root), _start_point())
        try:
            if (
                _git("config", "--get", "--type=bool", "--default=false", "core.sparseCheckout")
                == "true"
            ):
                _git("sparse-checkout", "disable", cwd=root)
            yield root
            (root / ".nojekyll").touch()
            _git("add", "--all", "--force", cwd=root)
            _git("commit", "--no-verify", "--allow-empty", "-m", message, cwd=root)
            commit = _git("rev-parse", "HEAD", cwd=root)
            _git("push", "origin", f"{commit}:refs/heads/{BRANCH}")
        finally:
            _git("worktree", "remove", "--force", str(root))
    logger.info("Pushed %s.", BRANCH)
