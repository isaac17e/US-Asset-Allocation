# How the market did (`contexto_mercado`)

[README](../README.md) · [Credit](credito.md) · [ETF optimizer](optimizador_etfs.md) · [Data sources](fuentes_de_datos.md) · [Environment variables](variables_de_entorno.md) · [Outputs](salidas.md)

Spanish dashboard **Cómo le fue al mercado**: total returns (Yahoo adjusted close) by region, sector, style, bonds, real estate and commodities. The package is [`contexto_mercado/`](../contexto_mercado/).

The HTML page shows six blocks, in this order (`fragmentos_del_informe`):

1. **Resumen** — a short rules-based summary.
2. **Retornos** — this board (region, sector, style, bonds, real estate, commodities).
3. **Márgenes de crédito** — credit spreads.
4. **Correlación y volatilidad** — equity-bond correlation.
5. **Memoria entre corridas** — run memory.
6. **Curvas de tasas y monedas** — government yield curves with a currency matrix.

The old README listed those same six as "points 1 to 6" starting with the summary, and later called margins "the second block". The package docstring numbers them in yet another order. Both wordings are kept below; the clash is spelled out in [texto a revisar](texto_a_revisar.md).

`US Asset Manager.py` prepends the boards to the HTML it just wrote, and therefore to the PDF when `REPORT_PDF=1`. The credit script does not: `python -m contexto_mercado.credito_oas` does. They are not part of the optimizer. The credit ranking's fixed yields stay as they were unless that command is run with the OAS switch on. `USAA_CONTEXTO_MERCADO=off` skips the insert. A failed ticker or FRED series is named in the report and in the log; the report is still written. API keys are masked in those messages.

## On its own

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

`--solo` accepts `todo` (default), `resumen`, `retornos`, `margenes`, `correlacion_vol`, `memoria` or `tasas_monedas`.

Return columns are YTD, 1 month, 3 months and 12 months, closed on `--hasta` (default: today's date in New York). `--inicio` and `--fin` together add a **Personalizado** column; both flags are required. Months are calendar months. YTD starts from the last close of the previous year. Prices use the same on-disk cache as the optimizer (`USAA_PRICE_CACHE_DIR`, `USAA_PRICE_CACHE=off` to disable). This board does not call FMP or Polygon, even if `USAA_PRICE_SOURCE` says otherwise.

## Credit spreads

The second block, **Márgenes de crédito**, is the ICE BofA OAS (IG total, AAA, AA, A, BBB, HY total, BB, B, CCC) plus the 3/5/10-year Treasury (`DGS3`, `DGS5`, `DGS10`). OAS is shown in basis points; Treasury yields in percent; changes of both in basis points. There is a percentile versus the last 5 to 10 years and an SVG of the path. FRED has published only about three years of these OAS series since April 2026, so that percentile is `n/d` until the history reaches five years, and the report says so. The Treasury series still have a long history.

Download is the public CSV `https://fred.stlouisfed.org/graph/fredgraph.csv?id=...` (no key). If `FRED_API_KEY` is set, the observations API is tried first and the CSV is the fallback; the key is masked in logs. Series are cached under `/workspace/pipeline/state/fred` (`USAA_FRED_CACHE_DIR`, `USAA_FRED_CACHE=off` to disable).

The optional shift of the credit script's minimum yield, using these same OAS series, is [credito.md](credito.md). It is not part of this board.

## Equity-bond correlation and volatility

The third block is the rolling Pearson correlation of daily returns, SPY versus IEF (7–10 year Treasuries, the reference pair; both are already in the master list) and versus TLT (long Treasuries, also in the list), in 63- and 252-session windows. It plots up to about ten years when the prices exist, and shows the latest value and its change over the same windows as the return board. VIX comes from Yahoo `^VIX`, with FRED `VIXCLS` as fallback: level, change, percentile and a chart. The 21-day realized volatility of SPY (daily standard deviation times √252) sits next to it. A short Spanish note describes what a negative or positive correlation means for a mix, and, if `portfolio_latest.json` exists, prints the portfolio volatility that run already stored. It does not recompute the optimizer or the credit screen.

ETFs are the ones already in `MASTER_ETF_LIST`, except **EWU** (iShares MSCI United Kingdom), the liquid proxy for the UK because the master list has no UK equity ETF. Large cap is SPY (S&P 500) and small cap is IWM (Russell 2000). The full map, including that note, is [`contexto_mercado/catalogo.py`](../contexto_mercado/catalogo.py). Megatrend ETFs (SMH, ARKK, and the rest) are left out: they are not a region, GICS sector, style, bond, real-estate or commodity sleeve.

## Run memory

The fourth block, **Memoria entre corridas**, reads the JSON the two pipelines already write and copies a snapshot into `USAA_MEMORIA_DIR` (default `/workspace/pipeline/memoria`, one JSON file per run). It does not recompute weights or metrics. Per profile it shows which ETFs entered or left, the largest weight changes, and the change in expected return, volatility and Sharpe when those fields are in the file. For credit it shows which issuers entered or left and how the minimum yields moved.

Those minimum yields are not in `corp_fr_*.json`. They are read from the heatmap in the latest `reporte_portafolio_renta_fija.html` (`USAA_CREDITO_HTML` points somewhere else) and kept in the memory folder only when that HTML matches a credit JSON that is already on disk and is at least as new as the HTML. If the HTML is missing, does not match, or was overwritten before this block ran, the cell is `n/d` and the report says so. The credit script writes its JSON after the HTML, so the run in progress is archived the next time the block is built.

**Cómo le habría ido al portafolio recomendado anterior** applies the previous run's weights to Yahoo adjusted closes from that date through `--hasta`: buy-and-hold, and a monthly rebalance back to the same weights. SPY and a 60/40 SPY–AGG mix (both in the master list) are the benchmarks. Several past runs are a table. The note in the report says it is a simulation without costs. With nothing saved yet, the block says **Sin corrida anterior** and the report still gets written.

```bash
python -m contexto_mercado --solo memoria
```

## Automatic summary

The block at the top, **Resumen**, is three to six Spanish sentences written by fixed rules from the four blocks below. It does not call a language model and it does not download anything by itself. It says which categories rose and fell the most in the main period (YTD when that column has a return, otherwise 12 months, 3 months, 1 month or the custom range), whether IG and HY spreads widened or tightened and by how many basis points, the VIX level, its change, its percentile and SPY's 21-day realized volatility, whether the SPY–IEF correlation changed sign or crossed an absolute threshold, and, when a previous run is on disk, the largest portfolio weight change. When the currency block has data, it also says whether the dollar strengthened or weakened against that basket.

A move is called a widening or a tightening only from `USAA_UMBRAL_ENSANCHE_PB` (default 10). A VIX increase is called a jump only from `USAA_UMBRAL_SALTO_VIX` (default 3 points). The correlation is past the extreme threshold from `USAA_UMBRAL_CORR_EXTREMO` (default 0.50). Below those lines the sentence still reports the number. A missing input drops that sentence; the block still renders. There is no house view in the rules. The box **Visión de Isaac: (por completar)** is filled by `USAA_VISION_ISAAC` or, if that is empty, by the text file in `USAA_VISION_ARCHIVO`.

```bash
python -m contexto_mercado --solo resumen
```

## Yield curves and currencies

The last block, **Curvas de tasas y monedas**, sits after run memory. It shows 2, 5, 10 and 30 year yields for the United States (FRED `DGS2`, `DGS5`, `DGS10`, `DGS30`, daily), Germany and the United Kingdom, the curve today against the start of the year, and the path of each 10-year yield.

Germany is the Bundesbank daily yield on listed Federal securities (`BBSIS`, no key). If that series stops short of the report date, the block switches to the ECB AAA euro-area Svensson spot curve and labels it as a proxy. The United Kingdom is the Bank of England nominal gilt spot curve, month-end, from the public GLC workbook. If either country fails, the FRED monthly long-term yield is the fallback (`IRLTLT01DEM156N`, `IRLTLT01GBM156N`) and the other tenors are `n/d`. Each row names the source and the frequency.

The currency section uses Yahoo (`EURUSD=X` and the other pairs). A positive number means that currency rose in dollar terms; inverted Yahoo quotes such as `USDJPY=X` are flipped first. The cross matrix is the main period (YTD when that column has a print). For unhedged single-currency ETFs the USD return is split into an approximate local return and a currency effect, using the ETF's main currency: VGK euro, EWU sterling, EWJ yen, FXI Hong Kong dollar (the shares trade in Hong Kong), INDA rupee, EWZ real. EFA and EEM are baskets, and EMB is dollar debt, so they are not split. Colombia's peso is left out: no ETF in the repo has it as a main currency. The summary adds one sentence on whether the dollar strengthened or weakened against the equal-weighted basket. A failed source is `n/d` plus a warning.

```bash
python -m contexto_mercado --solo tasas_monedas
```

## Wording kept from the old README

Points 1 to 6 of the market-context package are a short rules-based summary, this board, credit spreads, equity-bond correlation, run memory, and government yield curves with a currency matrix.

That sentence is the old README's list. The headings above ("the second block", "the third block", "the fourth block", "the last block") are the old README's other list. See [texto a revisar](texto_a_revisar.md).
