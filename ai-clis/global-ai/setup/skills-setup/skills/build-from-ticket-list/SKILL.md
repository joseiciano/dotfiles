---
name: build-from-ticket-list
argument-hint: '[tickets path or list] [sequential]'
description: Build a set of tickets end to end in waves of parallel work, one worktree per ticket, merging each wave before the next starts. Use when given a ticket directory or ticket list to build.
---

# Build From Ticket List

Orchestrate a set of **tickets** through to merged PRs, one isolated worktree per ticket. Delegate every unit of work: `build-from-ticket` implements each ticket; `babysit` merges each PR. This skill owns the order. It runs from the current worktree and never edits ticket code itself.

## Mode

- **Parallel (default):** build the tickets of each wave of the ticket map at the same time. Best for tickets that do not touch each other.
- **`sequential`** (in the arguments): build one ticket at a time, in number order. Best for tickets that build on each other.

## Process

### Step 1: Resolve the tickets

- **Path or list given:** read every ticket in it.
- **None given:** read every `<work>/tickets/ticket-*.md` in the knowledge base (find `<work>` with the knowledge-base skill's `kb-work.sh`).
- **No tickets found:** stop and ask the user for them.

Done when you hold every ticket whose status is not `Completed`.

### Step 2: Resolve the ticket map

Skip this step in `sequential`.

Use the ticket map given, or `ticket-map.md` in the tickets directory. If none exists, use the `ticket-map` skill to create one.

Done when a ticket map lists every ticket from Step 1.

### Step 3: Build

Find the default branch with `git symbolic-ref --short refs/remotes/origin/HEAD`.

- **Parallel:** for each wave in order, re-read the ticket map, then run the per-ticket loop for every ticket in the wave at the same time.
- **`sequential`:** run the per-ticket loop for one ticket at a time, in number order.

Start the next wave (or ticket) only when every PR of the current one is merged.

Done when every ticket's PR is merged, or a ticket stopped the run.

### Step 4: Report

Tell the user each ticket, its worktree, its PR URL, and whether it merged. Name any ticket that stopped the run and its blocker.

## Per-ticket loop

`<NN>` is the zero-padded ticket number; `<slug>` is the slug of its file name.

1. **Worktree.** Run `git fetch origin`, then
   `git worktree add ../<repo>-ticket-<NN> -b ticket-<NN>-<slug> origin/<default>`,
   where `<repo>` is the name of the repository directory. Leave the worktree in place after the merge.
   Done: the worktree exists on a new branch at the latest default branch.
2. **Implement.** Spawn a fresh `task` agent in that worktree to run `build-from-ticket` on the ticket file, requesting a PR.
   Done: the agent reports every acceptance criterion met, and a PR from `ticket-<NN>-<slug>` to the default branch is open.
3. **Merge.** Spawn a fresh `sonic` agent on the PR with the `babysit` skill: fix CI, handle review comments, rebase onto the default branch when earlier merges moved it, and merge when green.
   Done: the PR is merged into the default branch.

## Rules

- Each agent works only in its own worktree. It uses only the code committed there plus what earlier waves merged to the default branch.
- The merge owner (step 3) resolves conflicts by rebasing its own branch. No agent touches another ticket's worktree.
- When a ticket cannot reach done, hold the wave, and report the ticket and its blocker to the user.
