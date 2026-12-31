import json

import commit_guard
import pytest


@pytest.mark.parametrize(
    ("message", "count"),
    [
        ("feat: add dbdocs diff", 0),
        ("fix(ui)!: drop a tab\n\n# a git comment\n", 0),
        ("fix: ERD zoom on a phone", 0),
        ("Merge branch 'main' into feat/x", 0),
        ('Revert "feat: x"\n\nThis reverts commit abc.', 0),
        ("fixup! feat: x", 0),
        ("feat: a\n# ------------------------ >8 ------------------------\ndiff --git a b", 0),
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
    ("command", "messages"),
    [
        ("git commit -m 'feat: a'", ["feat: a"]),
        ('git add . && git commit -qm "feat: a" && gh pr create -m x', ["feat: a"]),
        ("git commit -m one --message two", ["one\n\ntwo"]),
        ('git commit -m"one"; git commit --message=two', ["one", "two"]),
        ("GIT_X=1 git -C dir -c k=v --no-pager commit -am one", ["one"]),
        ("git commit -m \"$(cat <<'EOF'\nfeat: a; it's\nEOF\n)\"", ["feat: a; it's"]),
        ("git commit -m 'feat: a'; python3 -m pytest", ["feat: a"]),
        ("git commit -m 'feat: a'\ngit tag -a v1 -m 'Release 1'", ["feat: a"]),
        ("git commit --amend --no-edit; python3 -m pytest", []),
        ("cat > a.md <<'EOF'\ngit commit -m \"WIP\"\nEOF\ngit commit -m b", ["b"]),
        ('git commit -m "feat: \\`dbdocs diff\\` lists"', ["feat: `dbdocs diff` lists"]),
        ("git commit \\\n  -m one", ["one"]),
        ("git commit -m \"$(cat << 'EOF'\nfeat: a\nEOF\n)\"", ["feat: a"]),
        ("git commit -unormal -tm.txt -m one -- -mfoo", ["one"]),
        ('git commit -m "$MSG"', []),
        ("git commit -m", []),
        ("echo git commit -m x", []),
        ("X=1", []),
        ("git log -m x", []),
        ("git", []),
        ("echo 'unclosed", []),
    ],
)
def test_commit_messages(command, messages):
    assert commit_guard.commit_messages(command) == messages


def test_hook_blocks_a_bad_message_and_ignores_other_commands(capsys):
    bad = json.dumps({"tool_input": {"command": "git commit -m 'Bad'"}})
    assert commit_guard.main(["--hook"], bad) == 2
    assert "Bad" in capsys.readouterr().err
    assert commit_guard.main(["--hook"], '{"tool_input": {"command": "ls"}}') == 0


def test_git_hook_reads_the_message_file(tmp_path):
    path = tmp_path / "MSG"
    path.write_text("Bad", encoding="utf-8")
    assert commit_guard.main([str(path)], "") == 1
