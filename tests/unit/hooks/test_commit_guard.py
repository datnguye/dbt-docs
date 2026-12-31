import json

import commit_guard
import pytest


@pytest.mark.parametrize(
    ("message", "count"),
    [
        ("feat: add dbdocs diff", 0),
        ("fix(ui)!: drop a tab\n\n# a git comment\n", 0),
        ("", 1),
        ("Add a thing", 1),
        ("feat: " + "x" * 80, 1),
        ("feat: a\n\nwith a body", 1),
        ("feat: a\n\nCo-Authored-By: Someone <a@b.c>", 1),
    ],
)
def test_message_problems(message, count):
    assert len(commit_guard.message_problems(message)) == count


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("git commit -m 'feat: a'", "feat: a"),
        ('git add . && git commit -qm "feat: a" && gh pr create -m x', "feat: a"),
        ("git commit -m one --message two", "one\n\ntwo"),
        ("git commit -m \"$(cat <<'EOF'\nfeat: a\nEOF\n)\"", "feat: a"),
        ("git commit --amend --no-edit", None),
        ("git log -m", None),
        ("echo 'unclosed", None),
    ],
)
def test_commit_message(command, message):
    assert commit_guard.commit_message(command) == message


def test_hook_blocks_a_bad_message_and_ignores_other_commands(capsys):
    bad = json.dumps({"tool_input": {"command": "git commit -m 'Bad'"}})
    assert commit_guard.main(["--hook"], bad) == 2
    assert "Bad" in capsys.readouterr().err
    assert commit_guard.main(["--hook"], '{"tool_input": {"command": "ls"}}') == 0


def test_git_hook_reads_the_message_file(tmp_path):
    path = tmp_path / "MSG"
    path.write_text("Bad", encoding="utf-8")
    assert commit_guard.main([str(path)], "") == 1
