# SPDX-License-Identifier: Apache-2.0
"""Identifier-level bundle comparisons."""

from pathlib import Path

from rx_arrow.engine import RxGraph
from rx_arrow.models import BundleDiff


def diff_bundles(old: str | Path, new: str | Path) -> BundleDiff:
    """Return added/retired identifiers and explicit replaced_by edges in the new release.

    Full RXNCUICHANGES/RXNCUI remapping ingestion is a future capability; absence
    from the configured language/suppression subset is not proof of global retirement.
    """
    with RxGraph.load(old) as before, RxGraph.load(new) as after:
        old_ids = {str(row[0]) for row in before._rows("SELECT DISTINCT rxcui FROM concepts")}
        new_ids = {str(row[0]) for row in after._rows("SELECT DISTINCT rxcui FROM concepts")}
        replacements: dict[str, list[str]] = {}
        for source, target in after._rows(
            "SELECT source, target FROM relationships WHERE relation='replaced_by' ORDER BY ALL"
        ):
            replacements.setdefault(source, []).append(target)
        return BundleDiff(
            added=sorted(new_ids - old_ids),
            retired=sorted(old_ids - new_ids),
            replacements=replacements,
        )
