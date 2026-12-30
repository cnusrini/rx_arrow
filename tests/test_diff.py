# SPDX-License-Identifier: Apache-2.0
import shutil
from pathlib import Path

import pytest

from rx_arrow import compile_bundle, diff_bundles
from rx_arrow.exceptions import BundleError
from tests.conftest import SAMPLE


def _new_source(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    path = source / "RXNCONSO.RRF"
    lines = [line for line in path.read_text().splitlines() if not line.startswith("500|")]
    new = [""] * 18
    for index, value in {
        0: "1000",
        1: "ENG",
        11: "RXNORM",
        12: "DF",
        13: "1000",
        14: "New form",
        16: "N",
    }.items():
        new[index] = value
    path.write_text("\n".join(lines + ["|".join(new) + "|"]) + "\n")
    return source


def test_diff_confirms_retirement_and_chained_split_replacements(
    tmp_path: Path, bundle: Path
) -> None:
    source = _new_source(tmp_path)
    (source / "RXNCUI.RRF").write_text(
        "500|FIRST|PREVIOUS|2|9999|\n"
        "500|FIRST|PREVIOUS|2|200|\n"
        "9999|FIRST|PREVIOUS|2|500|\n"
        "9999|FIRST|PREVIOUS|2|1000|\n"
    )
    new = compile_bundle(source, tmp_path / "new", rxnorm_release="new")
    result = diff_bundles(bundle, new)
    assert result.added == ["1000"] and result.removed == ["500"]
    assert result.retired == ["500"]
    assert result.replacements == {"500": ["1000", "200"]}
    assert result.history_available and result.replacement_source == "RXNCUI.RRF"
    assert diff_bundles(bundle, bundle).retired == []


def test_diff_without_history_reports_removal_not_retirement(tmp_path: Path, bundle: Path) -> None:
    source = _new_source(tmp_path)
    (source / "RXNCUI.RRF").unlink()
    new = compile_bundle(source, tmp_path / "new", rxnorm_release="new")
    result = diff_bundles(bundle, new)
    assert result.removed == ["500"] and result.retired == []
    assert result.replacements == {} and not result.history_available
    assert any("unknown" in note for note in result.notes)


def test_history_self_maps_are_not_replacements(tmp_path: Path, bundle: Path) -> None:
    source = _new_source(tmp_path)
    (source / "RXNCUI.RRF").write_text("500|FIRST|PREVIOUS|1|500|\n")
    new = compile_bundle(source, tmp_path / "new", rxnorm_release="new")
    result = diff_bundles(bundle, new)
    assert result.retired == ["500"] and result.replacements == {}


@pytest.mark.parametrize("options", [{"suppress": ("Y", "N")}, {"sources": None}])
def test_diff_refuses_incompatible_build_filters(
    tmp_path: Path,
    bundle: Path,
    options: dict[str, object],
) -> None:
    if options.get("sources", "not-specified") is None:
        with pytest.warns(UserWarning):
            new = compile_bundle(SAMPLE, tmp_path / "new", rxnorm_release="same", **options)
    else:
        new = compile_bundle(SAMPLE, tmp_path / "new", rxnorm_release="same", **options)
    with pytest.raises(BundleError, match="different.*filters"):
        diff_bundles(bundle, new)
