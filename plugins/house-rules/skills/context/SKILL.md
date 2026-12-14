---
name: context
description: "Find a document, find where a change goes, and check that a document is current. Use when asked to find or locate a decision record, a design, a spec, a runbook or any doc, which files to read before a change, where a change goes, or whether a doc is current, stale or a rule. Use it before the first read of a task and in place of Grep or Glob for docs. It runs devkit_context for, find and validate."
allowed-tools: Read, Glob, Grep, Bash(uv run python -m devkit_context*), Bash(PYTHONPATH=* python3 -m devkit_context*), Bash(python3 -m devkit_context*)
---

# context

Code gives the files to read. Run `for` before the first read, `find` when the pack does not answer, and `validate` before you cite a document as a rule.

## Steps

1. Before the first read for a change, run `devkit_context for <path>...` with the paths of the change, in the form of the Commands part. Add `--req <ID>` when the task has a requirement ID. Open the rows in the order of the output with the Read tool. Stop at the first file that answers.
2. Do not read a row of `not_loaded`, a file outside the pack or a full folder of documents. When the pack does not answer, run `devkit_context tags` to see the kinds and the tags. Then run `devkit_context find --kind <kind> --tag <tag>`. Always give `--kind` and `--tag`, and add `--text` only to narrow the rows. Read only the file of the best row. Do not use Grep or Glob to find a document.
3. Read an L3 document, such as a spec or a design, only when L0 to L2 do not answer. An example is a task that changes an interface that only a design document gives.
4. Before you cite a document as a rule, run `devkit_context validate <path>`. For CV-04, give the code and the count, and read the named code files, because the code is the truth. For CV-05, say that the document is a record and not a rule.
5. A record tells what happened. When a record and the root `AGENTS.md` do not agree, obey the root `AGENTS.md` and say that the record is not a rule.
6. After you write or change a document, run `devkit_context validate` on it, and fix each FAIL finding.
7. Copy each output line that you use as the command printed it. Do not quote a line of a file body.

## Commands

- Run `uv run python -m devkit_context`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_context`.

## References and examples

- [references/layers.md](references/layers.md): The layers, the pack and the codes.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- The commands print paths, codes, counts and front matter values. They never print a line of a file body.
- The command `for` keeps each L0 and L2 row. It moves the L3 rows to `not_loaded` when the sum of the lines is more than max_pack_lines.
- The commands `find` and `for` leave out the kinds `record` and `generated` unless `--records` is given.
- The code CV-04 needs the git history. A document with no commit gets no CV-04.
