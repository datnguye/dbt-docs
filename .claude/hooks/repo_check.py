#!/usr/bin/env python3
"""Vault hygiene: note properties, links, indexes, proposal names and retired terms.

A PostToolUse hook (``--hook``, only after an edit under docs/agentic/) or a CLI.
"""

import re
import sys
from pathlib import Path

from hook_input import tool_field

ROOT = Path(__file__).resolve().parents[2]
PROPOSAL_NAME = re.compile(r"^\d{8}-[0-9a-f]{4}-[a-z0-9-]+\.md$")
VAULT = "docs/agentic"
INDEXES = {
    "decisions": "decisions.md",
    "patterns": "patterns.md",
    "knowledge": "knowledge.md",
    "practices": "index.md",
}
PROPERTIES = re.compile(r"\A---\n(?:(?!---\n).*\n)*?type: \S")
NOTE_LINK = re.compile(r"\]\((?!\w+:)([^)#\s]+\.md)(?:#[^)\s]*)?\)")
SCANNED = (
    "dbdocs",
    "frontend/src",
    "docs/site/nav",
    "docs/site/index.md",
    "README.md",
    ".claude",
)
SCANNED_TYPES = (".py", ".js", ".ts", ".tsx", ".html", ".css", ".md")
SKIPPED = ("vendor", "graph", "node_modules")


def proposal_problems(root: Path) -> "list[str]":
    names = sorted(p.name for p in (root / VAULT / "proposals").glob("*.md"))
    return [
        f"{VAULT}/proposals/{name}: name it <YYYYMMDD>-<4 hex>-<slug>.md"
        for name in names
        if not PROPOSAL_NAME.match(name)
    ]


def index_problems(root: Path) -> "list[str]":
    vault = root / VAULT
    return [
        f"{VAULT}/{folder}/{path.name} is not listed in {index}"
        for folder, index in INDEXES.items()
        for path in sorted((vault / folder).glob("*.md"))
        if f"({folder}/{path.name}" not in (vault / index).read_text(encoding="utf-8")
    ]


def note_problems(root: Path) -> "list[str]":
    """Notes without properties, and links to notes that don't exist. Templates are exempt."""
    vault = root / VAULT
    found = []
    for path in sorted(vault.rglob("*.md")):
        if path.parent.name == "templates":
            continue
        name = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        if not PROPERTIES.match(text):
            found.append(f"{name}: starts without a `type` property")
        links = NOTE_LINK.findall(text)
        found += [f"{name}: broken link {x}" for x in links if not (path.parent / x).is_file()]
    return found


def retired_terms(root: Path) -> "list[str]":
    """The first column of the ontology's Retired terms table."""
    ontology = (root / VAULT / "ontology.md").read_text(encoding="utf-8")
    _, _, section = ontology.partition("## Retired terms")
    rows = [line for line in section.splitlines() if line.startswith("|")][2:]
    return [row.split("|")[1].strip(" `") for row in rows]


def term_problems(root: Path) -> "list[str]":
    terms = retired_terms(root)
    if not terms:
        return []
    pattern = re.compile(rf"\b({'|'.join(map(re.escape, terms))})\b", re.IGNORECASE)
    found = []
    scanned = [root / name for name in SCANNED]
    files = {p for start in scanned for p in (start, *start.rglob("*")) if p.is_file()}
    for path in sorted(files):
        relative = path.relative_to(root)
        if path.suffix not in SCANNED_TYPES or any(part in SKIPPED for part in relative.parts):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = pattern.search(line)
            if match:
                found.append(f"{relative.as_posix()}:{number}: retired term `{match[0]}`")
    return found


def problems(root: Path) -> "list[str]":
    return (
        proposal_problems(root) + index_problems(root) + note_problems(root) + term_problems(root)
    )


def main(argv: "list[str]", stdin: str, root: Path = ROOT) -> int:
    """0 when clean; 2 shows the hook's message to Claude Code, 1 fails the CLI."""
    hook = "--hook" in argv
    if hook:
        edited = tool_field(stdin, "file_path")
        if f"{VAULT}/" not in Path(edited).as_posix():
            return 0
    found = problems(root)
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        return 0
    return 2 if hook else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read() if "--hook" in sys.argv else ""))
