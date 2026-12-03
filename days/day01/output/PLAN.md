# Day 01 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution/solve.py`: entry point; `parse`, `part1`, `part2` only wire the modules below together.
- `solution/<module>.py`: <single responsibility, public functions/types with signatures>
- (Keep it to `solve.py` alone when the day is small; split when a file would mix responsibilities.)

## Part 1
- Input size (from peek): 
- Parse format → types (aliases / NamedTuple / dataclass): 
- Target complexity / est. ops: 
- Algorithm (numbered steps, each naming the function that does it): 
- Edge cases / traps: 

## Part 2
- What scaled up (×?): 
- Naive cost (ops / extrapolated time): 
- Escape route (cycle, intervals, memo/DP, math, compression, input structure…): 
- Target complexity / est. ops (< 60s hard limit): 
- File structure changes (new modules, moved functions): 
- Algorithm (numbered steps): 
- Verification: example · `--diff` vs brute2 (yes/no) · scale command: 
