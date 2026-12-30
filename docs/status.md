# Implementation status

## Completion gates

The four acceptance gates in
[REQUIREMENTS.md](https://github.com/cnusrini/rx_arrow/blob/dev/REQUIREMENTS.md#7-acceptance-gates-for-completion-and-submission-readiness)
are the definition of completion. None is fully satisfied by the starter.
Status updated for the unreleased schema-2 correctness patch; no new full-release validation is claimed.

| Gate | Status | Evidence and remaining work |
| --- | --- | --- |
| A — Functional correctness | Pending | Synthetic regressions and sampled checks on the real December 2026 prescribable subset pass; real-release FDA/Orange Book joins, structured strength/dose form and stripped-zero resolution remain incomplete. Optional RXNCUI retirement history is now ingested; full licensed-release/history validation remains pending. |
| B — Performance | Pending | Varied seeded public-API and SQL sample benchmarks are available; the full-release 10,000-query workload and peak RSS remain unmeasured. The prescribable-subset observations are recorded separately and miss the query-latency target. |
| C — Engineering | Pending; partially verified | [Starter CI](https://github.com/cnusrini/rx_arrow/actions/runs/50424613206) passed all nine OS/Python combinations. The unreleased correctness patch has expanded synthetic regression tests and a verified exact-minimum runtime check with current Click; see the changelog and current CI results. A wheel smoke test passed; PR #5 added a fresh-environment built-wheel quickstart check across all nine combinations. Minimum dependencies now have a separate CI job; explicit no-network verification, real-release integration and PyPI installation evidence remain required. |
| D — Editorial readiness | Pending | Sustained public development, research-use evidence, completed author-reviewed manuscript, AI disclosure and archival release evidence remain outstanding. |

Existing test coverage establishes coverage of implemented code; it does not
establish completion of the unimplemented requirements. June 2027 is a candidate
submission window, conditional on verified history and the current journal rules.

## Requirement coverage

| Requirement | v0.1 starter status |
| --- | --- |
| FR-01 | Streaming RRF parsing with recorded language/suppression/SAB filters; default RXNORM-only |
| FR-02 | Pending FDA ingestion; invented format examples only |
| FR-03 | Pending WHO ATC integration and licensing review |
| FR-04 | Six Zstd Parquet schemas; FDA/ATC tables reserved and empty |
| FR-05 | Schema 2: per-table filters, SHA-256 source hashes, releases and build time |
| FR-06 | Lazy DuckDB views; load-time target unverified |
| FR-07 | Canonical term-type ranking independent of ISPREF; exact/synonym lookup and ambiguity errors |
| FR-08 | Bounded ingredient/pack/brand traversal, MIN has_part and combination edges; dose-form filter pending |
| FR-09 | Unambiguous NDC-10/11 formats; Excel/GTIN support pending |
| FR-10 | RXNORM-source NDC attributes only; active-only queries raise until FDA status exists; TE/ATC pending |
| FR-11 | Reject mismatched scopes; distinguish removed/confirmed retired; optional RXNCUI chain/split history |
| FR-12 | build/info/lookup/diff/bench; fetch-fda exits explicitly unsupported |
| NFR-01/02 | Targets only; full-release latency, RSS and size not validated |
| NFR-03/04 | Five runtime dependencies; strict mypy and Ruff checks in CI |

The synthetic public-API benchmark currently exceeds the 0.5 ms latency target;
recorded lookup and ingredient results are linked from the root README. The [public prescribable-subset validation](validation.md) records sampled real-data
checks and single-run performance observations; full-release targets are not met
or established by those observations.

Documentation deployment is configured through GitHub Pages Actions. A successful
remote run is required before calling it deployed. CI covers the requested nine
OS/Python combinations with a 95% coverage gate; check remote results for proof.

Manuscripts are outlines awaiting research evidence, measured results, author
metadata and editorial-rule verification. No journal acceptance or eligibility,
archival DOI, PyPI publication or six-month development history is claimed.
