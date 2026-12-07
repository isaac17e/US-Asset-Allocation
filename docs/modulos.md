# Shared modules

[README](../README.md) · [ETF optimizer](optimizador_etfs.md) · [Credit](credito.md) · [Market context](contexto_mercado.md) · [Tests](pruebas.md)

The old README opened with two independent pipelines that share a few support modules. Each pipeline runs end to end, prints tables to the console, writes an interactive Plotly HTML report and exports a JSON file. Code comments, console output and HTML reports are in Spanish. `contexto_mercado` is a third entry point: it is prepended to both HTML reports and it is runnable on its own. It is not a third optimizer. That wording is discussed in [texto a revisar](texto_a_revisar.md).

| File | Role |
|---|---|
| [`US Asset Manager.py`](../US%20Asset%20Manager.py) | **ETF allocation**: universe → factors → risk/return estimates → optimal weights. |
| [`Corp_FR_Optimization.py`](../Corp_FR_Optimization.py) | **IG corporate bonds (USD)**: issuer screening, ranking and minimum required yield by tenor. |
| [`risk_estimators.py`](../risk_estimators.py) | Covariance (EWMA + Ledoit-Wolf), Q→P correction, portfolio moments, Cornish-Fisher. |
| [`bs_pricing.py`](../bs_pricing.py) | Black-Scholes and Bjerksund-Stensland (American) option pricing. |
| [`price_cache.py`](../price_cache.py) | Per-ticker price cache with incremental download; Yahoo Finance prices (FMP only as fallback). |
| [`fmp_client.py`](../fmp_client.py) | Shared FMP HTTP client (throttling, retries, cache, plan-error detection). |
| [`pipeline_io.py`](../pipeline_io.py) | Env/CLI parameter resolution and the JSON output contract. |
| [`report_pdf.py`](../report_pdf.py) | Optional HTML → PDF export. |
| [`contexto_mercado/`](../contexto_mercado/) | **Market context**: period returns by region, sector, style, bonds, real estate and commodities. Prepended to both HTML reports and runnable on its own. |

`risk_estimators.py` is a hand-synced copy of the author's own AM-PM repository module. `python scripts/check_risk_estimators_sync.py` diffs the two files and does not modify either. See [pruebas](pruebas.md).

The **IG corporate bonds** label in the table is the old README's label. The screen can keep issuers below BBB- when the rating selection includes them. See [crédito](credito.md) and [texto a revisar](texto_a_revisar.md).
