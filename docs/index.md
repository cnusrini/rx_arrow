# rx-arrow

A Python 3.10+ offline terminology library using Arrow/Parquet and DuckDB.
Install from the repository with `python -m pip install -e ".[dev]"`.

```sh
rx-arrow build --rxnorm-dir data/sample --rxnorm-release demo --out rx_bundle
rx-arrow lookup 200 --bundle rx_bundle
rx-arrow lookup 1234-5678-90 --ndc --bundle rx_bundle
rx-arrow info rx_bundle
rx-arrow bench rx_bundle
```

The examples are invented records, not medication guidance. See [status](status.md)
for implemented features and limitations. PyPI publication is pending.
