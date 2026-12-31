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


NOTE = "---\ntype: note\n---\n"


def _note(repo, name, body=""):
    path = repo / "docs/agentic" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(NOTE + body, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    _note(tmp_path, "index.md", "[code](practices/code.md#naming)")
    _note(tmp_path, "practices/code.md", "[home](../index.md), [web](https://e.com/a.md)")
    _note(tmp_path, "ontology.md", ONTOLOGY)
    _note(tmp_path, "proposals/20261231-0a1b-llms-txt.md")
    _note(tmp_path, "templates/decision.md", "[a](missing.md)")
    _note(tmp_path, "decisions/0001-spec-first.md")
    _note(tmp_path, "decisions.md", "[0001](decisions/0001-spec-first.md)")
    _note(tmp_path, "patterns.md")
    _note(tmp_path, "knowledge.md")
    (tmp_path / "dbdocs/site/bundle").mkdir(parents=True)
    (tmp_path / "dbdocs/ok.py").write_text("NEW_WORD = 1", encoding="utf-8")
    return tmp_path


def test_a_clean_repo_passes(repo):
    assert repo_check.problems(repo) == []


def test_main_is_silent_on_a_clean_repo(repo):
    assert repo_check.main([], "", repo) == 0


def test_bad_names_unlisted_decisions_and_retired_terms_are_reported(repo):
    _note(repo, "proposals/my-idea.md")
    _note(repo, "decisions/0002-next.md")
    (repo / "dbdocs/a.py").write_text("x\n# the Old Word", encoding="utf-8")
    (repo / "README.md").write_text("an old word", encoding="utf-8")
    found = "\n".join(repo_check.problems(repo))
    assert "my-idea.md" in found
    assert "decisions/0002-next.md is not listed in decisions.md" in found
    assert "dbdocs/a.py:2: retired term `Old Word`" in found
    assert "README.md:1: retired term `old word`" in found


def test_generated_bundles_and_missing_tables_are_skipped(repo):
    bundle = repo / "dbdocs/site/bundle/assets/graph"
    bundle.mkdir(parents=True)
    (bundle / "index.js").write_text("old word", encoding="utf-8")
    assert repo_check.problems(repo) == []
    (repo / "docs/agentic/ontology.md").write_text("# Words", encoding="utf-8")
    assert repo_check.retired_terms(repo) == []
    assert repo_check.term_problems(repo) == []


@pytest.mark.parametrize("folder", ["patterns", "knowledge", "practices"])
def test_every_folder_note_is_listed_in_its_index(repo, folder):
    _note(repo, f"{folder}/lost.md")
    assert f"{folder}/lost.md is not listed" in repo_check.problems(repo)[0]


def test_the_type_must_be_a_property_not_body_text(repo):
    body = "---\ntags: [a]\n---\ntype: note\n"
    (repo / "docs/agentic/spec.md").write_text(body, encoding="utf-8")
    assert "starts without a `type`" in repo_check.problems(repo)[0]


def test_notes_need_properties_and_working_links(repo):
    _note(repo, "patterns.md", "[gone](patterns/gone.md)")
    (repo / "docs/agentic/spec.md").write_text("# Spec", encoding="utf-8")
    assert repo_check.problems(repo) == [
        "docs/agentic/patterns.md: broken link patterns/gone.md",
        "docs/agentic/spec.md: starts without a `type` property",
    ]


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
    _note(repo, "proposals/my-idea.md")
    tool_input = {"file_path": str(repo / edited)} if edited else {}
    assert repo_check.main(argv, json.dumps({"tool_input": tool_input}), repo) == code
    assert bool(capsys.readouterr().err) == bool(code)


def test_this_repo_passes():
    assert repo_check.problems(Path(repo_check.ROOT)) == []
