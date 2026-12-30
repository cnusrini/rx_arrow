# Benchmarks

From the repository root:

```sh
rx-arrow build --rxnorm-dir data/sample --rxnorm-release demo --out rx_bundle
python benchmarks/bench_vs_sqlite.py rx_bundle --iterations 100 --seed 0
rx-arrow bench rx_bundle --iterations 100 --seed 0
```

The comparison validates backend result equivalence, then reports p50/p95/p99
for seeded varied RxCUI-to-name retrieval through equivalent SQL projections. SQLite uses an indexed in-memory
table; graph traversal and Pydantic object construction are not measured by that
comparison. The CLI benchmark includes public API/model cost and reports lookup and
ingredient traversal separately. It shuffles all available identifiers in seeded
cycles instead of repeatedly timing one concept; it reports the number of unique
queries, percentiles and aggregate-wall-time throughput.
Results include runtime/platform and dataset counts. Synthetic sample results do
not establish full-release latency, size or peak RSS. Full-scale memory benchmarking, an indexed memory-mapped backend and
SQLite multi-hop comparisons remain pending. A real public prescribable-subset snapshot was validated; see [validation](validation.md).
The full licensed release and external memory-mapped prototype were not available. `results_sample.json` records actual local
measurements when generated, rather than invented target numbers.

The API benchmark script only explains the opt-in design; automated network
benchmarking is pending. No network requests run during tests or default benchmarks.
