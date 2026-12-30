# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

from typer.testing import CliRunner

from rx_arrow.cli import app
from tests.conftest import SAMPLE

runner = CliRunner()


def test_cli_commands(tmp_path: Path, bundle: Path) -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    commands = [
        ["info", str(bundle)],
        ["lookup", "200", "--bundle", str(bundle)],
        ["lookup", "1234-5678-90", "--ndc", "--bundle", str(bundle)],
        ["diff", str(bundle), str(bundle)],
        ["bench", str(bundle), "--iterations", "2"],
        [
            "build",
            "--rxnorm-dir",
            str(SAMPLE),
            "--out",
            str(tmp_path / "new"),
            "--rxnorm-release",
            "demo",
        ],
    ]
    for command in commands:
        result = runner.invoke(app, command)
        assert result.exit_code == 0, (command, result.output, result.exception)
    result = runner.invoke(app, ["lookup", "missing", "--bundle", str(bundle)])
    assert result.exit_code == 1 and "Error:" in result.output
    result = runner.invoke(app, ["fetch-fda"])
    assert result.exit_code == 2 and "not implemented" in result.output
    result = runner.invoke(app, ["bench", str(bundle), "--iterations", "0"])
    assert result.exit_code == 2
