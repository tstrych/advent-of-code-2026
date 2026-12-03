---
description: Log today's tokens/attempts/lessons to log.md (prompting A/B record)
argument-hint: <day> <tokens or $cost> <prompt style used>
---
Append one row to the table in `log.md` for: $ARGUMENTS.
Wrong submissions: count them from `days/dayNN/output/attempts.json` (0 if missing).
"Lesson" column: ≤12 words — what in the prompt/plan helped or wasted tokens this day.
Then print the row. Nothing else.
