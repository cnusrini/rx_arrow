# rx-arrow

[![CI](https://github.com/cnusrini/rx_arrow/actions/workflows/ci.yml/badge.svg)](https://github.com/cnusrini/rx_arrow/actions/workflows/ci.yml)
[![Documentation](https://github.com/cnusrini/rx_arrow/actions/workflows/docs.yml/badge.svg)](https://github.com/cnusrini/rx_arrow/actions/workflows/docs.yml)

Offline drug terminology tooling powered by Apache Arrow and DuckDB. The v0.1.0
starter compiles RxNorm RRF files into Zstandard Parquet tables and supports
concept lookup, ingredient/pack traversal, brand/generic links, conservative NDC
normalization and identifier-level release comparisons.

## Install and run from source

Python 3.10+ is required. A PyPI release has not been published.

```sh
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
rx-arrow build --rxnorm-dir data/sample --rxnorm-release synthetic-demo --out rx_bundle
rx-arrow lookup 200 --bundle rx_bundle
rx-arrow lookup 1234-5678-90 --ndc --bundle rx_bundle
rx-arrow info rx_bundle
```

```python
from rx_arrow import RxGraph

with RxGraph.load("rx_bundle") as graph:
    concept = graph.lookup("200")
    ingredients = graph.get_ingredients(concept.rxcui)
    print(ingredients)
```

## Scope and evidence

The bundled examples are **synthetic**, not a public NLM/FDA extract or clinical
reference data. FDA NDC product/package ingestion, Orange Book TE joins, WHO ATC
integration, GTIN conversion and verified FDA downloads are planned for v0.2.
The corresponding empty Parquet tables reserve schema names only. Brand/generic
ontology links do not establish FDA therapeutic equivalence.

Latency, full-release size and RSS targets in [REQUIREMENTS.md](REQUIREMENTS.md)
have not been demonstrated. Compressed Parquet requires decoding; this starter
uses lazy DuckDB scans rather than claiming zero-copy memory-mapped query data.
Offline processing alone does not establish regulatory compliance.

## Development

```sh
ruff check .
ruff format --check .
mypy src/rx_arrow
pytest --cov=rx_arrow --cov-report=term-missing
mkdocs build --strict
python -m build
```

See [contribution guidelines](CONTRIBUTING.md), [implementation status](docs/status.md)
and [documentation](https://cnusrini.github.io/rx_arrow/). GitHub Pages must use
GitHub Actions as its publishing source for the included deployment workflow.
The documentation link becomes available after its first successful deployment.

License: [Apache-2.0](LICENSE). Journal manuscripts in `paper/` are drafts;
submission, external review, archival DOI creation and PyPI publication are pending.
