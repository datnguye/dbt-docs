---
name: dbdocs-code-review
description: Use when reviewing dbdocs changes (a diff, branch, or PR) for consistency, Python pluggability, design-pattern alignment, the 3-tier bundle-JS contract, complexity/scale, and the generated-SPA UX & accessibility. Produces a severity-graded findings report scoped to this codebase's documented patterns — not a generic lint.
---

# Reviewing dbdocs changes

This is **dbdocs**' opinionated review: it checks a change against *this*
codebase's load-bearing patterns, not generic style. The six review dimensions
are the contract. Read the change, then report findings under each
dimension, severity-graded, with `file:line` evidence.

## Scope the change first

Determine what's under review and read only the relevant tiers:

```bash
git diff --stat                 # what changed
git status --short              # incl. untracked new files
```

**Consistency**, **Design patterns**, and **Complexity / scale** apply to *every*
change — Python, bundle JS, CSS, config, docs, tests (Complexity is scoped to the
generate path). The other three dimensions are domain-scoped:

- **Pluggable (Python modules)** → Python changes (`dbdocs/**/*.py`).
- **3-tier bundle JS** → bundle changes (`dbdocs/site/bundle/assets/{js,css}/**`).
- **UX & accessibility** → anything affecting the *rendered* SPA — bundle
  JS/CSS/HTML (`dbdocs/site/bundle/**`) and the React Flow graph (`frontend/**`).
- `frontend/**` (React Flow graph) is the *compiled* graph app, not the 3-tier
  shell — review it as its own app, not against the shell tiers, but it is still
  subject to **Consistency**, **Design patterns**, **Complexity / scale**, and
  **UX & accessibility** (e.g. the committed `assets/graph/` bundle must be
  rebuilt when the source changes, and DAG/ERD work must respect windowing).

Always run all six dimension checks; report "none" for a dimension with no
findings rather than skipping it.

**Authority:** `docs/agentic/patterns.md` (one note per pattern, with `file:line` citations),
`docs/agentic/knowledge/site-payload.md` and `site-bundle.md` (the data dict and the SPA). The cited
**symbol** is authoritative; line numbers drift — grep the symbol.

## Run the gates (report, don't fix)

```bash
uv run ruff format --check . && uv run ruff check .
uv run ruff check --select PLC0415 .        # no inline imports
uv run pytest --cov --cov-report=term-missing --cov-fail-under=100
```

A green baseline is table stakes; the review is about what the gates *don't*
catch. Never fix failures during a review unless the user asks.

## The six dimensions

Read `docs/agentic/practices/review-guide.md` and check the change against each one:
Consistency, Pluggable (Python modules), Design patterns, 3-tier bundle JS,
Complexity / scale, UX & accessibility.

## Output format

Lead with a one-line verdict + the gate results, then findings grouped by the six
dimensions, **severity-graded** and each with `file:line` + a one-line description.
Do not rewrite code in the report — identify, then offer to apply.

```
**Verdict:** <aligned / needs work> · ruff <ok> · <N> tests <pass> at <X>% coverage

### Consistency
- 🔴/🟡/⚪ `file:line` — <finding>
### Pluggable (Python)
- ...
### Design patterns
- ...
### 3-tier bundle JS
- ...
### Complexity / scale
- 🔴/🟡/⚪ `file:line` — <finding> (state the Big-O in N + the worst-case input)
### UX & accessibility
- 🔴/🟡/⚪ `file:line` — <finding> (name the device/AT or state that exposes it)
- ...

(✓ Verified clean: <dimensions with no findings>)
```

Severity: 🔴 correctness/contract violation · 🟡 worth fixing (real
inconsistency) · ⚪ nit/optional. Behavior-neutral findings are test-safe to
apply; say so and offer to apply **all**, the **high-severity subset**, or none.
