# SPDX-License-Identifier: Apache-2.0
"""Streaming parser for the FDA NDC Directory product text file.

FDA's downloadable product.txt file is UTF-8, tab-delimited text. Its raw
strength headers are ACTIVE_NUMERATOR_STRENGTH and ACTIVE_INGRED_UNIT; FDA's
data-element definitions describe these fields as StrengthNumber and
StrengthUnit. Both documented names are accepted.

NdcProduct is the typed row contract shared with the package-parser task.
Every source value remains text, including identifiers and marketing dates.
Empty cells remain empty strings, and multi-value fields remain in their
original semicolon-delimited form. No RxCUI or active status is inferred.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict, cast

from rx_arrow.exceptions import BundleError


class NdcProductFileError(BundleError):
    """The FDA NDC product file has an invalid header or row structure."""


@dataclass(frozen=True, slots=True)
class NdcProduct:
    """One FDA product-file row, with identifiers and dates preserved as text.

    Empty source cells are represented by empty strings. Fields containing
    multiple values (for example, SubstanceName) retain FDA's original
    semicolon-separated representation. The record deliberately has no
    rxcui or active field because product rows establish neither.
    """

    product_id: str
    product_ndc: str
    product_type_name: str
    proprietary_name: str
    proprietary_name_suffix: str
    non_proprietary_name: str
    dosage_form_name: str
    route_name: str
    start_marketing_date: str
    end_marketing_date: str
    marketing_category_name: str
    application_number: str
    labeler_name: str
    substance_name: str
    strength_number: str
    strength_unit: str
    pharm_classes: str
    dea_schedule: str
    ndc_exclude_flag: str
    listing_record_certified_through: str


class _NdcProductValues(TypedDict):
    product_id: str
    product_ndc: str
    product_type_name: str
    proprietary_name: str
    proprietary_name_suffix: str
    non_proprietary_name: str
    dosage_form_name: str
    route_name: str
    start_marketing_date: str
    end_marketing_date: str
    marketing_category_name: str
    application_number: str
    labeler_name: str
    substance_name: str
    strength_number: str
    strength_unit: str
    pharm_classes: str
    dea_schedule: str
    ndc_exclude_flag: str
    listing_record_certified_through: str


# Raw headers from FDA's downloadable product.txt, in published file order.
# The definitions page uses StrengthNumber and StrengthUnit for the two
# ACTIVE_* columns; those names are accepted as aliases below.
_PRODUCT_FIELDS: tuple[tuple[str, str], ...] = (
    ("ProductID", "product_id"),
    ("ProductNDC", "product_ndc"),
    ("ProductTypeName", "product_type_name"),
    ("ProprietaryName", "proprietary_name"),
    ("ProprietaryNameSuffix", "proprietary_name_suffix"),
    ("NonProprietaryName", "non_proprietary_name"),
    ("DosageFormName", "dosage_form_name"),
    ("RouteName", "route_name"),
    ("StartMarketingDate", "start_marketing_date"),
    ("EndMarketingDate", "end_marketing_date"),
    ("MarketingCategoryName", "marketing_category_name"),
    ("ApplicationNumber", "application_number"),
    ("LabelerName", "labeler_name"),
    ("SubstanceName", "substance_name"),
    ("ACTIVE_NUMERATOR_STRENGTH", "strength_number"),
    ("ACTIVE_INGRED_UNIT", "strength_unit"),
    ("Pharm_Classes", "pharm_classes"),
    ("DEASchedule", "dea_schedule"),
    ("NDC_Exclude_Flag", "ndc_exclude_flag"),
    ("Listing_Record_Certified_Through", "listing_record_certified_through"),
)

_HEADER_ALIASES = {
    "strengthnumber": "strength_number",
    "strengthunit": "strength_unit",
}


def _normalise_header(value: str) -> str:
    """Return a comparison key without changing values read from a row."""

    return value.strip().casefold().replace("_", "")


def iter_ndc_products(
    path: str | Path,
    *,
    encoding: str = "utf-8-sig",
) -> Iterator[NdcProduct]:
    """Yield FDA product rows one at a time from a tab-delimited text file.

    The parser reads incrementally with csv.reader; it does not materialize
    the file. UTF-8 is the source encoding used by FDA's openFDA NDC ingestion
    pipeline. The default also accepts an optional UTF-8 BOM. Unknown named
    columns are ignored for forward compatibility, while all 20 product
    columns are required even when a column's values may be blank.

    Args:
        path: Path to the FDA product text file.
        encoding: Text encoding. Defaults to UTF-8 with optional BOM support.

    Yields:
        Immutable NdcProduct records in source order. Duplicate rows are
        preserved; dates, identifiers, and status flags are not interpreted.

    Raises:
        NdcProductFileError: If the header is missing or invalid, a row has
            an unexpected field count, or the file cannot be decoded.
    """

    source = Path(path)
    try:
        with source.open("r", encoding=encoding, newline="") as handle:
            reader = csv.reader(handle, delimiter="\t", strict=True)
            try:
                headers = next(reader)
            except StopIteration as exc:
                raise NdcProductFileError(
                    f"{source}: row 1: product file is empty; expected a header row"
                ) from exc
            except csv.Error as exc:
                raise NdcProductFileError(
                    f"{source}: row {reader.line_num or 1}: malformed header: {exc}"
                ) from exc

            positions: dict[str, int] = {}
            seen_headers: set[str] = set()
            for index, header in enumerate(headers):
                key = _normalise_header(header)
                if not key:
                    raise NdcProductFileError(
                        f"{source}: row 1: header column {index + 1} is empty"
                    )
                if key in seen_headers:
                    raise NdcProductFileError(
                        f"{source}: row 1: duplicate header {header!r}"
                    )
                seen_headers.add(key)

                field = _HEADER_ALIASES.get(key)
                if field is None:
                    field = next(
                        (
                            field_name
                            for column, field_name in _PRODUCT_FIELDS
                            if _normalise_header(column) == key
                        ),
                        None,
                    )
                if field is not None:
                    if field in positions:
                        raise NdcProductFileError(
                            f"{source}: row 1: multiple headers map to {field!r}"
                        )
                    positions[field] = index

            missing = [
                column for column, field in _PRODUCT_FIELDS if field not in positions
            ]
            if missing:
                raise NdcProductFileError(
                    f"{source}: row 1: missing required header(s): {', '.join(missing)}"
                )

            selected_positions = tuple(
                (field, positions[field]) for _, field in _PRODUCT_FIELDS
            )

            while True:
                try:
                    values = next(reader)
                except StopIteration:
                    break
                except csv.Error as exc:
                    raise NdcProductFileError(
                        f"{source}: row {reader.line_num}: malformed tab-delimited data: {exc}"
                    ) from exc

                row_number = reader.line_num
                if not values:
                    continue
                if len(values) != len(headers):
                    raise NdcProductFileError(
                        f"{source}: row {row_number}: expected {len(headers)} fields, "
                        f"found {len(values)}"
                    )
                row = {field: values[index] for field, index in selected_positions}
                yield NdcProduct(**cast(_NdcProductValues, row))
    except UnicodeError as exc:
        raise NdcProductFileError(
            f"{source}: unable to decode product file as {encoding}: {exc}"
        ) from exc
