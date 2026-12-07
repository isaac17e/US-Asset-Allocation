# Tests and tools

[README](../README.md) · [Modules](modulos.md) · [Outputs](salidas.md) · [Environment variables](variables_de_entorno.md)

```bash
python -m unittest discover -s tests          # offline, no network
python scripts/sweep_tail_penalty.py          # sweep the tail-penalty γ per profile (real data)
python scripts/check_risk_estimators_sync.py  # diff risk_estimators.py against the AM-PM copy
```

`python -m unittest discover -s tests` does not use the network.

`scripts/sweep_tail_penalty.py` sweeps the tail-penalty γ per profile on real data. It needs `FMP_API_KEY`. `POLYGON_API_KEY` is optional. Flags on that script: `--gammas` (default `0,0.5,1,2,4`) and `--profiles`.

`scripts/check_risk_estimators_sync.py` diffs [`risk_estimators.py`](../risk_estimators.py) against the author's AM-PM copy, function by function. It reports; it does not modify either file. Pass the other path as an argument or set `AM_PM_RISK_ESTIMATORS`. The script's default path is `/workspace/AM-PM-Architecture/risk_estimators.py`. `--strict` exits 1 when a function present in both files differs. `risk_estimators.py` is a hand-synced copy of that module.

Browser report checks need [`requirements-dev.txt`](../requirements-dev.txt) and `playwright install chromium` (set `SKIP_BROWSER_TESTS=1` to skip). Set `REPORT_PDF=1` to also export the reports as PDF. The PDF helper is [`report_pdf.py`](../report_pdf.py): it reads an HTML file and can write `--out`, with `--layout a4` or `single`, and `--landscape`.

Generated HTML and PDF reports are git-ignored. See [salidas](salidas.md).
