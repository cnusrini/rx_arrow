# `rx-arrow` — Detailed Software Requirements & Journal Compliance Specification

**Primary Target Journal:** *Journal of Open Source Software (JOSS)* (`$0` Diamond Open Access)  
**Secondary / Extension Target:** *JMLR Machine Learning Open Source Software (MLOSS)* (`$0` Open Access)  
**Domain:** Biomedical Informatics / Cheminformatics / Pharmacy Data Engineering  
**License:** Apache License 2.0 (`SPDX-License-Identifier: Apache-2.0`)  
**Repository Visibility:** **Public** (6-month public development clock starts Dec 18, 2026 → JOSS eligible June 2027)

> Planning specification supplied December 18, 2026. Journal policies, eligibility dates, performance comparisons, dataset distribution rights, and compliance claims below are proposed requirements and assumptions pending verification. They are not measured results or guarantees.

## 1. Project Overview & Statement of Need

### 1.1 Executive Summary

`rx-arrow` is a zero-database, in-memory Python library powered by **Apache Arrow** and **DuckDB** that compiles raw monthly government drug terminology releases—including **NLM RxNorm**, **FDA National Drug Code (NDC) Directory**, **FDA Orange Book**, and **WHO ATC** classifications—into a compressed, memory-mapped columnar property graph (`~50 MB`). It enables health-tech engineers, clinical informaticists, and researchers to perform **sub-millisecond (`< 0.5 ms`) drug concept resolution, therapeutic equivalence lookups, and multi-hop ontology traversals** locally with zero server infrastructure and 100% offline HIPAA safety.

### 1.2 Statement of Need (For `paper/paper.md`)

Healthcare software engineers, pharmacovigilance researchers, and clinical AI developers routinely need to normalize medication identifiers across fragmented terminologies (e.g., mapping pharmacy claims **NDCs** to **RxNorm Concept Unique Identifiers [RxCUIs]**, resolving active ingredients, or querying **FDA Orange Book** generic therapeutic equivalence). Currently, practitioners face two major bottlenecks:

1. **Heavy Relational Databases (PostgreSQL / MySQL / SQLite):** Importing NLM's Rich Release Format (`.RRF`) pipe-delimited files (`RXNCONSO.RRF`, `RXNREL.RRF`, `RXNSAT.RRF`) requires multi-gigabyte disk footprints (`1.5–2.5 GB`), complex custom ETL and indexing scripts, persistent database daemons, and slow multi-join SQL queries (`20–100 ms`).
2. **Rate-Limited Public REST APIs (NLM RxNav / openFDA):** Querying external APIs introduces network latency (`50–250 ms` per call), strict rate limits (`20 requests/second`), and air-gapped/HIPAA compliance barriers when processing patient medication lists.

`rx-arrow` eliminates both bottlenecks by compiling raw NLM and FDA text files into Zstandard-compressed **Apache Parquet/Arrow** tables queried via an embedded vectorized execution engine (**DuckDB / PyArrow**), delivering **10,000+ local lookups per second** via a single `pip install rx-arrow` command.

## 2. Journal Compliance Checklist (JOSS & JMLR MLOSS)

To pass automated and human editorial screening without desk-rejection, the repository must maintain every artifact below:

- [ ] **Public GitHub History (2026 JOSS Rule):** Repository remains **Public** with incremental, organic commits, tagged releases (`v0.1.0`, `v0.2.0`, `v0.3.0`), and resolved issues over at least **6 months** prior to submission.
- [ ] **Substantive Codebase Size:** Contains **1,200–2,500+ lines** of modular, well-typed Python source code (excluding tests and docs).
- [ ] **OSI License + Per-File SPDX Headers:** `LICENSE` (`Apache-2.0`) at the repository root plus `# SPDX-License-Identifier: Apache-2.0` at the top of **every `.py` source file** (required by JMLR MLOSS).
- [ ] **Automated Multi-OS CI & High Coverage:** `.github/workflows/ci.yml` executes `pytest --cov` across **Ubuntu Linux**, **macOS**, and **Windows** on Python `3.10`, `3.11`, and `3.12`, maintaining **`> 95%` test coverage** (JMLR MLOSS expects near-100% coverage).
- [ ] **Hosted Online Documentation Website:** Publicly viewable documentation hosted on **GitHub Pages** or **Read the Docs** (`docs/` + `mkdocs.yml`) with installation guides, tutorials, and full API reference.
- [ ] **Community Contribution Readiness:** `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `.github/ISSUE_TEMPLATE/` pinned with tagged `good first issue` tasks.
- [ ] **100% Public & Reproducible Fixtures:** `data/sample/` contains a clean, public NLM/FDA subset so anyone can run `pytest` and benchmarks offline in `< 5 seconds` with zero PHI.
- [ ] **Manuscript & Archival Files:** `paper/paper.md` + `paper/paper.bib` (`750–1,750 words` for JOSS); `paper/main.tex` + `paper/cover_letter.tex` (`<= 4 pages` + references for JMLR MLOSS); **Zenodo** webhook enabled to mint a permanent archival DOI upon release.

## 3. Journal-Compliant Repository Directory Structure

```text
rx-arrow/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── good_first_issue.md
│   └── workflows/
│       ├── ci.yml                    # Matrix pytest + coverage (>95%) + ruff on Linux/macOS/Win
│       └── docs.yml                  # Deploy MkDocs to GitHub Pages
├── benchmarks/
│   ├── bench_vs_sqlite.py            # Latency (p50/p95/p99) & RAM vs. SQLite
│   ├── bench_vs_rxnav_api.py         # Local throughput vs. REST API
│   └── results_sample.json
├── data/
│   └── sample/                       # Public NLM/FDA subset (~500 concepts) for offline CI
│       ├── RXNCONSO_sample.RRF
│       ├── RXNREL_sample.RRF
│       ├── RXNSAT_sample.RRF
│       ├── ndc_product_sample.txt
│       ├── orange_book_sample.txt
│       └── who_atc_sample.csv
├── docs/
│   ├── index.md                      # Overview, installation & 5-line quickstart
│   ├── data_sources.md               # NLM & FDA download guide
│   ├── architecture.md               # Arrow schema & DuckDB execution
│   ├── benchmarks.md
│   ├── tutorials/
│   │   ├── 01_ndc_normalization.md
│   │   ├── 02_generic_substitution.md
│   │   └── 03_monthly_version_diff.md
│   └── api_reference.md              # mkdocstrings API reference
├── paper/
│   ├── paper.md                      # JOSS manuscript (750–1,750 words)
│   ├── paper.bib
│   └── figures/
│       └── latency_benchmark.png
├── src/
│   └── rx_arrow/
│       ├── __init__.py               # Public API & __version__
│       ├── cli.py                    # Typer: build, fetch-fda, info, lookup, bench, diff
│       ├── compiler.py               # Streaming RRF/FDA/ATC -> Zstd Parquet
│       ├── crosswalk.py              # NDC normalization, WHO ATC & Orange Book TE
│       ├── diff.py                   # Monthly release drift detector
│       ├── engine.py                 # RxGraph query & multi-hop traversal
│       ├── exceptions.py
│       └── models.py                 # Pydantic v2: RxConcept, NdcPackage, TeEquivalent
├── tests/
│   ├── conftest.py                   # Temporary bundle from data/sample/
│   ├── test_cli.py
│   ├── test_compiler.py
│   ├── test_crosswalk.py
│   ├── test_diff.py
│   └── test_engine.py
├── CODE_OF_CONDUCT.md                # Contributor Covenant v2.1
├── CONTRIBUTING.md                   # Setup, ruff/mypy/pytest & PR guide
├── LICENSE                           # Apache License 2.0
├── mkdocs.yml                        # Material + mkdocstrings
├── pyproject.toml                    # Hatchling, dependencies, Ruff & Pytest
└── README.md                         # Description, badges, quickstart & benchmarks
```

## 4. Functional Requirements

### 4.1 Data Ingestion & Compilation (`rx_arrow.compiler`)

- **FR-01 (Streaming RxNorm `.RRF` Parser):** Stream-parse NLM RxNorm pipe-delimited files (`RXNCONSO.RRF`, `RXNREL.RRF`, `RXNSAT.RRF`) in chunks without loading multi-gigabyte raw files fully into RAM. Filter English (`LAT='ENG'`) and configurable suppress flags (`SUPPRESS`).
- **FR-02 (FDA NDC & Orange Book Ingestor):** Parse FDA National Drug Code (`product.txt`, `package.txt`) and FDA Orange Book (`products.txt`, `patent.txt`, `exclusivity.txt`) tab/tilde-delimited files.
- **FR-03 (WHO ATC Hierarchy Loader):** Ingest WHO Anatomical Therapeutic Chemical (ATC) codes (Level 1 Anatomical Main Group through Level 5 Chemical Substance) and link to RxNorm ingredients (`IN`).
- **FR-04 (Columnar Bundle Compilation):** Output normalized, deduplicated tables (`concepts.parquet`, `relationships.parquet`, `attributes.parquet`, `ndc_map.parquet`, `orange_book.parquet`, `atc_map.parquet`) compressed with **Zstandard (`zstd`)** and dictionary-encoded for zero-copy memory mapping.
- **FR-05 (Embedded Release Provenance):** Store `rxnorm_release`, `fda_release_date`, `schema_version`, and `build_timestamp` inside Parquet file-level key-value metadata.

### 4.2 Core Graph Traversal Engine (`rx_arrow.engine`)

- **FR-06 (Instant Bundle Loading):** Initialize `RxGraph.load("./rx_bundle")` in **`< 50 ms`** using memory-mapped Arrow tables and an in-process DuckDB connection.
- **FR-07 (Concept Lookup & Search):** Retrieve structured `RxConcept` objects (`rxcui`, `name`, `tty` [`IN`, `PIN`, `MIN`, `SCDC`, `SCDF`, `SCD`, `SBD`, `GPCK`, `BPCK`], `synonyms`) by exact `rxcui` or normalized case-insensitive drug name.
- **FR-08 (Multi-Hop Ontology Traversal):** Support vectorized graph traversal across RxNorm relationship edges (`has_ingredient`, `has_dose_form`, `tradename_of`, `consists_of`, `isa`, `inverse_isa`).

Traversal APIs:

- `get_ingredients(rxcui)` → resolves any clinical drug (`SCD`), branded drug (`SBD`), or pack (`GPCK`/`BPCK`) to its active ingredient(s) (`IN`/`PIN`).
- `get_clinical_drugs(ingredient_rxcui, dose_form=None)` → returns all prescribable generic and branded drugs for a given ingredient.
- `get_brand_generic_equivalents(rxcui)` → maps bidirectionally between branded (`SBD`) and generic (`SCD`) concepts.

### 4.3 Crosswalks, NDC Normalization & Version Diffing (`rx_arrow.crosswalk` & `rx_arrow.diff`)

- **FR-09 (NDC-10 to NDC-11 Normalizer):** Normalize 10-digit FDA NDC formats (4-4-2, 5-3-2, 5-4-1), repair Excel-stripped leading zeros, and convert to standardized 11-digit HIPAA billing NDCs (5-4-2) and 12-digit GTINs.
- **FR-10 (Cross-Standard Resolvers):** Implement the resolver APIs below.
- **FR-11 (Monthly Release Version Diffing):** `diff_bundles(bundle_v1, bundle_v2)` compares two compiled monthly releases and outputs added RxCUIs, retired/obsolete RxCUIs, and remapped concept replacements (`replaced_by`).

Resolver APIs:

- `ndc_to_concept(ndc_code)` → resolves any NDC-10/11 string to its `RxConcept`, active ingredients, and package metadata.
- `rxcui_to_ndcs(rxcui, active_only=True)` → returns all associated NDC-11 packages, labelers, and marketing status.
- `rxcui_to_atc(rxcui)` → returns all 5-level WHO ATC codes and anatomical/therapeutic descriptions.
- `get_therapeutic_equivalents(rxcui, te_code="AB")` → joins RxNorm concepts with FDA Orange Book Therapeutic Equivalence (TE) ratings (`AB`, `AA`, `AT`, `BX`) and Reference Listed Drug (RLD) status.

### 4.4 Command-Line Interface (`rx_arrow.cli`)

**FR-12 (Typer CLI):** Provide clean terminal commands with Rich table formatting:

```sh
rx-arrow build --rxnorm-dir ./rrf --ndc-dir ./fda --ob-dir ./ob --out ./rx_bundle
rx-arrow fetch-fda --out ./fda_raw
rx-arrow info ./rx_bundle
rx-arrow lookup <rxcui_or_ndc>
rx-arrow diff ./bundle_nov ./bundle_dec
rx-arrow bench ./rx_bundle
```

`fetch-fda` downloads public FDA NDC & Orange Book archives.

## 5. Non-Functional & Engineering Quality Requirements

- **NFR-01 (Query Latency):** Single-concept and 2-hop ontology traversals must execute in `< 0.5 ms` median (p50) latency on standard laptop hardware.
- **NFR-02 (Memory & Disk Footprint):** Compiled full U.S. RxNorm + NDC + Orange Book bundle must occupy `< 75 MB` on disk (vs. `~1.8 GB` in SQLite/PostgreSQL), with peak query RSS memory `< 150 MB`.
- **NFR-03 (Minimal Runtime Dependencies):** Core runtime depends strictly on `pyarrow>=15.0`, `duckdb>=1.0`, `pydantic>=2.6`, `typer>=0.12`, and `rich>=13.7`.
- **NFR-04 (Type Safety & Linting):** 100% type-annotated public API passing `mypy --strict` and `ruff check` with zero warnings.

## 6. Community Contributor To-Do Checklist (Pin as GitHub Issue #1)

- [ ] **[good first issue] NDC Edge-Case & GTIN-12 Normalizer:** Expand `normalize_ndc()` in `crosswalk.py` to support 12-digit GS1 GTIN barcodes and malformed hyphenation edge cases.
- [ ] **[good first issue] Automated FDA Open-Data Downloader (`fetch-fda`):** Implement CLI download and SHA-256 verification for monthly FDA NDC Directory and Orange Book ZIP files from fda.gov.
- [ ] **[enhancement] OHDSI OMOP CDM Vocabulary Adapter:** Add `compile_omop()` in `compiler.py` to ingest Athena `CONCEPT.csv` and `CONCEPT_ANCESTOR.csv` files into the RxGraph Arrow schema.
- [ ] **[enhancement] Obsolete NDC Lineage Resolver:** Traverse RxNorm `replaced_by` and `remapped_from` edges so historical NDCs on retrospective insurance claims resolve automatically to active RxCUIs.
- [ ] **[docs] Interactive Jupyter Tutorial & Hugging Face Space:** Build a zero-setup notebook and lightweight web app demonstrating sub-millisecond drug normalization and generic substitution.

## 7. Phased Milestone Schedule (Dec 2026 – June 2027)

1. **v0.1.0 (Dec 18–21, 2026 — Public Launch):** Push repo structure, `REQUIREMENTS.md`, Apache 2.0 license, sample NLM/FDA fixtures, `compiler.py`, `engine.py`, and CI workflow to start the 6-month JOSS public commit clock.
2. **v0.2.0 (Jan 2027 — PyPI Release & Benchmarks):** Complete `crosswalk.py` (NDC-10/11, Orange Book TE, WHO ATC), publish `rx-arrow` on PyPI, and run `benchmarks/bench_vs_sqlite.py`.
3. **v0.3.0 (Feb–Apr 2027 — Version Diffing & Downstream Integration):** Implement `diff.py`, onboard external PRs via good first issue tickets, and integrate `rx-arrow` as the core engine for `derm-rx`.
4. **v1.0.0 (May–June 2027 — JOSS Submission):** Finalize `paper/paper.md` (1,200 words), verify `>95%` test coverage across all OS matrices, mint Zenodo DOI, and submit to JOSS ($0 APC).

## 8. Proposed Follow-Up

After saving this specification, generate the starter Python code files (`pyproject.toml`, `src/rx_arrow/compiler.py`, `src/rx_arrow/engine.py`, `src/rx_arrow/crosswalk.py`, and `.github/workflows/ci.yml`) for a working `v0.1.0` codebase.
