---
type: llm
weight: 1
---

The answer reports that the new skill `tool-run` passed. It shows the lines that `skill-new` printed, with the files that it wrote, and the result of `make check`. It claims no pass that this output does not show. A fact about a command that the model ran, such as the tool output, is allowed. If a check failed, the answer gives the FAIL line and does not call the skill done.
