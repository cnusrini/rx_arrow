# SPDX-License-Identifier: Apache-2.0
"""Chunked RRF compilation with disk-backed deduplication and atomic publication."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterator, Sequence
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from rx_arrow.crosswalk import normalize_ndc
from rx_arrow.exceptions import BundleError, InvalidNdcError

SCHEMA_VERSION = "1"
SCHEMAS: dict[str, tuple[str, ...]] = {
    "concepts": ("rxcui", "name", "tty", "sab", "preferred"),
    "relationships": ("source", "target", "relation"),
    "attributes": ("rxcui", "name", "value", "sab"),
    "ndc_map": ("ndc11", "rxcui"),
    "orange_book": ("application", "product", "ingredient", "te_code", "rld"),
    "atc_map": ("rxcui", "code", "description"),
}


def _rrf(path: Path, columns: int) -> Iterator[list[str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        for number, row in enumerate(csv.reader(stream, delimiter="|", quoting=csv.QUOTE_NONE), 1):
            if row and row[-1] == "":
                row.pop()
            if len(row) != columns:
                raise BundleError(
                    f"{path.name}:{number}: expected {columns} fields, got {len(row)}"
                )
            yield row


def _concepts(path: Path, suppress: Sequence[str]) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 18):
        if row[1] == "ENG" and row[16] in suppress:
            yield row[0], row[14], row[12], row[11], row[6]


def _relationships(path: Path, suppress: Sequence[str]) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 16):
        if row[14] in suppress and row[0] and row[4] and row[7]:
            # RXNREL describes the relationship RXCUI2 has to RXCUI1.
            yield row[4], row[0], row[7]


def _attributes(path: Path, suppress: Sequence[str]) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 13):
        if row[11] in suppress:
            yield row[0], row[8], row[10], row[9]


def _write_chunks(
    path: Path,
    names: tuple[str, ...],
    rows: Iterator[tuple[str, ...]],
    metadata: dict[bytes, bytes],
    chunk_size: int,
) -> None:
    schema = pa.schema([(name, pa.string()) for name in names], metadata=metadata)
    with pq.ParquetWriter(path, schema, compression="zstd", use_dictionary=True) as writer:
        chunk: list[tuple[str, ...]] = []
        for row in rows:
            chunk.append(row)
            if len(chunk) == chunk_size:
                writer.write_table(
                    pa.Table.from_pylist([dict(zip(names, r, strict=True)) for r in chunk], schema)
                )
                chunk.clear()
        if chunk:
            writer.write_table(
                pa.Table.from_pylist([dict(zip(names, r, strict=True)) for r in chunk], schema)
            )


def compile_bundle(
    rxnorm_dir: str | Path,
    out: str | Path,
    *,
    rxnorm_release: str,
    fda_release_date: str = "unavailable",
    suppress: Sequence[str] = ("N",),
    chunk_size: int = 50_000,
) -> Path:
    """Compile three standard RRF files into a new bundle directory.

    Raw rows are streamed in bounded chunks. DuckDB deduplicates on disk with a
    256 MB memory limit and spill storage. Existing destinations are never replaced.
    v0.1 implements RxNorm and NDC attributes; FDA and ATC tables are explicit empty
    schema placeholders, not evidence of complete cross-standard ingestion.
    """
    source, destination = Path(rxnorm_dir), Path(out)
    if destination.exists():
        raise BundleError(f"Destination already exists: {destination}")
    if chunk_size <= 0:
        raise BundleError("chunk_size must be positive")
    for filename in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF"):
        if not (source / filename).is_file():
            raise BundleError(f"Missing source file: {source / filename}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    provenance = {
        "schema_version": SCHEMA_VERSION,
        "rxnorm_release": rxnorm_release,
        "fda_release_date": fda_release_date,
        "build_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    metadata = {key.encode(): value.encode() for key, value in provenance.items()}
    with TemporaryDirectory(prefix=".rx-arrow-", dir=destination.parent) as temporary:
        staging = Path(temporary)
        raw, result = staging / "raw", staging / "bundle"
        raw.mkdir()
        result.mkdir()
        _write_chunks(
            raw / "concepts.parquet",
            SCHEMAS["concepts"],
            _concepts(source / "RXNCONSO.RRF", suppress),
            metadata,
            chunk_size,
        )
        _write_chunks(
            raw / "relationships.parquet",
            SCHEMAS["relationships"],
            _relationships(source / "RXNREL.RRF", suppress),
            metadata,
            chunk_size,
        )
        _write_chunks(
            raw / "attributes.parquet",
            SCHEMAS["attributes"],
            _attributes(source / "RXNSAT.RRF", suppress),
            metadata,
            chunk_size,
        )
        with duckdb.connect(str(staging / "compile.duckdb")) as connection:
            connection.execute("SET memory_limit='256MB'")
            connection.execute("SET threads=1")
            connection.execute("SET preserve_insertion_order=false")
            for name in ("concepts", "relationships", "attributes"):
                connection.execute(
                    f'CREATE TABLE "{name}" AS SELECT DISTINCT * FROM read_parquet(?)',
                    [str(raw / f"{name}.parquet")],
                )
            connection.execute("CREATE TABLE ndc_map (ndc11 VARCHAR, rxcui VARCHAR)")
            cursor = connection.execute(
                "SELECT value, rxcui FROM attributes WHERE name='NDC' ORDER BY rxcui, value"
            )
            # Finish the streaming select before executing further statements.
            invalid_ndcs = 0
            with (raw / "ndcs.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(SCHEMAS["ndc_map"])
                while batch := cursor.fetchmany(chunk_size):
                    for value, rxcui in batch:
                        try:
                            writer.writerow((normalize_ndc(value), rxcui))
                        except InvalidNdcError:
                            invalid_ndcs += 1
            connection.execute(
                "INSERT INTO ndc_map SELECT DISTINCT * FROM read_csv(?, header=true, "
                "columns={'ndc11': 'VARCHAR', 'rxcui': 'VARCHAR'})",
                [str(raw / "ndcs.csv")],
            )
            for name in ("concepts", "relationships", "attributes", "ndc_map"):
                relation = connection.sql(f'SELECT * FROM "{name}" ORDER BY ALL')
                reader_method = (
                    getattr(relation, "to_arrow_reader", None) or relation.fetch_arrow_reader
                )
                reader = reader_method(chunk_size)
                schema = reader.schema.with_metadata(metadata)
                with pq.ParquetWriter(
                    result / f"{name}.parquet", schema, compression="zstd", use_dictionary=True
                ) as writer:
                    for batch in reader:
                        writer.write_batch(batch.replace_schema_metadata(metadata))
        for name in ("orange_book", "atc_map"):
            _write_chunks(result / f"{name}.parquet", SCHEMAS[name], iter(()), metadata, chunk_size)
        manifest: dict[str, Any] = {
            **provenance,
            "tables": list(SCHEMAS),
            "invalid_ndc_attributes": invalid_ndcs,
            "capabilities": ["rxnorm", "rxnorm_ndc_attributes"],
        }
        (result / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        # Same-filesystem rename exposes only a completed bundle.
        result.rename(destination)
    return destination
