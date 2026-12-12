import pytest
from total_cli.cli import main


def test_help_names_what_the_command_does(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "Sum the prices of one order" in capsys.readouterr().out


def test_the_command_prints_the_sum(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["1.10", "2.20"]) == 0
    assert capsys.readouterr().out == "3.30\n"
