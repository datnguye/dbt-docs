#!/usr/bin/env python3
"""One conventional line per commit: a PreToolUse hook (``--hook``) or a git commit-msg hook."""

import itertools
import re
import shlex
import sys
from pathlib import Path

from hook_input import tool_field

SUBJECT = re.compile(
    r"^(feat|fix|docs|test|chore|refactor|perf|build|ci)(\([a-z0-9-]+\))?!?: "
    r"(?:[a-z0-9`#]|[A-Z]{2})"
)
MAX_SUBJECT = 72
GIT_WRITTEN = ("Merge ", 'Revert "', "fixup! ", "squash! ")
SCISSORS = re.compile(r"^# -+ >8 -+\n.*", re.DOTALL | re.MULTILINE)
MESSAGE_HEREDOC = re.compile(r"\"\$\(cat <<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\s*\1\s*\)\"", re.DOTALL)
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?([^\n]*)\n.*?^\s*\1$", re.DOTALL | re.MULTILINE)
ASSIGNMENT = re.compile(r"^\w+=")
MESSAGE_FLAG = re.compile(r"^(?:-[aeinopqsvz]*m|--message=?)(.*)$", re.DOTALL)
VARIABLE = re.compile(r"\$[\w({]")
ESCAPED = re.compile(r"\\([`$])")
OPERATORS = ";|&()\n"
GIT_OPTIONS_WITH_VALUE = ("-C", "-c")


def message_problems(message: str) -> "list[str]":
    text = SCISSORS.sub("", message).strip()
    lines = [line for line in text.splitlines() if not line.startswith("#")]
    if not lines:
        return ["The commit message is empty."]
    subject, found = lines[0], []
    if subject.startswith(GIT_WRITTEN):
        return []
    if not SUBJECT.match(subject):
        found.append(f"`{subject}`: use `<type>(<scope>): <lower-case summary>`.")
    if len(subject) > MAX_SUBJECT:
        found.append(f"The subject is {len(subject)} characters; the limit is {MAX_SUBJECT}.")
    if any(line.strip() for line in lines[1:]):
        found.append("One line only: no body and no trailers.")
    return found


def _simple_commands(command: str) -> "list[list[str]]":
    """The words of each command in a shell line; heredoc bodies are data, not commands."""
    command = command.replace("\\\n", " ")
    command = MESSAGE_HEREDOC.sub(lambda match: shlex.quote(match[2]), command)
    command = HEREDOC.sub(r"\2", command)
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    commands = [[]]
    for word in lexer:
        if word.strip(OPERATORS):
            commands[-1].append(word)
        else:
            commands.append([])
    return commands


def _commit_arguments(words: "list[str]") -> "list[str]":
    """What follows ``git [options] commit``; empty for any other command."""
    rest = iter(itertools.dropwhile(ASSIGNMENT.match, words))
    if next(rest, None) != "git":
        return []
    for word in rest:
        if word in GIT_OPTIONS_WITH_VALUE:
            next(rest, None)
        elif not word.startswith("-"):
            return list(itertools.takewhile("--".__ne__, rest)) if word == "commit" else []
    return []


def commit_messages(command: str) -> "list[str]":
    """The message of every ``git commit -m`` in a shell command.

    One that holds a shell variable can't be judged here: the commit-msg hook sees it.
    """
    try:
        commands = _simple_commands(command)
    except ValueError:
        return []
    messages = []
    for words in commands:
        arguments = _commit_arguments(words)
        parts = [
            flag[1] or "".join(arguments[i + 1 : i + 2])
            for i, word in enumerate(arguments)
            if (flag := MESSAGE_FLAG.match(word))
        ]
        messages.append("\n\n".join(part for part in parts if part))
    judged = [message for message in messages if message and not VARIABLE.search(message)]
    return [ESCAPED.sub(r"\1", message) for message in judged]


def main(argv: "list[str]", stdin: str) -> int:
    """0 when fine; 2 blocks the tool call, 1 rejects the commit-msg file."""
    hook = "--hook" in argv
    if hook:
        messages = commit_messages(tool_field(stdin, "command"))
    else:
        messages = [Path(argv[0]).read_text(encoding="utf-8")]
    found = [problem for message in messages for problem in message_problems(message)]
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        return 0
    return 2 if hook else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read() if "--hook" in sys.argv else ""))
