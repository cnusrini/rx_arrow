# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest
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


def test_build_source_selection_and_conflicting_options(tmp_path: Path) -> None:
    options = ["build", "--rxnorm-dir", str(SAMPLE), "--rxnorm-release", "test"]
    result = runner.invoke(
        app, options + ["--out", str(tmp_path / "conflict"), "--source", "RXNORM", "--all-sources"]
    )
    assert result.exit_code == 1 and "not both" in result.output
    with pytest.warns(UserWarning, match="third-party"):
        result = runner.invoke(app, options + ["--out", str(tmp_path / "all"), "--all-sources"])
    assert result.exit_code == 0
    result = runner.invoke(app, options + ["--out", str(tmp_path / "core"), "--source", "RXNORM"])
    assert result.exit_code == 0


def test_benchmark_varies_identifiers_and_reports_both_workloads(bundle: Path) -> None:
    result = runner.invoke(app, ["bench", str(bundle), "--iterations", "17", "--seed", "42"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["seed"] == 42 and data["unique_queries"] == data["concepts"]
    assert data["unique_queries"] > 1
    assert set(data["measurements"]) == {"lookup", "ingredients"}
    for measurement in data["measurements"].values():
        assert measurement["p99_ms"] >= measurement["p50_ms"] >= 0
        assert measurement["queries_per_second"] > 0


def test_benchmark_rejects_an_empty_bundle(tmp_path: Path) -> None:
    from rx_arrow import compile_bundle

    source = tmp_path / "source"
    source.mkdir()
    for name in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF"):
        (source / name).write_text("")
    bundle = compile_bundle(source, tmp_path / "empty", rxnorm_release="empty")
    result = runner.invoke(app, ["bench", str(bundle)])
    assert result.exit_code == 1 and "empty bundle" in result.output
