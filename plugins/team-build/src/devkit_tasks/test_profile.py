from __future__ import annotations

import pytest

from devkit_tasks import profile
from devkit_tasks.tasks import TaskError

pytestmark = pytest.mark.req("SO-05")

TEXT = """## Lanes

| Lane | Builder agent | Gate command |
|---|---|---|
| `code` | developer | `make test` |

## Log command

```text
<command>
```
"""


def test_table_command_finds_the_row_by_its_first_cell() -> None:
    assert profile.table_command(TEXT, profile.LANE, "code") == "make test"


def test_a_missing_column_is_bad_input() -> None:
    with pytest.raises(TaskError, match="no column 'proof command'"):
        profile.table_command(TEXT.replace("## Lanes", "## Red lines"), profile.PROOF, "code")


def test_a_template_log_command_is_no_command() -> None:
    assert profile.log_command(TEXT) is None
    assert profile.log_command("## Log command\n\nnone\n") is None
