# Outputs

[README](../README.md) · [ETF optimizer](optimizador_etfs.md) · [Credit](credito.md) · [Market context](contexto_mercado.md)

Both scripts write `*_latest.json` plus a timestamped copy (UTF-8, atomic write, Bogotá timestamps). A write failure only prints a warning.

| Script | Directory (env var) | Files |
|---|---|---|
| `US Asset Manager.py` | `PORTFOLIO_OUT_DIR` | `portfolio_latest.json`, `portfolio_us_asset_manager_<timestamp>.json` |
| `Corp_FR_Optimization.py` | `UNIVERSE_OUT_DIR` | `corp_fr_latest.json`, `corp_fr_<timestamp>.json` |

The code defaults for those directories, when the variables are unset, are `/workspace/pipeline/portfolio` and `/workspace/pipeline/universe`.

## HTML and PDF

| Command | HTML |
|---|---|
| `python "US Asset Manager.py"` | `portfolio_dashboard.html` |
| `python Corp_FR_Optimization.py` | `reporte_portafolio_renta_fija.html` |
| `python -m contexto_mercado` | `como_le_fue_al_mercado.html` (override with `--salida`) |
| `python -m contexto_mercado.credito_oas` | the credit HTML, with the market-context boards prepended, and the OAS table when `--oas-mercado` or `USAA_OAS_MERCADO=on` |

`US Asset Manager.py` prepends the market-context boards to the HTML it just wrote. `Corp_FR_Optimization.py` does not. `USAA_CONTEXTO_MERCADO=off` skips the insert.

Set `REPORT_PDF=1` to also export the HTML the two scripts just wrote. The PDF uses the same name with a `.pdf` suffix (`portfolio_dashboard.pdf`, `reporte_portafolio_renta_fija.pdf`). The ETF export runs after the boards are prepended, so that PDF includes them. `python -m contexto_mercado` writes HTML only. [`report_pdf.py`](../report_pdf.py) can export that HTML too; [`.gitignore`](../.gitignore) also ignores `como_le_fue_al_mercado.pdf`. Do not commit generated reports or the `pipeline/` folder. Details: [pruebas](pruebas.md) and [fuentes de datos](fuentes_de_datos.md).

## Run memory

The memory block does not write a new portfolio. It reads the JSON the two pipelines already wrote and copies a snapshot into `USAA_MEMORIA_DIR` (default `/workspace/pipeline/memoria`, one JSON file per run).

Minimum credit yields are not in `corp_fr_*.json`. They are read from the heatmap in the latest `reporte_portafolio_renta_fija.html` (`USAA_CREDITO_HTML` points somewhere else) and kept in the memory folder only when that HTML matches a credit JSON that is already on disk and is at least as new as the HTML. If the HTML is missing, does not match, or was overwritten before this block ran, the cell is `n/d` and the report says so. The credit script writes its JSON after the HTML, so the run in progress is archived the next time the block is built.

The correlation block, if `portfolio_latest.json` exists, prints the portfolio volatility that run already stored. It does not recompute the optimizer or the credit screen.

See [contexto de mercado](contexto_mercado.md).
