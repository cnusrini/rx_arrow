# Data sources

For real RxNorm releases, follow [NLM access instructions](https://www.nlm.nih.gov/research/umls/rxnorm/docs/rxnormfiles.html),
accept any applicable terms, and extract RXNCONSO.RRF, RXNREL.RRF and RXNSAT.RRF
into one directory. Pass the actual release identifier to `rx-arrow build`.
Do not commit downloaded releases or credentials. Tests use invented fixtures.

FDA NDC Directory and Orange Book source adapters are pending. Consult the
[FDA NDC Directory](https://www.fda.gov/drugs/drug-approvals-and-databases/national-drug-code-directory)
and [Orange Book](https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files)
for current access and source definitions. The `fetch-fda` command explicitly exits
with a not-implemented message; no archive authenticity verification is claimed.

WHO ATC data must be obtained under applicable licensing terms. Public availability
does not imply permission to redistribute a complete classification. The included
ATC-format example is invented and is not ingested by v0.1.

## Source scope and sharing

By default, `rx-arrow build` includes only `SAB=RXNORM` rows. Use repeated
`--source RXNORM --source OTHER` options for an explicit selection, or
`--all-sources` for all SABs. The Python API accepts `sources=("RXNORM",)` by
default and `sources=None` only as an explicit all-source selection.

A full release can contain third-party vocabularies. Compiling it does not grant
redistribution permission. Review NLM and each selected source's terms before
sharing a bundle; the compiler records this warning and warns on non-RXNORM
selection. RXNORM-only filtering is not a blanket license grant either.

Keep optional `RXNCUI.RRF` beside the three required RRF files to enable
source-backed retirement/remapping comparisons. The manifest records included
history files, source hashes and all build filters. Raw licensed releases and
compiled real bundles should remain outside version control.
