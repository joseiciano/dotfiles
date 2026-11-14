---
name: show-tickets
description: Show the tickets for the current branch from the knowledge base, or say they are not made yet.
disable-model-invocation: true
---

# Show Tickets

Show the tickets for the branch checked out in the current worktree. Tickets live in the personal knowledge base, outside the repo.

## Process

1. **Resolve the knowledge base.**

```bash
bash ~/.claude/skills/knowledge-base/scripts/kb-path.sh
```

It prints `<kb>`. If it fails, there is no work item for this worktree: print the message in step 4 and stop.

2. **Find the work item for the branch.**

```bash
bash ~/.claude/skills/knowledge-base/scripts/kb-work.sh
```

- One directory: that is the work item.
- Several directories: ask the user which one this task is for.
- Nothing printed: print the message in step 4 and stop.

3. **Print the tickets.** Print every `<work>/tickets/ticket-*.md` in file-name order: each file's name on a `### ` line, then its full contents unchanged beneath. Do not summarize, shorten, or comment on any ticket. If there are none, go to step 4.

4. **No tickets.** Print exactly:

```
Tickets currently not made. Run /to-ticket to generate tickets
```
