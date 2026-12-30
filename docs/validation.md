# December 2026 public RxNorm validation

The unreleased schema-2 correctness patch was checked against the real
**December 7, 2026 Current Prescribable Content** snapshot downloaded from
[NLM's release catalog](https://www.nlm.nih.gov/research/umls/rxnorm/docs/rxnormfiles.html).
NLM describes this subset as available without login or licensing restrictions;
it is **not the full licensed RxNorm release**. See the
[subset documentation](https://www.nlm.nih.gov/research/umls/rxnorm/docs/prescribe.html).

The 75,153,777-byte ZIP matched the catalog's published MD5 checksum. The archive
SHA-256, raw source hashes, library source hashes, runtime versions and observations
are recorded in the
[machine-readable report](https://github.com/cnusrini/rx_arrow/blob/dev/benchmarks/validation_prescribable_2026-12.json).
Only the report is committed; the downloaded source files and compiled bundle
remain outside the repository. The ordinary test suite remains synthetic/offline.

## Sampled correctness results

The validator derives expected values independently from filtered raw RRF rows.
It does not reuse the engine's canonical-name selection or traversal query.

| Check | Result |
| --- | --- |
| Filtered distinct RxCUIs | All 82,013 match the compiled identifiers |
| Canonical SBD names/types | 24 cases pass, including four Lipitor cases |
| SBD/PSN collision cases | 20 pass with unfilled ISPREF |
| Authoritative NDC and reverse associations | 21 pass |
| MIN ingredient sets from has_part | 20 pass |
| Active-only NDC status request | Explicit unsupported-data error |
| Recorded input SHA-256 hashes | Independently re-read and verified |
| Identical-bundle diff | No additions, removals or retirements |

The real data exposed a bug beyond the five reported cases: all of its RXNREL
suppression fields were blank. Treating blank as excluded discarded every edge.
The fix retains these rows only when both concepts are in the selected scope,
and records the relationship-flag policy. The resulting graph has 555,852 edges.
NLM describes the suppression field as not yet used in the
[technical documentation](https://www.nlm.nih.gov/research/umls/rxnorm/docs/techdoc.html).

## Observations, not acceptance benchmarks

| Measurement | Single-run observation |
| --- | --- |
| Build time | 5.402 s |
| Bundle size | 8,672,556 bytes |
| Load time, filesystem cache uncontrolled | 10.133 ms |
| Varied public lookup p50 / p99 | 13.896 / 16.653 ms |
| Varied ingredient-query p50 / p99 | 82.852 / 164.127 ms |

The query observations use 100 seeded varied identifiers per workload, not the
10,000-query full-release acceptance experiment. The query latency target is
**not met**. Cache state and other system activity were not isolated; peak RSS
was not measured. These numbers do not establish full-U.S. bundle size, cold-start
performance, clinical validity or a speedup over another backend.

This subset contains no RXNCUI history. The compiler's history support remains
synthetically tested, and the diff reports `history_available=false` here. Full
licensed-release/history validation, FDA/ATC adapters, memory-mapped execution
and PyPI publication remain pending.

## Reproduce offline after acquiring the public snapshot

Download the exact archive from NLM, verify the catalog checksum, and extract
RXNCONSO.RRF, RXNREL.RRF and RXNSAT.RRF into a local directory. In an environment
with rx-arrow installed, run from this checkout using a new output directory:

```sh
python scripts/validate_rxnorm.py --rxnorm-dir /path/to/rrf \
  --release 2026-12-07-prescribable --dataset-kind prescribable \
  --out /path/to/new-bundle --report /path/to/validation.json \
  --source-url https://download.nlm.nih.gov/rxnorm/RxNorm_full_prescribe_12072026.zip \
  --bench-iterations 100
```

The script does not download anything. Missing required source files or failed
assertions stop the validation. For a full licensed release, select
`--dataset-kind full` and observe its applicable source terms; sampled checks
still do not establish complete coverage of the release.

The public RxNorm data used here is provided by NLM. NLM does not endorse
rx-arrow and is not responsible for it. See [NLM terms and acknowledgements](https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html).
