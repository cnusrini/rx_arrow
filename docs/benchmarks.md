# Benchmarks

From the repository root:

```sh
rx-arrow build --rxnorm-dir data/sample --rxnorm-release demo --out rx_bundle
python benchmarks/bench_vs_sqlite.py rx_bundle --iterations 100
rx-arrow bench rx_bundle --iterations 100
```

The comparison warms each backend and reports p50/p95/p99 for exact RxCUI-to-name
retrieval through equivalent SQL projections. SQLite uses an indexed in-memory
table; graph traversal and Pydantic object construction are not measured by that
comparison. The CLI benchmark does include the public lookup API cost.
Results include runtime/platform and dataset counts. Synthetic sample results do
not establish full-release latency, size or peak RSS. Memory benchmarking and
multi-hop comparisons remain pending. `results_sample.json` records actual local
measurements when generated, rather than invented target numbers.

The API benchmark script only explains the opt-in design; automated network
benchmarking is pending. No network requests run during tests or default benchmarks.
