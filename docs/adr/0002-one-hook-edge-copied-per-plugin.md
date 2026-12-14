---
description: "Decision record: One hook edge, copied byte for byte into each plugin."
tags: [adr, docs]
timestamp: 2026-12-12T01:04:33Z
---

# ADR 0002: One hook edge, copied byte for byte into each plugin

**Status:** accepted, 2026-12-12.

## Context

Each plugin keeps its own `hooklib.py`. The three copies read the event, write the JSON answer and fail in three different ways. None of them hardens git, finds tools safely or gives a stable error code.

A hook imports only from its own plugin, because a project can install one plugin without the others (ADR 0001).

## Options

1. One shared module in a plugin that the others import. This breaks when a project installs one plugin alone.
2. One source file in `house-rules`, and a byte-equal copy in each plugin that uses it. A test finds a copy that differs.
3. Keep a free copy in each plugin.

## Decision

Option 2.

- `plugins/house-rules/scripts/hook_io.py` is the source. It reads the event, renders one answer, writes one failure line with a stable code, and finds and runs tools.
- Each hook says how it fails. "Continue" exits 1, so the action goes on. "Block" exits 2, so the action stops.
- Git runs with `core.fsmonitor=false` and `core.hooksPath=/dev/null`. A tool from `PATH` inside the project is refused.
- The project root is `CLAUDE_PROJECT_DIR`, and only when the session folder is inside it.
- `hook_cases.py` runs a hook as its own process, with an empty `PATH`. Each case name is one spec line.
- `hook_io_copies_test.py` fails when a copy differs from the source.
- `hooklib.py` keeps the part that belongs to one plugin, such as its policy or its settings.

## Consequences

- To change the edge, edit the source, then copy it to each plugin that holds a copy.
- The pii-guard, work-log and gateway-guard hooks still use their own `hooklib.py`. A move to `hook_io.py` changes how they fail, so each plugin moves in its own change.

## Note, 2026-12-13

The `work-log` plugin was removed on 2026-12-13. Git history keeps its code. The text above stays as the record of the decision.
