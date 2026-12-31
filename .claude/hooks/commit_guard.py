#!/usr/bin/env python3
"""One conventional line per commit: a PreToolUse hook (``--hook``) or a git commit-msg hook."""

import re
import shlex
import sys
from pathlib import Path

from hook_input import read_hook_input

SUBJECT = re.compile(
    r"^(feat|fix|docs|test|chore|refactor|perf|build|ci)(\([a-z0-9-]+\))?!?: [a-z0-9`#]"
)
MAX_SUBJECT = 72
HEREDOC = re.compile(r"^\$\(cat <<'?(\w+)'?\n(.*?)\n\1\n?\)$", re.DOTALL)
MESSAGE_FLAG = re.compile(r"^(-[a-z]*m|--message)$")
SEPARATORS = ("&&", "||", ";", "|")


def message_problems(message: str) -> "list[str]":
    lines = [line for line in message.strip().splitlines() if not line.startswith("#")]
    if not lines:
        return ["The commit message is empty."]
    subject, found = lines[0], []
    if not SUBJECT.match(subject):
        found.append(f"`{subject}`: use `<type>(<scope>): <lower-case summary>`.")
    if len(subject) > MAX_SUBJECT:
        found.append(f"The subject is {len(subject)} characters; the limit is {MAX_SUBJECT}.")
    if any(line.strip() for line in lines[1:]):
        found.append("One line only: no body and no trailers.")
    return found


def commit_message(command: str) -> "str | None":
    """The ``-m`` message of a ``git commit`` command; ``None`` when there isn't one."""
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    pairs = range(len(words) - 1)
    start = next((i for i in pairs if words[i : i + 2] == ["git", "commit"]), None)
    if start is None:
        return None
    args = words[start + 2 :]
    end = next((i for i, word in enumerate(args) if word in SEPARATORS), len(args))
    args = args[:end]
    parts = [args[i + 1] for i in range(len(args) - 1) if MESSAGE_FLAG.match(args[i])]
    unwrapped = [HEREDOC.sub(r"\2", part.strip()) for part in parts]
    return "\n\n".join(unwrapped) or None


def main(argv: "list[str]", stdin: str) -> int:
    """0 when fine; 2 blocks the tool call, 1 rejects the commit-msg file."""
    hook = "--hook" in argv
    if hook:
        command = read_hook_input(stdin).get("tool_input", {}).get("command", "")
        message = commit_message(command)
    else:
        message = Path(argv[0]).read_text(encoding="utf-8")
    found = [] if message is None else message_problems(message)
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        return 0
    return 2 if hook else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read() if "--hook" in sys.argv else ""))
