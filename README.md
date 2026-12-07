# US Asset Allocation

Python tools that build US investment portfolios from live market data. Two independent pipelines share a few support modules. Each one runs end to end, prints tables to the console, writes an interactive Plotly HTML report and exports a JSON file.

> Code comments, console output and HTML reports are in Spanish.

| File | Role |
|---|---|
| [`US Asset Manager.py`](US%20Asset%20Manager.py) | **ETF allocation**: universe → factors → risk/return estimates → optimal weights. |
| [`Corp_FR_Optimization.py`](Corp_FR_Optimization.py) | **IG corporate bonds (USD)**: issuer screening, ranking and minimum required yield by tenor. |
| [`risk_estimators.py`](risk_estimators.py) | Covariance (EWMA + Ledoit-Wolf), Q→P correction, portfolio moments, Cornish-Fisher. |
| [`bs_pricing.py`](bs_pricing.py) | Black-Scholes and Bjerksund-Stensland (American) option pricing. |
| [`price_cache.py`](price_cache.py) | Per-ticker price cache with incremental download; Yahoo Finance prices (FMP only as fallback). |
| [`fmp_client.py`](fmp_client.py) | Shared FMP HTTP client (throttling, retries, cache, plan-error detection). |
| [`pipeline_io.py`](pipeline_io.py) | Env/CLI parameter resolution and the JSON output contract. |
| [`report_pdf.py`](report_pdf.py) | Optional HTML → PDF export. |
| [`contexto_mercado/`](contexto_mercado/) | **Market context**: period returns by region, sector, style, bonds, real estate and commodities. Prepended to both HTML reports and runnable on its own. |

## Quick start

```bash
pip install -r requirements.txt -c constraints.txt   # Python 3.10+

cp .env.example .env   # then add your own keys (.env is git-ignored)
#   FMP_API_KEY=...       required (both scripts)
#   FRED_API_KEY=...      required (Corp_FR_Optimization.py)
#   POLYGON_API_KEY=...   optional: option chains; without it, historical moments are used

python "US Asset Manager.py" --risk-profile moderado   # → portfolio_dashboard.html
python Corp_FR_Optimization.py                         # → reporte_portafolio_renta_fija.html
python -m contexto_mercado                            # → como_le_fue_al_mercado.html
```

### Bring your own API keys

This repository ships **code only: no market data and no credentials**. To run the pipelines you need your own keys:

| Provider | Used for | Needed by | Cost |
|---|---|---|---|
| [Financial Modeling Prep](https://site.financialmodelingprep.com/) | ETF universe, fundamentals, holdings | both scripts | Free tier available; some endpoints require a paid plan (the scripts detect this and fall back) |
| [FRED](https://fred.stlouisfed.org/docs/api/api_key.html) | Treasury risk-free curve | `Corp_FR_Optimization.py` | Free |
| [Polygon / Massive](https://massive.com/) | Option chains (implied moments) | `US Asset Manager.py` (optional) | Optional |

Keys are read from environment variables or `.env`, and are masked in logs and error messages (`redact_secrets` in `fmp_client.py`). Data returned by these providers is subject to their terms of use: do not commit or redistribute it (the `.gitignore` already excludes the generated reports and the `pipeline/` folder).

Parameters (profile, solver, thresholds, weights) live in the configuration block at the top of each script. Some FMP endpoints depend on your plan; if one is unavailable the script disables it and uses neutral or fallback values.

## 1. ETF allocation (`US Asset Manager.py`)

Orchestrated by `PassiveETFAllocationPipeline`:

1. **Universe**: ~50 core ETFs plus FMP screener candidates (liquidity filter, no leveraged/inverse). Near-duplicates (correlation ≥ 0.985) are removed.
2. **Factors (matrix B)**: Value, Growth, Momentum and Quality scores in [0, 1], from top-holdings fundamentals or, if the plan lacks `etf/holdings`, a returns-based style regression.
3. **Risk and return**:
   - Implied volatility, skewness and kurtosis from option chains (Bakshi-Kapadia-Madan), scaled to a common horizon (default 60 days).
   - Covariance Σ = D·R·D: implied vols adjusted from Q to P measure, EWMA correlation with Ledoit-Wolf shrinkage.
   - Expected return: 75% CAPM + 25% historical mean.
4. **Optimization**: maximize `μᵀw − ½λwᵀΣw` subject to full investment, a weight cap, minimum factor targets and a portfolio-beta band vs. SPY. An optional tail penalty (Cornish-Fisher expected shortfall) discourages fat tails. Solvers: `cvxpy` (default), `scipy` SLSQP, `qubo_sa`.
5. **Outputs**: console tables, `portfolio_dashboard.html`, and the pipeline JSON.

Profiles (`--risk-profile` or `RISK_PROFILE`):

| Profile | Style | Max weight | Beta band vs. SPY |
|---|---|---|---|
| `conservador` | Value + Quality, risk-averse (λ=8) | 15% | 0.60 – 0.80 |
| `moderado` (default → Crecimiento) | Growth + Momentum + Quality (λ=4) | 20% | 0.80 – 0.95 |
| `agresivo` (Momentum) | Growth + Momentum (λ=2) | 25% | ≥ 0.95 |

Useful environment variables: `RISK_FREE_RATE` (default 0.040), `USAA_HORIZON_DAYS` / `USAA_HORIZON_MONTHS` (7–400 days, default 60).

Prices: Yahoo Finance (`yfinance`) is the primary source and FMP is only a fallback when `FMP_API_KEY` is set. Each ticker's adjusted close is cached in `/workspace/pipeline/state/prices` and only the missing range is downloaded. `USAA_PRICE_CACHE_DIR` moves the cache, `USAA_PRICE_CACHE=off` disables it, and `USAA_PRICE_SOURCE` (`yahoo,fmp` default, `yahoo` or `fmp`) sets the source order.

## 2. IG corporate bonds (`Corp_FR_Optimization.py`)

`run_pipeline` in six steps:

1. **Risk-free curve**: Treasury nodes from FRED, PCHIP-interpolated.
2. **Solvency screen**: US non-financial companies, market cap ≥ USD 10bn, Debt/EBITDA ≤ 3.0x, EBITDA/Interest ≥ 2.5x, debt ≥ USD 2bn. Those two limits are baselines: the rating selection relaxes them just enough to reach its worst rating (e.g. BBB down to B+ → ≤ 6.0x and ≥ 1.75x); they are never tightened.
3. **Free cash flow**: increasing FCF or 3-year CAGR > 3%.
4. **Synthetic rating**: worse of an interest-coverage rating and a Debt/EBITDA rating (overridable with `MANUAL_RATING_OVERRIDES`). Issuers rated below BBB- survive only if the rating selection includes them.
5. **Credit score**: weighted Z-scores of coverage, leverage, FCF growth and rating; top `TOP_N` (25) issuers selected. Set the range with `RATING_CEILING` and `RATING_FLOOR` (e.g. `"BBB"` and `"B+"` keep BBB, BBB-, BB+, BB, BB-, B+); or give an exact list in `RATING_SELECTION`, which overrides them; all `None` keeps everything. Z-scores are computed over the whole universe before this filter. Minimum spreads per rating letter live in `MIN_SPREAD_BPS_BY_BUCKET` (BB 250 bp, B 400 bp are indicative).
6. **Weights and target yield**: Equal and Score weighting (15% cap); minimum yield for 3/5/10 years = `Rf + rating spread + tenor premium + score adjustment`.

`python Corp_FR_Optimization.py` always uses that fixed minimum. The optional market adjustment lives outside this file, in `python -m contexto_mercado.credito_oas`. It imports the same functions, runs the same pipeline, and — only with `--oas-mercado` or `USAA_OAS_MERCADO=on` — adds the gap, in basis points, between the ICE BofA OAS of the rating bucket and a reference (by default the median of the last 5 years, `USAA_OAS_VENTANA_ANIOS` from 5 to 10, or `USAA_OAS_REFERENCIA=YYYY-MM-DD`). The adjusted spread is floored at 0 and shown beside the fixed one. If FRED fails, the adjusted figure equals the fixed one and the report says so. That command also prepends the market-context boards (`USAA_CONTEXTO_MERCADO=off` skips them).

```bash
python Corp_FR_Optimization.py
python -m contexto_mercado.credito_oas
python -m contexto_mercado.credito_oas --oas-mercado
```

Outputs: console funnel and ranking, a Refinitiv checklist (buy if YTW ≥ target and OAS ≥ minimum), `reporte_portafolio_renta_fija.html` and the universe JSON. The OAS CLI adds the adjusted checklist line and the side-by-side table when the switch is on.

## 3. How the market did (`contexto_mercado`)

Spanish dashboard **Cómo le fue al mercado**: total returns (Yahoo adjusted close) by region, sector, style, bonds, real estate and commodities. Points 1 to 6 of the market-context package are a short rules-based summary, this board, credit spreads, equity-bond correlation, run memory, and government yield curves with a currency matrix.

`US Asset Manager.py` prepends the boards to the HTML it just wrote, and therefore to the PDF when `REPORT_PDF=1`. The credit script does not: `python -m contexto_mercado.credito_oas` does. They are not part of the optimizer. The credit ranking's fixed yields stay as they were unless that command is run with the OAS switch on. `USAA_CONTEXTO_MERCADO=off` skips the insert. A failed ticker or FRED series is named in the report and in the log; the report is still written. API keys are masked in those messages.

On its own:

```bash
python -m contexto_mercado
python -m contexto_mercado --solo resumen
python -m contexto_mercado --solo retornos
python -m contexto_mercado --solo margenes
python -m contexto_mercado --solo correlacion_vol
python -m contexto_mercado --solo memoria
python -m contexto_mercado --solo tasas_monedas
python -m contexto_mercado --hasta 2026-06-30 --inicio 2025-01-02 --fin 2025-12-31 --salida como_le_fue_al_mercado.html
```

Return columns are YTD, 1 month, 3 months and 12 months, closed on `--hasta` (default: today's date in New York). `--inicio` and `--fin` together add a **Personalizado** column; both flags are required. Months are calendar months. YTD starts from the last close of the previous year. Prices use the same on-disk cache as the optimizer (`USAA_PRICE_CACHE_DIR`, `USAA_PRICE_CACHE=off` to disable). This board does not call FMP or Polygon, even if `USAA_PRICE_SOURCE` says otherwise.

### Credit spreads

The second block, **Márgenes de crédito**, is the ICE BofA OAS (IG total, AAA, AA, A, BBB, HY total, BB, B, CCC) plus the 3/5/10-year Treasury (`DGS3`, `DGS5`, `DGS10`). OAS is shown in basis points; Treasury yields in percent; changes of both in basis points. There is a percentile versus the last 5 to 10 years and an SVG of the path. FRED has published only about three years of these OAS series since April 2026, so that percentile is `n/d` until the history reaches five years, and the report says so. The Treasury series still have a long history.

Download is the public CSV `https://fred.stlouisfed.org/graph/fredgraph.csv?id=...` (no key). If `FRED_API_KEY` is set, the observations API is tried first and the CSV is the fallback; the key is masked in logs. Series are cached under `/workspace/pipeline/state/fred` (`USAA_FRED_CACHE_DIR`, `USAA_FRED_CACHE=off` to disable).

### Equity-bond correlation and volatility

The third block is the rolling Pearson correlation of daily returns, SPY versus IEF (7–10 year Treasuries, the reference pair; both are already in the master list) and versus TLT (long Treasuries, also in the list), in 63- and 252-session windows. It plots up to about ten years when the prices exist, and shows the latest value and its change over the same windows as the return board. VIX comes from Yahoo `^VIX`, with FRED `VIXCLS` as fallback: level, change, percentile and a chart. The 21-day realized volatility of SPY (daily standard deviation times √252) sits next to it. A short Spanish note describes what a negative or positive correlation means for a mix, and, if `portfolio_latest.json` exists, prints the portfolio volatility that run already stored. It does not recompute the optimizer or the credit screen.

ETFs are the ones already in `MASTER_ETF_LIST`, except **EWU** (iShares MSCI United Kingdom), the liquid proxy for the UK because the master list has no UK equity ETF. Large cap is SPY (S&P 500) and small cap is IWM (Russell 2000). The full map, including that note, is `contexto_mercado/catalogo.py`. Megatrend ETFs (SMH, ARKK, and the rest) are left out: they are not a region, GICS sector, style, bond, real-estate or commodity sleeve.

### Run memory

The fourth block, **Memoria entre corridas**, reads the JSON the two pipelines already write and copies a snapshot into `USAA_MEMORIA_DIR` (default `/workspace/pipeline/memoria`, one JSON file per run). It does not recompute weights or metrics. Per profile it shows which ETFs entered or left, the largest weight changes, and the change in expected return, volatility and Sharpe when those fields are in the file. For credit it shows which issuers entered or left and how the minimum yields moved.

Those minimum yields are not in `corp_fr_*.json`. They are read from the heatmap in the latest `reporte_portafolio_renta_fija.html` (`USAA_CREDITO_HTML` points somewhere else) and kept in the memory folder only when that HTML matches a credit JSON that is already on disk and is at least as new as the HTML. If the HTML is missing, does not match, or was overwritten before this block ran, the cell is `n/d` and the report says so. The credit script writes its JSON after the HTML, so the run in progress is archived the next time the block is built.

**Cómo le habría ido al portafolio recomendado anterior** applies the previous run's weights to Yahoo adjusted closes from that date through `--hasta`: buy-and-hold, and a monthly rebalance back to the same weights. SPY and a 60/40 SPY–AGG mix (both in the master list) are the benchmarks. Several past runs are a table. The note in the report says it is a simulation without costs. With nothing saved yet, the block says **Sin corrida anterior** and the report still gets written.

```bash
python -m contexto_mercado --solo memoria
```

### Automatic summary

The block at the top, **Resumen**, is three to six Spanish sentences written by fixed rules from the four blocks below. It does not call a language model and it does not download anything by itself. It says which categories rose and fell the most in the main period (YTD when that column has a return, otherwise 12 months, 3 months, 1 month or the custom range), whether IG and HY spreads widened or tightened and by how many basis points, the VIX level, its change, its percentile and SPY's 21-day realized volatility, whether the SPY–IEF correlation changed sign or crossed an absolute threshold, and, when a previous run is on disk, the largest portfolio weight change. When the currency block has data, it also says whether the dollar strengthened or weakened against that basket.

A move is called a widening or a tightening only from `USAA_UMBRAL_ENSANCHE_PB` (default 10). A VIX increase is called a jump only from `USAA_UMBRAL_SALTO_VIX` (default 3 points). The correlation is past the extreme threshold from `USAA_UMBRAL_CORR_EXTREMO` (default 0.50). Below those lines the sentence still reports the number. A missing input drops that sentence; the block still renders. There is no house view in the rules. The box **Visión de Isaac: (por completar)** is filled by `USAA_VISION_ISAAC` or, if that is empty, by the text file in `USAA_VISION_ARCHIVO`.

```bash
python -m contexto_mercado --solo resumen
```

### Yield curves and currencies

The last block, **Curvas de tasas y monedas**, sits after run memory. It shows 2, 5, 10 and 30 year yields for the United States (FRED `DGS2`, `DGS5`, `DGS10`, `DGS30`, daily), Germany and the United Kingdom, the curve today against the start of the year, and the path of each 10-year yield.

Germany is the Bundesbank daily yield on listed Federal securities (`BBSIS`, no key). If that series stops short of the report date, the block switches to the ECB AAA euro-area Svensson spot curve and labels it as a proxy. The United Kingdom is the Bank of England nominal gilt spot curve, month-end, from the public GLC workbook. If either country fails, the FRED monthly long-term yield is the fallback (`IRLTLT01DEM156N`, `IRLTLT01GBM156N`) and the other tenors are `n/d`. Each row names the source and the frequency.

The currency section uses Yahoo (`EURUSD=X` and the other pairs). A positive number means that currency rose in dollar terms; inverted Yahoo quotes such as `USDJPY=X` are flipped first. The cross matrix is the main period (YTD when that column has a print). For unhedged single-currency ETFs the USD return is split into an approximate local return and a currency effect, using the ETF's main currency: VGK euro, EWU sterling, EWJ yen, FXI Hong Kong dollar (the shares trade in Hong Kong), INDA rupee, EWZ real. EFA and EEM are baskets, and EMB is dollar debt, so they are not split. Colombia's peso is left out: no ETF in the repo has it as a main currency. The summary adds one sentence on whether the dollar strengthened or weakened against the equal-weighted basket. A failed source is `n/d` plus a warning.

```bash
python -m contexto_mercado --solo tasas_monedas
```

## Pipeline JSON

Both scripts write `*_latest.json` plus a timestamped copy (UTF-8, atomic write, Bogotá timestamps). A write failure only prints a warning.

| Script | Directory (env var) | Files |
|---|---|---|
| `US Asset Manager.py` | `PORTFOLIO_OUT_DIR` | `portfolio_latest.json`, `portfolio_us_asset_manager_<timestamp>.json` |
| `Corp_FR_Optimization.py` | `UNIVERSE_OUT_DIR` | `corp_fr_latest.json`, `corp_fr_<timestamp>.json` |

## Tests and tools

```bash
python -m unittest discover -s tests          # offline, no network
python scripts/sweep_tail_penalty.py          # sweep the tail-penalty γ per profile (real data)
python scripts/check_risk_estimators_sync.py  # diff risk_estimators.py against the AM-PM copy
```

Browser report checks need `requirements-dev.txt` and `playwright install chromium` (set `SKIP_BROWSER_TESTS=1` to skip). Set `REPORT_PDF=1` to also export the reports as PDF.

`risk_estimators.py` is a hand-synced copy of the author's own AM-PM repository module.

## Disclaimer

This project is for **educational and research purposes only** and is **not investment advice**, an offer, or a solicitation to buy or sell any security. Model outputs depend on third-party data that may be incomplete or delayed, and on assumptions that may not hold. Past performance does not guarantee future results. You are solely responsible for any investment decision; consult a licensed financial professional first. The software is provided "as is", without warranty of any kind.

Synthetic ratings are a quantitative proxy and do not replace S&P, Moody's or Fitch ratings. Third-party data providers are not affiliated with or endorsing this project.

## License

[MIT](LICENSE) © 2026 Isaac Echeverri. The license covers this code only; data from third-party providers remains subject to their own terms.
