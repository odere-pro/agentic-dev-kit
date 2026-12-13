from __future__ import annotations


def fold(lines: list[str]) -> str:
    out = ""
    pending = 0
    prev_more = False
    started = False
    for line in lines:
        if line == "":
            pending += 1
            continue
        more = line[:1] in " \t"
        if not started:
            out += "\n" * pending
        elif pending == 0:
            out += "\n" if (more or prev_more) else " "
        else:
            out += "\n" * (pending + (1 if (more or prev_more) else 0))
        out += line
        prev_more, pending, started = more, 0, True
    return out


def chomp(body_lines: list[str], mode: str, folded: bool) -> str:
    trailing = 0
    while body_lines and body_lines[-1] == "":
        body_lines = body_lines[:-1]
        trailing += 1
    body = fold(body_lines) if folded else "\n".join(body_lines)
    if not body:
        return "\n" * trailing if mode == "keep" else ""
    if mode == "strip":
        return body
    return body + "\n" * (trailing + 1 if mode == "keep" else 1)
