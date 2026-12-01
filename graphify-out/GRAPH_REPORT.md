# Graph Report - US-Asset-Allocation  (2026-12-01)

## Corpus Check
- 24 files · ~36,816 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .example 1)

## Summary
- 850 nodes · 1777 edges · 52 communities (36 shown, 16 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 36 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b0cff12a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _rating_rank
- risk_estimators.py
- PortfolioOptimizer
- Mean-variance optimization with factor targets
- FMPClient
- test_html_reports_browser.py
- FakeResponse
- scale_moments
- Any
- Corp_FR_Optimization.py
- ._profile
- pipeline_io.py
- FakeProvider
- _tail_inputs
- test_risk_estimators_sync.py
- _load_manager
- math
- price_cache.py
- mock_patch
- YahooFetchTests
- WeightTests
- .prepare
- pandas
- cornish_fisher_moments
- test_pipeline_contract.py
- RiskFreeCurve
- RawBetaTests
- os
- stage_scoring
- report_pdf.py
- build_html_report
- .__init__
- _delta_referencia
- numpy
- DataFrame
- ndarray
- beta_range_reachable
- FactorModelBuilder
- MassiveBaseTests
- Series
- US Asset Manager.py
- cov_ewma_shrunk
- ResolveHorizonTests
- AtomicWriteTests
- cornish_fisher_params
- OptimizationError
- stage_fcf
- .compute
- ._solve_qubo_sa
- test_optimizer.py
- RiskProfileTests
- RiskFreeRateTests

## God Nodes (most connected - your core abstractions)
1. `run_pipeline()` - 29 edges
2. `FakeProvider` - 18 edges
3. `PortfolioOptimizer` - 17 edges
4. `FMPClient` - 16 edges
5. `APIAuthorizationError` - 16 edges
6. `ImpliedMomentsEngine` - 15 edges
7. `APIError` - 15 edges
8. `OptimizationResult` - 14 edges
9. `export_portfolio_json()` - 14 edges
10. `FMPClient` - 13 edges

## Surprising Connections (you probably didn't know these)
- `market_beta()` --implements--> `Market risk via beta band (market_beta, Blume shrinkage, raw beta for commodities)`  [EXTRACTED]
  US Asset Manager.py → README.md
- `mfik_cap_tenor()` --implements--> `BKM horizon scaling to 60 days and MFIK cap (mfik_cap_tenor)`  [EXTRACTED]
  risk_estimators.py → README.md
- `ImpliedTailModel` --implements--> `ImpliedTailModel (Cornish-Fisher marginals, Gaussian copula)`  [EXTRACTED]
  US Asset Manager.py → README.md
- `_client()` --calls--> `FMPClient`  [EXTRACTED]
  tests/test_fmp_client.py → fmp_client.py
- `resolve_risk_profile()` --implements--> `Risk profile selection (--risk-profile / RISK_PROFILE, resolve_risk_profile)`  [EXTRACTED]
  pipeline_io.py → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Corporate bond issuer screening funnel** — readme_risk_free_curve, readme_solvency_screen, readme_fcf_screen, readme_synthetic_rating, readme_composite_credit_score, readme_weighting_schemes, readme_minimum_required_yield [EXTRACTED 1.00]
- **ETF allocation pipeline phases (universe, factors, moments/covariance, optimization)** — readme_hybrid_universe, readme_factor_loading_matrix_b, readme_covariance_drd, readme_expected_return_mu, readme_mean_variance_optimization [EXTRACTED 1.00]
- **risk_estimators library components** — readme_covariance_ewma_shrunk, readme_q_to_p_correction, readme_portfolio_moments, readme_cornish_fisher, readme_svix_martin_wagner [EXTRACTED 1.00]

## Communities (52 total, 16 thin omitted)

### Community 0 - "_rating_rank"
Cohesion: 0.17
Nodes (8): effective_solvency_limits(), rating_bucket(), _rating_rank(), _selected_ratings(), stage_rating(), synthetic_rating(), validate_rating_selection(), _worst_selected_rating()

### Community 1 - "risk_estimators.py"
Cohesion: 0.13
Nodes (9): AM-PM repository (source of risk_estimators copy), Portfolio skewness/kurtosis in O(J n) with analytical gradients, Manual risk_estimators.py sync with AM-PM (drift check), SVIX / Martin-Wagner expected return (experimental, disabled), mfik_cap(), mfik_cap_tenor(), portfolio_moments(), q_to_p_correlation() (+1 more)

### Community 2 - "PortfolioOptimizer"
Cohesion: 0.22
Nodes (4): OptimizationResult, PassiveETFAllocationPipeline, PortfolioOptimizer, objective()

### Community 3 - "Mean-variance optimization with factor targets"
Cohesion: 0.06
Nodes (37): resolve_risk_free_rate(), Bjerksund-Stensland American option model, BKM horizon scaling to 60 days and MFIK cap (mfik_cap_tenor), Bakshi-Kapadia-Madan (BKM) model-free implied moments, Composite Credit Score, Cornish-Fisher VaR/CVaR (Maillard 2012), IG corporate bond issuer screening pipeline (run_pipeline), Covariance Sigma = D R D (+29 more)

### Community 4 - "FMPClient"
Cohesion: 0.16
Nodes (4): FMPClient, _latest(), stage_solvency(), _to_float()

### Community 5 - "test_html_reports_browser.py"
Cohesion: 0.11
Nodes (10): collect_page_errors(), install_offline_route(), wait_for_plotly(), AllocationDashboardTests, CorpFixedIncomeHTMLTests, CorpFixedIncomeReportTests, OfflineBrowserTestCase, _synthetic_corporate_inputs() (+2 more)

### Community 6 - "FakeResponse"
Cohesion: 0.12
Nodes (5): _client(), CorpTolerantClientTests, FakeResponse, SecretRedactionTests, TransportTests

### Community 7 - "scale_moments"
Cohesion: 0.25
Nodes (3): annualize(), scale_bkm_moments(), scale_moments()

### Community 8 - "Any"
Cohesion: 0.06
Nodes (16): APIAuthorizationError, APIError, BaseHTTPClient, FMPClient, _to_float(), to_years(), ETFDescriptor, _first_number() (+8 more)

### Community 9 - "Corp_FR_Optimization.py"
Cohesion: 0.26
Nodes (6): _abort_if_empty(), _check_keys(), export_universe_json(), print_funnel(), run_pipeline(), select_ratings()

### Community 10 - "._profile"
Cohesion: 0.11
Nodes (7): ExportProfileTests, FactorTargetTests, PortfolioConstraintTests, _reload_manager(), RiskContributionTests, RiskProfileSelectionTests, _synthetic_inputs()

### Community 11 - "pipeline_io.py"
Cohesion: 0.11
Nodes (12): atomic_write_json(), _atomic_write_text(), _cli_risk_profile(), _dumps(), _horizon_from_source(), _horizon_number(), months_to_days(), resolve_horizon_days() (+4 more)

### Community 12 - "FakeProvider"
Cohesion: 0.08
Nodes (8): FakeProvider, IncrementalCacheTests, boom(), LoaderIntegrationTests, OptimizerInputsTests, loader(), yahoo(), _raw_prices()

### Community 13 - "_tail_inputs"
Cohesion: 0.14
Nodes (5): OneSidedPenaltyTests, _tail_inputs(), TailModelTests, TailPenaltySolveTests, TailRiskReportTests

### Community 14 - "test_risk_estimators_sync.py"
Cohesion: 0.18
Nodes (5): definitions(), main(), _all_names(), _other_path(), RiskEstimatorsSyncTests

### Community 15 - "_load_manager"
Cohesion: 0.24
Nodes (3): ExportHorizonTests, _load_manager(), ManagerHorizonTests

### Community 16 - "math"
Cohesion: 0.08
Nodes (15): american_call(), american_price(), bs93_phi(), bs_price(), horizon_option_window(), iso_bogota(), normalize_weights(), now_bogota() (+7 more)

### Community 17 - "price_cache.py"
Cohesion: 0.10
Nodes (7): cache_dir_from_env(), _drop_open_session(), fetch_yahoo_adjusted_close(), _normalize(), PriceCache, resolve_price_sources(), to_yahoo_symbol()

### Community 18 - "mock_patch"
Cohesion: 0.15
Nodes (4): HorizonAlignmentTests, MfikCapTests, mock_patch, mock_stub()

### Community 21 - ".prepare"
Cohesion: 0.18
Nodes (4): ExpectedReturnModel, market_beta(), PipelineInputs, RedundancyFilter

### Community 22 - "pandas"
Cohesion: 0.26
Nodes (10): _banner(), _fmt_pct(), _overlay_pivot(), portfolio_summary(), print_curve(), print_overlay(), print_ranking(), print_refinitiv_instructions() (+2 more)

### Community 23 - "cornish_fisher_moments"
Cohesion: 0.22
Nodes (5): cornish_fisher_es_gradient(), cornish_fisher_moments(), cornish_fisher_tail(), cornish_fisher_z(), var_cvar_cornish_fisher()

### Community 24 - "test_pipeline_contract.py"
Cohesion: 0.25
Nodes (6): _am_pm_sample(), _load_by_path(), _load_us_manager(), PortfolioContractTests, _sibling_imports(), _us_sample()

### Community 25 - "RiskFreeCurve"
Cohesion: 0.15
Nodes (4): build_risk_free_curve(), RiskFreeCurve, stage_overlay(), redact_secrets()

### Community 27 - "os"
Cohesion: 0.15
Nodes (4): launch_browser(), load_playwright(), ReportPdfBrowserTests, ReportPdfUnitTests

### Community 28 - "stage_scoring"
Cohesion: 0.22
Nodes (4): cap_weights(), stage_scoring(), stage_weights(), zscore()

### Community 29 - "report_pdf.py"
Cohesion: 0.13
Nodes (5): default_pdf_path(), export_report_pdf(), main(), _QuietHandler, ReportExportError

### Community 31 - ".__init__"
Cohesion: 0.29
Nodes (3): higher_moments_admissible(), rescale_panel(), standardized_panel()

### Community 32 - "_delta_referencia"
Cohesion: 0.26
Nodes (4): _delta_referencia(), LedoitWolfEwmaTests, _retornos_normales(), _retornos_shock_covid()

### Community 33 - "numpy"
Cohesion: 0.14
Nodes (8): ewma_cov(), ewma_weights(), martin_wagner_excess_return(), nearest_psd(), portfolio_moment_gradients(), q_to_p_vol(), _nearest_psd(), _project_capped_simplex()

### Community 34 - "DataFrame"
Cohesion: 0.23
Nodes (3): ConsoleReporter, _historical_betas(), ImpliedCovarianceBuilder

### Community 36 - "beta_range_reachable"
Cohesion: 0.17
Nodes (3): beta_band_text(), beta_range_reachable(), BetaPoolFilter

### Community 37 - "FactorModelBuilder"
Cohesion: 0.26
Nodes (4): _clip(), _combine_scores(), FactorModelBuilder, _percentile_score()

### Community 40 - "US Asset Manager.py"
Cohesion: 0.16
Nodes (5): US Asset Allocation README, load_manager(), main(), configure_logging(), main()

### Community 41 - "cov_ewma_shrunk"
Cohesion: 0.25
Nodes (4): average_correlation(), cov_ewma_shrunk(), effective_sample_size(), ledoit_wolf_constant_correlation()

### Community 44 - "cornish_fisher_params"
Cohesion: 0.40
Nodes (4): cornish_fisher_domain(), cornish_fisher_params(), a_parametros(), residuo()

## Knowledge Gaps
- **13 isolated node(s):** `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Solvers: cvxpy, scipy SLSQP, QUBO simulated annealing`, `Linear program for factor target feasibility and relaxation`, `Free cash flow screen (increasing or CAGR > 3%)` (+8 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 279 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PortfolioOptimizer` connect `PortfolioOptimizer` to `beta_range_reachable`, `Series`, `US Asset Manager.py`, `OptimizationError`, `._solve_qubo_sa`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **What connects `Portfolio skewness/kurtosis in O(J n) with analytical gradients`, `SVIX / Martin-Wagner expected return (experimental, disabled)`, `Solvers: cvxpy, scipy SLSQP, QUBO simulated annealing` to the rest of the system?**
  _13 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk_estimators.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Why does `IG corporate bond issuer screening pipeline (run_pipeline)` connect `Mean-variance optimization with factor targets` to `Corp_FR_Optimization.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `Mean-variance optimization with factor targets` be split into smaller, more focused modules?**
  _Cohesion score 0.05555555555555555 - nodes in this community are weakly interconnected._
- **Why does `ResolveHorizonTests` connect `ResolveHorizonTests` to `test_optimizer.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `test_html_reports_browser.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10591133004926108 - nodes in this community are weakly interconnected._