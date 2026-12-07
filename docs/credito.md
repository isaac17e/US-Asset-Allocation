# US issuer credit (`Corp_FR_Optimization.py`)

[README](../README.md) · [Market context](contexto_mercado.md) · [Data sources](fuentes_de_datos.md) · [Environment variables](variables_de_entorno.md) · [Outputs](salidas.md)

[`Corp_FR_Optimization.py`](../Corp_FR_Optimization.py) screens US corporate issuers (USD), ranks them and sets a minimum required yield by tenor. The previous README titled this pipeline **IG corporate bonds**. The steps below are unchanged from that page. A note on the title and on the rating constants that are set in the file today is in [texto a revisar](texto_a_revisar.md).

`run_pipeline` in six steps:

1. **Risk-free curve**: Treasury nodes from FRED, PCHIP-interpolated.
2. **Solvency screen**: US non-financial companies, market cap ≥ USD 10bn, Debt/EBITDA ≤ 3.0x, EBITDA/Interest ≥ 2.5x, debt ≥ USD 2bn. Those two limits are baselines: the rating selection relaxes them just enough to reach its worst rating (e.g. BBB down to B+ → ≤ 6.0x and ≥ 1.75x); they are never tightened.
3. **Free cash flow**: increasing FCF or 3-year CAGR > 3%.
4. **Synthetic rating**: worse of an interest-coverage rating and a Debt/EBITDA rating (overridable with `MANUAL_RATING_OVERRIDES`). Issuers rated below BBB- survive only if the rating selection includes them.
5. **Credit score**: weighted Z-scores of coverage, leverage, FCF growth and rating; top `TOP_N` (25) issuers selected. Set the range with `RATING_CEILING` and `RATING_FLOOR` (e.g. `"BBB"` and `"B+"` keep BBB, BBB-, BB+, BB, BB-, B+); or give an exact list in `RATING_SELECTION`, which overrides them; all `None` keeps everything. Z-scores are computed over the whole universe before this filter. Minimum spreads per rating letter live in `MIN_SPREAD_BPS_BY_BUCKET` (BB 250 bp, B 400 bp are indicative).
6. **Weights and target yield**: Equal and Score weighting (15% cap); minimum yield for 3/5/10 years = `Rf + rating spread + tenor premium + score adjustment`.

Parameters (thresholds, weights, rating lists) live in the configuration block at the top of the script.

## Optional OAS adjustment

`python Corp_FR_Optimization.py` always uses that fixed minimum. The optional market adjustment lives outside this file, in `python -m contexto_mercado.credito_oas`. It imports the same functions, runs the same pipeline, and — only with `--oas-mercado` or `USAA_OAS_MERCADO=on` — adds the gap, in basis points, between the ICE BofA OAS of the rating bucket and a reference (by default the median of the last 5 years, `USAA_OAS_VENTANA_ANIOS` from 5 to 10, or `USAA_OAS_REFERENCIA=YYYY-MM-DD`). The adjusted spread is floored at 0 and shown beside the fixed one. If FRED fails, the adjusted figure equals the fixed one and the report says so. That command also prepends the market-context boards (`USAA_CONTEXTO_MERCADO=off` skips them).

The credit script itself does not prepend those boards. The fixed yields in the credit ranking stay as they were unless `credito_oas` is run with the OAS switch on.

```bash
python Corp_FR_Optimization.py
python -m contexto_mercado.credito_oas
python -m contexto_mercado.credito_oas --oas-mercado
```

## Outputs

Console funnel and ranking, a Refinitiv checklist (buy if YTW ≥ target and OAS ≥ minimum), `reporte_portafolio_renta_fija.html` and the universe JSON. The OAS CLI adds the adjusted checklist line and the side-by-side table when the switch is on.

`FRED_API_KEY` is required for the Treasury curve in this script. See [fuentes de datos](fuentes_de_datos.md).
