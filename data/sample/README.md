# Synthetic offline fixtures

All records here are invented test data licensed Apache-2.0. Identifiers and
names are not an authoritative medication crosswalk. No PHI or licensed source
extracts are included. `TESTSRC` is an invented third-party source abbreviation.

The RRF files follow NLM's documented column counts, trailing delimiters and blank
ISPREF and relationship SUPPRESS values. They deliberately include canonical SBD
and display PSN atoms for one concept, synonyms, a conflicting NDC from another
source, suppression and language exclusions, MIN `has_part` links, a combination
clinical drug and pack traversal. `RXNCUI.RRF` contains an invented retirement
mapping for history tests.

`orange_book_sample.txt` uses an invented ten-column, tilde-delimited product
layout to exercise the parser's header-name mapping. The records intentionally
cover leading-zero identifiers, distinct AB suffixes, a blank TE code, a
non-AB code, multi-ingredient text and a discontinued product. These are
illustrative parser fixtures, not FDA records or a claim about actual product
equivalence.

The FDA and ATC files are format examples reserved for future adapters. The
Orange Book parser is a standalone reader in this contribution; bundle ingestion,
RxNorm matching and public therapeutic-equivalence queries remain out of scope.
