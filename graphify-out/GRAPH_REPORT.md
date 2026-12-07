# Graph Report - US-Asset-Allocation  (2026-12-06)

## Corpus Check
- 53 files · ~67,541 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .example 1)

## Summary
- 1553 nodes · 4127 edges · 69 communities (60 shown, 9 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 218 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5c8d7d54`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _rating_rank
- numpy
- ndarray
- IG corporate bond issuer screening pipeline (run_pipeline)
- FMPClient
- test_html_reports_browser.py
- FakeResponse
- to_years
- fmp_client.py
- Corp_FR_Optimization.py
- ._profile
- write_json_files
- FakeProvider
- _tail_inputs
- test_risk_estimators_sync.py
- _load_manager
- memoria.py
- PriceCache
- tasas_monedas.py
- YahooFetchTests
- normalize_weights
- test_resumen.py
- run_pipeline
- US Asset Manager.py
- test_pipeline_contract.py
- build_html_report
- RawBetaTests
- test_tasas_monedas.py
- stage_scoring
- report_pdf.py
- html
- retornos.py
- test_memoria.py
- envolver
- _historical_betas
- ImpliedTailModel
- .prepare
- FactorModelBuilder
- test_massive_base.py
- DataFrame
- credito_oas.py
- enganche.py
- resolve_horizon_days
- iso_bogota
- margenes.py
- test_contexto_mercado.py
- fred_series.py
- test_correlacion_vol.py
- resumen.py
- test_margenes_credito.py
- pipeline_io.py
- informe.py
- correlacion.py
- resolve_risk_profile
- descargar_precios
- InvarianzaTests
- ajuste_oas.py
- resolve_risk_free_rate
- pandas
- _spot_de_xlsx
- informe_correlacion.py
- price_cache.py
- Mean-variance optimization with factor targets
- Bakshi-Kapadia-Madan (BKM) model-free implied moments
- .test_el_bloque_va_despues_de_la_correlacion
- Minimum required yield by tenor
- _Frozen
- horizon_option_window
- Risk-free curve (FRED Treasury CMT, PCHIP)

## God Nodes (most connected - your core abstractions)
1. `PriceCache` - 59 edges
2. `limpiar()` - 40 edges
3. `construir_memoria()` - 35 edges
4. `redactar()` - 32 edges
5. `main()` - 31 edges
6. `run_pipeline()` - 29 edges
7. `enmascarar()` - 29 edges
8. `FredCache` - 28 edges
9. `construir_tasas_monedas()` - 28 edges
10. `construir_correlacion()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `market_beta()` --implements--> `Market risk via beta band (market_beta, Blume shrinkage, raw beta for commodities)`  [EXTRACTED]
  US Asset Manager.py → README.md
- `fragmentos_del_informe()` --uses--> `PriceCache`  [INFERRED]
  contexto_mercado/enganche.py → price_cache.py
- `anteponer_si_activo()` --uses--> `PriceCache`  [INFERRED]
  contexto_mercado/enganche.py → price_cache.py
- `EngancheTests` --uses--> `FredCache`  [INFERRED]
  tests/test_contexto_mercado.py → contexto_mercado/fred_series.py
- `CorrelacionTests` --uses--> `FredCache`  [INFERRED]
  tests/test_correlacion_vol.py → contexto_mercado/fred_series.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Corporate bond issuer screening funnel** — readme_risk_free_curve, readme_solvency_screen, readme_fcf_screen, readme_synthetic_rating, readme_composite_credit_score, readme_weighting_schemes, readme_minimum_required_yield [EXTRACTED 1.00]
- **ETF allocation pipeline phases (universe, factors, moments/covariance, optimization)** — readme_hybrid_universe, readme_factor_loading_matrix_b, readme_covariance_drd, readme_expected_return_mu, readme_mean_variance_optimization [EXTRACTED 1.00]
- **risk_estimators library components** — readme_covariance_ewma_shrunk, readme_q_to_p_correction, readme_portfolio_moments, readme_cornish_fisher, readme_svix_martin_wagner [EXTRACTED 1.00]

## Communities (69 total, 9 thin omitted)

### Community 0 - "_rating_rank"
Cohesion: 0.17
Nodes (8): effective_solvency_limits(), rating_bucket(), _rating_rank(), _selected_ratings(), stage_rating(), synthetic_rating(), validate_rating_selection(), _worst_selected_rating()

### Community 1 - "numpy"
Cohesion: 0.08
Nodes (22): AM-PM repository (source of risk_estimators copy), Portfolio skewness/kurtosis in O(J n) with analytical gradients, Manual risk_estimators.py sync with AM-PM (drift check), SVIX / Martin-Wagner expected return (experimental, disabled), average_correlation(), cornish_fisher_domain(), cov_ewma_shrunk(), effective_sample_size() (+14 more)

### Community 2 - "ndarray"
Cohesion: 0.14
Nodes (7): BKMEstimator, OptimizationError, PortfolioOptimizer, flip_delta(), violation(), objective(), _project_capped_simplex()

### Community 3 - "IG corporate bond issuer screening pipeline (run_pipeline)"
Cohesion: 0.19
Nodes (12): Cornish-Fisher VaR/CVaR (Maillard 2012), IG corporate bond issuer screening pipeline (run_pipeline), Free cash flow screen (increasing or CAGR > 3%), Financial Modeling Prep (FMP) API, Shared FMP HTTP transport (throttling, retries, cache, plan-error detection), Phase 0 Hybrid ETF Universe, Offline unit tests (python -m unittest discover -s tests), PassiveETFAllocationPipeline (ETF allocation pipeline) (+4 more)

### Community 4 - "FMPClient"
Cohesion: 0.19
Nodes (3): _figure(), FMPClient, stage_screener()

### Community 5 - "test_html_reports_browser.py"
Cohesion: 0.09
Nodes (12): collect_page_errors(), install_offline_route(), launch_browser(), load_playwright(), wait_for_plotly(), AllocationDashboardTests, CorpFixedIncomeHTMLTests, CorpFixedIncomeReportTests (+4 more)

### Community 6 - "FakeResponse"
Cohesion: 0.17
Nodes (4): _client(), CorpTolerantClientTests, FakeResponse, TransportTests

### Community 7 - "to_years"
Cohesion: 0.22
Nodes (4): annualize(), scale_bkm_moments(), scale_moments(), to_years()

### Community 8 - "fmp_client.py"
Cohesion: 0.05
Nodes (19): APIAuthorizationError, APIError, BaseHTTPClient, FMPClient, redact_secrets(), _to_float(), SecretRedactionTests, configure_logging() (+11 more)

### Community 9 - "Corp_FR_Optimization.py"
Cohesion: 0.14
Nodes (6): _check_keys(), fcf_metrics(), _latest(), stage_fcf(), stage_solvency(), _to_float()

### Community 10 - "._profile"
Cohesion: 0.06
Nodes (11): ExportProfileTests, FactorTargetTests, HorizonAlignmentTests, MfikCapTests, mock_patch, mock_stub(), PortfolioConstraintTests, _reload_manager() (+3 more)

### Community 11 - "write_json_files"
Cohesion: 0.21
Nodes (6): atomic_write_json(), _atomic_write_text(), _warn(), write_json_files(), AtomicWriteTests, spy()

### Community 12 - "FakeProvider"
Cohesion: 0.08
Nodes (9): FakeProvider, IncrementalCacheTests, boom(), LoaderIntegrationTests, historical_adjusted_close(), OptimizerInputsTests, loader(), yahoo() (+1 more)

### Community 13 - "_tail_inputs"
Cohesion: 0.14
Nodes (5): OneSidedPenaltyTests, _tail_inputs(), TailModelTests, TailPenaltySolveTests, TailRiskReportTests

### Community 14 - "test_risk_estimators_sync.py"
Cohesion: 0.18
Nodes (5): definitions(), main(), _all_names(), _other_path(), RiskEstimatorsSyncTests

### Community 15 - "_load_manager"
Cohesion: 0.24
Nodes (3): ExportHorizonTests, _load_manager(), ManagerHorizonTests

### Community 16 - "memoria.py"
Cohesion: 0.05
Nodes (59): american_call(), american_price(), bs93_phi(), bs_price(), _alinear(), _aplicar_minimos(), _array_de(), _cambio_credito() (+51 more)

### Community 17 - "PriceCache"
Cohesion: 0.18
Nodes (3): fetch_yahoo_adjusted_close(), _normalize(), PriceCache

### Community 18 - "tasas_monedas.py"
Cohesion: 0.09
Nodes (31): _alemania(), bajar_boe(), bajar_bundesbank(), bajar_ecb(), cambio_cruzado(), _camino(), _canasta(), construir_tasas_monedas() (+23 more)

### Community 21 - "test_resumen.py"
Cohesion: 0.10
Nodes (18): fragmento_resumen(), redactar(), Resumen, ArchivosProtegidosTests, _correlacion(), _frase_corr(), _frase_credito(), _frase_vol() (+10 more)

### Community 22 - "run_pipeline"
Cohesion: 0.26
Nodes (12): _abort_if_empty(), _banner(), _fmt_pct(), _overlay_pivot(), portfolio_summary(), print_funnel(), print_overlay(), print_ranking() (+4 more)

### Community 23 - "US Asset Manager.py"
Cohesion: 0.10
Nodes (11): cornish_fisher_es_gradient(), cornish_fisher_moments(), cornish_fisher_params(), a_parametros(), residuo(), cornish_fisher_tail(), cornish_fisher_z(), higher_moments_admissible() (+3 more)

### Community 24 - "test_pipeline_contract.py"
Cohesion: 0.25
Nodes (6): _am_pm_sample(), _load_by_path(), _load_us_manager(), PortfolioContractTests, _sibling_imports(), _us_sample()

### Community 25 - "build_html_report"
Cohesion: 0.17
Nodes (5): build_html_report(), build_risk_free_curve(), print_curve(), RiskFreeCurve, stage_overlay()

### Community 27 - "test_tasas_monedas.py"
Cohesion: 0.11
Nodes (19): palabra_prohibida(), OrdenYCliTests, ArchivosProtegidosTests, _boe_plano(), _bund_fresco(), _construir(), _ecb_fresco(), _fred() (+11 more)

### Community 28 - "stage_scoring"
Cohesion: 0.22
Nodes (4): cap_weights(), stage_scoring(), stage_weights(), zscore()

### Community 29 - "report_pdf.py"
Cohesion: 0.10
Nodes (7): default_pdf_path(), export_report_pdf(), main(), _QuietHandler, ReportExportError, ReportPdfBrowserTests, ReportPdfUnitTests

### Community 30 - "html"
Cohesion: 0.07
Nodes (58): clase_retorno(), _avisos(), _fila(), _filas(), fragmento_margenes(), _grafico(), _nivel(), _pb() (+50 more)

### Community 31 - "retornos.py"
Cohesion: 0.10
Nodes (14): SerieMercado, Ventana, armar(), Celda, _evaluar(), limpiar(), retorno_ventana(), fetch() (+6 more)

### Community 32 - "test_memoria.py"
Cohesion: 0.13
Nodes (17): fragmento_memoria(), ArchivosProtegidosTests, _credito(), CreditoTests, _env(), _etf(), _heatmap(), HistorialTests (+9 more)

### Community 33 - "envolver"
Cohesion: 0.09
Nodes (12): aplicar(), aplicar_si_corresponde(), bucket_de_rating(), _pct(), pedido(), tabla_ajuste_html(), envolver(), build_html_report() (+4 more)

### Community 34 - "_historical_betas"
Cohesion: 0.18
Nodes (5): q_to_p_vol(), ExpectedReturnModel, _historical_betas(), ImpliedCovarianceBuilder, _nearest_psd()

### Community 35 - "ImpliedTailModel"
Cohesion: 0.22
Nodes (3): portfolio_moment_gradients(), ImpliedTailModel, PortfolioTailRisk

### Community 36 - ".prepare"
Cohesion: 0.10
Nodes (6): beta_band_text(), beta_range_reachable(), BetaPoolFilter, market_beta(), PipelineInputs, RedundancyFilter

### Community 37 - "FactorModelBuilder"
Cohesion: 0.26
Nodes (4): _clip(), _combine_scores(), FactorModelBuilder, _percentile_score()

### Community 39 - "DataFrame"
Cohesion: 0.24
Nodes (5): ConsoleReporter, DashboardBuilder, OptimizationResult, PassiveETFAllocationPipeline, ProfileConfig

### Community 40 - "credito_oas.py"
Cohesion: 0.23
Nodes (5): cargar(), main(), US Asset Allocation README, load_manager(), main()

### Community 41 - "enganche.py"
Cohesion: 0.11
Nodes (12): activo(), anteponer_si_activo(), _aviso(), escribir_atomico(), fragmentos_del_informe(), insertar_en_html(), _opcional(), quitar_tablero() (+4 more)

### Community 42 - "resolve_horizon_days"
Cohesion: 0.18
Nodes (5): _horizon_from_source(), _horizon_number(), months_to_days(), resolve_horizon_days(), ResolveHorizonTests

### Community 43 - "iso_bogota"
Cohesion: 0.23
Nodes (6): export_universe_json(), iso_bogota(), now_bogota(), stamp_bogota(), TimestampTests, export_portfolio_json()

### Community 44 - "margenes.py"
Cohesion: 0.13
Nodes (11): _a_unidad(), _cambio_pb(), construir_margenes(), _fila(), _percentil(), SerieFred, hoy_nueva_york(), rango_descarga() (+3 more)

### Community 45 - "test_contexto_mercado.py"
Cohesion: 0.12
Nodes (5): tickers_unicos(), main(), construir(), CliTests, _fred_plano()

### Community 46 - "fred_series.py"
Cohesion: 0.15
Nodes (11): _bajar_api(), _bajar_csv(), bajar_serie(), cache_dir_from_env(), _cache_sirve(), obtener_serie(), parsear_csv(), url_csv() (+3 more)

### Community 47 - "test_correlacion_vol.py"
Cohesion: 0.12
Nodes (12): correlacion_movil(), _anios(), CorrelacionTests, fred(), precios(), precios(), _load(), OrdenYNumerosTests (+4 more)

### Community 48 - "resumen.py"
Cohesion: 0.13
Nodes (20): _frase_cambio_credito(), _frase_cambio_etf(), _frase_correlacion(), _frase_credito(), _frase_dolar(), _frase_memoria(), _frase_retornos(), _frase_volatilidad() (+12 more)

### Community 49 - "test_margenes_credito.py"
Cohesion: 0.13
Nodes (7): FredCache, CliMargenesTests, FredSeriesTests, boom(), MargenTableroTests, _precio(), _serie_descarga()

### Community 51 - "informe.py"
Cohesion: 0.19
Nodes (12): _avisos(), documento_de_fragmentos(), documento_html(), _fila(), _filas(), formato_retorno(), fragmento_html(), _notas() (+4 more)

### Community 52 - "correlacion.py"
Cohesion: 0.19
Nodes (10): construir_correlacion(), _entero(), _frase_correlacion(), _frase_optimizador(), _frase_vix(), LecturaOptimizador, leer_optimizador(), _numero() (+2 more)

### Community 53 - "resolve_risk_profile"
Cohesion: 0.31
Nodes (3): _cli_risk_profile(), resolve_risk_profile(), RiskProfileTests

### Community 54 - "descargar_precios"
Cohesion: 0.13
Nodes (7): _aviso(), descargar_precios(), envuelto(), _detalle(), cache_dir_from_env(), PrecioTests, fetch()

### Community 55 - "InvarianzaTests"
Cohesion: 0.16
Nodes (4): CatalogoTests, _fuente(), InvarianzaTests, _load()

### Community 56 - "ajuste_oas.py"
Cohesion: 0.18
Nodes (6): calcular_desvios(), desvio_pb(), _mediana(), referencia_pedida(), ventana_anios(), _serie_oas()

### Community 58 - "pandas"
Cohesion: 0.25
Nodes (10): _anios(), _cambio(), _correlacion(), _fila_nivel(), _percentil(), _vix(), vol_realizada(), _vol_realizada() (+2 more)

### Community 59 - "_spot_de_xlsx"
Cohesion: 0.14
Nodes (9): _columna(), _columnas_plazos(), fecha_excel(), _hoja_spot(), parsear_ecb(), _ruta_relacion(), _spot_de_xlsx(), _textos() (+1 more)

### Community 60 - "informe_correlacion.py"
Cohesion: 0.25
Nodes (9): TableroCorrelacion, _avisos(), _cambio(), _fila(), fragmento_correlacion(), _grafico(), _nivel(), _svg() (+1 more)

### Community 61 - "price_cache.py"
Cohesion: 0.18
Nodes (4): _drop_open_session(), resolve_price_sources(), to_yahoo_symbol(), SymbolAndEnvTests

### Community 62 - "Mean-variance optimization with factor targets"
Cohesion: 0.20
Nodes (8): Factor loading matrix B (Value, Growth, Momentum, Quality), ImpliedTailModel (Cornish-Fisher marginals, Gaussian copula), Investment profiles (Conservador, Crecimiento, Momentum/Agresivo), Mean-variance optimization with factor targets, Risk profile selection (--risk-profile / RISK_PROFILE, resolve_risk_profile), Solvers: cvxpy, scipy SLSQP, QUBO simulated annealing, Tail penalty (USE_TAIL_PENALTY, one-sided ES_CF - ES_Gaussian, SLSQP), Linear program for factor target feasibility and relaxation

### Community 63 - "Bakshi-Kapadia-Madan (BKM) model-free implied moments"
Cohesion: 0.22
Nodes (7): Bjerksund-Stensland American option model, BKM horizon scaling to 60 days and MFIK cap (mfik_cap_tenor), Bakshi-Kapadia-Madan (BKM) model-free implied moments, Covariance Sigma = D R D, cov_ewma_shrunk (EWMA, Kish ESS, Ledoit-Wolf, nearest PSD), EWMA correlation with Ledoit-Wolf shrinkage, Polygon.io options API

### Community 65 - "Minimum required yield by tenor"
Cohesion: 0.40
Nodes (5): Composite Credit Score, Academic-use disclaimer, Minimum required yield by tenor, Refinitiv Workspace bond-finding checklist (YTW, OAS buy rule), Weighting schemes (Equal Weight, Credit-Score Weight)

### Community 68 - "Risk-free curve (FRED Treasury CMT, PCHIP)"
Cohesion: 0.50
Nodes (4): Expected return mu (75% CAPM, 25% historical), FRED API, Risk-free curve (FRED Treasury CMT, PCHIP), RISK_FREE_RATE override (resolve_risk_free_rate)

## Knowledge Gaps
- **13 isolated node(s):** `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Bjerksund-Stensland American option model`, `Academic-use disclaimer`, `Free cash flow screen (increasing or CAGR > 3%)` (+8 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 414 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PriceCache` connect `PriceCache` to `test_memoria.py`, `.test_el_bloque_va_despues_de_la_correlacion`, `.prepare`, `fmp_client.py`, `enganche.py`, `FakeProvider`, `test_contexto_mercado.py`, `test_correlacion_vol.py`, `memoria.py`, `tasas_monedas.py`, `descargar_precios`, `InvarianzaTests`, `test_tasas_monedas.py`, `price_cache.py`, `retornos.py`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `PriceCache` (e.g. with `anteponer_si_activo()` and `fragmentos_del_informe()`) actually correct?**
  _`PriceCache` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Bjerksund-Stensland American option model` to the rest of the system?**
  _13 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.07755102040816327 - nodes in this community are weakly interconnected._
- **Why does `PortfolioOptimizer` connect `ndarray` to `.prepare`, `DataFrame`, `US Asset Manager.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Should `ndarray` be split into smaller, more focused modules?**
  _Cohesion score 0.13756613756613756 - nodes in this community are weakly interconnected._
- **Why does `FMPClient` connect `FMPClient` to `fmp_client.py`, `Corp_FR_Optimization.py`, `run_pipeline`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._