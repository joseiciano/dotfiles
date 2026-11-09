---
name: ticket-map
argument-hint: '[tickets path or list]'
description: Group a set of tickets into waves, where every ticket in a wave can be built at the same time in its own worktree. Use when tickets need a parallel build order, or when `build-from-ticket-list` finds no ticket map.
---

# Ticket Map

Write a **ticket map**: the tickets of one body of work, grouped into numbered **waves**. Every ticket in a wave is **independent** of the others in that wave: no ticket blocks another, and no two tickets touch the same code. Each wave starts only after every earlier wave is merged, so a ticket sees the merged code of all earlier waves.

Write no code in this skill. The output is one map file.

## Process

### Step 1: Resolve the tickets

- **Path or list given:** read every ticket in it.
- **None given:** read every `<work>/tickets/ticket-*.md` in the knowledge base (find `<work>` with the knowledge-base skill's `kb-work.sh`).
- **No tickets found:** stop and tell the user.

Skip tickets whose status is `Completed`.

Done when you hold every open ticket in full.

### Step 2: Record what each ticket touches

For each ticket, record:

- **Blocked by:** the tickets it declares in its **Blocked by** section.
- **Touches:** the files, modules, schemas, migrations, and shared config it changes. Read its task list and design decisions, then read the code those name to find the files the change lands in.

Done when every ticket has a **Blocked by** list and a **Touches** list built from the code, not from its title.

### Step 3: Find conflicts

Two tickets **conflict** when either one blocks the other, or their **Touches** lists overlap. Shared files that both tickets only read do not count.

Done when every pair of tickets is checked and every conflict is recorded with its reason.

### Step 4: Assign waves

Walk the tickets in number order. Put each ticket in the earliest wave that:

- comes after the waves of all its blockers, and
- holds no ticket it conflicts with.

Wave numbers start at 0.

Done when every open ticket sits in exactly one wave and no wave holds a conflicting pair.

### Step 5: Write the map

Write the map with [references/template.md](references/template.md) to `ticket-map.md` in the tickets directory (`<work>/tickets/ticket-map.md` for knowledge base tickets). If a map already exists there, replace it.

Done when the file exists and lists every open ticket once.

### Step 6: Report

Tell the user the map path, the wave count, and each wave's tickets.
