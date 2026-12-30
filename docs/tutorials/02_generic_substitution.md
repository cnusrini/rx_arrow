# Brand and generic links

```python
from rx_arrow import RxGraph

with RxGraph.load("rx_bundle") as graph:
    print(graph.get_brand_generic_equivalents("300"))
    print(graph.get_ingredients("400"))
    print(graph.get_clinical_drugs("100"))
```

These are terminology relationships in the synthetic demonstration. They are not
substitution recommendations. FDA Orange Book TE joins, RLD status and dose-form
filtering are not implemented in v0.1. Ingredient equality alone must never be
presented as an FDA therapeutic-equivalence determination.
