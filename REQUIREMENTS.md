# `rx-arrow` — Detailed Software Requirements & Journal Compliance Specification

**Primary Target Journal:** *Journal of Open Source Software (JOSS)* (`$0` Diamond Open Access)  
**Secondary / Extension Target:** *JMLR Machine Learning Open Source Software (MLOSS)* (`$0` Open Access)  
**Domain:** Biomedical Informatics / Cheminformatics / Pharmacy Data Engineering  
**License:** Apache License 2.0 (`SPDX-License-Identifier: Apache-2.0`)  
**Repository Visibility:** **Public** (reported public-development start: Dec 18, 2026; June 2027 is a candidate submission window, subject to verified public history and current JOSS requirements)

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
- **NFR-03 (Minimal Runtime Dependencies):** Core runtime depends strictly on `pyarrow>=15.0`, `duckdb>=1.0`, `pydantic>=2.6`, `typer>=0.26.0`, and `rich>=13.8.0`.
- **NFR-04 (Type Safety & Linting):** 100% type-annotated public API passing `mypy --strict` and `ruff check` with zero warnings.

## 6. Community Contributor To-Do Checklist (Pin as GitHub Issue #1)

- [ ] **[good first issue] NDC Edge-Case & GTIN-12 Normalizer:** Expand `normalize_ndc()` in `crosswalk.py` to support 12-digit GS1 GTIN barcodes and malformed hyphenation edge cases.
- [ ] **[good first issue] Automated FDA Open-Data Downloader (`fetch-fda`):** Implement CLI download and SHA-256 verification for monthly FDA NDC Directory and Orange Book ZIP files from fda.gov.
- [ ] **[enhancement] OHDSI OMOP CDM Vocabulary Adapter:** Add `compile_omop()` in `compiler.py` to ingest Athena `CONCEPT.csv` and `CONCEPT_ANCESTOR.csv` files into the RxGraph Arrow schema.
- [ ] **[enhancement] Obsolete NDC Lineage Resolver:** Traverse RxNorm `replaced_by` and `remapped_from` edges so historical NDCs on retrospective insurance claims resolve automatically to active RxCUIs.
- [ ] **[docs] Interactive Jupyter Tutorial & Hugging Face Space:** Build a zero-setup notebook and lightweight web app demonstrating sub-millisecond drug normalization and generic substitution.

## 7. Acceptance Gates for Completion and Submission Readiness

These gates define project acceptance, not a phased implementation schedule.
Performance numbers below are targets requiring measurements on full releases.
Passing a synthetic demonstration does not establish real-release correctness,
clinical validity, or JOSS eligibility. Record each gate as **pending**, **pass**,
or **fail**, with a dated evidence link and the exact tested commit/release.
An unmeasured or partially implemented gate remains pending.

### 7.1 Gate A — Functional Correctness

Run all five workflows against identified real monthly NLM/FDA releases. Record
download/source identifiers, applicable licensing, compiler configuration, source
row counts, rejected records and independently checked expected results. Retain
redistributable evidence or reproducible local instructions when raw data cannot
be shared. No PHI is required.

| Workflow | Inputs | Acceptance outcome |
| --- | --- | --- |
| Zero-database bundle compilation | `RXNCONSO.RRF`, `RXNREL.RRF`, `RXNSAT.RRF`, FDA NDC `product.txt` and `package.txt`, Orange Book `products.txt` | Compile locally in `< 15 s` into Zstd Parquet, including `concepts.parquet`, `relationships.parquet`, `ndc_map.parquet` and `orange_book.parquet`; preserve the six-table bundle schema and release provenance. Total bundle size `< 75 MB`. Measure the actual raw input size rather than assuming a 1.5 GB baseline. |
| Messy NDC normalization and resolution | `0069-3150-83`, `69-3150-83`, `00069315083` | Produce `00069315083` and resolve the release-verified RxCUI, name, labeler and active status. Handle stripped zeros only when segment interpretation and source evidence are unambiguous; return explicit ambiguity/not-found results otherwise. Do not infer activity from the mere presence of an RxNorm attribute. |
| Multi-hop ontology traversal | A release-verified RxCUI for Lipitor 20 MG Oral Tablet | Resolve atorvastatin, structured strength `20 MG` and Oral Tablet dose form using the appropriate brand, clinical-drug/component, ingredient and dose-form relationships. Dose form is a separate branch from the drug/component, not necessarily an edge from the ingredient. Test packs, combinations, cycles and missing edges as well. |
| Orange Book generic equivalence | A branded RxCUI (`SBD`) linked to an FDA product | Return the applicable AB-rated generic (`SCD`) concepts and RLD flags using a validated product crosswalk. Match ingredient, strength, dosage form, route and product-specific TE group, including numbered AB subgroups where applicable. Do not equate all products sharing an ingredient or a bare `AB` prefix. Report unmatched/ambiguous joins explicitly. |
| Monthly release drift | Real November and December 2026 bundles, or another documented adjacent pair | Emit structured added, retired/obsolete and remapped-replacement results. Use identical subset/filter settings and authoritative RxNorm history/remapping inputs. Distinguish absence from a filtered subset from confirmed retirement; record replacement provenance. |

The specific medication example above is an acceptance case to verify against
the chosen source release, not a claim that the current synthetic fixture contains
that medication. WHO ATC and other claimed FR-01–FR-12 capabilities must also have
source-backed tests before the library is described as feature-complete.

### 7.2 Gate B — Reproducible Performance

Extend `benchmarks/bench_vs_sqlite.py` to run **10,000 seeded randomized queries**
against the full U.S. bundle. Include exact lookups, single-hop and two-hop
traversals, representative packs and combination drugs, and defined missing-ID
cases. Verify result equivalence before timing either backend.

| Metric | Project acceptance target |
| --- | --- |
| Cold `RxGraph.load()` time | `< 50 ms`; define process-cold versus filesystem-cache-cold conditions and report both when measured |
| Single-hop and two-hop latency | Each workload has p50 `< 0.5 ms` and p99 `< 2.0 ms` |
| Single-thread throughput | `> 5,000` completed lookups/second; `10,000+` is the stretch target |
| Peak query process RSS | `< 150 MB`, including the Python runtime and native allocations |
| Full bundle compilation and disk footprint | `< 15 s` and `< 75 MB`, as in Gate A |

Record hardware, OS, Python/dependency versions, source releases, tested commit,
random seed, query mix, warm-up policy, thread counts, repetitions, input/output
sizes and measurement boundaries. Include validation and model materialization
when claiming public-API latency. Report throughput from aggregate elapsed time,
not from the inverse of median latency. Measure RSS with a process-level method
that includes Arrow/DuckDB native memory; report compiler RSS separately.

Use an indexed, reasonably tuned SQLite baseline with equivalent results and
projections. Measure a PostgreSQL baseline separately before making PostgreSQL
claims. Treat the proposed **20x–50x speedup** as an unverified comparison target;
publish the actual ratio even if SQLite is faster. Record raw measurements and
p50/p95/p99 summaries in machine-readable benchmark artifacts.

Compressed Parquet requires decoding; loading it does not by itself establish
zero-copy memory mapping. Document the actual execution format and loading work
included in the cold-start measurement. The existing six-row synthetic benchmark
does not satisfy this gate.

### 7.3 Gate C — Engineering Quality and Installation

- [ ] **Cross-platform tests:** All unit and integration tests pass on Ubuntu,
  macOS and Windows with Python 3.10, 3.11 and 3.12. Line coverage is at least
  **90%**. Retain the current **95% combined line/branch coverage CI gate** as the
  stricter repository requirement; the acceptance floor does not relax CI.
- [ ] **Offline determinism:** After dependencies are installed, the complete
  test session, including temporary bundle compilation, uses only `data/sample/`
  and completes in `< 5 s` on documented CI hardware. No tests download data or
  depend on external APIs. Report timings and verify the no-network condition.
- [ ] **Static analysis:** `ruff check .`, `ruff format --check .` and
  `mypy --strict src/rx_arrow` exit successfully.
- [ ] **Distribution build:** Build both wheel and source distribution, install
  the wheel in a fresh environment, and run `rx-arrow --help` and the documented
  quickstart outside the source checkout. Exercise the source distribution too.
- [ ] **Public installation:** Once a release is published, create another fresh
  environment and install the exact release from PyPI with
  `python -m pip install rx-arrow==<release>`. Verify `rx-arrow --help` and the
  published quickstart without an editable checkout. An editable install is not
  evidence of successful PyPI publication. Document any separately required
  example-data acquisition or licensed-source download steps.
- [ ] **Release evidence:** Link the CI runs, coverage report, distribution
  artifacts, install transcript and complete local setup instructions from the
  root README and contributor guide. Do not tag `v1.0.0` while required gates are
  pending or failing.

### 7.4 Gate D — JOSS Editorial Readiness

Verify the current [submission requirements](https://joss.readthedocs.io/en/latest/submitting.html)
and [review checklist](https://joss.readthedocs.io/en/latest/review_checklist.html)
again immediately before submission. Policy checked December 20, 2026.

- [ ] Evidence of **more than six months of active public development**, not just
  an old initial commit; confirm the actual date the repository became public.
  If that was December 18, 2026, plan after the June 18, 2027 anniversary, subject
  to all other requirements. Elapsed time alone does not establish readiness.
- [ ] Demonstrated research use, meaningful design decisions, and sustained open
  maintenance, with supporting research-workflow, release and issue evidence.
- [ ] Public source, Apache-2.0 license, clear support/contribution routes,
  working documentation, verified functionality and substantiated claims.
- [ ] Complete author-approved manuscript: Summary, Statement of need, State of
  the field, Software design, Research impact statement, AI usage disclosure,
  references and accurate authorship/affiliations. Disclose the tools and scope
  of AI assistance and confirm human review of assisted work.
- [ ] Prepare a reproducible tagged software archive; obtain its archival DOI
  when requested during review. A planned Zenodo integration is not a minted DOI.

These project gates support a submission decision; they do not guarantee an
editorial decision. The current paper outline is not a completed manuscript.

## 8. Current Correctness Contract (Unreleased Schema 2)

This implementation contract refines the earlier API requirements. Canonical
RXNORM term types rank before display names independently of ISPREF. NDC maps
use RXNORM attributes exclusively. Active-only NDC queries raise an explicit
capability error until FDA status exists. MIN traversal follows has_part.

Builds record language/suppression/SAB filters and SHA-256 input hashes; diffing
incompatible scopes is an error. Removed subset identifiers are not automatically
retired. Only optional RXNCUI history confirms retirement and replacement chains.
Default builds include RXNORM only; third-party source selection requires an
explicit option and does not grant redistribution rights.

The minimum CLI runtime is Typer 0.26.0 / Rich 13.8.0; CI must exercise the exact
minimum set alongside current Click. Sampled checks passed on the December 2026 prescribable subset, which also
exposed blank RXNREL suppression flags. These now use eligible concept endpoints.
Full licensed-release/history validation, memory-mapped execution, additional source adapters and v0.2 publication remain pending.
