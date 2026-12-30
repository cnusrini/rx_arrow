# SPDX-License-Identifier: Apache-2.0
"""Chunked RRF compilation with disk-backed deduplication and atomic publication."""

from __future__ import annotations

import csv
import hashlib
import json
import warnings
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

SCHEMA_VERSION = "2"
RELATIONSHIP_FLAG_POLICY = "blank_uses_filtered_endpoints"
# Normal-form term types precede display/synonym atoms. ISPREF is unfilled in RxNorm.
TERM_TYPES = (
    "SBD",
    "SCD",
    "BPCK",
    "GPCK",
    "IN",
    "PIN",
    "MIN",
    "BN",
    "SBDC",
    "SCDC",
    "SBDF",
    "SCDF",
    "SBDFP",
    "SCDFP",
    "SBDG",
    "SCDG",
    "SCDGP",
    "DF",
    "DFG",
    "PSN",
    "SY",
    "TMSY",
)
CONCEPT_ORDER = (
    "(sab='RXNORM') DESC, CASE tty "
    + " ".join(f"WHEN '{tty}' THEN {rank}" for rank, tty in enumerate(TERM_TYPES))
    + " ELSE 1000 END, name, tty, sab"
)
SCHEMAS: dict[str, tuple[str, ...]] = {
    "concepts": ("rxcui", "name", "tty", "sab", "preferred"),
    "relationships": ("source", "target", "relation"),
    "attributes": ("rxcui", "name", "value", "sab"),
    "ndc_map": ("ndc11", "rxcui"),
    "orange_book": ("application", "product", "ingredient", "te_code", "rld"),
    "atc_map": ("rxcui", "code", "description"),
    "history": ("source", "target", "first_release", "last_release", "cardinality"),
}


def _rrf(path: Path, columns: int, hashes: dict[str, str]) -> Iterator[list[str]]:
    digest = hashlib.sha256()
    with path.open("rb") as stream:

        def decoded_lines() -> Iterator[str]:
            for line in stream:
                digest.update(line)
                yield line.decode("utf-8")

        for number, row in enumerate(
            csv.reader(decoded_lines(), delimiter="|", quoting=csv.QUOTE_NONE), 1
        ):
            if row and row[-1] == "":
                row.pop()
            if len(row) != columns:
                raise BundleError(
                    f"{path.name}:{number}: expected {columns} fields, got {len(row)}"
                )
            yield row
    hashes[path.name] = digest.hexdigest()


def _concepts(
    path: Path,
    suppress: Sequence[str],
    sources: Sequence[str] | None,
    hashes: dict[str, str],
) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 18, hashes):
        if row[1] == "ENG" and row[16] in suppress and (sources is None or row[11] in sources):
            yield row[0], row[14], row[12], row[11], row[6]


def _relationships(
    path: Path,
    suppress: Sequence[str],
    sources: Sequence[str] | None,
    hashes: dict[str, str],
) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 16, hashes):
        if (
            (row[14] == "" or row[14] in suppress)
            and row[0]
            and row[4]
            and row[7]
            and (sources is None or row[10] in sources)
        ):
            # RXNREL describes the relationship RXCUI2 has to RXCUI1.
            yield row[4], row[0], row[7]


def _attributes(
    path: Path,
    suppress: Sequence[str],
    sources: Sequence[str] | None,
    hashes: dict[str, str],
) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 13, hashes):
        if row[11] in suppress and (sources is None or row[9] in sources):
            yield row[0], row[8], row[10], row[9]


def _history(path: Path, hashes: dict[str, str]) -> Iterator[tuple[str, ...]]:
    for row in _rrf(path, 5, hashes):
        yield row[0], row[4], row[1], row[2], row[3]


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
    sources: Sequence[str] | None = ("RXNORM",),
    chunk_size: int = 50_000,
) -> Path:
    """Compile three standard RRF files into a new bundle directory.

    Raw rows are streamed in bounded chunks. DuckDB deduplicates on disk with a
    256 MB memory limit and spill storage. Existing destinations are never replaced.
    Only RXNORM-source rows are included by default. Pass sources=None explicitly
    to include other sources, subject to their terms. Never assume a compiled
    bundle is redistributable. RXNCUI.RRF is ingested when present. FDA/ATC adapters
    remain unimplemented. Schema-1 bundles must be rebuilt.
    """
    source, destination = Path(rxnorm_dir), Path(out)
    if destination.exists():
        raise BundleError(f"Destination already exists: {destination}")
    if chunk_size <= 0:
        raise BundleError("chunk_size must be positive")
    suppress = tuple(sorted(set(suppress)))
    if not suppress or not set(suppress) <= {"N", "Y", "O", "E"}:
        raise BundleError("suppress must contain valid NLM flags: N, Y, O, E")
    if sources is not None:
        sources = tuple(sorted({value.strip().upper() for value in sources}))
        if not sources or "" in sources:
            raise BundleError("sources must be nonempty; use None explicitly for all sources")
    if sources is None or any(value != "RXNORM" for value in sources):
        warnings.warn(
            "Non-RXNORM sources may carry third-party restrictions; review source terms "
            "before sharing this bundle",
            UserWarning,
            stacklevel=2,
        )
    if not rxnorm_release.strip():
        raise BundleError("rxnorm_release must be nonempty")
    for filename in ("RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF"):
        if not (source / filename).is_file():
            raise BundleError(f"Missing source file: {source / filename}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    provenance = {
        "schema_version": SCHEMA_VERSION,
        "rxnorm_release": rxnorm_release,
        "fda_release_date": fda_release_date,
        "build_timestamp": datetime.now(timezone.utc).isoformat(),
        "relationship_flag_policy": RELATIONSHIP_FLAG_POLICY,
    }
    metadata = {key.encode(): value.encode() for key, value in provenance.items()}
    filters = {
        "language": "ENG",
        "suppress": list(suppress),
        "sources": list(sources) if sources is not None else None,
    }
    metadata[b"build_filters"] = json.dumps(filters, sort_keys=True).encode()
    source_hashes: dict[str, str] = {}
    with TemporaryDirectory(prefix=".rx-arrow-", dir=destination.parent) as temporary:
        staging = Path(temporary)
        raw, result = staging / "raw", staging / "bundle"
        raw.mkdir()
        result.mkdir()
        _write_chunks(
            raw / "concepts.parquet",
            SCHEMAS["concepts"],
            _concepts(source / "RXNCONSO.RRF", suppress, sources, source_hashes),
            metadata,
            chunk_size,
        )
        _write_chunks(
            raw / "relationships.parquet",
            SCHEMAS["relationships"],
            _relationships(source / "RXNREL.RRF", suppress, sources, source_hashes),
            metadata,
            chunk_size,
        )
        _write_chunks(
            raw / "attributes.parquet",
            SCHEMAS["attributes"],
            _attributes(source / "RXNSAT.RRF", suppress, sources, source_hashes),
            metadata,
            chunk_size,
        )
        history_path = source / "RXNCUI.RRF"
        history_files = [history_path.name] if history_path.is_file() else []
        _write_chunks(
            raw / "history.parquet",
            SCHEMAS["history"],
            _history(history_path, source_hashes) if history_files else iter(()),
            metadata,
            chunk_size,
        )
        metadata[b"source_hashes"] = json.dumps(source_hashes, sort_keys=True).encode()
        with duckdb.connect(str(staging / "compile.duckdb")) as connection:
            connection.execute("SET memory_limit='256MB'")
            connection.execute("SET threads=1")
            connection.execute("SET preserve_insertion_order=false")
            for name in ("concepts", "relationships", "attributes", "history"):
                scope = ""
                if name == "relationships":
                    scope = (
                        " WHERE EXISTS (SELECT 1 FROM concepts c WHERE c.rxcui=r.source)"
                        " AND EXISTS (SELECT 1 FROM concepts c WHERE c.rxcui=r.target)"
                    )
                connection.execute(
                    f'CREATE TABLE "{name}" AS SELECT DISTINCT r.* FROM read_parquet(?) r{scope}',
                    [str(raw / f"{name}.parquet")],
                )
            connection.execute("CREATE TABLE ndc_map (ndc11 VARCHAR, rxcui VARCHAR)")
            cursor = connection.execute(
                "SELECT a.value, a.rxcui FROM attributes a WHERE a.name='NDC' "
                "AND a.sab='RXNORM' AND EXISTS (SELECT 1 FROM concepts c "
                "WHERE c.rxcui=a.rxcui) ORDER BY a.rxcui, a.value"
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
            for name in ("concepts", "relationships", "attributes", "ndc_map", "history"):
                ordering = "rxcui, " + CONCEPT_ORDER if name == "concepts" else "ALL"
                relation = connection.sql(f'SELECT * FROM "{name}" ORDER BY {ordering}')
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
            "build_filters": filters,
            "source_hashes": source_hashes,
            "history_files": history_files,
            "capabilities": ["rxnorm", "rxnorm_ndc_attributes"]
            + (["rxnorm_history"] if history_files else []),
            "redistribution": "Check source terms before sharing any compiled bundle",
        }
        (result / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        # Same-filesystem rename exposes only a completed bundle.
        result.rename(destination)
    return destination
