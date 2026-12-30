# SPDX-License-Identifier: Apache-2.0
"""Conservative identifier normalization without guessing missing segments."""

from rx_arrow.exceptions import InvalidNdcError


def normalize_ndc(value: str) -> str:
    """Return an 11-digit billing NDC.

    Accept 4-4-2, 5-3-2, 5-4-1, 5-4-2, or unhyphenated NDC-11.
    Bare NDC-10 and Excel-truncated identifiers are ambiguous and rejected.
    GTIN/UPC requires distinct validation and is not treated as an NDC.
    """
    value = value.strip()
    parts = value.split("-")
    if len(parts) == 1:
        if len(value) == 11 and value.isascii() and value.isdigit():
            return value
    elif tuple(map(len, parts)) in {(4, 4, 2), (5, 3, 2), (5, 4, 1), (5, 4, 2)}:
        if all(part.isascii() and part.isdigit() for part in parts):
            return "".join(part.zfill(width) for part, width in zip(parts, (5, 4, 2), strict=True))
    raise InvalidNdcError(f"Invalid or ambiguous NDC: {value!r}; supply explicit segments")
