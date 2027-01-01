# SPDX-License-Identifier: Apache-2.0
"""Reader for the FDA Orange Book tilde-delimited products.txt file."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from pathlib import Path
from typing import TypedDict

from rx_arrow.exceptions import BundleError

ORANGE_BOOK_PRODUCT_FIELDS = (
    "Appl_Type",
    "Appl_No",
    "Product_No",
    "Ingredient",
    "DF;Route",
    "Strength",
    "TE_Code",
    "RLD",
    "RS",
    "Type",
)


OrangeBookProduct = TypedDict(
    "OrangeBookProduct",
    {
        "Appl_Type": str,
        "Appl_No": str,
        "Product_No": str,
        "Ingredient": str,
        "DF;Route": str,
        "Strength": str,
        "TE_Code": str,
        "RLD": str,
        "RS": str,
        "Type": str,
    },
)


def read_orange_book_products(path: str | Path) -> Iterator[OrangeBookProduct]:
    """Yield product rows from a tilde-delimited FDA products.txt file.

    Columns are resolved by header name, not position. Identifiers and TE codes
    are kept as text (including leading zeroes, suffixes and blank TE codes).
    Multi-ingredient values and discontinued product rows are preserved verbatim
    apart from surrounding whitespace. No RxNorm matching is attempted here.
    """
    source = Path(path)
    try:
        stream = source.open("r", encoding="utf-8-sig", newline="")
    except OSError as exc:
        raise BundleError(f"Cannot open Orange Book source {source}: {exc}") from exc

    with stream:
        reader = csv.reader(stream, delimiter="~", strict=True)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise BundleError(f"{source}: Orange Book source is empty; header is missing") from exc
        except csv.Error as exc:
            raise BundleError(f"{source}: invalid Orange Book header: {exc}") from exc

        names = [name.strip() for name in header]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise BundleError(
                f"{source}: duplicate Orange Book header column(s): {', '.join(duplicates)}"
            )
        missing = [name for name in ORANGE_BOOK_PRODUCT_FIELDS if name not in names]
        if missing:
            raise BundleError(
                f"{source}: missing required Orange Book column(s): {', '.join(missing)}"
            )

        positions = {name: names.index(name) for name in ORANGE_BOOK_PRODUCT_FIELDS}
        for line_number, row in enumerate(reader, start=2):
            if not row or all(not value.strip() for value in row):
                continue
            if len(row) != len(names):
                raise BundleError(
                    f"{source}:{line_number}: expected {len(names)} fields, got {len(row)}"
                )
            values = {name: row[index].strip() for name, index in positions.items()}
            yield {
                "Appl_Type": values["Appl_Type"],
                "Appl_No": values["Appl_No"],
                "Product_No": values["Product_No"],
                "Ingredient": values["Ingredient"],
                "DF;Route": values["DF;Route"],
                "Strength": values["Strength"],
                "TE_Code": values["TE_Code"],
                "RLD": values["RLD"],
                "RS": values["RS"],
                "Type": values["Type"],
            }
