"""Memoria entre corridas. Sin red: JSON, HTML y precios de mentira."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from contexto_mercado.cli import main  # noqa: E402
from contexto_mercado.enganche import fragmentos_del_informe  # noqa: E402
from contexto_mercado.informe_memoria import fragmento_memoria  # noqa: E402
from contexto_mercado.memoria import (  # noqa: E402
    construir_memoria,
    extraer_minimos_html,
    retorno_compra_y_mantiene,
    retorno_rebalanceo_mensual,
)
from price_cache import PriceCache  # noqa: E402

CORTE = date(2025, 12, 31)
_PRECIOS = {
    "SPY": [("2025-01-02", 100.0), ("2025-02-03", 120.0), ("2025-03-03", 120.0)],
    "IEF": [("2025-01-02", 100.0), ("2025-02-03", 100.0), ("2025-03-03", 80.0)],
    "AGG": [("2025-01-02", 100.0), ("2025-02-03", 100.0), ("2025-03-03", 100.0)],
}


def _serie(ticker: str) -> pd.Series:
    puntos = _PRECIOS.get(ticker, [])
    if not puntos:
        return pd.Series(dtype=float)
    indice = pd.to_datetime([dia for dia, _valor in puntos])
    return pd.Series([valor for _dia, valor in puntos], index=indice)


def _precios(ticker: str, inicio: date, fin: date) -> pd.Series:
    return _serie(ticker)


class RetornoTests(unittest.TestCase):
    def test_compra_y_rebalanceo_mensual(self):
        indice = pd.to_datetime(["2025-01-02", "2025-02-03", "2025-03-03"])
        cuadro = pd.DataFrame({"SPY": [100.0, 120.0, 120.0], "IEF": [100.0, 100.0, 80.0]}, index=indice)
        pesos = {"SPY": 0.5, "IEF": 0.5}
        self.assertAlmostEqual(retorno_compra_y_mantiene(cuadro, pesos), 0.0)
        self.assertAlmostEqual(retorno_rebalanceo_mensual(cuadro, pesos), -0.01)
        solo = cuadro[["SPY"]]
        self.assertAlmostEqual(retorno_compra_y_mantiene(solo, {"SPY": 1.0}), 0.20)
        self.assertAlmostEqual(retorno_rebalanceo_mensual(solo, {"SPY": 1.0}), 0.20)
        self.assertIsNone(retorno_compra_y_mantiene(cuadro.iloc[:1], pesos))

    def test_el_heatmap_de_plotly_esta_en_porcentaje(self):
        fig = go.Figure([go.Heatmap(
            x=["AAA", "BBB"], y=["3Y", "5Y", "10Y"],
            z=[[4.10, 5.85], [4.20, 6.00], [4.40, 6.15]],
            texttemplate="%{z:.2f}",
        )])
        html = (
            "<h2>Yield Target mínimo por emisor y tenor (%)</h2>"
            + fig.to_html(full_html=False, include_plotlyjs=False)
        )
        minimos = extraer_minimos_html(html)
        self.assertAlmostEqual(minimos["BBB"]["10"], 0.0615)
        self.assertAlmostEqual(minimos["AAA"]["3"], 0.041)
        self.assertIsNone(extraer_minimos_html("<p>sin mapa</p>"))


class HistorialTests(unittest.TestCase):
    def test_sin_corridas_no_pide_precios_ni_falla(self):
        def precios(ticker, inicio, fin):
            raise AssertionError("no debía pedir precios")

        with tempfile.TemporaryDirectory() as tmp:
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=precios, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            self.assertEqual(tablero.etf, ())
            self.assertEqual(tablero.credito, ())
            html = fragmento_memoria(tablero)
        self.assertIn("Sin corrida anterior.", html)
        self.assertNotIn("Buy-and-hold", html)
        self.assertGreaterEqual(html.count("Sin corrida anterior."), 2)

    def test_una_corrida_guarda_el_json_y_no_compara(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            _etf(raiz / "port" / "portfolio_us_asset_manager_a.json", "2025-01-02T10:00:00-05:00", "moderado", {"SPY": 0.5, "IEF": 0.5})
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_prohibido, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            otra = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_prohibido, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            guardados = list((raiz / "mem").glob("*.json"))
            html = fragmento_memoria(tablero)
        self.assertEqual(len(guardados), 1)
        self.assertEqual(len(otra.etf), 1)
        self.assertIn("Sin corrida anterior.", html)
        self.assertIn("SPY 50.0%", html)
        self.assertIn("8.0%", html)
        self.assertNotIn("Buy-and-hold", html)

    def test_que_cambio_y_como_le_habria_ido(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            _etf(
                raiz / "port" / "portfolio_a.json", "2025-01-02T10:00:00-05:00", "moderado",
                {"SPY": 0.5, "IEF": 0.5}, {"expected_return": 0.08, "volatility": 0.10, "sharpe": 0.50},
            )
            _etf(
                raiz / "port" / "portfolio_b.json", "2025-06-02T10:00:00-05:00", "moderado",
                {"SPY": 0.2, "AGG": 0.8}, {"expected_return": 0.07, "volatility": 0.09, "sharpe": 0.40},
                inversion="Balanceado",
            )
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_precios, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            html = fragmento_memoria(tablero)
        self.assertEqual(len(tablero.cambios_etf), 1)
        cambio = tablero.cambios_etf[0]
        self.assertEqual(cambio.entran, ("AGG",))
        self.assertEqual(cambio.salen, ("IEF",))
        self.assertEqual(tablero.simulaciones[0].fecha, date(2025, 1, 2))
        self.assertAlmostEqual(tablero.simulaciones[0].buy_hold, 0.0)
        self.assertAlmostEqual(tablero.simulaciones[0].rebalanceo, -0.01)
        self.assertAlmostEqual(tablero.simulaciones[0].spy, 0.20)
        self.assertAlmostEqual(tablero.simulaciones[0].mezcla_buy_hold, 0.12)
        self.assertIn("Entran: AGG", html)
        self.assertIn("Salen: IEF", html)
        self.assertIn("-30.0 pp", html)
        self.assertIn("+80.0 pp", html)
        self.assertIn("-1.0 pp", html)
        self.assertIn("+0.0%", html)
        self.assertIn("-1.0%", html)
        self.assertIn("+20.0%", html)
        self.assertIn("+12.0%", html)
        self.assertIn("Simulación sin costos", html)
        self.assertIn("moderado (Balanceado)", html)

    def test_si_yahoo_falla_la_celda_es_nd(self):
        def precios(ticker, inicio, fin):
            raise RuntimeError("yahoo caido")

        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            _etf(raiz / "port" / "portfolio_a.json", "2025-01-02T10:00:00-05:00", "moderado", {"SPY": 1.0})
            _etf(raiz / "port" / "portfolio_b.json", "2025-06-02T10:00:00-05:00", "moderado", {"IEF": 1.0})
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=precios, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            html = fragmento_memoria(tablero)
        self.assertTrue(tablero.simulaciones)
        self.assertIsNone(tablero.simulaciones[0].buy_hold)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)

    def test_un_json_roto_no_tumba_el_resto(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "port").mkdir()
            (raiz / "port" / "portfolio_roto.json").write_text("{", encoding="utf-8")
            _etf(raiz / "port" / "portfolio_a.json", "2025-01-02T10:00:00-05:00", "moderado", {"SPY": 1.0})
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_prohibido, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
            html = fragmento_memoria(tablero)
        self.assertEqual(len(tablero.etf), 1)
        self.assertIn("Sin corrida anterior.", html)
        self.assertTrue(any("portfolio_roto.json" in aviso for aviso in tablero.avisos))


class CreditoTests(unittest.TestCase):
    def test_minimos_del_html_y_el_cambio_de_emisores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            primero = raiz / "uni" / "corp_fr_a.json"
            segundo = raiz / "uni" / "corp_fr_b.json"
            html_path = raiz / "credito.html"
            _credito(primero, "2025-01-02T10:00:00-05:00", [("AAA", "Uno"), ("BBB", "Dos")])
            _heatmap(html_path, ["AAA", "BBB"], [[4.10, 5.85], [4.20, 6.00], [4.40, 6.15]])
            _html_mas_viejo_que(html_path, primero)
            entorno = _env(tmp, html_path)
            construir_memoria(CORTE, cache=PriceCache(None), fetcher=_prohibido, env=entorno, generado="2026-12-06T12:00:00-05:00")
            _credito(segundo, "2025-06-02T10:00:00-05:00", [("BBB", "Dos"), ("CCC", "Tres")])
            _heatmap(html_path, ["BBB", "CCC"], [[5.90, 8.00], [6.10, 8.50], [6.30, 9.00]])
            _html_mas_viejo_que(html_path, segundo)
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_prohibido, env=entorno, generado="2026-12-06T12:00:00-05:00",
            )
            archivo_primero = next((raiz / "mem").glob("credito-*2025-01-02*.json"))
            guardado = json.loads(archivo_primero.read_text(encoding="utf-8"))
            html = fragmento_memoria(tablero)
        self.assertAlmostEqual(guardado["minimos"]["BBB"]["10"], 0.0615)
        self.assertEqual(tablero.cambio_credito.entran, ("CCC",))
        self.assertEqual(tablero.cambio_credito.salen, ("AAA",))
        self.assertIn("Entran: CCC", html)
        self.assertIn("Salen: AAA", html)
        self.assertIn("+0.15 pp", html)
        self.assertIn("6.15%", html)
        self.assertIn("6.30%", html)

    def test_sin_html_los_minimos_salen_nd(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            _credito(raiz / "uni" / "corp_fr_a.json", "2025-01-02T10:00:00-05:00", [("AAA", "Uno")])
            _credito(raiz / "uni" / "corp_fr_b.json", "2025-06-02T10:00:00-05:00", [("BBB", "Dos")])
            tablero = construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_prohibido, env=_env(tmp, raiz / "no-esta.html"),
                generado="2026-12-06T12:00:00-05:00",
            )
            html = fragmento_memoria(tablero)
        self.assertIsNone(tablero.credito[-1].minimos)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)
        self.assertTrue(any("HTML del crédito" in aviso for aviso in tablero.avisos))


class OrdenYCliTests(unittest.TestCase):
    def test_el_bloque_va_despues_de_la_correlacion(self):
        def precios(ticker, inicio, fin):
            indice = pd.bdate_range(inicio, fin)
            return pd.Series(np.linspace(100, 110, len(indice)), index=indice)

        def fred(series_id, inicio, fin):
            return pd.Series(1.2, index=pd.bdate_range("2016-01-04", fin))

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", lambda *a, **k: pd.Series(dtype=float)), \
                mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", lambda *a, **k: pd.Series(dtype=float)), \
                mock.patch("contexto_mercado.tasas_monedas.bajar_boe", lambda *a, **k: {}):
            bloques = fragmentos_del_informe(
                CORTE, cache=PriceCache(None), fetcher=precios, descargador_fred=fred,
                generado="2026-12-06T12:00:00-05:00", env=_env(tmp),
            )
        html = "\n".join(bloques)
        self.assertLess(html.index("Correlación acciones-bonos"), html.index("Memoria entre corridas"))
        self.assertLess(html.index("Memoria entre corridas"), html.index("Qué cambió frente a la corrida anterior"))

    def test_solo_memoria_no_pide_yahoo_ni_fred_si_no_hay_historial(self):
        def yahoo(ticker, inicio, fin):
            raise AssertionError("no debía pedir Yahoo")

        def fred(series_id, inicio, fin, env=None):
            raise AssertionError("no debía pedir FRED")

        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "memoria.html"
            with mock.patch.dict(os.environ, _env(tmp)):
                with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", yahoo):
                    with mock.patch("contexto_mercado.fred_series.bajar_serie", fred):
                        with mock.patch("sys.stdout"):
                            codigo = main(["--solo", "memoria", "--hasta", "2025-12-31", "--salida", str(salida)])
            html = salida.read_text(encoding="utf-8")
        self.assertEqual(codigo, 0)
        self.assertIn("Memoria entre corridas", html)
        self.assertIn("Sin corrida anterior.", html)
        self.assertNotIn("Cómo le fue al mercado", html)
        self.assertNotIn("Márgenes de crédito", html)


class InvarianzaTests(unittest.TestCase):
    def test_no_cambia_el_solve_ni_el_overlay(self):
        corp = _load("corp_fr_memoria", "Corp_FR_Optimization.py")
        mgr = _load("us_mgr_memoria", "US Asset Manager.py")
        antes = _resolver(mgr)
        overlay_antes = _overlay(corp)
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            _etf(raiz / "port" / "portfolio_a.json", "2025-01-02T10:00:00-05:00", "moderado", {"SPY": 0.5, "IEF": 0.5})
            _etf(raiz / "port" / "portfolio_b.json", "2025-06-02T10:00:00-05:00", "moderado", {"AGG": 1.0})
            construir_memoria(
                CORTE, cache=PriceCache(None), fetcher=_precios, env=_env(tmp),
                generado="2026-12-06T12:00:00-05:00",
            )
        despues = _resolver(mgr)
        np.testing.assert_allclose(antes.weights.to_numpy(), despues.weights.to_numpy(), rtol=0, atol=0)
        self.assertEqual(antes.expected_return, despues.expected_return)
        self.assertEqual(antes.volatility, despues.volatility)
        pd.testing.assert_frame_equal(overlay_antes, _overlay(corp))


class ArchivosProtegidosTests(unittest.TestCase):
    def test_corp_fr_sigue_igual_que_main_y_el_manager_solo_tiene_el_enganche(self):
        corp = subprocess.run(
            ["git", "diff", "--exit-code", "origin/main", "--", "Corp_FR_Optimization.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(corp.returncode, 0, corp.stdout)
        self.assertEqual(corp.stdout, "")
        numstat = subprocess.run(
            ["git", "diff", "--numstat", "origin/main", "--", "US Asset Manager.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        added, deleted, _path = numstat.stdout.strip().split(maxsplit=2)
        self.assertEqual((added, deleted), ("8", "1"))
        diff = subprocess.run(
            ["git", "diff", "origin/main", "--", "US Asset Manager.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertIn("anteponer_si_activo", diff.stdout)
        self.assertNotIn("memoria", diff.stdout)
        self.assertNotIn("USAA_OAS", diff.stdout)


def _env(tmp: str | Path, html: Path | None = None) -> dict[str, str]:
    raiz = Path(tmp)
    return {
        "PORTFOLIO_OUT_DIR": str(raiz / "port"),
        "UNIVERSE_OUT_DIR": str(raiz / "uni"),
        "USAA_MEMORIA_DIR": str(raiz / "mem"),
        "USAA_CREDITO_HTML": str(html or (raiz / "no-esta.html")),
        "USAA_PRICE_CACHE": "off",
        "USAA_FRED_CACHE": "off",
    }


def _etf(path: Path, run_ts: str, perfil: str, pesos: dict, metricas: dict | None = None, inversion: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema_version": 1,
        "optimizer": "us_asset_manager",
        "risk_profile": perfil,
        "investment_profile": inversion,
        "run_ts": run_ts,
        "tickers": list(pesos),
        "weights": pesos,
        "metrics": metricas or {"expected_return": 0.08, "volatility": 0.10, "sharpe": 0.50},
    }), encoding="utf-8")


def _credito(path: Path, run_ts: str, emisores: list[tuple[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema_version": 1,
        "source": "Corp_FR_Optimization",
        "run_ts": run_ts,
        "tickers": [ticker for ticker, _nombre in emisores],
        "details": [
            {"ticker": ticker, "name": nombre, "rank": i + 1, "score": 0.1}
            for i, (ticker, nombre) in enumerate(emisores)
        ],
    }), encoding="utf-8")


def _heatmap(path: Path, tickers: list[str], zeta: list[list[float]]) -> None:
    fig = go.Figure([go.Heatmap(x=tickers, y=["3Y", "5Y", "10Y"], z=zeta, texttemplate="%{z:.2f}")])
    path.write_text(
        "<html><body><h2>Yield Target mínimo por emisor y tenor (%)</h2>"
        + fig.to_html(full_html=False, include_plotlyjs=False)
        + "</body></html>",
        encoding="utf-8",
    )


def _html_mas_viejo_que(html: Path, json_path: Path) -> None:
    ahora = time.time()
    os.utime(html, (ahora - 100, ahora - 100))
    os.utime(json_path, (ahora, ahora))


def _prohibido(ticker, inicio, fin):
    raise AssertionError("no debía pedir precios")


def _load(alias: str, filename: str):
    spec = importlib.util.spec_from_file_location(alias, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


def _resolver(mgr):
    rng = np.random.default_rng(7)
    tickers = [f"E{i}" for i in range(8)]
    mu = pd.Series(rng.uniform(0.04, 0.12, 8), index=tickers)
    factor = rng.normal(size=(8, 8))
    cov = pd.DataFrame(factor @ factor.T / 8 * 0.02 + np.eye(8) * 0.01, index=tickers, columns=tickers)
    factores = pd.DataFrame(
        rng.uniform(0.1, 0.9, (8, len(mgr.FACTORS))), index=tickers, columns=list(mgr.FACTORS),
    )
    perfil = mgr.ProfileConfig("test", 4.0, 0.4, {nombre: 0.0 for nombre in mgr.FACTORS})
    return mgr.PortfolioOptimizer(mu, cov, factores, perfil).solve("scipy")


def _overlay(corp):
    top = pd.DataFrame({
        "symbol": ["ACME"], "rating": ["BBB"], "ratingBucket": ["BBB"], "CompositeScore": [0.0],
    })
    curva = corp.RiskFreeCurve(
        np.array([1.0, 5.0, 10.0]), np.array([4.2, 4.2, 4.2]),
        {1.0: "2026-01-01", 5.0: "2026-01-01", 10.0: "2026-01-01"},
    )
    return corp.stage_overlay(top, curva)


if __name__ == "__main__":
    unittest.main()
