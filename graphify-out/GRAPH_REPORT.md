# Graph Report - wt-USAA  (2026-12-07)

## Corpus Check
- 63 files · ~71,598 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 5, .example 1)

## Summary
- 1606 nodes · 4215 edges · 79 communities (62 shown, 17 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 224 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `316d6549`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _rating_rank
- numpy
- ndarray
- Mean-variance optimization with factor targets
- FMPClient
- test_html_reports_browser.py
- importlib_util
- to_years
- fmp_client.py
- Corp_FR_Optimization.py
- ._profile
- pipeline_io.py
- _raw_prices
- _tail_inputs
- pathlib
- math
- memoria.py
- .get
- tasas_monedas.py
- fetch_yahoo_adjusted_close
- normalize_weights
- test_resumen.py
- run_pipeline
- US Asset Allocation README
- test_pipeline_contract.py
- build_html_report
- RawBetaTests
- test_tasas_monedas.py
- stage_scoring
- report_pdf.py
- informe_memoria.py
- construir
- PriceCache
- credito_oas.py
- ImpliedCovarianceBuilder
- ImpliedTailModel
- US Asset Manager.py
- FactorModelBuilder
- unittest
- DataFrame
- sweep_tail_penalty.py
- test_contexto_mercado.py
- resolve_horizon_days
- os
- margenes.py
- _laborables
- limpiar
- correlacion.py
- Series
- FredCache
- informe.py
- ledoit_wolf_constant_correlation
- resolve_risk_profile
- descargar_precios
- InvarianzaTests
- ajuste_oas.py
- resolve_risk_free_rate
- pandas
- parsear_ecb
- html
- to_yahoo_symbol
- _fila_simulacion
- FakeProvider
- .test_el_bloque_va_despues_de_la_correlacion
- redact_secrets
- Any
- ImpliedMomentsEngine
- FMPClient
- test_report_pdf.py
- MarketDataLoader
- test_optimizer.py
- mock_patch
- test_price_cache.py
- MfikCapTests
- extraer_minimos_html
- ExportProfileTests
- TailPenaltySolveTests
- months_to_days

## God Nodes (most connected - your core abstractions)
1. `PriceCache` - 59 edges
2. `limpiar()` - 40 edges
3. `construir_memoria()` - 35 edges
4. `redactar()` - 32 edges
5. `main()` - 31 edges
6. `run_pipeline()` - 30 edges
7. `enmascarar()` - 29 edges
8. `fragmentos_del_informe()` - 28 edges
9. `FredCache` - 28 edges
10. `construir_tasas_monedas()` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Six blocks, three orders` --references--> `fragmentos_del_informe()`  [INFERRED]
  docs/texto_a_revisar.md → contexto_mercado/enganche.py
- `Bring your own API keys` --references--> `redact_secrets()`  [INFERRED]
  docs/fuentes_de_datos.md → fmp_client.py
- `Data` --references--> `redact_secrets()`  [INFERRED]
  docs/limitaciones.md → fmp_client.py
- `US issuer credit (`Corp_FR_Optimization.py`)` --references--> `run_pipeline()`  [INFERRED]
  docs/credito.md → Corp_FR_Optimization.py
- `ETF allocation (`US Asset Manager.py`)` --references--> `PassiveETFAllocationPipeline`  [INFERRED]
  docs/optimizador_etfs.md → US Asset Manager.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Corporate bond issuer screening funnel** — readme_risk_free_curve, readme_solvency_screen, readme_fcf_screen, readme_synthetic_rating, readme_composite_credit_score, readme_weighting_schemes, readme_minimum_required_yield [EXTRACTED 1.00]
- **ETF allocation pipeline phases (universe, factors, moments/covariance, optimization)** — readme_hybrid_universe, readme_factor_loading_matrix_b, readme_covariance_drd, readme_expected_return_mu, readme_mean_variance_optimization [EXTRACTED 1.00]
- **risk_estimators library components** — readme_covariance_ewma_shrunk, readme_q_to_p_correction, readme_portfolio_moments, readme_cornish_fisher, readme_svix_martin_wagner [EXTRACTED 1.00]

## Communities (79 total, 17 thin omitted)

### Community 0 - "_rating_rank"
Cohesion: 0.14
Nodes (9): effective_solvency_limits(), rating_bucket(), _rating_rank(), select_ratings(), _selected_ratings(), stage_rating(), synthetic_rating(), validate_rating_selection() (+1 more)

### Community 1 - "numpy"
Cohesion: 0.07
Nodes (24): Portfolio skewness/kurtosis in O(J n) with analytical gradients, SVIX / Martin-Wagner expected return (experimental, disabled), average_correlation(), cornish_fisher_domain(), cornish_fisher_es_gradient(), cornish_fisher_moments(), cornish_fisher_params(), a_parametros() (+16 more)

### Community 2 - "ndarray"
Cohesion: 0.13
Nodes (7): beta_range_reachable(), OptimizationError, PortfolioOptimizer, flip_delta(), violation(), objective(), _project_capped_simplex()

### Community 3 - "Mean-variance optimization with factor targets"
Cohesion: 0.06
Nodes (36): Bjerksund-Stensland American option model, BKM horizon scaling to 60 days and MFIK cap (mfik_cap_tenor), Bakshi-Kapadia-Madan (BKM) model-free implied moments, Composite Credit Score, Cornish-Fisher VaR/CVaR (Maillard 2012), IG corporate bond issuer screening pipeline (run_pipeline), Covariance Sigma = D R D, cov_ewma_shrunk (EWMA, Kish ESS, Ledoit-Wolf, nearest PSD) (+28 more)

### Community 4 - "FMPClient"
Cohesion: 0.17
Nodes (4): FMPClient, _latest(), stage_solvency(), _to_float()

### Community 5 - "test_html_reports_browser.py"
Cohesion: 0.11
Nodes (10): collect_page_errors(), install_offline_route(), wait_for_plotly(), AllocationDashboardTests, CorpFixedIncomeHTMLTests, CorpFixedIncomeReportTests, OfflineBrowserTestCase, _synthetic_corporate_inputs() (+2 more)

### Community 6 - "importlib_util"
Cohesion: 0.16
Nodes (4): _client(), CorpTolerantClientTests, FakeResponse, TransportTests

### Community 7 - "to_years"
Cohesion: 0.22
Nodes (4): annualize(), scale_bkm_moments(), scale_moments(), to_years()

### Community 8 - "fmp_client.py"
Cohesion: 0.20
Nodes (7): APIAuthorizationError, APIError, BaseHTTPClient, _to_float(), configure_logging(), main(), PolygonClient

### Community 9 - "Corp_FR_Optimization.py"
Cohesion: 0.20
Nodes (3): _check_keys(), fcf_metrics(), stage_fcf()

### Community 10 - "._profile"
Cohesion: 0.19
Nodes (3): FactorTargetTests, PortfolioConstraintTests, RiskProfileSelectionTests

### Community 11 - "pipeline_io.py"
Cohesion: 0.18
Nodes (9): atomic_write_json(), _atomic_write_text(), _dumps(), _horizon_from_source(), _horizon_number(), _warn(), write_json_files(), AtomicWriteTests (+1 more)

### Community 12 - "_raw_prices"
Cohesion: 0.14
Nodes (3): LoaderIntegrationTests, historical_adjusted_close(), _raw_prices()

### Community 13 - "_tail_inputs"
Cohesion: 0.19
Nodes (4): OneSidedPenaltyTests, _tail_inputs(), TailModelTests, TailRiskReportTests

### Community 14 - "pathlib"
Cohesion: 0.15
Nodes (7): AM-PM repository (source of risk_estimators copy), Manual risk_estimators.py sync with AM-PM (drift check), definitions(), main(), _all_names(), _other_path(), RiskEstimatorsSyncTests

### Community 15 - "math"
Cohesion: 0.06
Nodes (15): american_call(), american_price(), bs93_phi(), bs_price(), horizon_option_window(), BlackScholesPricingTests, _Frozen, _load_manager() (+7 more)

### Community 16 - "memoria.py"
Cohesion: 0.12
Nodes (34): _array_de(), _cambio_credito(), CambioEtf, _cambios_etf(), _camino(), _cerrar(), _clave_plazo(), construir_memoria() (+26 more)

### Community 18 - "tasas_monedas.py"
Cohesion: 0.11
Nodes (21): bajar_boe(), cambio_cruzado(), _canasta(), _columna(), _columnas_plazos(), construir_tasas_monedas(), _etfs(), fecha_excel() (+13 more)

### Community 19 - "fetch_yahoo_adjusted_close"
Cohesion: 0.23
Nodes (3): _drop_open_session(), fetch_yahoo_adjusted_close(), YahooFetchTests

### Community 21 - "test_resumen.py"
Cohesion: 0.06
Nodes (37): fragmento_resumen(), CambioCredito, _frase_cambio_credito(), _frase_cambio_etf(), _frase_correlacion(), _frase_credito(), _frase_dolar(), _frase_memoria() (+29 more)

### Community 22 - "run_pipeline"
Cohesion: 0.26
Nodes (12): _abort_if_empty(), _banner(), _fmt_pct(), _overlay_pivot(), portfolio_summary(), print_funnel(), print_overlay(), print_ranking() (+4 more)

### Community 23 - "US Asset Allocation README"
Cohesion: 0.06
Nodes (44): Automatic summary, Credit spreads, Equity-bond correlation and volatility, How the market did (`contexto_mercado`), On its own, Run memory, Wording kept from the old README, Yield curves and currencies (+36 more)

### Community 24 - "test_pipeline_contract.py"
Cohesion: 0.30
Nodes (6): _am_pm_sample(), _load_by_path(), _load_us_manager(), PortfolioContractTests, _sibling_imports(), _us_sample()

### Community 25 - "build_html_report"
Cohesion: 0.15
Nodes (6): build_html_report(), build_risk_free_curve(), _figure(), print_curve(), RiskFreeCurve, stage_overlay()

### Community 27 - "test_tasas_monedas.py"
Cohesion: 0.07
Nodes (37): _avisos(), _curvas_svg(), _dibujo(), _fila_curva(), fragmento_tasas_monedas(), _historia_svg(), _matriz(), _nd() (+29 more)

### Community 28 - "stage_scoring"
Cohesion: 0.22
Nodes (4): cap_weights(), stage_scoring(), stage_weights(), zscore()

### Community 29 - "report_pdf.py"
Cohesion: 0.11
Nodes (6): default_pdf_path(), export_report_pdf(), main(), _QuietHandler, ReportExportError, ReportPdfUnitTests

### Community 30 - "informe_memoria.py"
Cohesion: 0.17
Nodes (25): _avisos(), _cambio_credito(), _cambio_etf(), _cambios(), _clase(), _clase_nivel(), _desempeno(), _fila_credito() (+17 more)

### Community 31 - "construir"
Cohesion: 0.11
Nodes (11): SerieMercado, armar(), Celda, _evaluar(), limpiar(), retorno_ventana(), construir(), InformeTests (+3 more)

### Community 32 - "PriceCache"
Cohesion: 0.13
Nodes (17): fragmento_memoria(), PriceCache, ArchivosProtegidosTests, _credito(), CreditoTests, _env(), _etf(), _heatmap() (+9 more)

### Community 33 - "credito_oas.py"
Cohesion: 0.08
Nodes (13): aplicar(), aplicar_si_corresponde(), bucket_de_rating(), _pct(), pedido(), tabla_ajuste_html(), cargar(), envolver() (+5 more)

### Community 34 - "ImpliedCovarianceBuilder"
Cohesion: 0.28
Nodes (3): q_to_p_vol(), ImpliedCovarianceBuilder, _nearest_psd()

### Community 36 - "US Asset Manager.py"
Cohesion: 0.09
Nodes (7): beta_band_text(), BetaPoolFilter, ExpectedReturnModel, market_beta(), PassiveETFAllocationPipeline, PipelineInputs, RedundancyFilter

### Community 39 - "DataFrame"
Cohesion: 0.20
Nodes (7): _combine_scores(), ConsoleReporter, DashboardBuilder, _historical_betas(), OptimizationResult, _percentile_score(), ProfileConfig

### Community 41 - "test_contexto_mercado.py"
Cohesion: 0.06
Nodes (19): tickers_unicos(), main(), main(), activo(), anteponer_si_activo(), _aviso(), escribir_atomico(), fragmentos_del_informe() (+11 more)

### Community 43 - "os"
Cohesion: 0.22
Nodes (6): export_universe_json(), iso_bogota(), now_bogota(), stamp_bogota(), TimestampTests, export_portfolio_json()

### Community 44 - "margenes.py"
Cohesion: 0.12
Nodes (15): _a_unidad(), _cambio_pb(), construir_margenes(), _fila(), FilaMargen, _percentil(), SerieFred, TableroMargenes (+7 more)

### Community 45 - "_laborables"
Cohesion: 0.24
Nodes (5): CliTests, fetch(), fetch(), _laborables(), fetch()

### Community 46 - "limpiar"
Cohesion: 0.19
Nodes (10): _bajar_api(), _bajar_csv(), bajar_serie(), _cache_sirve(), limpiar(), nivel_en_o_antes(), url_csv(), _validar_id() (+2 more)

### Community 47 - "correlacion.py"
Cohesion: 0.07
Nodes (31): _anios(), _cambio(), construir_correlacion(), _correlacion(), correlacion_movil(), _entero(), _fila_nivel(), _frase_correlacion() (+23 more)

### Community 48 - "Series"
Cohesion: 0.17
Nodes (16): _alemania(), bajar_bundesbank(), bajar_ecb(), _camino(), Curva, _curva(), _detalle(), _eeuu() (+8 more)

### Community 49 - "FredCache"
Cohesion: 0.16
Nodes (4): cache_dir_from_env(), FredCache, obtener_serie(), FredSeriesTests

### Community 51 - "informe.py"
Cohesion: 0.20
Nodes (12): _avisos(), documento_html(), _fila(), _filas(), formato_retorno(), fragmento_html(), _notas(), _texto_ventanas() (+4 more)

### Community 52 - "ledoit_wolf_constant_correlation"
Cohesion: 0.17
Nodes (8): cov_ewma_shrunk(), effective_sample_size(), ewma_cov(), ledoit_wolf_constant_correlation(), _delta_referencia(), LedoitWolfEwmaTests, _retornos_normales(), _retornos_shock_covid()

### Community 53 - "resolve_risk_profile"
Cohesion: 0.31
Nodes (3): _cli_risk_profile(), resolve_risk_profile(), RiskProfileTests

### Community 54 - "descargar_precios"
Cohesion: 0.16
Nodes (6): _aviso(), descargar_precios(), envuelto(), _detalle(), PrecioTests, fetch()

### Community 55 - "InvarianzaTests"
Cohesion: 0.19
Nodes (3): _fuente(), InvarianzaTests, _load()

### Community 56 - "ajuste_oas.py"
Cohesion: 0.26
Nodes (5): calcular_desvios(), desvio_pb(), _mediana(), referencia_pedida(), ventana_anios()

### Community 58 - "pandas"
Cohesion: 0.19
Nodes (5): parsear_csv(), CliMargenesTests, _precio(), _serie_descarga(), _serie_oas()

### Community 59 - "parsear_ecb"
Cohesion: 0.25
Nodes (3): parsear_bundesbank(), parsear_ecb(), ParserTests

### Community 60 - "html"
Cohesion: 0.11
Nodes (22): TableroCorrelacion, clase_retorno(), _avisos(), _cambio(), _fila(), fragmento_correlacion(), _grafico(), _nivel() (+14 more)

### Community 61 - "to_yahoo_symbol"
Cohesion: 0.25
Nodes (3): resolve_price_sources(), to_yahoo_symbol(), SymbolAndEnvTests

### Community 62 - "_fila_simulacion"
Cohesion: 0.14
Nodes (13): _alinear(), _columna(), _crecimiento(), _fila_simulacion(), FilaSimulacion, _limpiar_serie(), _normalizar_precios(), _orden() (+5 more)

### Community 63 - "FakeProvider"
Cohesion: 0.25
Nodes (3): FakeProvider, IncrementalCacheTests, boom()

### Community 64 - ".test_el_bloque_va_despues_de_la_correlacion"
Cohesion: 0.29
Nodes (3): precios(), OrdenYCliTests, fred()

### Community 65 - "redact_secrets"
Cohesion: 0.18
Nodes (3): FMPClient, redact_secrets(), SecretRedactionTests

### Community 66 - "Any"
Cohesion: 0.31
Nodes (4): ETFDescriptor, _first_number(), _to_float(), UniverseBuilder

### Community 69 - "test_report_pdf.py"
Cohesion: 0.24
Nodes (3): launch_browser(), load_playwright(), ReportPdfBrowserTests

### Community 70 - "MarketDataLoader"
Cohesion: 0.25
Nodes (3): _is_configured_key(), MarketDataLoader, validate_configuration()

### Community 71 - "test_optimizer.py"
Cohesion: 0.22
Nodes (3): _reload_manager(), RiskContributionTests, _synthetic_inputs()

### Community 73 - "test_price_cache.py"
Cohesion: 0.22
Nodes (3): OptimizerInputsTests, loader(), yahoo()

### Community 75 - "extraer_minimos_html"
Cohesion: 0.40
Nodes (3): _aplicar_minimos(), extraer_minimos_html(), RetornoTests

## Knowledge Gaps
- **13 isolated node(s):** `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Free cash flow screen (increasing or CAGR > 3%)`, `Solvency screening (Debt/EBITDA, EBITDA/Interest, market cap)`, `portfolio_dashboard.html` (+8 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 445 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **17 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PriceCache` connect `PriceCache` to `.test_el_bloque_va_despues_de_la_correlacion`, `US Asset Manager.py`, `MarketDataLoader`, `test_contexto_mercado.py`, `test_price_cache.py`, `_raw_prices`, `correlacion.py`, `memoria.py`, `.get`, `tasas_monedas.py`, `descargar_precios`, `InvarianzaTests`, `test_tasas_monedas.py`, `FakeProvider`, `construir`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `PriceCache` (e.g. with `anteponer_si_activo()` and `fragmentos_del_informe()`) actually correct?**
  _`PriceCache` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Free cash flow screen (increasing or CAGR > 3%)` to the rest of the system?**
  _13 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `_rating_rank` be split into smaller, more focused modules?**
  _Cohesion score 0.1437908496732026 - nodes in this community are weakly interconnected._
- **Why does `US Asset Allocation README` connect `US Asset Allocation README` to `numpy`, `US Asset Manager.py`, `fmp_client.py`, `Corp_FR_Optimization.py`, `sweep_tail_penalty.py`, `pipeline_io.py`, `pathlib`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.0700354609929078 - nodes in this community are weakly interconnected._
- **Why does `PortfolioOptimizer` connect `ndarray` to `US Asset Manager.py`, `DataFrame`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._