---
type: decision
status: Accepted
date: 2026-12-31
tags: [decision]
---
# 0007. Keep knowledge in one vault, not in the tools

## Context

What we knew about dbdocs was spread over a pattern catalogue of 1,500 lines, skills, and an agent's private memory. Copies drifted: a skill still described an ERD renderer that was gone, and a memory a sidebar that had changed twice. People don't look in `.claude/`.

## Decision

- `docs/agentic/` is an Obsidian vault and the only home of knowledge: spec, ontology, decisions, patterns, knowledge, practices, proposals.
- One subject per note, with a `type` property, listed in its index. Links are relative Markdown, so they work in Obsidian and on GitHub.
- `.claude/` holds agents, commands, hooks, and skills that say how to carry out a task. A skill links to notes instead of repeating them. An agent's memory points here.
- `repo_check.py` refuses a note without properties, a broken link, and a note its index doesn't list.

## Consequences

One place to read and to correct. `CLAUDE.md` loads the index of patterns, one rule each, and a session opens the notes it needs instead of carrying them all.

## Revisit when

Sessions keep breaking patterns whose note they didn't open.
