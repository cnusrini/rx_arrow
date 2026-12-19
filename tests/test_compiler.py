# SPDX-License-Identifier: Apache-2.0
import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from rx_arrow import RxGraph, compile_bundle
from rx_arrow.compiler import SCHEMAS
from rx_arrow.exceptions import BundleError
from tests.conftest import SAMPLE


def test_bundle_tables_and_metadata(bundle: Path) -> None:
    for name in SCHEMAS:
        schema = pq.read_schema(bundle / f"{name}.parquet")
        assert tuple(schema.names) == SCHEMAS[name]
        assert schema.metadata[b"rxnorm_release"] == b"synthetic-demo"
        assert schema.metadata[b"schema_version"] == b"1"
    assert pq.read_table(bundle / "concepts.parquet").num_rows == 6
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
    sat.write_text(sat.read_text().replace("1234-5678-90", "ambiguous"))
    out = compile_bundle(source, tmp_path / "all", rxnorm_release="all", suppress=("N", "Y"))
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["invalid_ndc_attributes"] == 1
    with RxGraph.load(out) as graph:
        assert graph.lookup("901").name == "Suppressed concept"
    for name in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF"):
        (source / name).write_text("")
    empty = compile_bundle(source, tmp_path / "empty", rxnorm_release="empty")
    with RxGraph.load(empty) as graph:
        assert graph._rows("SELECT count(*) FROM concepts") == [(0,)]
