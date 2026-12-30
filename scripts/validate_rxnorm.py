# SPDX-License-Identifier: Apache-2.0
"""Validate local RxNorm inputs against independent raw-file expectations, offline."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from collections.abc import Iterator
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from rx_arrow import RxGraph, compile_bundle, diff_bundles
from rx_arrow.compiler import SCHEMAS
from rx_arrow.exceptions import BundleError, UnsupportedCapabilityError


def _rows(path: Path, fields: int) -> Iterator[list[str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream, delimiter="|", quoting=csv.QUOTE_NONE):
            if row and row[-1] == "":
                row.pop()
            if len(row) != fields:
                raise ValueError(f"Unexpected source layout in {path.name}")
            yield row


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rxnorm-dir", type=Path, required=True)
    parser.add_argument("--release", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source-url", default="not supplied")
    parser.add_argument(
        "--dataset-kind", choices=("prescribable", "full", "custom"), default="custom"
    )
    parser.add_argument("--sample-size", type=int, default=20)
    parser.add_argument("--bench-iterations", type=int, default=0)
    args = parser.parse_args()
    if args.sample_size < 1 or args.bench_iterations < 0:
        parser.error("sample size must be positive and benchmark iterations nonnegative")
    print("Compiling the supplied real-data snapshot with RXNORM-only scope", flush=True)
    begin = perf_counter()
    bundle = compile_bundle(args.rxnorm_dir, args.out, rxnorm_release=args.release)
    compile_seconds = perf_counter() - begin
    print("Deriving independent expectations from raw source rows", flush=True)
    ids: set[str] = set()
    multiple: set[str] = set()
    displays: set[str] = set()
    names: dict[str, set[str]] = {}
    lipitor: dict[str, set[str]] = {}
    unfilled = 0
    for row in _rows(args.rxnorm_dir / "RXNCONSO.RRF", 18):
        if row[1] != "ENG" or row[11] != "RXNORM" or row[16] != "N":
            continue
        cui, tty, name = row[0], row[12], row[14]
        ids.add(cui)
        unfilled += row[6] == ""
        if tty == "MIN":
            multiple.add(cui)
        if tty == "PSN":
            displays.add(cui)
        if tty == "SBD":
            if len(names) < args.sample_size or cui in names:
                names.setdefault(cui, set()).add(name)
            if "lipitor" in name.lower():
                lipitor.setdefault(cui, set()).add(name)
    ndcs: dict[str, set[str]] = {}
    for row in _rows(args.rxnorm_dir / "RXNSAT.RRF", 13):
        if row[8] != "NDC" or row[9] != "RXNORM" or row[11] != "N" or row[0] not in ids:
            continue
        code = row[10]
        if len(code) == 11 and code.isascii() and code.isdigit():
            if len(ndcs) < args.sample_size or code in ndcs or code == "00069315083":
                ndcs.setdefault(code, set()).add(row[0])
    parts: dict[str, set[str]] = {}
    for row in _rows(args.rxnorm_dir / "RXNREL.RRF", 16):
        if row[7] == "has_part" and row[10] == "RXNORM" and row[14] in {"", "N"}:
            if row[4] in multiple:
                parts.setdefault(row[4], set()).add(row[0])
    print("Checking canonical SBD names, normalized NDCs and MIN ingredients", flush=True)
    begin = perf_counter()
    graph = RxGraph.load(bundle)
    load_ms = (perf_counter() - begin) * 1000
    with graph:
        actual_ids = {row[0] for row in graph._rows("SELECT DISTINCT rxcui FROM concepts")}
        if actual_ids != ids:
            raise RuntimeError("Compiled concept identifiers differ from the filtered raw source")
        sbd_checks = 0
        for cui, expected in {**names, **lipitor}.items():
            concept = graph.lookup(cui)
            if concept.tty != "SBD" or concept.name not in expected:
                raise RuntimeError(f"Incorrect canonical SBD result: {cui}")
            sbd_checks += 1
        if not names or not displays.intersection(names):
            raise RuntimeError("Source did not exercise an SBD/PSN name collision")
        ndc_checks = 0
        for code, expected_ids in ndcs.items():
            if len(expected_ids) != 1:
                try:
                    graph.ndc_to_concept(code)
                except BundleError:
                    continue
                raise RuntimeError(f"Ambiguous source NDC was silently resolved: {code}")
            concept = graph.ndc_to_concept(code)
            if concept.rxcui not in expected_ids:
                raise RuntimeError(f"Incorrect NDC mapping: {code}")
            packages = graph.rxcui_to_ndcs(concept.rxcui, active_only=False)
            if code not in {item.ndc11 for item in packages}:
                raise RuntimeError(f"Missing reverse NDC association: {code}")
            ndc_checks += 1
        try:
            graph.rxcui_to_ndcs(next(iter(ids)))
        except UnsupportedCapabilityError:
            pass
        else:
            raise RuntimeError("Active-only NDC status silently accepted without FDA data")
        # Select MINs whose direct parts are normal IN concepts, avoiding an
        # independent oracle that would need to replicate precise-form traversal.
        normal_ingredients = set()
        for row in _rows(args.rxnorm_dir / "RXNCONSO.RRF", 18):
            if row[1] == "ENG" and row[11] == "RXNORM" and row[16] == "N" and row[12] == "IN":
                normal_ingredients.add(row[0])
        min_checks = 0
        for cui in sorted(parts):
            expected_parts = parts[cui]
            if not expected_parts or not expected_parts <= normal_ingredients:
                continue
            actual = {item.rxcui for item in graph.get_ingredients(cui)}
            if actual != expected_parts:
                raise RuntimeError(f"Incorrect MIN ingredients: {cui}")
            min_checks += 1
            if min_checks == args.sample_size:
                break
        if not ndc_checks or not min_checks:
            raise RuntimeError("Source did not exercise NDC and MIN validation cases")
        counts = {name: graph._rows(f'SELECT count(*) FROM "{name}"')[0][0] for name in SCHEMAS}
        manifest = graph.manifest
    for filename, expected_hash in manifest["source_hashes"].items():
        if _sha256(args.rxnorm_dir / filename) != expected_hash:
            raise RuntimeError(f"Recorded source fingerprint does not match: {filename}")
    difference = diff_bundles(bundle, bundle)
    if difference.added or difference.removed or difference.retired or difference.replacements:
        raise RuntimeError("An identical bundle produced a nonempty diff")
    report = {
        "release": args.release,
        "source_url": args.source_url,
        "scope": f"RXNORM-only {args.dataset_kind} snapshot; sampled validation",
        "dataset_kind": args.dataset_kind,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "dependencies": {
            name: version(name) for name in ("pyarrow", "duckdb", "pydantic", "typer", "rich")
        },
        "schema_version": manifest["schema_version"],
        "filters": manifest["build_filters"],
        "source_hashes": manifest["source_hashes"],
        "table_rows": counts,
        "compile_seconds": compile_seconds,
        "load_ms_uncontrolled_cache": load_ms,
        "bundle_bytes": sum(path.stat().st_size for path in bundle.iterdir()),
        "unfilled_ispref_atoms": unfilled,
        "sbd_checks": sbd_checks,
        "sbd_with_psn_checks": len(displays.intersection(names)),
        "lipitor_checks": len(lipitor),
        "ndc_checks": ndc_checks,
        "min_checks": min_checks,
        "history_available": difference.history_available,
        "limits": [
            "No full licensed release, FDA/ATC adapter or real retirement-history validation",
            "Sampled correctness checks do not establish complete clinical validity",
            "Filesystem cache is uncontrolled; compilation and load are single observations",
            "Peak RSS is not measured",
        ],
    }
    if args.bench_iterations:
        print("Measuring seeded varied public-API queries", flush=True)
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "from rx_arrow.cli import app; app()",
                "bench",
                str(bundle),
                "--iterations",
                str(args.bench_iterations),
                "--seed",
                "0",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        report["public_api_sample"] = json.loads(result.stdout)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
