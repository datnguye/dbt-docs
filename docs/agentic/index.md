---
type: map
tags: [map]
---
# dbdocs vault

What dbdocs is, why, and how it is built. Open this folder as a vault in [Obsidian](https://obsidian.md), or read it on GitHub: links are plain relative Markdown and work in both.

| Start here | To learn |
|---|---|
| [Spec](spec.md) | What dbdocs does today: the contract |
| [Ontology](ontology.md) | The words, and the ones we retired |
| [Decisions](decisions.md) | Why it is this way |
| [Patterns](patterns.md) | How the code is shaped, one rule per note |
| [Knowledge](knowledge.md) | What we learned about dbt, dbterd and our own site |

## Practices

- [Code](practices/code.md): the checklist a change is reviewed against
- [Site](practices/ui.md): the checklist for what people see
- [Review guide](practices/review-guide.md): the detail behind both, in 6 dimensions

## Changes on their way

`proposals/` holds one note per change, named `<YYYYMMDD>-<4 hex>-<slug>.md`. New ones start from [the template](templates/proposal.md), decisions from [theirs](templates/decision.md).

## What goes where

Knowledge lives here. `.claude/` holds the agents, commands and hooks, and skills that say how to carry out a task and link to the notes it needs.
