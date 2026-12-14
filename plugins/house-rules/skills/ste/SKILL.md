---
name: ste
description: "Write, rewrite, audit or fix software documentation in Simplified Technical English (STE-SD) with the approved vocabulary of the document type. Use when asked to write, convert or check a design proposal, ADR, README, runbook, how-to guide, API reference, incident report, commit message, pull request, error message, UI text, code comment, ticket or agent instruction, or when the request names STE, controlled language or approved terms. Also use it to review or fix files, code comments, docstrings and commit messages in place. Not for chat replies, marketing text, code tokens, SKILL.md files or prompt files."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash(uv run python -m devkit_lints.ste_check*), Bash(uv run python -m devkit_lints.ste_commit*), Bash(PYTHONPATH=* python3 -m devkit_lints.ste_*), Bash(make ste-check*), Bash(make ste-commits*), Bash(make ste-suggest*), Bash(make ste-amend*), Bash(git log*), Bash(git show*)
---

# ste

Write text that a reader understands on the first read. Pick one mode, one target, one profile and at most 3 vocabularies. Run the checker. End with the report.

## Files

| Path | Content | Read when |
|---|---|---|
| `references/rules.md` | The full standard, rules SD-1.1 to SD-10.12 | The profile level is 2, or a rule ID needs its full text |
| `references/examples.md` | Before and after pairs for each profile | Rewrite and Fix modes |
| `references/vocabulary-<n>-<slug>.md` | One vocabulary, listed in the routing table | Step 3 selects it |

## Modes

| Mode | Use when | Output |
|---|---|---|
| **Write** | The request asks for new text | The new text, then the report |
| **Rewrite** | The request gives text in the chat and asks for a conversion | A before and after table of each changed sentence, then the report |
| **Audit** | The request asks for findings only | A findings table |
| **Fix** | The request names a file, a glob or a commit and asks for a change in place | The edited files, then the report |

Existing text with "rewrite", "convert" or "apply" selects Rewrite. A request with "audit", "review" or "check" selects Audit. A request with "fix", "apply to the file", "apply to the repo" or "clean up" and a path selects Fix. A path or a commit in the request makes Fix win over Rewrite. Every other request selects Write.

Never change the supplied text in Audit mode. Read `references/examples.md` in Rewrite and Fix modes.

Fix mode rules:

- In Fix mode, use Edit for each change. Never use Write on an existing file.
- In Fix mode, change only the sentences that the checker reports. List other problems in the report as proposals.
- Do not expand an abbreviation that the checker accepts, such as API, CPU or JSON.
- A "do not use" finding can name a word with a different meaning in this text. Examples are *check* for a code check and *chain* for a list of models. Do not replace that word. Leave the sentence unchanged and list the word in the report under "Words to keep".
- The checker skips tables and code blocks. In Fix mode, leave them unchanged.
- When a modal verb in a sentence can mean *must* or *can*, ask the user. Leave that sentence unchanged until the user answers.
- Fix every other finding first. Write the report, then ask all questions together at the end of the reply.

## Targets

| Target | Input | Check | Fix |
|---|---|---|---|
| Docs | `*.md` paths or a glob | Run the checker, then write a findings table | Edit each sentence. Run the checker again |
| Comments | Source paths | Run the checker on each file | Edit comment and docstring text only. Then run `ste_check --same-code <old> <new>`. Exit 0 means that the code did not change |
| Commits | `HEAD`, a range or a message file | See the commit commands | See the commit rule |
| Chat text | Text in the request, with no file | Give the draft on stdin: `ste_check - --profile <profile> <<'EOF'`, then the draft, then `EOF`. Write no file | Change the draft in the reply. Run the checker again |

Run the checker in one of these forms. Use `make ste-check FILE=<file>` if the Makefile has it. Else use `uv run python -m devkit_lints.ste_check <file>`. Else use `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.ste_check <file>`.

Commit commands:

1. One commit: write `git log -1 --format=%B <rev>` to a file. Then run `ste_check --commit-msg <file>`.
2. A message file: run `ste_check --commit-msg <file>`.
3. A range: use `make ste-commits RANGE=<a>..<b>` if the Makefile has it. Else use `uv run python -m devkit_lints.ste_commit --range <a>..<b>`. Both read the range with `--no-merges`.

For machine output, add `--format json` to the checker, or `FORMAT=json` to the make targets.

### Commit rule

1. By default, propose the new message in the chat and in the file `.git/STE_COMMIT_MSG`. Change no commit.
2. Amend only `HEAD`, and only when the request in this message says "amend". A request to fix, correct or check a message is not a request to amend.
3. Before an amend, run `make ste-amend-check`. Without `make`, run `uv run python -m devkit_lints.ste_commit --amend-check`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.ste_commit --amend-check`.
4. The command runs `git branch -r --contains HEAD` and `git diff --cached --quiet`. The output `amend: ok` means that HEAD is not pushed and nothing is staged. Any other output stops the amend.
5. Write the new message to a file. Then amend with `make ste-amend MSG=<file>`. Without `make`, run `uv run python -m devkit_lints.ste_commit --amend <file>`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.ste_commit --amend <file>`.
6. The command does the check of step 3 again and then runs `git commit --amend --only -F <file>`. The output `amend: done` means that the message of HEAD changed. Do not run `git commit` yourself. If the `git` program fails, add `--git <program>` with the path of a `git` program that works.
7. Keep the trailers of the old message. Add no new trailer, such as `Co-Authored-By`.
8. Never rewrite an older commit. List the proposed messages instead.

### Fix loop

1. Run the checker. When the first pass reports 0 findings, change no file. Report "No finding" and stop.
2. Fix each finding.
3. Run the checker again.
4. Stop at 0 findings, at 3 passes, or when each remaining finding is a word to keep.
5. For comments: before the first edit of a source file, copy it to a temporary file. After the last edit, run `ste_check --same-code <copy> <file>`. Exit 0 means that the code did not change.
6. Report the files changed, the findings before and after, and each sentence that you left, with the reason.

### Batch

When a request covers more than 20 files, audit all files first. Then fix in groups and write one summary for each group.

## Profiles

Each row sets the sentence limit in words. Level 1 applies the 10 core rules. Level 2 applies all rules in `references/rules.md`.

| Profile | Limit | Level | Structure rule |
|---|---|---|---|
| `design-proposal` | 25 | 1 | Summary first. Each open question has an owner and a proposed answer |
| `adr` | 25 | 1 | Context, Decision, Consequences. The decision uses *will* |
| `readme` | 25 | 1 | The first paragraph states the function of the project. Steps use 20 words |
| `runbook` | 20 | 2 | Conditions first. Expected result after each critical step. Rollback steps |
| `how-to-guide` | 20 | 2 | One task for each guide |
| `api-reference` | 25 | 2 | Each description starts with a present-tense verb |
| `incident-report` | 25 | 1 | Simple past. Timeline in UTC. No blame |
| `commit-message` | 25 | 1 | Imperative subject of 72 characters or less. The body gives the reason |
| `pull-request` | 25 | 1 | Summary, Changes, How to test, Risks |
| `error-message` | 20 | 2 | What happened, why, what the user can do |
| `ui-text` | 20 | 2 | Vocabulary terms only |
| `code-comment` | 25 | 1 | State why, not what |
| `ticket` | 25 | 1 | Summary, context, acceptance criteria as a *must* list |
| `agent-instruction` | 20 | 2 | For instruction text that the user gives. One instruction in each sentence. Condition first |

A numbered step has 20 words or less in every profile. When the user states a level, use it. When no row matches, use `design-proposal` and say so in the report.

## Steps

### 1. Select the mode and the profile

Pick one mode from the Modes table. When the request names a file, run the suggest command of step 2 and use its profile. When the user names another profile, use that one. When the request names no file, pick one profile from the Profiles table.

### 2. Select the vocabularies

Load at most 3 vocabularies. Never read a vocabulary that this step did not select.

When the request names a file, run `make ste-suggest FILE=<file>`. Without `make`, run `uv run python -m devkit_lints.ste_check --suggest <file>`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.ste_check --suggest <file>`. It prints one line: `--profile <profile> --vocab <n,n>`.

Use the profile and the vocabularies of that line. A note on the error stream names each excluded vocabulary. Put that note in the report. Add `FORMAT=json` for machine output.

For new text with no file, use the routing table.

| Profile | Always load | Add by subject |
|---|---|---|
| `design-proposal`, `adr` | 1 | up to 2 |
| `runbook`, `incident-report` | 6 | up to 2 |
| `api-reference` | 3 | up to 1 |
| `commit-message`, `pull-request`, `ticket` | 4 | up to 2 |
| `error-message`, `ui-text` | 2 | up to 1 |
| `agent-instruction` | 8 | up to 2 |
| `readme`, `how-to-guide`, `code-comment` | none | up to 3 for `readme` and `how-to-guide`, else up to 2 |

Pick the subject vocabulary from the nouns that occur 3 times or more in the source.

| Subject nouns | Vocabulary file |
|---|---|
| Components, services, contracts, events, trade-offs | `vocabulary-1-system-design-and-architecture.md` |
| Pages, forms, UI components, accessibility | `vocabulary-2-frontend-and-ui.md` |
| Endpoints, payloads, databases, schemas, queries | `vocabulary-3-backend-and-data.md` |
| Branches, commits, pull requests, pipelines, releases | `vocabulary-4-delivery.md` |
| Tests, test doubles, coverage, defects | `vocabulary-5-testing-and-quality.md` |
| Environments, clusters, metrics, alerts, incidents | `vocabulary-6-infrastructure-and-operations.md` |
| Authentication, permissions, secrets, encryption | `vocabulary-7-security-and-privacy.md` |
| Models, prompts, tokens, retrieval, agents, tools | `vocabulary-8-ai-and-agentic-development.md` |

When more than 3 vocabularies match, keep the 3 with the most matching nouns. Name each excluded vocabulary in the report.

### 3. Load the references

Open each reference with the Read tool, not with a shell command. A shell command cuts the file and hides the part that you did not print.

1. Read each selected vocabulary in full.
2. For a level 2 profile, read `references/rules.md` before you write the text. The 10 core rules are not sufficient for level 2.

### 4. Resolve the terms

A higher source wins over a lower one.

1. A term that the user states in the request.
2. The project glossary: `[lints] ste_glossary` and `[lints] ste_keep` in `devkit.toml`, `docs/glossary.md`, `GLOSSARY.md` or a file that the user names.
3. The selected vocabularies.
4. The dictionary in `references/rules.md`, Part 2.

When two loaded vocabularies define one word, use the qualified form. When no source has a term, state the concept in general words and list it as a term candidate. Never invent a term.

### 5. Produce the text

Apply the 10 core rules to every sentence.

1. Put the summary and the required decision first (SD-6.1).
2. Replace each "Do not use" word with its term (SD-1.6).
3. Keep each sentence within the profile limit (SD-4.1).
4. Keep the articles *a*, *an* and *the* (SD-4.2).
5. Use the active voice and name the actor (SD-3.5).
6. Use no idiom, figure of speech or slang (SD-1.8).
7. Use at most 3 nouns in a noun cluster (SD-2.1).
8. Define each abbreviation at its first use (SD-1.9).
9. Use *must* for a requirement, *can* for an option and *will* for the future (SD-3.7).
10. Put code elements in `code` format and keep them unchanged (SD-10.1).

Rewrite each bad sentence from its meaning. Do not swap words one for one when that changes the meaning (SD-9.1).

### 6. Run the checker

Write the text to a file. Run:

```bash
uv run python -m devkit_lints.ste_check <file> --profile <profile> --vocab <n,n,n> [--glossary <path>]
```

The checker reads `[lints] ste_glossary` (abbreviations) and `[lints] ste_keep` (words that keep their meaning) from `devkit.toml` in the current folder. Add `--root <folder>` for another folder. The checker prints `file:line: rule type detail` for each finding. Exit 0 means no finding. Exit 1 means findings. Exit 2 means a bad argument.

1. Fix each finding.
2. Run the checker again.
3. Stop at 0 findings or after at most 3 passes.
4. After pass 3, list each remaining finding in the report with its reason.

When the module `devkit_lints.ste_check` is missing or fails to start, or when no tool can run it, check the 6 finding types by hand. Write "Checker not run" in the report. Cite the rule ID of each finding.

| Finding type | Rule ID |
|---|---|
| Sentence length | (SD-4.1) |
| "Do not use" word | (SD-1.6) |
| Modal verb | (SD-3.7) |
| Contraction | (SD-4.3) |
| Latin abbreviation | (SD-1.11) |
| Undefined abbreviation | (SD-1.9) |

### 7. Write the report

Put the report after the deliverable. Write the report in every mode except Audit, also when the reply has a question. Keep the title of the template. Omit a row with a count of 0, except the first 2 rows.

```markdown
**STE report**

| Item | Value |
|---|---|
| Profile and level | <profile>, level <1 or 2> |
| Files changed | <count and paths>, Fix mode only |
| Findings before and after | <count before> to <count after> |
| Vocabularies loaded | <numbers and names> |
| Vocabularies excluded | <numbers and reason> |
| Terms replaced | <old word> to <term> (<count>) |
| Term candidates | <concept>: <one-sentence meaning> |
| Words to keep | <word>: <its meaning in this text>. Propose it for `[lints] ste_keep` |
| Remaining findings | <rule ID>: <sentence>, <reason> |
| Checker | <run, N passes> or Checker not run |
```

In Audit mode, write this findings table and no rewritten text. Rank wrong terms first, then a missing summary, modal verbs, sentence length and other rules.

```markdown
| # | Location | Rule ID | Finding | Proposed correction |
|---|---|---|---|---|
```

## Rules

- Never load more than 3 vocabularies for one task.
- Never edit a vocabulary file or the project glossary. Report term candidates only.
- Never change a code block, code element, file path, URL, command, quotation or proper name.
- Never change a fact, a number or a decision. When two readings give two rewrites, ask the user first.
- Never edit a SKILL.md file, an agent file or a prompt file unless the user names the file. The `agent-instruction` profile applies to instruction text that the user gives.
- When vocabulary 8 is loaded, never describe a model as a person. A model generates, selects and returns.
- Never treat the terms of vocabulary 7 as legal definitions.
