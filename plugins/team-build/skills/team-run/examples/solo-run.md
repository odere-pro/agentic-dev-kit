---
description: "An example of the team-run skill: solo mode on a task file."
tags: [example, team-build, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: solo mode on a task file

Solo mode calls the commands of the package `devkit_tasks`. The task file has 2 open tasks.

```text
| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | Read the new type | `reader.py` | `test -d .`; `true` | open |
| T2 | Show the new type | `report.py` | `true`; `echo no report; false` | open |
```

The session picks T1, checks it and marks it done. Then it picks T2. The second command of T2 fails, so the check counts the first fix round.

```text
$ python3 -m devkit_tasks next --tasks TASKS.md
id: T1
title: Read the new type
command: test -d .
command: true
exit 0

$ python3 -m devkit_tasks check T1 --tasks TASKS.md
0 test -d .
0 true
PASS
exit 0

$ python3 -m devkit_tasks done T1 --tasks TASKS.md
done: T1
exit 0

$ python3 -m devkit_tasks next --tasks TASKS.md
id: T2
title: Show the new type
command: true
command: echo no report; false
exit 0

$ python3 -m devkit_tasks check T2 --tasks TASKS.md
0 true
1 echo no report; false
    no report
FAIL
round 1 of 2
exit 1
```

Under the line of a failed command, `check` shows the last 5 lines of the output of that command. After the second failed round, `check` prints `round 2 of 2, block the task`. Then `block T2 --reason "<why>"` writes the task to `BLOCKED.md`, and `next` never returns T2 again.
