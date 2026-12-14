---
description: "Design card: an eval runs on one model or one chain of any length, and each row names the model that answered."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, eval-kit

Bottom line: an eval runs on one model or one chain of any length, and each row names the model that answered. Stream folder: `plugins/eval-kit`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| EK-09 | `run` takes `--chain N` (`--pair N` is the same option) or `--model REF`. Both, neither, or `--chain` with `--pair` give exit 2 before any call |
| EK-10 | Chain N is the chain numbered N in `models.yaml`, the shape that reg-check reads. Run-1 `pairs:` entry N reads as chain N of 2 models |
| EK-11 | An unknown chain number gives exit 2 and lists the numbers that exist. 2 chains with one number, or `pairs:` with chains, give exit 2 |
| EK-12 | A chain model on a route with `key_env` and an empty variable stops the run with exit 2 before any call. The message names the variable, never a value. No calls file is written |
| EK-13 | `chain.run_chain` tries the models in chain order. A local model is tried at its place in the order, like the others |
| EK-14 | A model that raises, or that passes its limit on the injected clock, gives the turn to the next model. All models fail: the case is a miss, as a task error is now |
| EK-15 | Model P has the limit `switch_after_s[P]`. The last model, or a missing entry, uses the rest of `total_s` (default 10). `asyncio.wait_for` enforces the limit in a real run |
| EK-16 | A chain run writes `RESULTS.chain-<n>.md` and `calls.chain-<n>.jsonl`. The header names the models in order. Each row names the model that answered (`CallStat.model`) |
| EK-17 | Skill `eval-run` takes `CHAIN=<n>` (`PAIR=<n>` is the same) or `MODEL=<ref>`. It names the results file. Its eval case covers `CHAIN` |

Chain shape: `roles.<role>.chains."<n>": {models: [<ref>, ...], switch_after_s: [..], total_s: 10}`. A chain has 1 or more models. Numbers are unique in the file.

## Interfaces

- `Selection(chain: int | None, refs: tuple[str, ...], limits: tuple[float, ...], total_s: float)` replaces `default` and `fallback`.
- `async run_chain(selection, call, now) -> Traced`: `call(ref, limit_s)` is the app call. `now()` returns seconds. `degraded` is true when model 1 did not answer.
- The task signature stays `(case, selection)`. An app task uses `run_chain` or its own gateway.
- Tests use fake models `local/fake-a`, `cloud/fake-b`, `cloud/fake-c` and a fake clock that the fake call moves forward. No sleep, no network, no product model name.
- Test cases, each with `@pytest.mark.req("EK-nn")`:

| Case | Expected |
|---|---|
| Chain `local/fake-a` → `cloud/fake-b`, local down | `cloud/fake-b` answers; the row names it |
| Chain `cloud/fake-b` → `cloud/fake-c` → `local/fake-a`, model 1 over its limit | `cloud/fake-c` answers |
| Chain with a cloud model, key variable empty | exit 2, no call, no calls file |
| `--chain 1 --model local/fake-a` | exit 2 |
| `--chain 9` | exit 2, lists the chain numbers |
| Run-1 pairs file, `--pair 1` | writes `RESULTS.chain-1.md` |

## Acceptance

- `uv run pytest plugins/eval-kit -q -k "chain or pair or selection"`
- `uv run pytest plugins/eval-kit -q`
- `uv run python -m devkit_lints.skill_lint --root plugins/eval-kit`
- `! grep -rnE 'gemma|deepseek|mistral|qwen' plugins/eval-kit`

## Integrate step adds

- `Makefile`: `eval-chain` target (`--chain $(or $(CHAIN),$(PAIR))`); `eval-pair` calls `eval-chain`.
- `marketplace.json`: eval-kit version 0.3.0; description "one model or one model chain".
- `pyproject.toml`, `devkit.toml`: no change.
