---
name: deliver
description: Implement an accepted proposal, or a fix whose behaviour the spec already describes, end to end - tests first, code, verify, review, commit. Use after /spec.
---

# Deliver

1. **Load the contract:** the proposal, the spec sections it changes, and the parts of `docs/agentic/practices/patterns.md` for the code it touches. If the spec doesn't describe the behaviour, stop and run `spec-change`.
2. **Tests first.** One test per new spec sentence: pytest for Python, vitest for graph logic, Playwright for what a person sees. Run them and watch them fail for the right reason.
3. **Implement** the smallest change that passes, following `docs/agentic/practices/code.md` (and `ui.md` for the site). After a change under `frontend/src/`, `task frontend:build` and commit the bundle.
4. **Prove the tests bite:** break the code on purpose, see red, restore.
5. Run `/verify` until green, then `/lazy:lazy-review` and apply what holds.
6. Run `/review` and fix every open blocker and major, or mark it `dropped: <reason>`. A finding that teaches something new becomes an item in `docs/agentic/practices/`.
7. **Close the contract:** remove *(not built yet)* from what now works, set the proposal to Shipped, and update the user docs (`docs/site/nav/`, `README.md`, `dbdocs.yml.example`).
8. Commit with one conventional line. Push only when the user asks.

Report what changed, the tests that prove it and the verify results.
