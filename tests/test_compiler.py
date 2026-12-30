# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from rx_arrow import RxGraph, compile_bundle
from rx_arrow.compiler import SCHEMA_VERSION, SCHEMAS
from rx_arrow.exceptions import BundleError
from tests.conftest import SAMPLE


def test_bundle_tables_and_metadata(bundle: Path) -> None:
    for name in SCHEMAS:
        schema = pq.read_schema(bundle / f"{name}.parquet")
        assert tuple(schema.names) == SCHEMAS[name]
        assert schema.metadata[b"rxnorm_release"] == b"synthetic-demo"
        assert schema.metadata[b"schema_version"] == SCHEMA_VERSION.encode()
    assert pq.read_table(bundle / "concepts.parquet").num_rows == 10
    assert pq.read_table(bundle / "ndc_map.parquet").to_pylist() == [
        {"ndc11": "01234567890", "rxcui": "200"}
    ]


def test_invalid_build_inputs(tmp_path: Path, bundle: Path) -> None:
    with pytest.raises(BundleError, match="already exists"):
        compile_bundle(SAMPLE, bundle, rxnorm_release="test")
    with pytest.raises(BundleError, match="positive"):
        compile_bundle(SAMPLE, tmp_path / "bad", rxnorm_release="test", chunk_size=0)
    with pytest.raises(BundleError, match="Missing"):
        compile_bundle(tmp_path, tmp_path / "bad", rxnorm_release="test")


def test_malformed_input_is_not_published(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    (source / "RXNCONSO.RRF").write_text("malformed|record|\n")
    with pytest.raises(BundleError, match="expected 18"):
        compile_bundle(source, tmp_path / "out", rxnorm_release="bad")
    assert not (tmp_path / "out").exists()
    assert not list(tmp_path.glob(".rx-arrow-*"))


def test_rrf_literal_quotes_are_not_csv_escapes(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    conso = source / "RXNCONSO.RRF"
    conso.write_text(conso.read_text().replace("Example ingredient|", '"Example ingredient"|'))
    out = compile_bundle(source, tmp_path / "out", rxnorm_release="quoted")
    with RxGraph.load(out) as graph:
        assert graph.lookup("100").name == '"Example ingredient"'


def test_suppression_empty_and_invalid_ndc(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    sat = source / "RXNSAT.RRF"
    sat.write_text(sat.read_text().replace("01234567890", "ambiguous"))
    out = compile_bundle(source, tmp_path / "all", rxnorm_release="all", suppress=("N", "Y"))
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["invalid_ndc_attributes"] == 1
    with RxGraph.load(out) as graph:
        assert graph.lookup("901").name == "Suppressed concept"
    for name in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF", "RXNCUI.RRF"):
        (source / name).write_text("")
    empty = compile_bundle(source, tmp_path / "empty", rxnorm_release="empty")
    with RxGraph.load(empty) as graph:
        assert graph._rows("SELECT count(*) FROM concepts") == [(0,)]


def test_source_filter_and_authoritative_ndcs(tmp_path: Path) -> None:
    with pytest.warns(UserWarning, match="third-party"):
        out = compile_bundle(SAMPLE, tmp_path / "all", rxnorm_release="all", sources=None)
    with RxGraph.load(out) as graph:
        assert graph.lookup("950").name == "Third-party only concept"
        assert graph.lookup("300").tty == "SBD"
        assert graph.ndc_to_concept("1234-5678-90").rxcui == "200"
        assert graph.rxcui_to_ndcs("300", active_only=False) == []
        assert graph._rows("SELECT count(*) FROM attributes WHERE sab='TESTSRC'")[0][0] == 2
    only = compile_bundle(SAMPLE, tmp_path / "only", rxnorm_release="only")
    with RxGraph.load(only) as graph:
        assert graph._rows("SELECT count(*) FROM concepts WHERE sab != 'RXNORM'") == [(0,)]
        assert [x.rxcui for x in graph.get_ingredients("200")] == ["100"]


def test_source_hashes_and_filters_are_embedded(bundle: Path) -> None:
    manifest = json.loads((bundle / "manifest.json").read_text())
    assert manifest["build_filters"] == {
        "language": "ENG",
        "sources": ["RXNORM"],
        "suppress": ["N"],
    }
    for filename in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF", "RXNCUI.RRF"):
        assert (
            manifest["source_hashes"][filename]
            == hashlib.sha256((SAMPLE / filename).read_bytes()).hexdigest()
        )
    for name in SCHEMAS:
        metadata = pq.read_schema(bundle / f"{name}.parquet").metadata
        assert json.loads(metadata[b"build_filters"]) == manifest["build_filters"]
        assert json.loads(metadata[b"source_hashes"]) == manifest["source_hashes"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"suppress": ()},
        {"suppress": ("?",)},
        {"sources": ()},
        {"sources": ("",)},
        {"rxnorm_release": ""},
    ],
)
def test_invalid_build_configuration(tmp_path: Path, kwargs: dict[str, object]) -> None:
    with pytest.raises(BundleError):
        compile_bundle(SAMPLE, tmp_path / "invalid", **{"rxnorm_release": "test", **kwargs})


def test_blank_relationship_flags_use_eligible_concept_endpoints(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    row = [""] * 16
    for index, value in {
        0: "100",
        2: "CUI",
        3: "RO",
        4: "901",
        6: "CUI",
        7: "has_ingredient",
        10: "RXNORM",
    }.items():
        row[index] = value
    path = source / "RXNREL.RRF"
    path.write_text(path.read_text() + "|".join(row) + "|\n")
    normal = compile_bundle(source, tmp_path / "normal", rxnorm_release="normal")
    with RxGraph.load(normal) as graph:
        assert graph._rows("SELECT count(*) FROM relationships") == [(8,)]
        assert graph._rows("SELECT count(*) FROM relationships WHERE source='901'") == [(0,)]
        assert [x.rxcui for x in graph.get_ingredients("600")] == ["100", "800"]
    suppressed = compile_bundle(
        source, tmp_path / "suppressed", rxnorm_release="test", suppress=("Y",)
    )
    with RxGraph.load(suppressed) as graph:
        assert graph.lookup("901").rxcui == "901"
        assert graph._rows("SELECT count(*) FROM relationships") == [(0,)]
