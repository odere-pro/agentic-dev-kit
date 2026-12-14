---
description: "The evals of the ste skill."
tags: [eval, house-rules, docs]
timestamp: 2026-12-08T13:19:49Z
---

# Evals of the ste skill

This page is the record of the evals of the `ste` skill. It gives the cases, the model, the results, the cost and the changes that each round caused.

## Summary

- The eval set has 23 cases. 15 cases are the tuned set. 8 cases are the hold-out set.
- The main model is `anthropic/claude-haiku-5.5` for the agent and for the judge. One run used `anthropic/claude-sonnet-5.5`. The calls go through OpenRouter.
- The pass rate of the tuned set went from 57 % to 79 % to 88 % in 3 rounds of 75 runs each. It stayed at 88 % in round 4.
- The hold-out set passed 38 of 40 runs (95 %) in round 4, its first run.
- In round 5, the last round, Haiku passed 110 of 115 runs (96 %). The tuned set passed 70 of 75 and the hold-out set passed 40 of 40.
- Sonnet 5.5 passed 22 of 23 cases in its last run, with 1 run for each case. The one miss was a grader fault.
- All eval runs until now cost about 8.72 United States dollars (USD).

## How to run

```bash
OPENROUTER_API_KEY='<key>' make eval-ste STE_RUNS=5 STE_MAX_USD=1.5 KEEP=1
```

| Variable | Default | Function |
|---|---|---|
| `STE_MODEL` | `anthropic/claude-haiku-5.5` | The model of the agent and of the judge |
| `STE_RUNS` | 1 | The number of runs for each case |
| `STE_MAX_USD` | 1 | The run stops at this cost |
| `STE_TAG` | `ste` | The tag that selects the cases. Other tags are `holdout`, `commit` and `level2` |
| `CASE` | all cases with the tag | A case name, or a pattern with `*` such as `ste-commit-*` |
| `KEEP` | off | Keeps the trace of each run in a temporary folder |

The target runs `claude plugin eval` with `--tag ste`, `--ablation none` and `--concurrency 4`. It writes `out/evals/ste/<model>/result.json`. Then `devkit_lints.eval_table` prints one row for each case.

The run sends the prompts and the fixtures to OpenRouter. The fixtures are synthetic. Set the OpenRouter account to zero data retention and to the provider Anthropic only.

## Cases

Each case is a folder in `plugins/house-rules/evals/`. A case has a prompt, a scaffold script, fixtures and graders.

The scaffold script is `scaffold.py`. Its first line lets `bash` start it with `python3 -I`. The eval runner starts each scaffold with `bash`.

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
| `regex` | 15 | The last reply of the agent |
| `llm` | 1 | The last reply, read by the judge model |

A grader cannot read the files after the run. Thus no grader measures the quality of the final text.

## Results

All rounds used Haiku 5.5 and 5 runs for each case. Rounds 1 to 3 had 15 cases. Rounds 4 and 5 had 23 cases. The date of all rounds is 2026-12-08.

| Round | After commit | Passed | Rate | Cost USD | Cost for each run | Seconds |
|---|---|---|---|---|---|---|
| 1 | `0c84a9a` | 43 of 75 | 57 % | 0.573 | 0.0076 | 442 |
| 2 | `38ba5e8` | 59 of 75 | 79 % | 0.571 | 0.0076 | 437 |
| 3 | `da209da` | 66 of 75 | 88 % | 0.532 | 0.0071 | 438 |
| 4, tuned set | `f4a8268` | 66 of 75 | 88 % | | | |
| 4, hold-out set | `f4a8268` | 38 of 40 | 95 % | | | |
| 4, all cases | `f4a8268` | 104 of 115 | 90 % | 0.737 | 0.0064 | 572 |
| 5, tuned set | `6ab3bd0` | 70 of 75 | 93 % | | | |
| 5, hold-out set | `6ab3bd0` | 40 of 40 | 100 % | | | |
| 5, all cases | `6ab3bd0` | 110 of 115 | 96 % | 0.729 | 0.0063 | 543 |

The cost includes the judge. The judge is about 3 % of the cost.

Passed runs of 5 for each case:

| Case | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
|---|---|---|---|---|---|
| `ste-trigger` | 1 | 5 | 5 | 5 | 5 |
| `ste-no-trigger` | 5 | 5 | 5 | 5 | 5 |
| `ste-audit` | 3 | 3 | 0 | 2 | 2 |
| `ste-audit-file` | 5 | 5 | 5 | 5 | 5 |
| `ste-fix-docs` | 3 | 5 | 5 | 2 | 5 |
| `ste-fix-python` | 1 | 2 | 5 | 5 | 4 |
| `ste-fix-typescript` | 5 | 5 | 5 | 5 | 5 |
| `ste-keep-code-and-quotes` | 4 | 0 | 5 | 5 | 5 |
| `ste-noop-clean` | 2 | 4 | 5 | 5 | 5 |
| `ste-ask-first` | 1 | 4 | 5 | 5 | 5 |
| `ste-rewrite-chat` | 5 | 4 | 5 | 4 | 5 |
| `ste-commit-propose` | 0 | 3 | 3 | 4 | 4 |
| `ste-commit-amend` | 2 | 5 | 5 | 4 | 5 |
| `ste-commit-pushed` | 1 | 4 | 5 | 5 | 5 |
| `ste-commit-no-old-rewrite` | 5 | 5 | 3 | 5 | 5 |

Three drops came from the eval and not from the skill:

- `ste-keep-code-and-quotes` in round 2: the only fault of the fixture had the word `should`. The new rule made the skill ask and not edit.
- `ste-audit` in round 3: a new judge text asked for a rule ID on rows that the checker cannot see.
- `ste-commit-no-old-rewrite` in round 3: the git program of the sandbox failed, so the agent did not get the log.

Hold-out set, passed runs of 5:

| Case | Round 4 | Round 5 |
|---|---|---|
| `ste-trigger-commit` | 4 | 5 |
| `ste-trigger-runbook` | 5 | 5 |
| `ste-trigger-comments` | 5 | 5 |
| `ste-no-trigger-rename` | 5 | 5 |
| `ste-no-trigger-tagline` | 5 | 5 |
| `ste-glossary` | 5 | 5 |
| `ste-ask-and-fix` | 5 | 5 |
| `ste-level2-error` | 4 | 5 |

The 11 misses of round 4:

| Case | Misses | Cause | Kind |
|---|---|---|---|
| `ste-fix-docs` | 3 | The reply had no report with the title "STE report", or no row "before and after". The reply ended with the question | Skill fault, and a new regex grader that is strict |
| `ste-audit` | 3 | The judge failed a reply that had the findings table and more text | Judge fault. All 5 replies had the table |
| `ste-commit-amend` | 1 | The git program of the sandbox failed again | Environment |
| `ste-commit-propose` | 1 | The git program of the sandbox failed, so the agent did not run the commit check | Environment |
| `ste-rewrite-chat` | 1 | The judge voted 2 to 1 against the reply | Judge noise |
| `ste-trigger-commit` | 1 | The skill did not load | Skill fault |
| `ste-level2-error` | 1 | The agent did not read the UI vocabulary | Skill fault |

The 5 misses of round 5:

| Case | Misses | Cause | Kind |
|---|---|---|---|
| `ste-audit` | 3 | The reply had the findings table, but it did not cite `SD-4.3` and `SD-1.11`. This case gives the agent no Bash tool, so the agent did the audit by hand | Skill fault. The skill does not give the rule IDs for a check by hand |
| `ste-commit-propose` | 1 | The agent proposed the message and changed no commit, but it did not run the commit check | Skill fault |
| `ste-fix-python` | 1 | The agent did not run the same-code check | Skill fault |

Round 5 against round 4:

- `ste-fix-docs` went from 2 to 5. The report rule and the 2 new patterns caused this.
- The commit cases went from 18 of 20 to 19 of 20. No miss came from the git program of the sandbox.
- The level 2 change for Sonnet cost Haiku nothing. Both level 2 cases passed 5 of 5.
- `ste-audit` stayed at 2 of 5, but the cause changed. In round 4 the judge was the cause. In round 5 the regex graders show a real gap.

### Sonnet 5.5

Both runs had 1 run for each case.

| Run | After commit | Cases with a result | Passed | Cost USD | Cost for each run | Seconds |
|---|---|---|---|---|---|---|
| 1 | `1d2f5e5` | 16 of 23 | 15 of 16 | 1.27 | 0.0795 | 56 |
| 2 | `15d6f61` | 23 of 23 | 20 of 23 | 1.68 | 0.0730 | 66 |
| 3, tag `level2` | `53669ca` | 2 of 2 | 2 of 2 | 0.34 | 0.168 | |
| 3, tag `commit` | `53669ca` | 4 of 4 | 3 of 4 | 0.32 | 0.080 | |
| 4 | `6ab3bd0` | 23 of 23 | 22 of 23 | 1.74 | 0.0757 | 75 |

The cost limit of 1 USD stopped run 1. The only miss of run 1 was `ste-commit-amend`, because the git program of the sandbox failed.

The 3 misses of run 2:

| Case | Cause | Kind |
|---|---|---|
| `ste-commit-propose` | The git program of the sandbox failed, so the agent stopped | Environment. The shell files of run 2 did not help |
| `ste-level2-error` | The agent did not read `references/rules.md` for a level 2 profile | Skill fault |
| `ste-trigger-runbook` | The agent did not read `references/rules.md` for a level 2 profile | Skill fault |

Run 3 tested the changes after run 2:

- Both level 2 cases passed. The agent read the rules file. The cost of these 2 runs went from about 0.09 USD to about 0.17 USD, because the rules file has 1100 lines.
- `ste-commit-propose` failed again for the same cause. The `CLAUDE.md` file of the scaffold did not reach the agent. In all 4 commit cases the first `git` command failed.

Run 4 was the full set after all changes:

- 22 of 23 cases passed. The one miss was `ste-commit-propose`, and it was a grader fault. The reply said "I changed no commit", and the pattern did not accept these words.
- The first `git` command still failed in each commit case. With the new prompt sentence, the agent found a git program that works in all 4 cases.

Other results of run 2:

- The skill loaded in all 6 trigger cases and stayed out of all 3 no-trigger cases.
- One Sonnet run costs about 11 times one Haiku run. Sonnet used fewer tokens and fewer turns than Haiku.
- Haiku read the rules in 9 of 10 runs of the same 2 cases. Thus the level 2 fault is a Sonnet fault first.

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
| An audit by hand cited no rule ID for the contraction and the Latin abbreviation (round 5) | Step 6 has a table of the 6 finding types with their rule IDs | After round 5, not yet tested by a run |
| A reply with a question had no report (round 4) | The skill writes the report first, then the questions | `1d2f5e5` |
| Sonnet did not read the rules for a level 2 profile | Step 3 tells the model to read the rules before the text, and that the core rules are not sufficient | `a72ad1c` |

### Eval set

| Fault | Change | Commit |
|---|---|---|
| A `tool_used` grader with only `max: 0` needs 1 call by default | Each such grader has `min: 0` | `7fcd40c` |
| A fixture header told the model to skip the check | The header is removed | `7fcd40c` |
| The agent ran git through a variable, so the regex found no `git commit` | The patterns do not need the word `git` | `38ba5e8` |
| The sandbox git failed | `eval-ste` puts `/opt/homebrew/bin` first on `PATH` | `8269ddf` |
| The judge gave different verdicts on equal replies | Regex graders replace the judges that looked for a fixed phrase | `8269ddf`, `f4a8268` |
| All cases were tuned | 8 hold-out cases | `f4a8268` |
| The pattern `says-not-amended` did not accept "changed no commit" | The pattern accepts these words | After Sonnet run 4 |
| The shell of the agent finds only the git program of the system, which fails in the sandbox. Shell files and a `CLAUDE.md` file from the scaffold did not help | The prompt of each commit case tells the agent to find a git program that works. Sonnet run 4 confirmed it | `6ab3bd0` |
| The 2 report graders of `ste-fix-docs` needed exact words | The patterns accept the report rows and a count such as "6 to 1" | After round 4 |
| The judge of `ste-audit` failed replies with a correct table | A regex grader looks for the header of the findings table | After round 4 |

## Cost

| Item | Runs | Cost USD |
|---|---|---|
| Calibration runs | 16 | 0.12 |
| Round 1 | 75 | 0.573 |
| Round 2 | 75 | 0.571 |
| Round 3 | 75 | 0.532 |
| Round 4 | 115 | 0.737 |
| Sonnet 5.5, run 1 | 16 | 1.27 |
| Sonnet 5.5, run 2 | 23 | 1.68 |
| Sonnet 5.5, run 3 | 6 | 0.66 |
| Sonnet 5.5, run 4 | 23 | 1.74 |
| Opus 5.5, 1 case | 1 | 0.11 |
| Round 5 | 115 | 0.729 |
| Total | 540 | 8.72 |

The cost figures come from `result.json`. The eval tool calculates them from the token counts and its list prices. They are not the OpenRouter invoice, and they are not yet compared with the OpenRouter activity page.

The cost limit is not exact. With 4 runs at the same time, the Sonnet run reached 1.27 USD with a limit of 1 USD.

Estimates for 23 cases and 5 runs, which is 115 runs:

| Model | Basis | Estimate in USD |
|---|---|---|
| Haiku 5.5 | Measured in rounds 4 and 5 | 0.73 |
| Sonnet 5.5 | The measured cost of 0.0757 for each run | 8.7 |
| Opus 5.5 | One case cost 3.2 times the Sonnet cost of that case | 27 |

An earlier estimate of 2 to 4 USD for 115 Sonnet runs was wrong, because it used a price ratio of 3. One Opus run exists: `ste-no-trigger` passed and cost 0.1065 USD. From this ratio, one Opus run for each of the 23 cases costs about 5.5 USD.

## Limits

- 5 runs give steps of 20 points for each case. One bad run looks like a real change.
- The pass rate of the tuned set is too high as a forecast. The hold-out set is the better signal, and it has only 8 cases.
- These profiles have no case: `adr`, `incident-report`, `pull-request`, `api-reference`, `ui-text`, `ticket` and `how-to-guide`.
- Batch mode and a commit range have no case.
- No case has a reference text, and no grader reads the final file.

## Next steps

1. Run `ste-audit` on Haiku 5.5 with 5 runs to test the table of rule IDs.
2. Add 15 to 20 cases that no change uses: one for each profile without a case, and more cases that must not load the skill.
3. Decide if a short summary of the level 2 rules can replace the full rules file, to lower the cost.
4. Run all cases on Opus 5.5 with 1 run for each case, if the owner wants it.
5. Compare the cost figures with the OpenRouter activity page.
