# NDC normalization

```python
from rx_arrow import normalize_ndc

assert normalize_ndc("1234-5678-90") == "01234567890"
```

Supported patterns are 4-4-2, 5-3-2, 5-4-1 and 5-4-2, plus bare NDC-11.
Bare NDC-10, Excel-truncated values and GTINs raise InvalidNdcError; segment
information cannot reliably be recovered by guessing. Preserve string values.
Use `graph.ndc_to_concept(code)` for normalized `SAB=RXNORM` attribute associations only, even in all-source bundles. Use
`graph.rxcui_to_ndcs(rxcui, active_only=False)` to see associations with unknown
marketing status; `active_only=True` (the default) raises `UnsupportedCapabilityError` because FDA marketing status is not available. Unknown status is not silently reported as an empty active-package list.
