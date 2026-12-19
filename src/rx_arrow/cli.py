# SPDX-License-Identifier: Apache-2.0
"""Command line operations. All v0.1 commands work offline."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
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
) -> None:
    """Compile local standard RxNorm RRF files into a new bundle."""
    with _errors():
        console.print(str(compile_bundle(rxnorm_dir, out, rxnorm_release=rxnorm_release)))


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
def bench(bundle: Path, iterations: Annotated[int, typer.Option(min=1)] = 100) -> None:
    """Measure warm lookup p50 for the first concept; no performance guarantee."""
    with _errors(), RxGraph.load(bundle) as graph:
        rows = graph._rows("SELECT rxcui FROM concepts ORDER BY rxcui LIMIT 1")
        if not rows:
            raise ValueError("Cannot benchmark an empty bundle")
        identifier = str(rows[0][0])
        graph.lookup(identifier)
        timings = []
        for _ in range(iterations):
            start = perf_counter_ns()
            graph.lookup(identifier)
            timings.append((perf_counter_ns() - start) / 1_000_000)
        console.print_json(data={"iterations": iterations, "warm_lookup_p50_ms": median(timings)})


@app.command("fetch-fda")
def fetch_fda() -> None:
    """FDA download automation is planned for v0.2; see docs/data_sources.md."""
    console.print("FDA downloader is not implemented in v0.1. See docs/data_sources.md.")
    raise typer.Exit(2)
