# AI inventory

**Bottom line:** the code has 1 model chain(s) in 1 role(s) and 1 gateway call site(s).

Source: the models file and a scan of app code.
Refresh with `python -m devkit_regcheck.ai_inventory --write`.

## Chains

| Role | Chain | Models | Routes | Weights | Data class | Owner |
|---|---|---|---|---|---|---|
| extract | 1 | local/fake-a > cloud/fake-b > local/fake-c | local > cloud > local | open > closed > open | local > cloud zdr > local | tech lead |

Each owner is a role name, not a person.

## Gateway call sites

| File | Function | Role |
|---|---|---|
| `demo_gate/use.py` | `extract` | extract |
