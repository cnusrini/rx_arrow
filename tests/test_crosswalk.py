# SPDX-License-Identifier: Apache-2.0
import pytest

from rx_arrow import normalize_ndc
from rx_arrow.exceptions import InvalidNdcError


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1234-5678-90", "01234567890"),
        ("12345-678-90", "12345067890"),
        ("12345-6789-0", "12345678900"),
        ("12345-6789-01", "12345678901"),
        (" 01234567890 ", "01234567890"),
    ],
)
def test_normalization(value: str, expected: str) -> None:
    assert normalize_ndc(value) == expected


@pytest.mark.parametrize(
    "value",
    ["", "1234567890", "123456789012", "abcd-5678-90", "12345--90", "١٢٣٤٥٦٧٨٩٠١", "1-234-5678-90"],
)
def test_reject_ambiguous(value: str) -> None:
    with pytest.raises(InvalidNdcError):
        normalize_ndc(value)
