---
title: 'rx-arrow: Offline columnar drug terminology tooling'
tags:
  - Python
  - biomedical informatics
  - terminology
authors: []
bibliography: paper.bib
---

# Draft status

This manuscript is an outline, not submission-ready. Authors, affiliations,
statement of need, comparisons, evaluation, citations and acknowledgements must
be completed and reviewed. No benchmark or journal-compliance claim is established.

# Summary

rx-arrow compiles RxNorm-format records into compressed Parquet tables and exposes
local DuckDB-backed concept, ingredient and NDC-attribute queries. Synthetic test
fixtures support offline development. FDA and WHO integrations are planned.

# Statement of need

Describe a supported research use case and compare current alternatives with
primary-source citations. Distinguish clinical substitution decisions from
terminology links. Establish source licensing and reproducible evaluation.

# Evaluation plan

Report full-release compilation time, peak RSS, bundle size, p50/p95/p99 query
latency, hardware/software versions and equivalent baseline workloads. Explain
subset filtering, ambiguity handling, provenance and limitations.
