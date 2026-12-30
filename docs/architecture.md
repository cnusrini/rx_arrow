# Architecture

The compiler reads each RRF file line by line into bounded Arrow batches, filters
English and configured SUPPRESS values, then uses a temporary DuckDB database
with a 256 MB execution memory limit and disk spill for deduplication. This limit
is not a process RSS guarantee. A same-filesystem rename publishes the completed
bundle only after every output file is written. Existing outputs are rejected.

Tables are `concepts`, `relationships`, `attributes`, `ndc_map`, `orange_book` and
`atc_map`. Every Parquet schema embeds schema version, release identifiers and UTC
build time. The manifest lists implemented source capabilities and invalid NDC
attribute counts. Orange Book and ATC tables are empty reserved schemas in v0.1.

The engine validates columns and provenance and registers lazy DuckDB Parquet
views. Parameter-bound queries resolve concepts. Recursive CTEs traverse selected
ingredient and pack edges to a bounded depth; relations are directed from RXCUI2
to RXCUI1 as defined by [NLM](https://www.nlm.nih.gov/research/umls/rxnorm/docs/2012/rxnorm_doco_full_2012-2.html).
Use one graph connection per thread and close it or use a context manager.

Compressed Parquet pages require decoding. `memory_map=True` alone would not make
these arrays zero-copy, as [Arrow documents](https://arrow.apache.org/docs/python/parquet/parquet.html).
An optional uncompressed Arrow IPC execution format is a possible future design.
