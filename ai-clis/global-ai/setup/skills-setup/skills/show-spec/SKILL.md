---
name: show-spec
description: Show the spec for the current branch from the knowledge base, or say it is not made yet.
disable-model-invocation: true
---

# Show Spec

Show the spec for the branch checked out in the current worktree. Specs live in the personal knowledge base, outside the repo.

## Process

1. **Resolve the knowledge base.**

```bash
bash ~/.claude/skills/knowledge-base/scripts/kb-path.sh
```

It prints `<kb>`. If it fails, there is no spec for this worktree: print the message in step 4 and stop.

2. **Find the work item for the branch.**

```bash
bash ~/.claude/skills/knowledge-base/scripts/kb-work.sh
```

- One directory: that is the work item.
- Several directories: ask the user which one this task is for.
- Nothing printed: print the message in step 4 and stop.

3. **Print the spec.** If `<work>/SPEC.md` exists, print its full contents, unchanged. Do not summarize, shorten, or comment on it. If it does not exist, go to step 4.

4. **No spec.** Print exactly:

```
Spec currently not made. Run /to-spec to generate a spec
```
