# SPDX-License-Identifier: Apache-2.0
"""Build only synthetic offline fixtures."""

from pathlib import Path

import pytest

from rx_arrow import compile_bundle

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample"


@pytest.fixture(scope="session")
def bundle(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return compile_bundle(
        SAMPLE,
        tmp_path_factory.mktemp("compiled") / "bundle",
        rxnorm_release="synthetic-demo",
        chunk_size=2,
    )
