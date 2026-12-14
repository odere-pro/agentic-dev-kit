import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
COUNTS = "Add the counts `pack_reads`, `extra_reads` and `stale_cited` to the answer"
READERS = ("designer", "engineering-manager", "product-manager")
BUILDERS = ("developer", "document-author", "worker")
READ_RULE = (
    "- Bash runs only the read commands of devkit_context: `<context command>` with `find`, `for`, `validate`, "
    "`tags` or `check`. A hook denies any other command, and `stamp`, `restore` and `new-feature`."
)


def text(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8")


def tools(name: str) -> set[str]:
    found = re.search(r"^tools: (.+)$", text(name), re.M)
    assert found
    return {t.strip() for t in found.group(1).split(",")}


def workflow(name: str) -> str:
    return (ROOT / "workflows" / name).read_text(encoding="utf-8")


@pytest.mark.req("AT-03")
def test_at03_the_card_writers_fill_reads_from_the_pack() -> None:
    assert "`<context command> for <paths of the task> --req <ID>`" in text("designer")
    assert "## Reads" in text("designer")
    assert "`reads` list of each task from `<context command> for <files of the task> --req <ID>`" in text(
        "engineering-manager"
    )
    assert "reads: STRS }, required: ['id', 'lane', 'phase', 'title', 'spec', 'ac', 'reads']" in workflow(
        "team-build.js"
    )
    assert "required: ['path', 'reads'" in workflow("deliver.js")


@pytest.mark.req("AT-04")
@pytest.mark.parametrize("name", BUILDERS)
def test_at04_each_builder_reads_the_list_first_and_runs_find_for_more(name: str) -> None:
    body = text(name)
    assert "Read the files of the `reads` list of the task first, in order." in body
    assert "`<context command> find --kind <kind> --tag <tag>`" in body
    assert "Never read a full folder of documents." in body


@pytest.mark.req("AT-05")
@pytest.mark.parametrize("path", sorted(AGENTS.glob("*.md")), ids=lambda p: p.stem)
def test_at05_each_agent_answer_has_the_read_counts(path: Path) -> None:
    assert COUNTS in path.read_text(encoding="utf-8")


@pytest.mark.req("AT-05")
def test_at05_the_collector_gives_the_share_of_needed_reads() -> None:
    body = text("collector")
    assert "`needed_read_share`: the sum of `pack_reads` divided by the sum of `pack_reads` and `extra_reads`" in body
    assert "needed_read_share" in workflow("team-build.js")
    assert "needed_read_share: readShare(reads)" in workflow("deliver.js")


@pytest.mark.req("AT-06")
def test_at06_qa_runs_validate_and_check_and_fails_on_a_fail_finding() -> None:
    body = text("qa")
    assert "`<context command> validate <path>` on each document that the task changed" in body
    assert "`<context command> check` on the tree. A FAIL finding fails the task." in body


@pytest.mark.req("AT-08")
def test_at08_the_document_author_uses_tags_and_stamp_and_keeps_the_timestamp() -> None:
    body = text("document-author")
    assert "`<context command> tags`" in body
    assert "`<context command> stamp <path> --description" in body
    assert "- Never change a `timestamp`." in body


@pytest.mark.req("AT-09")
@pytest.mark.parametrize("name", ("developer", "worker"))
def test_at09_developer_and_worker_use_new_feature_and_update_the_file_table(name: str) -> None:
    body = text(name)
    assert "`<context command> new-feature <root>/<name>" in body
    assert "file table of the folder `AGENTS.md` in the same change as the module" in body


@pytest.mark.req("AT-10")
@pytest.mark.parametrize("name", READERS)
def test_at10_a_read_only_agent_has_bash_only_for_reads_of_devkit_context(name: str) -> None:
    body = text(name)
    assert "Bash" in tools(name)
    assert not tools(name) & {"Write", "Edit"} or name == "designer"
    assert READ_RULE in body
    commands = re.findall(r"`<context command> (\S+)", body)
    assert commands
    assert set(commands) <= {"find", "for", "validate", "tags", "check"}


@pytest.mark.req("AT-11")
def test_at11_the_profile_template_has_a_context_part() -> None:
    profile = (ROOT / "skills/team-run/references/PROFILE.md").read_text(encoding="utf-8")
    part = profile.split("## Context\n", 1)[1].split("\n## ", 1)[0]
    assert "Pack budget: 600 lines" in part
    assert "`python3 -m devkit_context for <paths of the task> --req <ID>`" in part
