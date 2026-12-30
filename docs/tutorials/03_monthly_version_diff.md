# Monthly version differences

```python
from rx_arrow import diff_bundles

result = diff_bundles("bundle_old", "bundle_new")
print(result.model_dump_json(indent=2))
```

Schema-2 bundles record language, source and suppression filters. Comparing
incompatible scopes raises `BundleError`; it cannot silently report filter
changes as retirement. Schema-1 bundles must be rebuilt.

`added` and `removed` are identifier changes within that exact compiled subset.
`retired` contains only removed identifiers confirmed by the newer release's
`RXNCUI.RRF`. That optional history file is streamed automatically when present.
Replacement chains and splits resolve to concepts in the newer subset, with
cycle and self-map handling. `replacement_source` identifies `RXNCUI.RRF`.

If history was not supplied, `history_available` is false and `notes` explicitly
states that retirement and remapping are unknown. An empty `retired` list in that
case is not evidence that no concepts retired. Ordinary RXNREL edges are not
substituted for the authoritative history file. RXNCUICHANGES and atom-archive
adapters, and a complete non-RXNORM source history, remain pending.
