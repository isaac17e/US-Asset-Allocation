# Flags and environment variables

[README](../README.md) · [ETF optimizer](optimizador_etfs.md) · [Credit](credito.md) · [Market context](contexto_mercado.md) · [Data sources](fuentes_de_datos.md) · [Outputs](salidas.md)

Names only. Put real keys in `.env`, which is git-ignored. See [`.env.example`](../.env.example) and [fuentes de datos](fuentes_de_datos.md).

Knobs that are Python constants at the top of a script (not environment variables) are listed at the bottom. They were described in the old README next to the env vars, so they stay here too.

## API keys

| Name | Role |
|---|---|
| `FMP_API_KEY` | Required by both scripts. ETF universe, fundamentals, holdings. Also the fallback price source when it is set. |
| `FRED_API_KEY` | Required by `Corp_FR_Optimization.py` for the Treasury curve. Optional for the market-context boards: if it is set, the FRED observations API is tried first and the public CSV is the fallback. The key is masked in logs. |
| `POLYGON_API_KEY` | Optional. Option chains (implied moments) for `US Asset Manager.py`. Without it, historical moments are used. |

## ETF optimizer

| Name | Role |
|---|---|
| `--risk-profile` | Chooses `conservador`, `moderado` or `agresivo`. Wins over `RISK_PROFILE`. |
| `RISK_PROFILE` | Same three names, used when the flag is absent. Default `moderado` (Crecimiento). |
| `RISK_FREE_RATE` | Annual decimal risk-free rate. Default `0.040`. |
| `USAA_HORIZON_DAYS` | Horizon in days, from 7 to 400. Default 60. If this and `USAA_HORIZON_MONTHS` are both set, they must agree. |
| `USAA_HORIZON_MONTHS` | Same horizon in months (`months / 12 * 365`, rounded to a day). Same 7–400 day window. |
| `USAA_PRICE_CACHE_DIR` | Moves the adjusted-close cache. Default `/workspace/pipeline/state/prices`. |
| `USAA_PRICE_CACHE` | `off` disables the price cache. |
| `USAA_PRICE_SOURCE` | Source order: `yahoo,fmp` (default), `yahoo` or `fmp`. The market-context return board does not call FMP or Polygon even if this says otherwise. |
| `USAA_CONTEXTO_MERCADO` | `off` skips prepending the market-context boards to the HTML `US Asset Manager.py` just wrote. |
| `REPORT_PDF` | `1` also exports the HTML report as PDF. |
| `PORTFOLIO_OUT_DIR` | Directory for `portfolio_latest.json` and the timestamped copy. |

Profile caps, factor targets and beta bands are in [optimizador de ETFs](optimizador_etfs.md), not in environment variables.

## Credit script and OAS adjustment

| Name | Role |
|---|---|
| `USAA_OAS_MERCADO` | `on` adjusts the minimum yield with the ICE BofA OAS. Off unless this is `on` or the CLI flag `--oas-mercado` is passed to `python -m contexto_mercado.credito_oas`. `Corp_FR_Optimization.py` itself always uses the fixed minimum. |
| `--oas-mercado` | Same switch, on the `contexto_mercado.credito_oas` command. |
| `USAA_OAS_VENTANA_ANIOS` | Reference window for the OAS median, from 5 to 10 years. Default 5. |
| `USAA_OAS_REFERENCIA` | `YYYY-MM-DD`. Uses that date as the OAS reference instead of the median. |
| `USAA_CONTEXTO_MERCADO` | `off` skips prepending the market-context boards when the report is built from `python -m contexto_mercado.credito_oas`. |
| `UNIVERSE_OUT_DIR` | Directory for `corp_fr_latest.json` and the timestamped copy. |
| `REPORT_PDF` | `1` also exports the credit HTML as PDF. |

The adjusted spread is floored at 0 and shown beside the fixed one. If FRED fails, the adjusted figure equals the fixed one and the report says so.

### Constants in `Corp_FR_Optimization.py`

These are not environment variables. They live in the configuration block at the top of the script.

| Name | Role |
|---|---|
| `MANUAL_RATING_OVERRIDES` | Map of issuer to an agency rating. Overrides the synthetic rating for that name. |
| `RATING_CEILING`, `RATING_FLOOR` | Inclusive rating range. Example from the old README: `"BBB"` and `"B+"` keep BBB, BBB-, BB+, BB, BB-, B+. |
| `RATING_SELECTION` | Exact list. When it is set, it overrides the ceiling and the floor. All `None` keeps everything. |
| `TOP_N` | How many issuers are kept after the credit score. The old README records `25`. |
| `MIN_SPREAD_BPS_BY_BUCKET` | Minimum spread in basis points by rating letter. BB 250 bp and B 400 bp are indicative. |

Z-scores are computed over the whole universe before the rating filter. The solvency limits (Debt/EBITDA ≤ 3.0x, EBITDA/Interest ≥ 2.5x) are baselines: the rating selection relaxes them just enough to reach its worst rating, and never tightens them. See [crédito](credito.md).

## Market context

| Name | Role |
|---|---|
| `--salida` | HTML path. Default `como_le_fue_al_mercado.html`. |
| `--hasta` | Cutoff for YTD, 1 month, 3 months and 12 months (`YYYY-MM-DD`). Default: today's date in New York. |
| `--inicio`, `--fin` | Together they add a **Personalizado** column. Both are required. A bad date, or only one of the two, is an error. |
| `--solo` | `todo` (default), `resumen`, `retornos`, `margenes`, `correlacion_vol`, `memoria` or `tasas_monedas`. |
| `USAA_PRICE_CACHE_DIR`, `USAA_PRICE_CACHE` | Same price cache as the optimizer. `off` disables it. |
| `USAA_FRED_CACHE_DIR` | Moves the FRED series cache. Default `/workspace/pipeline/state/fred`. |
| `USAA_FRED_CACHE` | `off` disables the FRED cache. |
| `USAA_MEMORIA_DIR` | Where run snapshots are copied. Default `/workspace/pipeline/memoria`, one JSON file per run. |
| `USAA_CREDITO_HTML` | Points at a credit HTML other than the latest `reporte_portafolio_renta_fija.html` when the memory block reads minimum yields. |
| `USAA_UMBRAL_ENSANCHE_PB` | A spread move is called a widening or a tightening only from this many basis points. Default 10. Below the line the sentence still reports the number. |
| `USAA_UMBRAL_SALTO_VIX` | A VIX increase is called a jump only from this many points. Default 3. |
| `USAA_UMBRAL_CORR_EXTREMO` | The correlation is past the extreme threshold from this absolute level. Default `0.50`. |
| `USAA_VISION_ISAAC` | Text for the box **Visión de Isaac: (por completar)**. |
| `USAA_VISION_ARCHIVO` | Text file used for that box when `USAA_VISION_ISAAC` is empty. |
| `USAA_CONTEXTO_MERCADO` | `off` skips inserting the boards into the ETF HTML and into the credit report built by `credito_oas`. |

A missing input drops the summary sentence that needed it; the block still renders. There is no house view in the rules.

## Tests

| Name | Role |
|---|---|
| `SKIP_BROWSER_TESTS` | `1` skips the browser report checks. |
| `REPORT_PDF` | `1` also exports the reports as PDF. |
| `AM_PM_RISK_ESTIMATORS` | Path to the other `risk_estimators.py` for `scripts/check_risk_estimators_sync.py`. The script's own default is `/workspace/AM-PM-Architecture/risk_estimators.py`. This variable was not in the old README; it is the switch the script documents. |

See [pruebas](pruebas.md).
