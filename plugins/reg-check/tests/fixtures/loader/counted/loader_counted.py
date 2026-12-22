from pathlib import Path

with Path("loader-starts.txt").open("a", encoding="utf-8") as starts:
    starts.write("start\n")


def load(path: Path) -> dict[str, object]:
    return {"path": path.name}
