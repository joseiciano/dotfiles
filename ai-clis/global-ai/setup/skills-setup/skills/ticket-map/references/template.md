# Ticket map template

Keep every heading in the order shown. Repeat the wave section once per wave. With no conflicts, keep the **Conflicts** heading with `None.` beneath it.

```markdown
# Ticket map: <body of work>

**Tickets:** <tickets directory>
**Waves:** <count>

## Wave 0

| Ticket | Title | Blocked by | Touches |
|--------|-------|------------|---------|
| 01 | <title> | None | `<path>`, `<path>` |
| 02 | <title> | None | `<path>` |

## Wave 1

| Ticket | Title | Blocked by | Touches |
|--------|-------|------------|---------|
| 03 | <title> | 01 | `<path>` |

## Conflicts

- 02 and 04: both change `<path>`. 04 moved to Wave 1.
```
