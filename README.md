# rx-arrow

**Drug terminology graphs on your laptop. No database server required.**

[![CI](https://github.com/cnusrini/rx_arrow/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/cnusrini/rx_arrow/actions/workflows/ci.yml?query=branch%3Adev)
[![Docs](https://github.com/cnusrini/rx_arrow/actions/workflows/docs.yml/badge.svg?branch=dev)](https://cnusrini.github.io/rx_arrow/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)

Compile RxNorm terminology files into compressed Apache Parquet tables, then
resolve concepts, NDC associations and ingredient relationships locally with
Apache Arrow and DuckDB. Built for medication data engineering and research.

[Documentation](https://cnusrini.github.io/rx_arrow/) ·
[API reference](https://cnusrini.github.io/rx_arrow/api_reference/) ·
[Contributor tasks](https://github.com/cnusrini/rx_arrow/issues/1) ·
[Discord](https://discord.gg/DfKbAwmNG) ·
[Implementation status](https://cnusrini.github.io/rx_arrow/status/)

## Key capabilities

- **Streaming compilation:** Read the three standard RxNorm RRF files in chunks;
  filter English, suppression flags and source abbreviations and deduplicate into Zstandard Parquet tables.
- **Local concept resolution:** Look up an RxCUI or exact case-insensitive name
  and return typed concepts with synonyms.
- **Graph traversal:** Follow ingredient, brand/generic and pack relationships
  with bounded traversal and cycle handling.
- **NDC crosswalk:** Normalize unambiguous segmented NDC-10 or NDC-11 values and
  resolve associations exclusively from RXNORM-source NDC attributes.
- **Release comparisons:** Report identifier additions/removals and explicit
  RXNCUI retirement/remapping history when supplied, with explicit subset-removal reporting.
- **Offline CLI:** Build, inspect, look up, compare and benchmark local bundles.

This is a **v0.1 starter**. FDA NDC product/package ingestion, Orange Book
therapeutic-equivalence joins, WHO ATC integration, GTIN conversion and automated
FDA downloads are pending. Reserved FDA/ATC tables are empty in this release.
FHIR is a potential integration domain; no FHIR adapter is implemented.

## Five-line quickstart

Use Python 3.10+ in an activated virtual environment. The included records are
invented, redistributable fixtures; no real-release download is needed.

```sh
git clone --branch dev https://github.com/cnusrini/rx_arrow.git
cd rx_arrow
python -m pip install -e ".[dev]"
rx-arrow build --rxnorm-dir data/sample --rxnorm-release synthetic-demo --out rx_bundle
rx-arrow lookup 200 --bundle rx_bundle
```

## Local development setup

After cloning and entering `rx_arrow`, create and activate your environment.
On macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

On Windows PowerShell, with Python 3.10+ installed:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

`python -m pip install -e .` installs only the runtime package. The `[dev]` extra
also installs pytest, coverage, lint/type checks, documentation and build tools.
A PyPI release has not been published; install from this repository for now.

Run the sample build once in a new output directory (existing bundles are never
overwritten), then try an NDC lookup or inspect the bundle:

```sh
rx-arrow lookup 1234-5678-90 --ndc --bundle rx_bundle
rx-arrow info rx_bundle
```

```python
from rx_arrow import RxGraph

with RxGraph.load("rx_bundle") as graph:
    concept = graph.lookup("200")
    print(graph.get_ingredients(concept.rxcui))
```

## SQL vs. REST API vs. rx-arrow

The numbers below are **measured synthetic sample results**, not full-release
performance claims. The benchmark ran 100 seeded varied
RxCUI-to-name SQL queries over eight concepts and ten name rows on macOS ARM64 / Python 3.11.14.
SQLite used an indexed in-memory table; rx-arrow used DuckDB Parquet views.
Neither graph traversal nor Python result models were timed in this comparison.

| Measurement / behavior | SQLite SQL baseline | REST API | rx-arrow / DuckDB |
| --- | --- | --- | --- |
| Warm sample lookup p50 | 0.000834 ms | Not measured | 0.486208 ms |
| Warm sample lookup p95 | 0.001292 ms | Not measured | 0.549667 ms |
| Warm sample lookup p99 | 0.005292 ms | Not measured | 0.574542 ms |
| Local offline queries | Yes, with imported data | Requires access to the service | Yes, after bundle compilation |
| Full-release latency / RSS | Not measured | Not measured | Not measured |

SQLite is faster in this tiny workload. No 20x–50x speedup, full-dataset bundle
size or production latency claim is established. See the
[recorded measurements](benchmarks/results_sample.json),
[benchmark methodology](docs/benchmarks.md) and
[acceptance gates](REQUIREMENTS.md#7-acceptance-gates-for-completion-and-submission-readiness).

Reproduce the local comparison after building the sample bundle:

```sh
python benchmarks/bench_vs_sqlite.py rx_bundle --iterations 100
rx-arrow bench rx_bundle --iterations 100
```

The CLI benchmark measures varied seeded public lookup and ingredient queries separately.
The recorded synthetic public-API p50 values were **1.301 ms**
for lookup and **4.659 ms** for ingredient traversal,
both above the 0.5 ms target. See [public-API sample results](benchmarks/results_cli_sample.json). It is not
directly comparable with the SQL-only timing table above.

## Test and contribute

Join the [rx-arrow Discord community](https://discord.gg/DfKbAwmNG) to discuss
ideas, collaborate on contributor tasks, and ask development questions. Track
actionable work and pull requests on GitHub so decisions stay easy to find.

```sh
pytest --cov=rx_arrow --cov-report=term-missing
ruff check .
ruff format --check .
mypy --strict src/rx_arrow
mkdocs build --strict
python -m build
```

Tests use the committed synthetic fixtures and require no data downloads. CI
covers Ubuntu, macOS and Windows on Python 3.10, 3.11 and 3.12 with a 95% coverage
gate. Every Python file carries an Apache-2.0 SPDX header.

Start with the [community checklist](https://github.com/cnusrini/rx_arrow/issues/1)
or browse [good first issues](https://github.com/cnusrini/rx_arrow/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22).
Read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Create feature branches from `dev` and
open pull requests against `dev`.

## Data and limitations

The sample records are **synthetic**, not NLM/FDA extracts or clinical reference
data. Their [README](data/sample/README.md) explains provenance and licensing.
For real data, follow the [source acquisition guide](docs/data_sources.md) and
applicable source terms. No patient data is included or needed.

Brand/generic terminology links do not establish FDA therapeutic equivalence or
provide substitution recommendations. RxNorm NDC attributes do not establish FDA
marketing status. Ambiguous identifiers raise errors rather than guessing.
Compressed Parquet requires decoding; offline processing alone does not establish
regulatory compliance. Full-release source files may include third-party vocabularies: review all selected source terms before sharing compiled bundles.

License: [Apache-2.0](LICENSE). Journal manuscripts are outlines. Full-release
validation, research-use evidence, archival DOI creation and PyPI publication
remain pending; see the [completion status](docs/status.md).

## Unreleased correctness patch: rebuild bundles

Bundle schema **2** records language, suppression and source filters plus SHA-256
hashes of parsed input files. Rebuild schema-1 bundles; no filter assumptions are
silently supplied for older artifacts. `RXNORM` is the default source selection.
Use repeated `--source` options or `--all-sources` only after reviewing source terms.

Canonical term types now take precedence over PSN/SY names without relying on
ISPREF. MIN traversal includes `has_part`. The default
`rxcui_to_ndcs(active_only=True)` raises `UnsupportedCapabilityError` until FDA
status is implemented; pass `active_only=False` for unknown-status associations.
Diffs require matching scopes, report subset `removed` separately from confirmed
`retired`, and ingest optional `RXNCUI.RRF` history rather than assuming RXNREL
contains replacement history. See [CHANGELOG.md](CHANGELOG.md).

Sampled canonical-name, NDC and MIN checks passed on NLM’s real December 2026
prescribable subset; see [validation results](docs/validation.md). The full
licensed release, retirement history and external memory-mapped prototype remain
unvalidated. The DuckDB backend remains in place; the full-scale latency and
memory targets are still unverified. A v0.2 tag/PyPI release should follow that
validation and the planned source adapters, not precede them.
