---
name: build-step
description: "Build one requirement the test-first way: find its ID in the spec, write a failing test marked with the ID, make the smallest change that passes, then run verify. Use when asked to implement, add or fix a feature that has a requirement ID, or to work on one requirement of a spec."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash, Skill
---

# build-step

Build one requirement. Test first. Make the smallest change. Prove the result with the `verify` skill.

## Steps

1. Find the requirement ID in the spec. Read its row and its "Done when" text. If no ID exists, stop and ask for one.
2. Write one outcome test. Mark it `@pytest.mark.req("<ID>")`. The test runs the entry point and asserts what a caller observes.
3. Run the test. It must fail for the reason that the requirement names. Paste the command and the tail.
4. Make the smallest change that passes the test. Touch no file that the requirement does not need.
5. Run the test again. It must pass.
6. Add the failure outcomes that the requirement names: bad input, empty input, a tool that is down.
7. Run the `verify` skill. Report its output.

## Limits

- Never edit a test to make it pass. If the test is wrong, say why, fix the test in its own step, and show it fail first.
- Never build a second requirement in the same step.
- Keep each module at 300 lines or less and each function at complexity 10 or less.
- Use fakes in tests. No network, no `sleep`, no unseeded randomness.

## Report

```text
build-step: <ID>
RED   <command>: <tail>
GREEN <command>: <tail>
verify: <result>
Left: <what is not done, or "nothing">
```
