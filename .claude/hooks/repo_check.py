#!/usr/bin/env python3
"""Contract hygiene: proposal names, the decision index and retired terms.

A PostToolUse hook (``--hook``, only after an edit under docs/agentic/) or a CLI.
"""

import re
import sys
from pathlib import Path

from hook_input import read_hook_input

ROOT = Path(__file__).resolve().parents[2]
PROPOSAL_NAME = re.compile(r"^(0000-template|\d{8}-[0-9a-f]{4}-[a-z0-9-]+)\.md$")
SCANNED = ("dbdocs", "frontend/src", "docs/site/nav")
SCANNED_TYPES = (".py", ".js", ".ts", ".tsx", ".html", ".css", ".md")
SKIPPED = ("vendor", "graph", "node_modules")


def proposal_problems(root: Path) -> "list[str]":
    names = sorted(p.name for p in (root / "docs/agentic/proposals").glob("*.md"))
    return [
        f"docs/agentic/proposals/{name}: name it <YYYYMMDD>-<4 hex>-<slug>.md"
        for name in names
        if not PROPOSAL_NAME.match(name)
    ]


def decision_problems(root: Path) -> "list[str]":
    folder = root / "docs/agentic/decisions"
    index = (folder / "README.md").read_text(encoding="utf-8")
    return [
        f"docs/agentic/decisions/{path.name} is not listed in README.md"
        for path in sorted(folder.glob("[0-9]*.md"))
        if path.name not in index
    ]


def retired_terms(root: Path) -> "list[str]":
    """The first column of the ontology's Retired terms table."""
    ontology = (root / "docs/agentic/ontology.md").read_text(encoding="utf-8")
    _, _, section = ontology.partition("## Retired terms")
    rows = [line for line in section.splitlines() if line.startswith("|")][2:]
    return [row.split("|")[1].strip(" `") for row in rows]


def term_problems(root: Path) -> "list[str]":
    terms = retired_terms(root)
    if not terms:
        return []
    pattern = re.compile(rf"\b({'|'.join(map(re.escape, terms))})\b", re.IGNORECASE)
    found = []
    for path in sorted(p for folder in SCANNED for p in (root / folder).rglob("*")):
        relative = path.relative_to(root)
        if path.suffix not in SCANNED_TYPES or any(part in SKIPPED for part in relative.parts):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = pattern.search(line)
            if match:
                found.append(f"{relative.as_posix()}:{number}: retired term `{match[0]}`")
    return found


def problems(root: Path) -> "list[str]":
    return proposal_problems(root) + decision_problems(root) + term_problems(root)


def main(argv: "list[str]", stdin: str, root: Path = ROOT) -> int:
    """0 when clean; 2 shows the hook's message to Claude Code, 1 fails the CLI."""
    hook = "--hook" in argv
    if hook:
        edited = read_hook_input(stdin).get("tool_input", {}).get("file_path", "")
        if "docs/agentic/" not in Path(edited).as_posix():
            return 0
    found = problems(root)
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        return 0
    return 2 if hook else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read() if "--hook" in sys.argv else ""))
