# SPDX-License-Identifier: Apache-2.0
import shutil
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from rx_arrow import RxGraph
from rx_arrow.exceptions import BundleError, ConceptNotFoundError, UnsupportedCapabilityError


def test_lookup_and_traversal(bundle: Path) -> None:
    with RxGraph.load(bundle) as graph:
        assert graph.lookup("  EXAMPLE SYNONYM ").rxcui == "100"
        assert graph.lookup("100").synonyms == ["Example synonym"]
        assert [x.rxcui for x in graph.get_ingredients("400")] == ["100"]
        assert [x.rxcui for x in graph.get_ingredients("100")] == ["100"]
        assert [x.rxcui for x in graph.get_clinical_drugs("100")] == ["200", "300", "650"]
        assert [x.rxcui for x in graph.get_brand_generic_equivalents("200")] == ["300"]
        assert [x.rxcui for x in graph.get_brand_generic_equivalents("300")] == ["200"]
        assert graph.ndc_to_concept("1234-5678-90").rxcui == "200"
        with pytest.raises(UnsupportedCapabilityError, match="active_only=False"):
            graph.rxcui_to_ndcs("200")
        packages = graph.rxcui_to_ndcs("200", active_only=False)
        assert packages[0].ndc11 == "01234567890" and packages[0].active is None
        with pytest.raises(ConceptNotFoundError):
            graph.lookup("' OR 1=1 --")
        with pytest.raises(ConceptNotFoundError):
            graph.ndc_to_concept("00000-0000-00")
        with pytest.raises(ValueError):
            graph.get_ingredients("100", max_depth=0)
    graph.close()
    with pytest.raises(BundleError, match="closed"):
        graph.lookup("100")


def test_missing_corrupt_and_schema_errors(tmp_path: Path, bundle: Path) -> None:
    with pytest.raises(BundleError, match="Cannot load"):
        RxGraph.load(tmp_path)
    root = tmp_path / "copy"
    shutil.copytree(bundle, root)
    manifest = root / "manifest.json"
    original = manifest.read_text()
    for content in ("{bad json", "[]", '{"schema_version":"999"}', '{"schema_version":"1"}'):
        manifest.write_text(content)
        with pytest.raises(BundleError):
            RxGraph.load(root)
    manifest.write_text(original)
    table_path = root / "concepts.parquet"
    table = pq.read_table(table_path)
    pq.write_table(table.replace_schema_metadata({}), table_path)
    with pytest.raises(BundleError, match="provenance"):
        RxGraph.load(root)
    pq.write_table(pa.table({"wrong": ["column"]}), table_path)
    with pytest.raises(BundleError, match="columns"):
        RxGraph.load(root)


def test_ambiguity_and_cycles(tmp_path: Path, bundle: Path) -> None:
    root = tmp_path / "copy"
    shutil.copytree(bundle, root)
    table = pq.read_table(root / "concepts.parquet")
    extra = pa.Table.from_pylist(
        [
            {
                "rxcui": "999",
                "name": "Example ingredient",
                "tty": "IN",
                "sab": "RXNORM",
                "preferred": "Y",
            }
        ],
        schema=table.schema,
    )
    pq.write_table(pa.concat_tables([table, extra]), root / "concepts.parquet")
    ndcs = pq.read_table(root / "ndc_map.parquet")
    extra_ndc = pa.Table.from_pylist([{"ndc11": "01234567890", "rxcui": "300"}], schema=ndcs.schema)
    pq.write_table(pa.concat_tables([ndcs, extra_ndc]), root / "ndc_map.parquet")
    relations = pq.read_table(root / "relationships.parquet")
    cycle = pa.Table.from_pylist(
        [{"source": "100", "target": "400", "relation": "contains"}], schema=relations.schema
    )
    pq.write_table(pa.concat_tables([relations, cycle]), root / "relationships.parquet")
    with RxGraph.load(root) as graph:
        with pytest.raises(BundleError, match="Ambiguous"):
            graph.lookup("Example ingredient")
        with pytest.raises(BundleError, match="multiple"):
            graph.ndc_to_concept("1234-5678-90")
        assert [x.rxcui for x in graph.get_ingredients("400", max_depth=5)] == ["100"]


def test_normal_form_beats_display_name_with_unfilled_ispref(bundle: Path) -> None:
    with RxGraph.load(bundle) as graph:
        for identifier in ("300", "A branded display name"):
            concept = graph.lookup(identifier)
            assert concept.tty == "SBD"
            assert concept.name == "ExampleBrand 10 mg oral tablet"
            assert "A branded display name" in concept.synonyms


def test_combination_ingredients_and_reverse_traversal(bundle: Path) -> None:
    with RxGraph.load(bundle) as graph:
        assert [item.rxcui for item in graph.get_ingredients("600")] == ["100", "800"]
        assert [item.rxcui for item in graph.get_ingredients("650")] == ["100", "800"]
        assert [item.rxcui for item in graph.get_clinical_drugs("800")] == ["650"]


def test_schema_types_and_filter_provenance_are_validated(tmp_path: Path, bundle: Path) -> None:
    root = tmp_path / "copy"
    shutil.copytree(bundle, root)
    path = root / "concepts.parquet"
    table = pq.read_table(path)
    converted = table.set_column(0, "rxcui", pa.array([int(x.as_py()) for x in table[0]]))
    pq.write_table(converted, path)
    with pytest.raises(BundleError, match="types"):
        RxGraph.load(root)
    pq.write_table(table, path)
    metadata = dict(table.schema.metadata)
    metadata[b"build_filters"] = b"{}"
    pq.write_table(table.replace_schema_metadata(metadata), path)
    with pytest.raises(BundleError, match="build_filters"):
        RxGraph.load(root)


def test_missing_manifest_filter_evidence_is_rejected(tmp_path: Path, bundle: Path) -> None:
    import json

    root = tmp_path / "copy"
    shutil.copytree(bundle, root)
    path = root / "manifest.json"
    manifest = json.loads(path.read_text())
    del manifest["build_filters"]
    path.write_text(json.dumps(manifest))
    with pytest.raises(BundleError, match="filters or source hashes"):
        RxGraph.load(root)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("build_filters", {}, "build filters"),
        (
            "build_filters",
            {"language": "ENG", "suppress": ["?"], "sources": ["RXNORM"]},
            "build filters",
        ),
        ("build_filters", {"language": "ENG", "suppress": ["N"], "sources": []}, "source filters"),
        ("source_hashes", {}, "source hashes"),
        ("rxnorm_release", "", "provenance field"),
        (
            "source_hashes",
            {"RXNCONSO.RRF": "not a hash", "RXNREL.RRF": "bad", "RXNSAT.RRF": "bad"},
            "source hashes",
        ),
        ("history_files", ["unsupported.RRF"], "history-file"),
        ("relationship_flag_policy", "unknown", "relationship flag policy"),
    ],
)
def test_invalid_manifest_evidence_is_rejected(
    tmp_path: Path,
    bundle: Path,
    field: str,
    value: object,
    message: str,
) -> None:
    import json

    root = tmp_path / "copy"
    shutil.copytree(bundle, root)
    path = root / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest[field] = value
    path.write_text(json.dumps(manifest))
    with pytest.raises(BundleError, match=message):
        RxGraph.load(root)
