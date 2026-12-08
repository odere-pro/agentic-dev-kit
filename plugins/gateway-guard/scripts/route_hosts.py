"""Read the hosts of the model routes from a models file with the standard library only.

The hook cannot parse full YAML. It scans the `routes:` block line by line and takes each `base_url`
value. Block mappings and flow mappings both work.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

ROUTES_KEY = re.compile(r"^routes\s*:")
BASE_URL = re.compile(r"""\bbase_url\s*:\s*["']?([^\s,"'}\]]+)""")
TRAILING_COMMENT = re.compile(r"\s#.*$")


def _continues_block(line: str) -> bool:
    return not line.strip() or line[0] in " \t-#"


def _routes_lines(lines: list[str]) -> Iterator[str]:
    inside = False
    for line in lines:
        if ROUTES_KEY.match(line):
            inside = True
            yield line.split(":", 1)[1]
        elif inside and _continues_block(line):
            yield line
        elif inside:
            return


def route_hosts(models: Path) -> tuple[str, ...]:
    """Return the host of each route `base_url`, in file order, without repeats."""
    try:
        lines = models.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ()
    hosts: list[str] = []
    for line in _routes_lines(lines):
        if line.lstrip().startswith("#"):
            continue
        match = BASE_URL.search(TRAILING_COMMENT.sub("", line))
        host = urlparse(match.group(1)).hostname if match else None
        if host and host not in hosts:
            hosts.append(host)
    return tuple(hosts)
