# Implementation status

## Completion gates

The four acceptance gates in
[REQUIREMENTS.md](https://github.com/cnusrini/rx_arrow/blob/dev/REQUIREMENTS.md#7-acceptance-gates-for-completion-and-submission-readiness)
are the definition of completion. None is fully satisfied by the starter.
Status assessed December 20, 2026; no new full-release validation is claimed.

| Gate | Status | Evidence and remaining work |
| --- | --- | --- |
| A — Functional correctness | Pending | Synthetic RxNorm workflows work; real-release FDA/Orange Book joins, structured strength/dose form, stripped-zero resolution and authoritative remapping history remain incomplete. |
| B — Performance | Pending | The sample benchmark is recorded; the full-release 10,000-query workload, compiler timing, load time, latency, throughput and peak RSS remain unmeasured. |
| C — Engineering | Pending; partially verified | [Starter CI](https://github.com/cnusrini/rx_arrow/actions/runs/50424613206) passed all nine OS/Python combinations. Local tests recorded 22 passes and 97.93% combined coverage. A wheel smoke test passed; fresh-environment distribution/quickstart checks, explicit no-network verification and PyPI installation evidence are still required. |
| D — Editorial readiness | Pending | Sustained public development, research-use evidence, completed author-reviewed manuscript, AI disclosure and archival release evidence remain outstanding. |

Existing test coverage establishes coverage of implemented code; it does not
establish completion of the unimplemented requirements. June 2027 is a candidate
submission window, conditional on verified history and the current journal rules.

## Requirement coverage

| Requirement | v0.1 starter status |
| --- | --- |
| FR-01 | Streaming three RRF formats, English/suppression filtering |
| FR-02 | Pending FDA ingestion; invented format examples only |
| FR-03 | Pending WHO ATC integration and licensing review |
| FR-04 | Six Zstd Parquet schemas; FDA/ATC tables reserved and empty |
| FR-05 | Per-table provenance and manifest |
| FR-06 | Lazy DuckDB views; load-time target unverified |
| FR-07 | Exact RxCUI/name/synonym lookup; ambiguity errors |
| FR-08 | Bounded ingredient/pack and brand/generic traversal; dose-form filter pending |
| FR-09 | Unambiguous NDC-10/11 formats; Excel/GTIN support pending |
| FR-10 | RxNorm NDC attributes only; FDA marketing/TE and ATC resolution pending |
| FR-11 | Identifier subset diff and explicit replacement edges; full history pending |
| FR-12 | build/info/lookup/diff/bench; fetch-fda exits explicitly unsupported |
| NFR-01/02 | Targets only; full-release latency, RSS and size not validated |
| NFR-03/04 | Five runtime dependencies; strict mypy and Ruff checks in CI |

Documentation deployment is configured through GitHub Pages Actions. A successful
remote run is required before calling it deployed. CI covers the requested nine
OS/Python combinations with a 95% coverage gate; check remote results for proof.

Manuscripts are outlines awaiting research evidence, measured results, author
metadata and editorial-rule verification. No journal acceptance or eligibility,
archival DOI, PyPI publication or six-month development history is claimed.
