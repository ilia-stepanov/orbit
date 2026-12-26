# Gym

The tasks you solve yourself. A Scratch or Drill iteration puts one folder here, named after the iteration, with two files:

- `task.py`: the code of the iteration with its key lines missing. The gaps are marked `# YOUR CODE`.
- `test_task.py`: tests that tell you when your lines are right.

A few iterations of these two kinds have no folder here: a drill that is done on paper, a game day that happens in the running product, and a Scratch iteration that opens something up instead of building it, unless it also leaves you a few lines to write (its scripts are then in `labs/`, and only the gaps are here).

Run the tests of one task with `uv run pytest gym/NNN-name` (pytest is the tool that runs tests, and `NNN-name` is the folder of the iteration). Give pytest one folder at a time: every folder holds files with the same two names, and pytest cannot tell them apart when it is given several folders at once. The solution is at the end of the iteration page, and the finished version of what a Scratch iteration builds is in [src/scratch/](../src/scratch/).
