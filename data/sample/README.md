# Synthetic offline fixtures

All records here are invented test data licensed Apache-2.0. Identifiers and
names are not an authoritative medication crosswalk. No PHI or licensed source
extracts are included. TESTSRC is an invented third-party source abbreviation.

The RRF files follow NLM's documented column counts, trailing delimiters and blank
ISPREF and relationship SUPPRESS values. They deliberately include canonical SBD and display PSN atoms for
one concept, synonyms, a conflicting NDC from another source, suppression and
language exclusions, MIN has_part links, a combination clinical drug and pack
traversal. RXNCUI.RRF contains an invented retirement mapping for history tests.

ndc_product_sample.txt is an invented 20-column, tab-delimited FDA product-file
fixture. It includes the raw ACTIVE_NUMERATOR_STRENGTH and ACTIVE_INGRED_UNIT
headers, leading-zero identifiers, and blank nullable values. The standalone
product-row parser consumes this fixture without changing bundle schemas or
integrating FDA metadata into the compiler.

The FDA package and ATC files remain format examples for future adapters; they
are not ingested by the current compiler. Fixtures test parser/query behavior;
they do not replace validation against a licensed real monthly release.
