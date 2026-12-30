# SPDX-License-Identifier: Apache-2.0
"""Local DuckDB queries over compressed Parquet bundles."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import TracebackType
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from rx_arrow.compiler import CONCEPT_ORDER, RELATIONSHIP_FLAG_POLICY, SCHEMA_VERSION, SCHEMAS
from rx_arrow.crosswalk import normalize_ndc
from rx_arrow.exceptions import BundleError, ConceptNotFoundError, UnsupportedCapabilityError
from rx_arrow.models import NdcPackage, RxConcept


class RxGraph:
    """A local graph connection. Use one instance per thread and close after use."""

    def __init__(self, path: Path, manifest: dict[str, Any]) -> None:
        self.path = path
        self.manifest = manifest
        self._connection = duckdb.connect()
        self._closed = False
        try:
            for name in SCHEMAS:
                self._connection.from_parquet(str(path / f"{name}.parquet")).create_view(name)
        except Exception:
            self.close()
            raise

    @classmethod
    def load(cls, path: str | Path) -> RxGraph:
        """Validate a complete bundle and register lazy Parquet views."""
        root = Path(path)
        try:
            manifest = json.loads((root / "manifest.json").read_text())
            if not isinstance(manifest, dict) or manifest.get("schema_version") != SCHEMA_VERSION:
                raise BundleError("Unsupported bundle schema; rebuild with the current compiler")
            if manifest.get("relationship_flag_policy") != RELATIONSHIP_FLAG_POLICY:
                raise BundleError("Unknown relationship flag policy; rebuild the bundle")
            filters = manifest.get("build_filters")
            hashes = manifest.get("source_hashes")
            if not isinstance(filters, dict) or not isinstance(hashes, dict):
                raise BundleError("Missing build filters or source hashes; rebuild the bundle")
            flags, sources = filters.get("suppress"), filters.get("sources")
            if (
                set(filters) != {"language", "suppress", "sources"}
                or filters["language"] != "ENG"
                or not isinstance(flags, list)
                or not flags
                or any(flag not in ("N", "Y", "O", "E") for flag in flags)
            ):
                raise BundleError("Invalid build filters")
            if sources is not None and (
                not isinstance(sources, list)
                or not sources
                or any(not isinstance(value, str) or not value.strip() for value in sources)
            ):
                raise BundleError("Invalid source filters")
            history_files = manifest.get("history_files")
            if not isinstance(history_files, list) or any(
                name != "RXNCUI.RRF" for name in history_files
            ):
                raise BundleError("Invalid history-file provenance")
            required_files = {"RXNCONSO.RRF", "RXNREL.RRF", "RXNSAT.RRF", *history_files}
            if not required_files <= hashes.keys() or any(
                not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None
                for value in hashes.values()
            ):
                raise BundleError("Invalid source hashes")
            for name, columns in SCHEMAS.items():
                schema = pq.read_schema(root / f"{name}.parquet")
                if tuple(schema.names) != columns:
                    raise BundleError(f"Invalid table columns: {name}")
                if any(not field.type.equals(pa.string()) for field in schema):
                    raise BundleError(f"Invalid table types: {name}")
                metadata = schema.metadata or {}
                for key in (
                    "schema_version",
                    "rxnorm_release",
                    "fda_release_date",
                    "build_timestamp",
                    "relationship_flag_policy",
                ):
                    if not isinstance(manifest.get(key), str) or not manifest[key].strip():
                        raise BundleError(f"Missing or invalid provenance field: {key}")
                    if metadata.get(key.encode()) != str(manifest.get(key)).encode():
                        raise BundleError(f"Inconsistent provenance in {name}: {key}")
                for key, value in (("build_filters", filters), ("source_hashes", hashes)):
                    if metadata.get(key.encode()) != json.dumps(value, sort_keys=True).encode():
                        raise BundleError(f"Inconsistent provenance in {name}: {key}")
        except (OSError, ValueError) as error:
            raise BundleError(f"Cannot load bundle {root}: {error}") from error
        return cls(root, manifest)

    def _rows(self, sql: str, params: list[Any] | None = None) -> list[tuple[Any, ...]]:
        if self._closed:
            raise BundleError("Graph is closed")
        return self._connection.execute(sql, params or []).fetchall()

    def lookup(self, identifier: str) -> RxConcept:
        """Look up an RxCUI or exact case-insensitive name (including synonyms)."""
        matches = self._rows(
            "SELECT DISTINCT rxcui FROM concepts WHERE rxcui=? OR lower(trim(name))=? "
            "ORDER BY rxcui",
            [identifier.strip(), identifier.strip().lower()],
        )
        if not matches:
            raise ConceptNotFoundError(identifier)
        if len(matches) > 1:
            raise BundleError(f"Ambiguous concept name: {identifier!r}; use an RxCUI")
        rxcui = str(matches[0][0])
        rows = self._rows(
            f"SELECT name, tty FROM concepts WHERE rxcui=? ORDER BY {CONCEPT_ORDER}",
            [rxcui],
        )
        return RxConcept(
            rxcui=rxcui,
            name=rows[0][0],
            tty=rows[0][1],
            synonyms=sorted({r[0] for r in rows if r[0] != rows[0][0]}),
        )

    def get_ingredients(self, rxcui: str, *, max_depth: int = 12) -> list[RxConcept]:
        """Follow ingredient/component/pack edges with a bounded recursive traversal."""
        self.lookup(rxcui)
        if not 1 <= max_depth <= 64:
            raise ValueError("max_depth must be between 1 and 64")
        rows = self._rows(
            "WITH RECURSIVE walk(id, depth) AS (SELECT ?::VARCHAR, 0 UNION "
            "SELECT r.target, w.depth+1 FROM walk w JOIN relationships r ON r.source=w.id "
            "WHERE w.depth < ? AND r.relation IN "
            "('has_ingredient','has_precise_ingredient','consists_of','contains',"
            "'tradename_of','form_of','has_part','has_ingredients')) "
            "SELECT DISTINCT c.rxcui FROM walk JOIN concepts c ON c.rxcui=walk.id "
            "WHERE c.tty IN ('IN','PIN') ORDER BY c.rxcui",
            [rxcui, max_depth],
        )
        return [self.lookup(str(row[0])) for row in rows]

    def get_clinical_drugs(self, ingredient_rxcui: str) -> list[RxConcept]:
        """Resolve drugs reaching an ingredient; optional dose-form filtering is pending."""
        self.lookup(ingredient_rxcui)
        rows = self._rows(
            "WITH RECURSIVE walk(id, depth) AS (SELECT ?::VARCHAR, 0 UNION "
            "SELECT r.source, w.depth+1 FROM walk w JOIN relationships r ON r.target=w.id "
            "WHERE w.depth < 12 AND r.relation IN "
            "('has_ingredient','has_precise_ingredient','consists_of','contains',"
            "'tradename_of','form_of','has_part','has_ingredients')) "
            "SELECT DISTINCT c.rxcui FROM walk JOIN concepts c ON c.rxcui=walk.id "
            "WHERE c.tty IN ('SCD','SBD') ORDER BY c.rxcui",
            [ingredient_rxcui],
        )
        return [self.lookup(str(row[0])) for row in rows]

    def get_brand_generic_equivalents(self, rxcui: str) -> list[RxConcept]:
        """Return directly linked brand/generic concepts; this is not an FDA TE rating."""
        self.lookup(rxcui)
        rows = self._rows(
            "SELECT DISTINCT CASE WHEN source=? THEN target ELSE source END AS id "
            "FROM relationships WHERE (source=? OR target=?) "
            "AND relation IN ('tradename_of','has_tradename') ORDER BY id",
            [rxcui, rxcui, rxcui],
        )
        return [self.lookup(str(row[0])) for row in rows]

    def ndc_to_concept(self, ndc_code: str) -> RxConcept:
        """Resolve an unambiguous NDC association from RxNorm attributes."""
        code = normalize_ndc(ndc_code)
        rows = self._rows("SELECT DISTINCT rxcui FROM ndc_map WHERE ndc11=?", [code])
        if not rows:
            raise ConceptNotFoundError(code)
        if len(rows) > 1:
            raise BundleError(f"NDC {code} maps to multiple concepts")
        return self.lookup(str(rows[0][0]))

    def rxcui_to_ndcs(self, rxcui: str, *, active_only: bool = True) -> list[NdcPackage]:
        """Return normalized RxNorm NDC associations.

        RxNorm NDC attributes do not establish FDA marketing status. Pass
        active_only=False to include these associations with active=None. The
        default raises UnsupportedCapabilityError until FDA status is supported.
        """
        self.lookup(rxcui)
        if active_only:
            raise UnsupportedCapabilityError(
                "FDA marketing status is unavailable; pass active_only=False "
                "to include RxNorm associations with unknown status"
            )
        return [
            NdcPackage(ndc11=str(row[0]), rxcui=rxcui)
            for row in self._rows(
                "SELECT ndc11 FROM ndc_map WHERE rxcui=? ORDER BY ndc11",
                [rxcui],
            )
        ]

    def close(self) -> None:
        """Release backend resources; safe to call more than once."""
        if not self._closed:
            self._connection.close()
            self._closed = True

    def __enter__(self) -> RxGraph:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()
