# Changelog

## Unreleased

### Correctness and compatibility

- Rank canonical RxNorm term types before display/synonym atoms; do not use the
  unfilled `ISPREF` field to choose a concept's name or type.
- Derive NDC associations exclusively from `SAB=RXNORM` attributes, even when
  third-party vocabularies are explicitly included in the build.
- Raise `UnsupportedCapabilityError` for `rxcui_to_ndcs(active_only=True)` until
  FDA marketing status is implemented. `active_only=False` returns associations
  with unknown status explicitly.
- Follow MIN `has_part` edges and clinical-drug `has_ingredients` edges.
- Require matching build filters for diffs. Separate subset removals from
  confirmed retirement; ingest optional `RXNCUI.RRF` and resolve replacement
  chains/splits with cycle handling and explicit missing-history reporting.
- Bump the bundle schema to **2**: rebuild schema-1 bundles. Add recorded source,
  language and suppression filters plus SHA-256 hashes of the actual source
  bytes consumed. Persist the evidence in every output Parquet file.
- Default to `RXNORM` source rows. Other sources require explicit selection and
  may have additional redistribution restrictions.
- Raise the supported minimum to Typer 0.26.0 and Rich 13.8.0. Add a minimum
  dependency CI job without a Click compatibility cap.
- Benchmark varied seeded identifiers and report separate lookup/ingredient
  latency percentiles; validate SQL baseline result equivalence before timing.

These changes are tested against synthetic records and sampled independent raw-file
expectations from NLM’s real December 2026 prescribable subset. Real-data validation
also found and fixed empty RXNREL.SUPPRESS flags discarding all edges; blank flags
now use the filtered concept-endpoint scope. Full licensed-release/history
validation, an indexed memory-mapped query backend, FDA/ATC adapters,
full-scale benchmark acceptance and PyPI publication remain pending.

## Initial v0.1 development

Established source packaging, a streaming three-file RRF compiler, DuckDB-backed
queries, synthetic offline fixtures, multi-platform CI, hosted documentation,
contribution guidelines and a built-wheel CLI smoke test. This entry does not
imply a published PyPI release or a release tag.
