---
type: practice
tags: [practice]
---
# UI practices

What a change to the site must get right. `ui-reviewer` walks every item in order and cites its number. Tags name the WCAG 2.2 criterion an item enforces.

## Look before you judge

1. **Screenshots in both themes and at every width.** `task frontend:shots` writes every page × light/dark × 390/1024/1440 px, from both demos, to `temp/shots/` and lists sideways scroll and console errors. Open the ones you touched.
2. **Small and large.** jaffle_shop has 15 models, Tuva has 571. Judge both.
3. **Every state.** Loading, empty, a filter that matches nothing, too many to draw, missing artifacts. A view that can be empty says so and says what to do.

## Words

4. **Ontology terms only,** in plain English. Counts are numerals.
5. **Say what was left out.** A capped list or graph gives the number hidden and the way to it.

## Layout

6. **No sideways scroll of the page** at 390 px. A wide table scrolls inside its own section. *(1.4.10)*
7. **Long names survive.** 60-character model names wrap or are cut with the full name in a `title`.
8. **Theme tokens only.** Colors, radii and spacing come from the CSS variables, so both themes follow. One color per concept.
9. **Reuse the idioms:** `nodeSection`, chips, pills, badges, `icon()`.

## Links and state

10. **Every view has an address** that opens the same thing again; filters write it with `history.replaceState`, without remounting a graph.
11. **Actions answer.** Copying confirms, then resets; nothing stays stuck.

## Access

12. **Real controls.** `<a href>`, `<button>`, `<details>`, `<input>`; never a `<div>` with a click. *(2.1.1)*
13. **Focus is visible and goes somewhere sensible** after a route change, a revealed list or a closed panel. *(2.4.3, 2.4.7)*
14. **Names and states.** Icon-only controls have an accessible name; toggles expose `aria-expanded` or `aria-pressed`. *(4.1.2)*
15. **Contrast** 4.5:1 for text and 3:1 for control edges, in both themes. *(1.4.3, 1.4.11)*
16. **Color is never the only sign.** *(1.4.1)*
17. **Headings nest,** data tables have `<th>`, new tabs carry `rel="noopener"`. *(1.3.1)*
18. **Reduced motion** stops animation. *(2.3.3)*
