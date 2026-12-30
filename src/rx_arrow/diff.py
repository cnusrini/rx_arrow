# SPDX-License-Identifier: Apache-2.0
"""Comparable-subset changes and explicitly sourced RxNorm history."""

from pathlib import Path

from rx_arrow.engine import RxGraph
from rx_arrow.exceptions import BundleError
from rx_arrow.models import BundleDiff


def diff_bundles(old: str | Path, new: str | Path) -> BundleDiff:
    """Compare matching language/source/suppression scopes.

    ``removed`` means absent from the newer compiled subset. Only RXNCUI.RRF
    records confirm ``retired`` identifiers; missing history never silently
    turns a subset deletion into a retirement. Replacement chains resolve to
    concepts present in the new subset and retain their history source.
    """
    with RxGraph.load(old) as before, RxGraph.load(new) as after:
        if before.manifest["build_filters"] != after.manifest["build_filters"]:
            raise BundleError(
                "Cannot diff bundles with different language/source/suppression filters"
            )
        old_ids = {str(row[0]) for row in before._rows("SELECT DISTINCT rxcui FROM concepts")}
        new_ids = {str(row[0]) for row in after._rows("SELECT DISTINCT rxcui FROM concepts")}
        removed = old_ids - new_ids
        history_available = "RXNCUI.RRF" in after.manifest.get("history_files", [])
        notes = ["Removed identifiers are differences within the recorded build filters."]
        edges: dict[str, set[str]] = {}
        if history_available:
            for source, target in after._rows("SELECT source, target FROM history ORDER BY ALL"):
                edges.setdefault(source, set()).add(target)
        else:
            notes.append(
                "RXNCUI.RRF is unavailable: retirement and replacement status are unknown."
            )
        replacements: dict[str, list[str]] = {}
        for identifier in sorted(removed & edges.keys()):
            pending = list(edges[identifier])
            visited = {identifier}
            targets: set[str] = set()
            while pending:
                target = pending.pop()
                if not target or target in visited:
                    continue
                visited.add(target)
                if target in new_ids:
                    targets.add(target)
                else:
                    pending.extend(edges.get(target, ()))
            if targets:
                replacements[identifier] = sorted(targets)
        if history_available:
            notes.append(
                "RXNCUI history is cumulative for RXNORM, not a complete history of "
                "third-party sources. Replacements resolve only within the new subset."
            )
        return BundleDiff(
            added=sorted(new_ids - old_ids),
            removed=sorted(removed),
            retired=sorted(removed & edges.keys()),
            replacements=replacements,
            history_available=history_available,
            replacement_source="RXNCUI.RRF" if history_available else None,
            notes=notes,
        )
