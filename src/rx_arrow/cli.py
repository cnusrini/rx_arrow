# SPDX-License-Identifier: Apache-2.0
"""Command line operations. All v0.1 commands work offline."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from math import ceil
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from rx_arrow.compiler import SCHEMAS, compile_bundle
from rx_arrow.diff import diff_bundles
from rx_arrow.engine import RxGraph
from rx_arrow.exceptions import RxArrowError

app = typer.Typer(no_args_is_help=True, help="Offline drug terminology graph tools.")
console = Console()


@contextmanager
def _errors() -> Iterator[None]:
    try:
        yield
    except (RxArrowError, OSError, ValueError) as error:
        console.print(f"Error: {error}", markup=False)
        raise typer.Exit(1) from error


@app.command()
def build(
    rxnorm_dir: Annotated[Path, typer.Option(exists=True, file_okay=False)],
    out: Annotated[Path, typer.Option()],
    rxnorm_release: Annotated[str, typer.Option(help="Source release identifier, e.g. 2026-12")],
    sources: Annotated[
        list[str] | None,
        typer.Option(
            "--source", help="SAB to include; repeat for multiple sources. Default: RXNORM only"
        ),
    ] = None,
    all_sources: Annotated[
        bool, typer.Option(help="Include every SAB; review source licenses")
    ] = False,
) -> None:
    """Compile local standard RxNorm RRF files into a new bundle."""
    with _errors():
        if all_sources and sources:
            raise ValueError("Use --source or --all-sources, not both")
        console.print(
            str(
                compile_bundle(
                    rxnorm_dir,
                    out,
                    rxnorm_release=rxnorm_release,
                    sources=None if all_sources else tuple(sources or ["RXNORM"]),
                )
            )
        )
        console.print("Review source terms before sharing compiled bundles.")


@app.command()
def info(bundle: Path) -> None:
    """Validate and print release provenance and table counts."""
    with _errors(), RxGraph.load(bundle) as graph:
        console.print_json(data=graph.manifest)
        table = Table("Table", "Rows")
        for name in SCHEMAS:
            table.add_row(name, str(graph._rows(f'SELECT count(*) FROM "{name}"')[0][0]))
        console.print(table)


@app.command()
def lookup(
    identifier: str,
    bundle: Annotated[Path, typer.Option()] = Path("rx_bundle"),
    ndc: Annotated[bool, typer.Option(help="Interpret identifier as an NDC")] = False,
) -> None:
    """Resolve a concept; explicit --ndc avoids ambiguity with numeric RxCUIs."""
    with _errors(), RxGraph.load(bundle) as graph:
        concept = graph.ndc_to_concept(identifier) if ndc else graph.lookup(identifier)
        console.print_json(concept.model_dump_json())


@app.command()
def diff(old: Path, new: Path) -> None:
    """Compare concept identifiers in two releases."""
    with _errors():
        console.print_json(diff_bundles(old, new).model_dump_json())


@app.command()
def bench(
    bundle: Path,
    iterations: Annotated[int, typer.Option(min=1)] = 100,
    seed: Annotated[int, typer.Option(help="Seed for a reproducible mix of identifiers")] = 0,
) -> None:
    """Measure varied concept and ingredient queries, separately; no latency guarantee."""
    with _errors(), RxGraph.load(bundle) as graph:
        rows = graph._rows("SELECT DISTINCT rxcui FROM concepts ORDER BY rxcui")
        if not rows:
            raise ValueError("Cannot benchmark an empty bundle")
        identifiers = [str(row[0]) for row in rows]
        random = Random(seed)
        queries: list[str] = []
        while len(queries) < iterations:
            cycle = identifiers.copy()
            random.shuffle(cycle)
            queries.extend(cycle[: iterations - len(queries)])
        results = {}
        for operation, query in (("lookup", graph.lookup), ("ingredients", graph.get_ingredients)):
            query(queries[0])
            timings = []
            begin = perf_counter_ns()
            for identifier in queries:
                start = perf_counter_ns()
                query(identifier)
                timings.append((perf_counter_ns() - start) / 1_000_000)
            elapsed = (perf_counter_ns() - begin) / 1_000_000_000
            timings.sort()
            results[operation] = {
                "p50_ms": median(timings),
                "p95_ms": timings[ceil(len(timings) * 0.95) - 1],
                "p99_ms": timings[ceil(len(timings) * 0.99) - 1],
                "queries_per_second": iterations / elapsed,
            }
        console.print_json(
            data={
                "iterations_per_workload": iterations,
                "seed": seed,
                "concepts": len(identifiers),
                "unique_queries": len(set(queries)),
                "release": graph.manifest["rxnorm_release"],
                "measurements": results,
            }
        )


@app.command("fetch-fda")
def fetch_fda() -> None:
    """FDA download automation is planned for v0.2; see docs/data_sources.md."""
    console.print("FDA downloader is not implemented in v0.1. See docs/data_sources.md.")
    raise typer.Exit(2)
