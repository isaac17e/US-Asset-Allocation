# US Asset Allocation

Python tools that build US investment portfolios from live market data. The ETF optimizer and the credit screen each run end to end: console tables, an interactive Plotly HTML report and a JSON file. Comments, console output and the HTML reports are in Spanish, the repository ships code only (no bundled market data or credentials), and the scope is in [docs/limitaciones.md](docs/limitaciones.md).

## The three tools

- **ETF optimizer by profile.** [`US Asset Manager.py`](US%20Asset%20Manager.py) builds weights for `conservador`, `moderado` (default) or `agresivo` and writes `portfolio_dashboard.html`. It also prepends the market-context boards to that HTML. [Guide](docs/optimizador_etfs.md).
- **US issuer credit.** [`Corp_FR_Optimization.py`](Corp_FR_Optimization.py) screens US non-financial issuers, ranks them and sets a minimum yield at 3, 5 and 10 years. It writes `reporte_portafolio_renta_fija.html`. [Guide](docs/credito.md).
- **Market context.** [`contexto_mercado/`](contexto_mercado/) is the Spanish dashboard **Cómo le fue al mercado** (`como_le_fue_al_mercado.html`). It runs on its own and is prepended to the ETF report. Six blocks, in the order the page shows them:
  1. **Resumen** — three to six sentences from fixed rules, with no language model.
  2. **Retornos** — total return by region, sector, style, bonds, real estate and commodities.
  3. **Márgenes de crédito** — ICE BofA option-adjusted spreads and Treasury yields.
  4. **Correlación y volatilidad** — SPY versus IEF and TLT, plus VIX and realized volatility.
  5. **Memoria entre corridas** — what changed since the previous portfolio and credit runs.
  6. **Curvas de tasas y monedas** — government yield curves and a currency matrix.

  [Guide](docs/contexto_mercado.md).

`risk_estimators.py`, `bs_pricing.py`, `price_cache.py`, `fmp_client.py`, `pipeline_io.py` and `report_pdf.py` are shared. [Module list](docs/modulos.md).

## How to run

Python 3.10+.

```bash
pip install -r requirements.txt -c constraints.txt
cp .env.example .env   # then add your own keys (.env is git-ignored)

python "US Asset Manager.py" --risk-profile moderado   # portfolio_dashboard.html
python Corp_FR_Optimization.py                         # reporte_portafolio_renta_fija.html
python -m contexto_mercado                            # como_le_fue_al_mercado.html
```

`FMP_API_KEY` is required by both scripts. `FRED_API_KEY` is required by the credit script. `POLYGON_API_KEY` is optional: option chains for the ETF optimizer; without it, historical moments are used. Providers, caches and terms of use: [docs/fuentes_de_datos.md](docs/fuentes_de_datos.md). Flags and variables: [docs/variables_de_entorno.md](docs/variables_de_entorno.md).

```bash
python -m contexto_mercado.credito_oas                 # credit report, plus the market boards
python -m contexto_mercado.credito_oas --oas-mercado   # also shift the minimum yield with the ICE BofA OAS
python -m contexto_mercado --solo resumen              # one block; the other names are in the guide
python -m contexto_mercado --hasta 2026-06-30 --inicio 2025-01-02 --fin 2025-12-31
```

JSON, HTML and PDF paths: [docs/salidas.md](docs/salidas.md).

## Tests

```bash
python -m unittest discover -s tests          # offline, no network
python scripts/sweep_tail_penalty.py          # tail-penalty γ sweep; this one uses live data
python scripts/check_risk_estimators_sync.py  # diff risk_estimators.py against the AM-PM copy
```

Browser checks and the optional PDF export: [docs/pruebas.md](docs/pruebas.md).

## Documentation

| Guide | What it holds |
|---|---|
| [docs/optimizador_etfs.md](docs/optimizador_etfs.md) | ETF pipeline, profiles, solvers, price cache |
| [docs/credito.md](docs/credito.md) | Issuer screen, ratings, minimum yield, optional OAS adjustment |
| [docs/contexto_mercado.md](docs/contexto_mercado.md) | The six blocks, CLI flags and thresholds |
| [docs/fuentes_de_datos.md](docs/fuentes_de_datos.md) | API keys, data providers, caches, terms of use |
| [docs/variables_de_entorno.md](docs/variables_de_entorno.md) | Flags and environment variables |
| [docs/salidas.md](docs/salidas.md) | JSON contract, HTML and PDF filenames |
| [docs/modulos.md](docs/modulos.md) | Shared Python modules |
| [docs/pruebas.md](docs/pruebas.md) | Unit tests, browser checks, helper scripts |
| [docs/limitaciones.md](docs/limitaciones.md) | Disclaimer, synthetic ratings, data limits |
| [docs/texto_a_revisar.md](docs/texto_a_revisar.md) | Overlapping or possibly stale wording from the old README |

## License

[MIT](LICENSE) © 2026 Isaac Echeverri. The license covers this code only; data from third-party providers remains subject to their own terms.
