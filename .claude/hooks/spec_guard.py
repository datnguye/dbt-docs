#!/usr/bin/env python3
"""Product code moves together with its contract and its tests (decision 0001).

A Stop hook (``--hook``) or a CLI: ``--base <ref>`` adds everything changed since the
branch left ``ref``; ``--tests-only`` is for a fix the spec already describes.
"""

import subprocess
import sys
from collections.abc import Callable

from hook_input import read_hook_input

PRODUCT = ("dbdocs/", "frontend/src/", "action.yml", ".github/scripts/pr-diff.sh")
GENERATED = ("dbdocs/site/bundle/assets/graph/", "dbdocs/site/bundle/assets/vendor/")
TESTS = ("tests/", "frontend/test/")
CONTRACT = (
    "docs/agentic/spec.md",
    "docs/agentic/ontology.md",
    "docs/agentic/decisions/",
    "docs/agentic/proposals/",
)


def run_git(*args: str) -> str:
    """git's output, empty when it fails."""
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else ""


def changed_files(fork: str, git: "Callable[..., str]") -> "set[str]":
    """Every path changed in the working tree, plus those changed since ``fork``."""
    status = git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    files = {entry[3:] for entry in status.split("\0") if entry}
    if fork:
        diff = git("diff", "--name-only", "-z", "--no-renames", fork)
        files.update(path for path in diff.split("\0") if path)
    return files


def problems(files: "set[str]", tests_only: bool = False) -> "list[str]":
    if not any(f.startswith(PRODUCT) and not f.startswith(GENERATED) for f in files):
        return []
    found = []
    if not tests_only and not any(f.startswith(CONTRACT) for f in files):
        found.append(
            "Product code changed with no contract change under docs/agentic/: run /spec, "
            "or say which spec line already describes it (a fix) or that behaviour is "
            "unchanged (a refactor)."
        )
    if not any(f.startswith(TESTS) for f in files):
        found.append("Product code changed with no test change under tests/ or frontend/test/.")
    return found


def main(argv: "list[str]", stdin: str, git: "Callable[..., str]" = run_git) -> int:
    """0 when specified and tested; 2 blocks the Stop hook once, 1 fails the CLI."""
    hook = "--hook" in argv
    if hook and read_hook_input(stdin).get("stop_hook_active"):
        return 0
    base = argv[argv.index("--base") + 1] if "--base" in argv else None
    fork = git("merge-base", base, "HEAD").strip() if base else ""
    if base and not fork and not hook:
        print(f"Can't find where this branch left {base}: fetch it first.", file=sys.stderr)
        return 1
    found = problems(changed_files(fork, git), "--tests-only" in argv)
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        return 0
    return 2 if hook else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read() if "--hook" in sys.argv else ""))
