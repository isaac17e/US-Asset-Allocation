# ETF allocation (`US Asset Manager.py`)

[README](../README.md) · [Data sources](fuentes_de_datos.md) · [Environment variables](variables_de_entorno.md) · [Outputs](salidas.md) · [Modules](modulos.md)

[`US Asset Manager.py`](../US%20Asset%20Manager.py) is the ETF allocation pipeline: universe, then factors, then risk and return estimates, then optimal weights. Orchestrated by `PassiveETFAllocationPipeline`.

Parameters (profile, solver, thresholds, weights) live in the configuration block at the top of the script. Some FMP endpoints depend on your plan; if one is unavailable the script disables it and uses neutral or fallback values.

1. **Universe**: ~50 core ETFs plus FMP screener candidates (liquidity filter, no leveraged/inverse). Near-duplicates (correlation ≥ 0.985) are removed.
2. **Factors (matrix B)**: Value, Growth, Momentum and Quality scores in [0, 1], from top-holdings fundamentals or, if the plan lacks `etf/holdings`, a returns-based style regression.
3. **Risk and return**:
   - Implied volatility, skewness and kurtosis from option chains (Bakshi-Kapadia-Madan), scaled to a common horizon (default 60 days).
   - Covariance Σ = D·R·D: implied vols adjusted from Q to P measure, EWMA correlation with Ledoit-Wolf shrinkage.
   - Expected return: 75% CAPM + 25% historical mean.
4. **Optimization**: maximize `μᵀw − ½λwᵀΣw` subject to full investment, a weight cap, minimum factor targets and a portfolio-beta band vs. SPY. An optional tail penalty (Cornish-Fisher expected shortfall) discourages fat tails. Solvers: `cvxpy` (default), `scipy` SLSQP, `qubo_sa`.
5. **Outputs**: console tables, `portfolio_dashboard.html`, and the pipeline JSON. The market-context boards are prepended to the HTML this script just wrote, and therefore to the PDF when `REPORT_PDF=1`. They are not part of the optimizer. `USAA_CONTEXTO_MERCADO=off` skips the insert. See [Market context](contexto_mercado.md) and [Outputs](salidas.md).

## Profiles

Profiles (`--risk-profile` or `RISK_PROFILE`):

| Profile | Style | Max weight | Beta band vs. SPY |
|---|---|---|---|
| `conservador` | Value + Quality, risk-averse (λ=8) | 15% | 0.60 – 0.80 |
| `moderado` (default → Crecimiento) | Growth + Momentum + Quality (λ=4) | 20% | 0.80 – 0.95 |
| `agresivo` (Momentum) | Growth + Momentum (λ=2) | 25% | ≥ 0.95 |

Useful environment variables: `RISK_FREE_RATE` (default 0.040), `USAA_HORIZON_DAYS` / `USAA_HORIZON_MONTHS` (7–400 days, default 60). The full list is in [variables de entorno](variables_de_entorno.md).

## Prices

Yahoo Finance (`yfinance`) is the primary source and FMP is only a fallback when `FMP_API_KEY` is set. Each ticker's adjusted close is cached in `/workspace/pipeline/state/prices` and only the missing range is downloaded. `USAA_PRICE_CACHE_DIR` moves the cache, `USAA_PRICE_CACHE=off` disables it, and `USAA_PRICE_SOURCE` (`yahoo,fmp` default, `yahoo` or `fmp`) sets the source order.

The same cache is used by the market-context return board. That board does not call FMP or Polygon, even if `USAA_PRICE_SOURCE` says otherwise: [contexto de mercado](contexto_mercado.md).

```bash
python "US Asset Manager.py" --risk-profile moderado   # → portfolio_dashboard.html
```
