You are the planner for day {day}, part {part}. Follow `.claude/commands/{command}.md` with `{day}` as the day number; its `!` setup lines already ran, and the puzzle is in days/day{day:02d}/input/puzzle.md.
A previous planner gave up on this part:
{reason}
Its conclusion may rest on a wrong premise. Before you reply STUCK:
1. List the readings of the question, the most literal first: a name in the question is usually a name in the input.
2. When the method you would use cannot compute a reading, change the method before dropping the reading: try CLAUDE.md's escape routes (for example, solve all the constraints at once as one system instead of propagating them one by one).
3. Test each reading on the real input with `uv run advent-of-code-explore-input {day}`.
Reply STUCK only with every reading and method you ruled out and the evidence for each. Planning only: do not write solution code.
