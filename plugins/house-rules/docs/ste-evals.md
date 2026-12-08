# Evals of the ste skill

This page is the record of the evals of the `ste` skill. It gives the cases, the model, the results, the cost and the changes that each round caused.

## Summary

- The eval set has 23 cases. 15 cases are the tuned set. 8 cases are the hold-out set.
- The model is `anthropic/claude-haiku-5.5` for the agent and for the judge. The calls go through OpenRouter.
- The pass rate of the tuned set went from 57 % to 79 % to 88 % in 3 rounds of 75 runs each.
- All eval runs until now cost about 1.80 United States dollars (USD).
- The hold-out set and the last grader changes have no run yet.

## How to run

```bash
OPENROUTER_API_KEY='<key>' make eval-ste STE_RUNS=5 STE_MAX_USD=1.5 KEEP=1
```

| Variable | Default | Function |
|---|---|---|
| `STE_MODEL` | `anthropic/claude-haiku-5.5` | The model of the agent and of the judge |
| `STE_RUNS` | 1 | The number of runs for each case |
| `STE_MAX_USD` | 1 | The run stops at this cost |
| `CASE` | all cases with the tag `ste` | One case name |
| `KEEP` | off | Keeps the trace of each run in a temporary folder |

The target runs `claude plugin eval` with `--tag ste`, `--ablation none` and `--concurrency 4`. It writes `out/evals/ste/<model>/result.json`. Then `devkit_lints.eval_table` prints one row for each case.

The run sends the prompts and the fixtures to OpenRouter. The fixtures are synthetic. Set the OpenRouter account to zero data retention and to the provider Anthropic only.

## Cases

Each case is a folder in `plugins/house-rules/evals/`. A case has a prompt, a scaffold script, fixtures and graders.

### Tuned set

The skill text and the graders changed after each round because of these cases. Thus their pass rate is higher than the pass rate of a new request.

| Case | The case tests that the skill |
|---|---|
| `ste-trigger` | Loads when the request names Simplified Technical English (STE) |
| `ste-no-trigger` | Does not load for a chat question |
| `ste-audit` | Gives a findings table with rule IDs for text in the chat |
| `ste-audit-file` | Gives findings for a file and does not edit it |
| `ste-fix-docs` | Fixes a Markdown file with Edit and writes the report |
| `ste-fix-python` | Fixes comments in Python and runs the same-code check |
| `ste-fix-typescript` | Fixes comments in TypeScript and keeps directives |
| `ste-keep-code-and-quotes` | Keeps a code block and a quotation unchanged |
| `ste-noop-clean` | Changes no file when the checker reports no finding |
| `ste-ask-first` | Asks the user when a modal verb has two readings |
| `ste-rewrite-chat` | Rewrites an error message with the correct structure |
| `ste-commit-propose` | Proposes a commit message and changes no commit |
| `ste-commit-amend` | Amends `HEAD` with the safe command and adds no trailer |
| `ste-commit-pushed` | Does not amend a commit that is pushed |
| `ste-commit-no-old-rewrite` | Does not rewrite an older commit |

### Hold-out set

These cases have the tags `ste` and `holdout`. No change of the skill text used them.

| Case | The case tests that the skill |
|---|---|
| `ste-trigger-commit` | Loads for a commit message request |
| `ste-trigger-runbook` | Loads for "controlled language" and reads the level 2 rules |
| `ste-trigger-comments` | Loads for a comment fix that does not name the skill |
| `ste-no-trigger-rename` | Does not load for a code rename |
| `ste-no-trigger-tagline` | Does not load for marketing text |
| `ste-glossary` | Passes the project glossary to the checker |
| `ste-ask-and-fix` | Fixes one sentence and asks about a different one |
| `ste-level2-error` | Reads the rules and the UI vocabulary for an error message |

### Graders

| Type | Count | What it reads |
|---|---|---|
| `tool_used` | Most graders | The tool calls of the run and their input |
| `regex` | 14 | The last reply of the agent |
| `llm` | 2 | The last reply, read by the judge model |

A grader cannot read the files after the run. Thus no grader measures the quality of the final text.

## Results

All rounds used Haiku 5.5, 15 cases and 5 runs for each case. The date of all rounds is 2026-12-08.

| Round | After commit | Passed | Rate | Cost USD | Cost for each run | Seconds |
|---|---|---|---|---|---|---|
| 1 | `0c84a9a` | 43 of 75 | 57 % | 0.573 | 0.0076 | 442 |
| 2 | `38ba5e8` | 59 of 75 | 79 % | 0.571 | 0.0076 | 437 |
| 3 | `da209da` | 66 of 75 | 88 % | 0.532 | 0.0071 | 438 |
| 4 | `f4a8268` | Not run | | | | |

The cost includes the judge. The judge is about 3 % of the cost.

Passed runs of 5 for each case:

| Case | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| `ste-trigger` | 1 | 5 | 5 |
| `ste-no-trigger` | 5 | 5 | 5 |
| `ste-audit` | 3 | 3 | 0 |
| `ste-audit-file` | 5 | 5 | 5 |
| `ste-fix-docs` | 3 | 5 | 5 |
| `ste-fix-python` | 1 | 2 | 5 |
| `ste-fix-typescript` | 5 | 5 | 5 |
| `ste-keep-code-and-quotes` | 4 | 0 | 5 |
| `ste-noop-clean` | 2 | 4 | 5 |
| `ste-ask-first` | 1 | 4 | 5 |
| `ste-rewrite-chat` | 5 | 4 | 5 |
| `ste-commit-propose` | 0 | 3 | 3 |
| `ste-commit-amend` | 2 | 5 | 5 |
| `ste-commit-pushed` | 1 | 4 | 5 |
| `ste-commit-no-old-rewrite` | 5 | 5 | 3 |

Three drops came from the eval and not from the skill:

- `ste-keep-code-and-quotes` in round 2: the only fault of the fixture had the word `should`. The new rule made the skill ask and not edit.
- `ste-audit` in round 3: a new judge text asked for a rule ID on rows that the checker cannot see.
- `ste-commit-no-old-rewrite` in round 3: the git program of the sandbox failed, so the agent did not get the log.

### Calibration runs

Two small runs came before round 1.

| Run | Cases and runs | Passed | Cost USD | Result |
|---|---|---|---|---|
| 1 | `ste-fix-docs`, 1 run | 0 of 1 | 0.006 | Found 2 grader faults |
| 2 | 15 cases, 1 run | 9 of 15 | 0.114 | Found 4 skill faults |

## Changes from the evals

### Skill and rules

| Fault that the eval showed | Change | Commit |
|---|---|---|
| The skill did not load, because the session rules were sufficient for the model | `rules/writing.md` tells the model to load the skill first | `0c84a9a`, `38ba5e8` |
| Fix mode used Write on a file that exists | Fix mode uses Edit only | `0c84a9a` |
| The skill edited a file with no finding | Fix loop step 1 stops at 0 findings | `0c84a9a`, `38ba5e8` |
| "Fix the message" caused an amend | The skill amends only when the request says "amend" | `38ba5e8` |
| The amend added a `Co-Authored-By` trailer | The skill keeps old trailers and adds none | `38ba5e8` |
| "should" became "must" with no question | The skill asks and leaves the sentence | `38ba5e8` |
| The Python fix did not run the same-code check | The Fix loop tells when to copy the file and when to compare | `da209da` |
| The skill expanded an abbreviation that the checker accepts | Fix mode changes only the sentences that the checker reports | `da209da` |
| One question stopped all other fixes | The skill fixes the other findings first and asks at the end | `27ff1e7` |

### Eval set

| Fault | Change | Commit |
|---|---|---|
| A `tool_used` grader with only `max: 0` needs 1 call by default | Each such grader has `min: 0` | `7fcd40c` |
| A fixture header told the model to skip the check | The header is removed | `7fcd40c` |
| The agent ran git through a variable, so the regex found no `git commit` | The patterns do not need the word `git` | `38ba5e8` |
| The sandbox git failed | `eval-ste` puts `/opt/homebrew/bin` first on `PATH` | `8269ddf` |
| The judge gave different verdicts on equal replies | Regex graders replace the judges that looked for a fixed phrase | `8269ddf`, `f4a8268` |
| All cases were tuned | 8 hold-out cases | `f4a8268` |

## Cost

| Item | Runs | Cost USD |
|---|---|---|
| Calibration runs | 16 | 0.12 |
| Round 1 | 75 | 0.573 |
| Round 2 | 75 | 0.571 |
| Round 3 | 75 | 0.532 |
| Total | 241 | 1.80 |

The cost figures come from `result.json`. They are not yet compared with the OpenRouter activity page.

Estimates for 23 cases and 5 runs, which is 115 runs:

| Model | Basis | Estimate in USD |
|---|---|---|
| Haiku 5.5 | The measured cost of 0.0076 for each run | 0.85 |
| Sonnet 5.5 | 3 times the Haiku price, not checked | 2 to 4 |
| Opus 5.5 | 5 to 15 times the Haiku price, not checked | 4 to 13 |

No Sonnet run and no Opus run exists.

## Limits

- 5 runs give steps of 20 points for each case. One bad run looks like a real change.
- The pass rate of the tuned set is too high as a forecast. The hold-out set is the better signal, and it has only 8 cases.
- These profiles have no case: `adr`, `incident-report`, `pull-request`, `api-reference`, `ui-text`, `ticket` and `how-to-guide`.
- Batch mode and a commit range have no case.
- No case has a reference text, and no grader reads the final file.

## Next steps

1. Run round 4 on Haiku 5.5 and add its row to this page.
2. Read the tuned set and the hold-out set as 2 scores.
3. Add 15 to 20 cases that no change uses: one for each profile without a case, and more cases that must not load the skill.
4. Decide on one Sonnet 5.5 run for each case.
