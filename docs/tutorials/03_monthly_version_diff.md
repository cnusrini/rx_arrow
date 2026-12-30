# Monthly version differences

```python
from rx_arrow import diff_bundles

result = diff_bundles("bundle_old", "bundle_new")
print(result.model_dump_json(indent=2))
```

The result lists added and retired identifiers relative to each compiled subset,
and explicit `replaced_by` relationships present in the newer bundle. Use matching
language/suppression settings when comparing. Full RxNorm remapping history needs
additional source files and is pending; absence in a subset does not prove a
concept is globally obsolete.
