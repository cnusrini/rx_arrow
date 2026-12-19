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
