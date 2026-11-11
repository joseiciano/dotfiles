---
name: frontend-unslop
description: "Cut AI tells from a frontend UI: filler badges, stray italics and mono, decoration, weak headlines, missing loading states. Use for 'frontend-unslop', or after building or changing a page or component. For prose, use unslop."
argument-hint: "[file, directory, or URL]"
---

# Frontend unslop

Edit a UI to remove the **AI aesthetic**: the look a model converges on when nothing was chosen. Apply every rule below to the target, fix in place, then check the render.

## Process

### 1. Fix the target

Take the files, directory, or URL in the argument. With none, take the UI files (components, pages, styles) in the current diff. Done when the target list is fixed.

### 2. Read the design system

Find the tokens, theme config, and component library. Done when you know the accent colour, spacing scale, radius scale, type faces, and icon set.

### 3. Apply every rule

Walk the [rules](#rules) against every target file and fix in place. Rules 6, 7, and 9 need product facts: when the real screenshot, feature, or claim is not in the repo, flag it instead of inventing one. Done when every rule is marked fixed, clean, or flagged for every target.

### 4. Check the render

Open the result in a browser with `principle-browser-testing-with-devtools` at 320px and 1440px. Rules 14 to 17 are judged on the render, not the source. Done when both widths hold every rule.

### 5. Report

One line per rule: number, result (fixed, clean, flagged), and the file and line or the reason flagged.

## Rules

Rule numbers are stable ids.

1. **Filler badges.** "New", "Beta", "AI-powered", sparkle pills that state no fact. Delete. A badge stays only when it carries state the user acts on: a count, a status, an unread marker.
2. **Redundant labels.** A label that repeats what the heading, icon, or value already says ("Price" above "$20/mo", "Email:" inside an Email section). Drop the label.
3. **Random italics.** Set italic words upright. Italics stay for titles of works, a term at its definition, and a quoted voice.
4. **Mono only where needed.** Monospace is for code, commands, IDs, hashes, and keys. Labels, headings, numbers, and body text use the text face.
5. **Design system.** Every colour, spacing, radius, shadow, and font size comes from a token, and every control from an existing component before a new one. A raw value moves to the nearest token.
6. **Show the actual product.** Replace abstract illustrations, stock art, gradient blobs, and fake mockups with real screenshots, real UI, and real data.
7. **Enlarge the main feature.** The one thing the page exists for gets the most size and space. A row of equal-weight feature cards becomes one dominant item with smaller supporting items.
8. **Group with spacing.** Related items sit closer together than unrelated ones, by at least one step of the spacing scale. Spacing shows the groups; borders, dividers, and boxes go where spacing already does the job.
9. **Specific headline.** The headline says what the product does and for whom ("Send invoices your clients pay in a day"). Test: if it could sit unchanged on a competitor's page, rewrite it.
10. **Emphasize the CTA.** One primary action per view, filled in the accent colour. Every other action is secondary or ghost.
11. **One accent colour.** One accent from the system marks the primary action, links, focus, and active state; everything else is neutral. Add one to an all-grey UI; collapse several into one.
12. **Consistent icons.** One icon set, one stroke width, one style (outline or filled), one size per context.
13. **Remove embellishments.** Decorative gradients, glows, glass blur, shadows on every card, background blobs, emoji in headings, and ambient animation. Keep only what carries information or depth the layout needs.
14. **Nested radius.** Inner radius equals outer radius minus padding, floored at 0. A 16px card with 8px padding holds an 8px-radius child.
15. **Text contrast.** Body text reaches 4.5:1 against its background, large text 3:1. Pale grey secondary text is the usual failure: darken it.
16. **Headline wrapping.** `text-wrap: balance` on headings and `text-wrap: pretty` on body copy, so no line ends on a lone word. Remove `<br>` tags that only fit one viewport.
17. **Align by eye.** Shift icons in buttons, play triangles, quote marks, and round shapes until they look centred; the measured centre often looks off.
18. **Tabular numbers.** `font-variant-numeric: tabular-nums` on numbers that change or stack: tables, prices, timers, counters, stats.
19. **Loading states.** Every async view shows a skeleton in the content's shape. A submitting button shows pending and disables until it settles.
20. **Animate useful feedback.** Motion confirms an action or shows a state change: press, toggle, item added, error. 150 to 250ms, and none under `prefers-reduced-motion`.
