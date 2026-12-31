---
name: spec-change
description: Turn a request into an accepted contract change before any code - a proposal, the spec delta, ontology terms and a decision when one changes. Use first for any new feature, behaviour change, command, option, page or configuration key. Writes docs only.
---

# Spec change

No code in this skill. The output is a contract someone else could build from.

1. **Read** `docs/agentic/spec.md`, `docs/agentic/ontology.md` and `docs/agentic/decisions/README.md`. Find what the request touches.
2. **Verify facts.** Anything about dbt, dbterd, sqlglot, artifact-parser or a file format is checked on a fixture (`tests/fixtures/`), the installed package or its docs (context7), never from memory. Note how.
3. **Write the proposal:** copy `docs/agentic/proposals/0000-template.md` to `docs/agentic/proposals/$(date +%Y%m%d)-$(openssl rand -hex 2)-<slug>.md`. "Out of scope" is not optional.
4. **Change the spec:** behaviour a person or a program can observe. No tasks, no TODOs. Mark a line *(not built yet)* until its code lands.
5. **Ontology:** add new concepts. A renamed one moves its old name to **Retired terms**.
6. **Decision:** when the change contradicts one or makes an architectural choice, add a record and list it in the index.
7. Run `spec-reviewer` on the diff until it reports no blocker.
8. Show the user the proposal path and the spec delta in one short block and ask to accept. Code starts with `/build` after a yes. When the user already asked for the change to be built, say what you specified and go on.
