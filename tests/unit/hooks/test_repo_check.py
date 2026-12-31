import json
from pathlib import Path

import pytest
import repo_check

ONTOLOGY = """# Words

## Retired terms

| Retired | Use |
|---|---|
| old word | new word |
"""


@pytest.fixture
def repo(tmp_path):
    for folder in ("docs/agentic/proposals", "docs/agentic/decisions", "dbdocs/site/bundle"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "docs/agentic/ontology.md").write_text(ONTOLOGY, encoding="utf-8")
    (tmp_path / "docs/agentic/proposals/20261231-0a1b-llms-txt.md").touch()
    (tmp_path / "docs/agentic/decisions/0001-spec-first.md").touch()
    (tmp_path / "docs/agentic/decisions/README.md").write_text("0001-spec-first.md")
    (tmp_path / "dbdocs/ok.py").write_text("NEW_WORD = 1", encoding="utf-8")
    return tmp_path


def test_a_clean_repo_passes(repo):
    assert repo_check.problems(repo) == []


def test_main_is_silent_on_a_clean_repo(repo):
    assert repo_check.main([], "", repo) == 0


def test_bad_names_unlisted_decisions_and_retired_terms_are_reported(repo):
    (repo / "docs/agentic/proposals/my-idea.md").touch()
    (repo / "docs/agentic/decisions/0002-next.md").touch()
    (repo / "dbdocs/a.py").write_text("x\n# the Old Word", encoding="utf-8")
    found = "\n".join(repo_check.problems(repo))
    assert "my-idea.md" in found
    assert "0002-next.md is not listed" in found
    assert "dbdocs/a.py:2: retired term `Old Word`" in found


def test_generated_bundles_and_missing_tables_are_skipped(repo):
    bundle = repo / "dbdocs/site/bundle/assets/graph"
    bundle.mkdir(parents=True)
    (bundle / "index.js").write_text("old word", encoding="utf-8")
    assert repo_check.problems(repo) == []
    (repo / "docs/agentic/ontology.md").write_text("# Words", encoding="utf-8")
    assert repo_check.retired_terms(repo) == []
    assert repo_check.term_problems(repo) == []


@pytest.mark.parametrize(
    ("argv", "edited", "code"),
    [
        ([], None, 1),
        (["--hook"], "docs/agentic/proposals/my-idea.md", 2),
        (["--hook"], "README.md", 0),
        (["--hook"], None, 0),
    ],
)
def test_main(repo, argv, edited, code, capsys):
    (repo / "docs/agentic/proposals/my-idea.md").touch()
    tool_input = {"file_path": str(repo / edited)} if edited else {}
    assert repo_check.main(argv, json.dumps({"tool_input": tool_input}), repo) == code
    assert bool(capsys.readouterr().err) == bool(code)


def test_this_repo_passes():
    assert repo_check.problems(Path(repo_check.ROOT)) == []
