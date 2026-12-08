"""Command line entry: `python -m app check <file>` prints one JSON result."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from app.reader import read_document

EXIT_OK = 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app", description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    print(read_document(args.file).model_dump_json())
    return EXIT_OK
