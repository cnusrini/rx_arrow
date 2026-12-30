# SPDX-License-Identifier: Apache-2.0
"""Equivalent exact identifier/name projections on DuckDB and indexed SQLite."""

import argparse
import json
import platform
import sqlite3
from math import ceil
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from rx_arrow import RxGraph


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    with RxGraph.load(args.bundle) as graph, sqlite3.connect(":memory:") as sqlite:
        rows = graph._rows("SELECT DISTINCT rxcui, name FROM concepts ORDER BY ALL")
        if not rows:
            parser.error("bundle has no concepts")
        sqlite.execute("CREATE TABLE concepts(rxcui TEXT, name TEXT)")
        sqlite.executemany("INSERT INTO concepts VALUES (?, ?)", rows)
        sqlite.execute("CREATE INDEX concept_id ON concepts(rxcui)")
        identifiers = sorted({row[0] for row in rows})
        queries = []
        random = Random(args.seed)
        while len(queries) < args.iterations:
            cycle = identifiers.copy()
            random.shuffle(cycle)
            queries.extend(cycle[: args.iterations - len(queries)])
        sql = "SELECT DISTINCT name FROM concepts WHERE rxcui=? ORDER BY name"
        for identifier in sorted(set(queries)):
            if sqlite.execute(sql, [identifier]).fetchall() != graph._rows(sql, [identifier]):
                raise RuntimeError(f"Backend results disagree for {identifier}")
        measurements = {}
        for backend in ("duckdb", "sqlite"):
            timings = []
            for identifier in queries:
                start = perf_counter_ns()
                if backend == "duckdb":
                    graph._rows(sql, [identifier])
                else:
                    sqlite.execute(sql, [identifier]).fetchall()
                timings.append((perf_counter_ns() - start) / 1_000_000)
            timings.sort()
            measurements[backend] = {
                "p50_ms": median(timings),
                "p95_ms": timings[ceil(len(timings) * 0.95) - 1],
                "p99_ms": timings[ceil(len(timings) * 0.99) - 1],
            }
        result = {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "iterations": args.iterations,
            "seed": args.seed,
            "unique_queries": len(set(queries)),
            "name_rows": len(rows),
            "release": graph.manifest["rxnorm_release"],
            "workload": "seeded varied exact rxcui/name projection; "
            "no graph traversal or model creation",
            "measurements": measurements,
        }
        text = json.dumps(result, indent=2) + "\n"
        print(text, end="")
        if args.out:
            args.out.write_text(text)


if __name__ == "__main__":
    main()
