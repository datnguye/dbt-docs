# 0001. Move the contract first, then the tests, then the code

- Status: Accepted
- Date: 2026-12-31

## Context

Much of dbdocs is written with coding agents. Without a written contract an agent builds what it guesses and a reviewer reviews taste. The behaviour was spread over the README, the guides, code comments and a 900-line pattern catalogue.

## Decision

- A change to what dbdocs does changes `docs/agentic/` first, then a failing test, then the code.
- `spec_guard.py` holds product code to a contract change and a test change, as a Stop hook and in CI for `feat` pull requests. A `fix` needs a test; its behaviour is already in the spec. Other types (`refactor`, `chore`, `docs`, …) promise unchanged behaviour and are not guarded.
- 100% line and branch coverage of `dbdocs/` and `.claude/hooks/`.
- A commit message is one conventional line of at most 72 characters, with no body and no trailers.
- There is no separate mockup: the site builds in seconds, so the demo sites are the approved look.

## Consequences

Every change can be reviewed against a sentence. Small features cost a few more lines of writing.

## Revisit when

The guards stop more good changes than bad ones.
