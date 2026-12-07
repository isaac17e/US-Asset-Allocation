# Data sources and API keys

[README](../README.md) · [ETF optimizer](optimizador_etfs.md) · [Credit](credito.md) · [Market context](contexto_mercado.md) · [Environment variables](variables_de_entorno.md)

## Bring your own API keys

This repository ships **code only: no market data and no credentials**. To run the pipelines you need your own keys. Copy [`.env.example`](../.env.example) to `.env` (git-ignored) and fill in your own values. Never commit real keys.

| Provider | Used for | Needed by | Cost |
|---|---|---|---|
| [Financial Modeling Prep](https://site.financialmodelingprep.com/) | ETF universe, fundamentals, holdings | both scripts | Free tier available; some endpoints require a paid plan (the scripts detect this and fall back) |
| [FRED](https://fred.stlouisfed.org/docs/api/api_key.html) | Treasury risk-free curve | `Corp_FR_Optimization.py` | Free |
| [Polygon / Massive](https://massive.com/) | Option chains (implied moments) | `US Asset Manager.py` (optional) | Optional |

```bash
# FMP_API_KEY=...       required (both scripts)
# FRED_API_KEY=...      required (Corp_FR_Optimization.py)
# POLYGON_API_KEY=...   optional: option chains; without it, historical moments are used
```

Keys are read from environment variables or `.env`, and are masked in logs and error messages (`redact_secrets` in [`fmp_client.py`](../fmp_client.py)). Data returned by these providers is subject to their terms of use: do not commit or redistribute it (the [`.gitignore`](../.gitignore) already excludes the generated reports and the `pipeline/` folder).

Parameters (profile, solver, thresholds, weights) live in the configuration block at the top of each script. Some FMP endpoints depend on your plan; if one is unavailable the script disables it and uses neutral or fallback values.

The table above is the old README's provider list. It does not mention two paths that the market-context package uses without a key. Those paths are documented in [contexto de mercado](contexto_mercado.md) and noted in [texto a revisar](texto_a_revisar.md):

- Credit-spread and Treasury series for the boards can come from the public FRED CSV. If `FRED_API_KEY` is set, the observations API is tried first and the CSV is the fallback.
- The return board, the correlation board and the currency matrix use Yahoo Finance. They do not call FMP or Polygon.

## Prices

Yahoo Finance (`yfinance`) is the primary source and FMP is only a fallback when `FMP_API_KEY` is set. Each ticker's adjusted close is cached in `/workspace/pipeline/state/prices` and only the missing range is downloaded. `USAA_PRICE_CACHE_DIR` moves the cache, `USAA_PRICE_CACHE=off` disables it, and `USAA_PRICE_SOURCE` (`yahoo,fmp` default, `yahoo` or `fmp`) sets the source order.

That paragraph is the ETF pipeline's price rule. The market-context board uses the same on-disk cache and does not follow `USAA_PRICE_SOURCE` into FMP or Polygon. See [optimizador de ETFs](optimizador_etfs.md).

## FRED caches

Download of the OAS and Treasury series used by the boards is the public CSV `https://fred.stlouisfed.org/graph/fredgraph.csv?id=...` (no key). If `FRED_API_KEY` is set, the observations API is tried first and the CSV is the fallback; the key is masked in logs. Series are cached under `/workspace/pipeline/state/fred` (`USAA_FRED_CACHE_DIR`, `USAA_FRED_CACHE=off` to disable).

FRED has published only about three years of these OAS series since April 2026, so the 5-to-10-year percentile is `n/d` until the history reaches five years, and the report says so. The Treasury series still have a long history. Germany (Bundesbank `BBSIS`, then an ECB proxy) and the United Kingdom (Bank of England GLC workbook, then a FRED monthly fallback) are described in [contexto de mercado](contexto_mercado.md).

The credit script's risk-free curve is a separate FRED pull (Treasury nodes, PCHIP-interpolated) and does require `FRED_API_KEY`. See [crédito](credito.md).
