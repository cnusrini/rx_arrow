# Architecture

The compiler reads each RRF file line by line into bounded Arrow batches, filters
English, configured SUPPRESS values and selected source abbreviations, then uses a temporary DuckDB database
with a 256 MB execution memory limit and disk spill for deduplication. This limit
is not a process RSS guarantee. A same-filesystem rename publishes the completed
bundle only after every output file is written. Existing outputs are rejected.

Tables are `concepts`, `relationships`, `attributes`, `ndc_map`, `orange_book` and
`atc_map`, plus `history` for optional RXNCUI retirement records. Schema version
**2** requires a rebuild of older bundles. Every Parquet schema embeds release
identifiers, UTC build time, normalized build filters and SHA-256 source hashes. The manifest lists implemented source capabilities and invalid NDC
attribute counts. Orange Book and ATC tables are empty reserved schemas in v0.1.

The engine validates columns and provenance and registers lazy DuckDB Parquet
views. Parameter-bound queries resolve concepts. Recursive CTEs traverse selected
ingredient and pack edges to a bounded depth; relations are directed from RXCUI2
to RXCUI1 as defined by [NLM](https://www.nlm.nih.gov/research/umls/rxnorm/docs/2012/rxnorm_doco_full_2012-2.html).
Use one graph connection per thread and close it or use a context manager.

Compressed Parquet pages require decoding. `memory_map=True` alone would not make
these arrays zero-copy, as [Arrow documents](https://arrow.apache.org/docs/python/parquet/parquet.html).
An optional uncompressed Arrow IPC execution format is a possible future design.

Canonical RXNORM term types are ranked ahead of PSN/SY display atoms; the unfilled
ISPREF column is retained as raw source data but is not used to select a concept.
NDC associations use RXNORM attributes exclusively. MIN ingredient traversal
includes `has_part` and clinical combinations include `has_ingredients`.

Source hashes cover the exact raw bytes consumed, including excluded rows and
line endings, and are computed while parsing rather than by loading files into
memory. They identify inputs; they do not authenticate the publisher or prove
that derived data may be redistributed. `RXNORM` is the default SAB scope.
Non-RXNORM sources require explicit selection and may impose additional terms.

RXNREL.SUPPRESS is blank in the December 2026 prescribable release. Blank flags
are retained using the selected concept endpoints; explicit relationship flags
are filtered normally. Dangling or excluded-concept edges are removed. The
manifest records this relationship-flag policy.
