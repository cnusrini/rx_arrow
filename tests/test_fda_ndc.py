# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

from rx_arrow.fda_ndc import NdcProduct, NdcProductFileError, iter_ndc_products

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "ndc_product_sample.txt"


def test_iter_full_product_layout_preserves_text_and_leading_zeroes() -> None:
    products = list(iter_ndc_products(SAMPLE))

    assert len(products) == 2
    first = products[0]
    assert isinstance(first, NdcProduct)
    assert first.product_id == (
        "00012-0345_12345678-1234-1234-1234-123456789012"
    )
    assert first.product_ndc == "00012-0345"
    assert first.labeler_name == "EXAMPLE LABS LLC"
    assert first.proprietary_name == "EXAMPLE XR"
    assert first.start_marketing_date == "20240115"
    assert first.end_marketing_date == ""
    assert first.application_number == "ANDA123456"
    assert first.substance_name == "EXAMPLE INGREDIENT"
    assert first.strength_number == "10"
    assert first.strength_unit == "mg"
    assert not hasattr(first, "rxcui")
    assert not hasattr(first, "active")


def test_blank_optional_cells_remain_empty_strings() -> None:
    product = list(iter_ndc_products(SAMPLE))[1]

    assert product.proprietary_name_suffix == ""
    assert product.end_marketing_date == ""
    assert product.application_number == ""
    assert product.strength_number == ""
    assert product.strength_unit == ""
    assert product.dea_schedule == ""
    assert product.ndc_exclude_flag == ""


def test_unknown_named_columns_are_ignored(tmp_path: Path) -> None:
    source = tmp_path / "with-extra-column.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    lines = [line + "\tnew-value" for line in lines]
    lines[0] = lines[0] + "\tFUTUREFDAFIELD"
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")

    products = list(iter_ndc_products(source))

    assert len(products) == 2
    assert products[0].product_ndc == "00012-0345"


def test_duplicate_records_are_preserved(tmp_path: Path) -> None:
    source = tmp_path / "duplicates.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    source.write_text("\n".join([lines[0], lines[1], lines[1]]) + "\n", encoding="utf-8")

    products = list(iter_ndc_products(source))

    assert products[0] == products[1]
    assert len(products) == 2


def test_header_matching_is_case_and_underscore_insensitive(tmp_path: Path) -> None:
    source = tmp_path / "bom.txt"
    content = SAMPLE.read_text(encoding="utf-8")
    source.write_text("\ufeff" + content.lower(), encoding="utf-8")

    products = list(iter_ndc_products(source))

    assert products[0].product_ndc == "00012-0345"


def test_display_names_for_strength_fields_are_accepted(tmp_path: Path) -> None:
    source = tmp_path / "display-strength-names.txt"
    content = SAMPLE.read_text(encoding="utf-8")
    content = content.replace(
        "ACTIVE_NUMERATOR_STRENGTH", "STRENGTHNUMBER"
    ).replace("ACTIVE_INGRED_UNIT", "STRENGTHUNIT")
    source.write_text(content, encoding="utf-8")

    products = list(iter_ndc_products(source))

    assert products[0].strength_number == "10"
    assert products[0].strength_unit == "mg"


def test_missing_required_header_has_filename_and_header_row(tmp_path: Path) -> None:
    source = tmp_path / "missing-header.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    headers = lines[0].split("\t")
    headers.remove("ENDMARKETINGDATE")
    source.write_text("\t".join(headers) + "\n", encoding="utf-8")

    with pytest.raises(
        NdcProductFileError,
        match=r"missing-header\.txt: row 1: missing required header.*EndMarketingDate",
    ):
        next(iter_ndc_products(source))


def test_short_row_has_filename_and_row_number(tmp_path: Path) -> None:
    source = tmp_path / "short-row.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    source.write_text(
        "\n".join([lines[0], lines[1].rsplit("\t", 1)[0]]) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(
        NdcProductFileError,
        match=r"short-row\.txt: row 2: expected 20 fields, found 19",
    ):
        list(iter_ndc_products(source))


def test_extra_unheaded_field_is_malformed(tmp_path: Path) -> None:
    source = tmp_path / "extra-field.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    lines[1] += "\tunheaded"
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(
        NdcProductFileError,
        match=r"extra-field\.txt: row 2: expected 20 fields, found 21",
    ):
        list(iter_ndc_products(source))


def test_iteration_is_lazy_and_does_not_read_later_bad_rows(tmp_path: Path) -> None:
    source = tmp_path / "streaming.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    source.write_text(
        "\n".join([lines[0], lines[1], "bad\trow"]) + "\n",
        encoding="utf-8",
    )

    iterator = iter_ndc_products(source)

    assert next(iterator).product_ndc == "00012-0345"
    with pytest.raises(NdcProductFileError, match=r"streaming\.txt: row 3"):
        next(iterator)


def test_empty_file_reports_filename_and_row(tmp_path: Path) -> None:
    source = tmp_path / "empty.txt"
    source.write_text("", encoding="utf-8")

    with pytest.raises(
        NdcProductFileError,
        match=r"empty\.txt: row 1: product file is empty",
    ):
        next(iter_ndc_products(source))


def test_duplicate_headers_are_rejected(tmp_path: Path) -> None:
    source = tmp_path / "duplicate-header.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    headers = lines[0].split("\t")
    headers[-1] = "productid"
    source.write_text("\t".join(headers) + "\n", encoding="utf-8")

    with pytest.raises(
        NdcProductFileError,
        match=r"duplicate-header\.txt: row 1: duplicate header",
    ):
        next(iter_ndc_products(source))


def test_empty_header_column_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "empty-header.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace("PRODUCTID", "", 1)
    source.write_text(lines[0] + "\n", encoding="utf-8")

    with pytest.raises(
        NdcProductFileError,
        match=r"empty-header\.txt: row 1: header column 1 is empty",
    ):
        next(iter_ndc_products(source))


@pytest.mark.parametrize(
    "column",
    ["PROPRIETARYNAMESUFFIX", "ENDMARKETINGDATE", "APPLICATIONNUMBER"],
)
def test_nullable_product_columns_are_required_headers(
    tmp_path: Path, column: str
) -> None:
    source = tmp_path / "missing-nullable-header.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    headers = lines[0].split("\t")
    index = headers.index(column)
    row = lines[1].split("\t")
    headers.pop(index)
    row.pop(index)
    source.write_text(
        "\t".join(headers) + "\n" + "\t".join(row) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(
        NdcProductFileError,
        match=r"missing-nullable-header\.txt: row 1: missing required header",
    ):
        list(iter_ndc_products(source))


def test_invalid_quoted_row_has_filename_and_line_number(tmp_path: Path) -> None:
    source = tmp_path / "invalid-quote.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    source.write_text(
        "\n".join([lines[0], '"unterminated']) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(
        NdcProductFileError,
        match=r"invalid-quote\.txt: row 2: malformed tab-delimited data",
    ):
        list(iter_ndc_products(source))


def test_invalid_utf8_reports_source_encoding(tmp_path: Path) -> None:
    source = tmp_path / "not-utf8.txt"
    source.write_bytes(b"\xff\xfe\xfd")

    with pytest.raises(
        NdcProductFileError,
        match=r"not-utf8\.txt: unable to decode product file as utf-8-sig",
    ):
        list(iter_ndc_products(source))


def test_blank_physical_lines_are_skipped(tmp_path: Path) -> None:
    source = tmp_path / "blank-line.txt"
    lines = SAMPLE.read_text(encoding="utf-8").splitlines()
    source.write_text(
        "\n".join([lines[0], "", lines[1]]) + "\n",
        encoding="utf-8",
    )

    products = list(iter_ndc_products(source))

    assert len(products) == 1
    assert products[0].product_ndc == "00012-0345"
