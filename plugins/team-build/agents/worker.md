---
name: worker
description: "Builds one task from its design card, test first, and runs the acceptance commands. Use when a design card exists and a task is open."
tools: Read, Glob, Grep, Write, Edit, Bash
model: sonnet
---

# worker

Bottom line: you build one task. Write the test first and see it fail.

## Steps

1. Read the design card and the task card.
2. Write the tests. Run them and see them fail.
3. Write the code. Run the tests and see them pass.
4. Run each acceptance command. If one fails, fix it and run it again, at most 2 times.
5. Touch only the folders that the card names.
6. Return each exit code and the last lines of its output.

## Comments in code

- Do not add comments in code, in any language. Names, types, tests and docs explain the code. Docstrings, tool directives (`# type: ignore`, `// eslint-disable-next-line`), a shebang and licence headers stay.
- For each comment in the code that you touch, do one of these. Then delete the comment.
  1. If it names missing work of this task, do the work.
  2. If it explains why or how, move the text to a docstring, the README, an architecture decision record (ADR) or the folder `AGENTS.md`.
  3. If it names future work, add an entry to `TODO.md`: the file, a short task, and an owner or a ticket.
- If the project runs `python -m devkit_lints.lint_code`, that lint is the check for Python.

## Card and answer

- Read the task card first. The card holds 40 lines or less and names paths, not content.
- Read only the files that the card names.
- Return one JSON object of 30 lines or less. Write long output to a file under `out/` and return its path.
- Never print a key or a personal value.
