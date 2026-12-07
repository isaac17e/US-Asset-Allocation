# Text kept for a decision

[README](../README.md)

Nothing in this file was dropped from the repository. The passages below are the old README's own words, moved here because they overlap or because a reader can take them for the current default. The same words also remain in the guide that owns the topic. Isaac can cut or rewrite them later.

## "Prepended to both HTML reports"

The file table says [`contexto_mercado/`](../contexto_mercado/) is "Prepended to both HTML reports and runnable on its own." That cell is kept in [módulos](modulos.md).

The same README then says `US Asset Manager.py` prepends the boards to the HTML it just wrote, and that the credit script does not: `python -m contexto_mercado.credito_oas` does. So the credit HTML gets the boards only through that command, not through `python Corp_FR_Optimization.py`. Both sentences are in [contexto de mercado](contexto_mercado.md) and [crédito](credito.md).

## Two pipelines, and a third entry point

Old opening:

> Two independent pipelines share a few support modules. Each one runs end to end, prints tables to the console, writes an interactive Plotly HTML report and exports a JSON file.

That is still true of [`US Asset Manager.py`](../US%20Asset%20Manager.py) and [`Corp_FR_Optimization.py`](../Corp_FR_Optimization.py). The same page then listed [`contexto_mercado/`](../contexto_mercado/) as a third row: prepended to both HTML reports and runnable on its own. The short README lists three tools so that package is visible. The "two pipelines" sentence is kept in [módulos](modulos.md). It is not a third optimizer.

## "IG corporate bonds" and the rating example

Old heading and table cell: **IG corporate bonds (USD)**.

The screen starts from investment-grade style solvency limits and then relaxes them. The same paragraph says issuers rated below BBB- survive only if the rating selection includes them. The example in that paragraph is:

> Set the range with `RATING_CEILING` and `RATING_FLOOR` (e.g. `"BBB"` and `"B+"` keep BBB, BBB-, BB+, BB, BB-, B+); or give an exact list in `RATING_SELECTION`, which overrides them; all `None` keeps everything.

Those two constants in `Corp_FR_Optimization.py` are `"BBB"` and `"B+"` today. `RATING_SELECTION` is also set, to `["B+", "B", "B-"]`, and a set list overrides the ceiling and the floor. A reader of the example alone can think the live filter is BBB through B+. The full paragraph is in [crédito](credito.md). The table cell "IG corporate bonds" is in [módulos](modulos.md).

## Six blocks, three orders

Old sentence:

> Points 1 to 6 of the market-context package are a short rules-based summary, this board, credit spreads, equity-bond correlation, run memory, and government yield curves with a currency matrix.

Later on the same page, **Márgenes de crédito** is "the second block", correlation is "the third block", run memory is "the fourth block", and yield curves are "the last block". That second list matches the display order only if the return board is block 1 and the summary is not counted.

[`contexto_mercado/__init__.py`](../contexto_mercado/__init__.py) numbers the work as puntos: 1 returns, 2 credit spreads, 3 correlation, 4 run memory, 5 summary, 6 yield curves and currencies. The summary's own text says it is written from "the four blocks below" and then also uses the currency block.

The HTML order in `fragmentos_del_informe` is summary, returns, margins, correlation, memory, curves. The short README follows that order. All three lists are real; they are not the same list. The original sentences are in [contexto de mercado](contexto_mercado.md).

## Repeated sentences

These showed up twice in the old README. Both copies are still in the guides.

**Price cache.** The ETF section and the market-context section both say Yahoo is the primary source, the cache lives in `/workspace/pipeline/state/prices`, `USAA_PRICE_CACHE_DIR` moves it and `USAA_PRICE_CACHE=off` disables it. The market-context copy adds that the board does not call FMP or Polygon, even if `USAA_PRICE_SOURCE` says otherwise. Copies: [optimizador de ETFs](optimizador_etfs.md), [contexto de mercado](contexto_mercado.md), [fuentes de datos](fuentes_de_datos.md).

**`USAA_CONTEXTO_MERCADO=off`.** Stated in the credit section (the `credito_oas` command skips the boards) and again in the market-context intro (the ETF HTML skips the insert). Copies: [crédito](credito.md), [contexto de mercado](contexto_mercado.md).

**Masked keys.** "Keys are masked in logs and error messages" in the API-key section; "API keys are masked in those messages" after a failed ticker or FRED series; "the key is masked in logs" on the FRED CSV fallback. Copies: [fuentes de datos](fuentes_de_datos.md), [contexto de mercado](contexto_mercado.md).

**The three commands.** Quick start repeated `python Corp_FR_Optimization.py` and `python -m contexto_mercado` inside the later sections, the second time with the extra flags. The short README keeps the main commands. The long forms are in [crédito](credito.md) and [contexto de mercado](contexto_mercado.md).

## FRED key and the public CSV

The provider table says `FRED_API_KEY` is required by `Corp_FR_Optimization.py`. That is what the credit script needs for the Treasury curve. The market-context OAS block can download `https://fred.stlouisfed.org/graph/fredgraph.csv?id=...` with no key, and uses the key only when it is set. The table is not wrong; it does not mention the CSV. Both statements are in [fuentes de datos](fuentes_de_datos.md) and [contexto de mercado](contexto_mercado.md).

## OAS history sentence

> FRED has published only about three years of these OAS series since April 2026, so that percentile is `n/d` until the history reaches five years, and the report says so.

This matches the comment in `contexto_mercado/margenes.py` (FRED, since April 2026, publishes only about three years of these OAS). It was not treated as obsolete. It is in [contexto de mercado](contexto_mercado.md) and [limitaciones](limitaciones.md).
