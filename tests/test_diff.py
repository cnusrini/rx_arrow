# SPDX-License-Identifier: Apache-2.0
import shutil
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from rx_arrow import diff_bundles


def test_diff_changes_and_replacements(tmp_path: Path, bundle: Path) -> None:
    root = tmp_path / "new"
    shutil.copytree(bundle, root)
    table = pq.read_table(root / "concepts.parquet")
    table = table.filter(pc.not_equal(table["rxcui"], "500"))
    extra = pa.Table.from_pylist(
        [{"rxcui": "600", "name": "New concept", "tty": "DF", "sab": "RXNORM", "preferred": "Y"}],
        schema=table.schema,
    )
    pq.write_table(pa.concat_tables([table, extra]), root / "concepts.parquet")
    rels = pq.read_table(root / "relationships.parquet")
    edge = pa.Table.from_pylist(
        [{"source": "500", "target": "600", "relation": "replaced_by"}], schema=rels.schema
    )
    pq.write_table(pa.concat_tables([rels, edge]), root / "relationships.parquet")
    result = diff_bundles(bundle, root)
    assert result.added == ["600"] and result.retired == ["500"]
    assert result.replacements == {"500": ["600"]}
    assert diff_bundles(bundle, bundle).added == []
