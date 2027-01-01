# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

from rx_arrow.exceptions import BundleError
from rx_arrow.orange_book import read_orange_book_products

FIXTURE = Path(__file__).parent.parent / "data" / "sample" / "orange_book_sample.txt"


def test_reads_full_synthetic_products_layout() -> None:
    products = list(read_orange_book_products(FIXTURE))

    assert len(products) == 5
    assert products[0]["Appl_Type"] == "ANDA"
    assert products[0]["Appl_No"] == "000123"
    assert products[0]["Product_No"] == "001"
    assert products[0]["TE_Code"] == "AB1"
    assert products[0]["RLD"] == "No"
    assert products[0]["RS"] == "No"
    assert products[0]["DF;Route"] == "TABLET;ORAL"
    assert products[1]["TE_Code"] == "AB2"
    assert products[1]["TE_Code"] != products[0]["TE_Code"]


def test_preserves_multi_ingredient_blank_te_and_discontinued_rows() -> None:
    products = list(read_orange_book_products(FIXTURE))

    assert products[2]["Ingredient"] == "ALPHA DRUG;BETA DRUG"
    assert products[2]["TE_Code"] == ""
    assert products[3]["TE_Code"] == "BX"
    assert products[4]["Type"] == "DISCN"
    assert products[4]["Product_No"] == "005"


def test_header_order_does_not_change_field_mapping(tmp_path: Path) -> None:
    source = tmp_path / "products.txt"
    source.write_text(
        "Product_No~Appl_No~Appl_Type~Ingredient~DF;Route~Strength~TE_Code~RLD~RS~Type\n"
        "009~000777~NDA~SAMPLE~CAPSULE;ORAL~10 mg~AB~Yes~Yes~DISCN\n",
        encoding="utf-8",
    )

    product = next(read_orange_book_products(source))

    assert product["Appl_No"] == "000777"
    assert product["Product_No"] == "009"
    assert product["TE_Code"] == "AB"
    assert product["Type"] == "DISCN"


def test_missing_required_header_column_has_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "products.txt"
    source.write_text(
        "Appl_Type~Appl_No~Product_No~Ingredient~TE_Code~RLD~RS~Type\n",
        encoding="utf-8",
    )

    with pytest.raises(BundleError, match=r"missing required.*DF;Route.*Strength"):
        list(read_orange_book_products(source))


def test_malformed_row_has_line_number(tmp_path: Path) -> None:
    source = tmp_path / "products.txt"
    source.write_text(
        "Appl_Type~Appl_No~Product_No~Ingredient~DF;Route~Strength~TE_Code~RLD~RS~Type\n"
        "ANDA~000001~001~SAMPLE~TABLET;ORAL~10 mg~AB~No~No\n",
        encoding="utf-8",
    )

    with pytest.raises(BundleError, match=r":2: expected 10 fields, got 9"):
        list(read_orange_book_products(source))


def test_empty_source_has_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "empty.txt"
    source.write_text("", encoding="utf-8")

    with pytest.raises(BundleError, match="header is missing"):
        list(read_orange_book_products(source))


def test_missing_source_has_clear_error(tmp_path: Path) -> None:
    with pytest.raises(BundleError, match="Cannot open Orange Book source"):
        list(read_orange_book_products(tmp_path / "missing.txt"))


def test_duplicate_header_has_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.txt"
    source.write_text(
        "Appl_Type~Appl_Type~Appl_No~Product_No~Ingredient~DF;Route~Strength~"
        "TE_Code~RLD~RS~Type\\n",
        encoding="utf-8",
    )

    with pytest.raises(BundleError, match="duplicate Orange Book header"):
        list(read_orange_book_products(source))


def test_blank_lines_are_ignored(tmp_path: Path) -> None:
    source = tmp_path / "products.txt"
    source.write_text(
        "Appl_Type~Appl_No~Product_No~Ingredient~DF;Route~Strength~TE_Code~RLD~RS~Type\\n"
        "\\n"
        "   \\n"
        "ANDA~000001~001~SAMPLE~TABLET;ORAL~10 mg~AB~No~No~RX\\n",
        encoding="utf-8",
    )

    assert len(list(read_orange_book_products(source))) == 1
