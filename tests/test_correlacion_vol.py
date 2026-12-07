"""Correlación SPY–bonos y VIX. Sin red."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from contexto_mercado.correlacion import (  # noqa: E402
    construir_correlacion,
    correlacion_movil,
    texto_explicativo,
    vol_realizada,
)
from contexto_mercado.enganche import fragmentos_del_informe  # noqa: E402
from contexto_mercado.fred_series import FredCache  # noqa: E402
from contexto_mercado.informe_correlacion import fragmento_correlacion  # noqa: E402
from price_cache import PriceCache  # noqa: E402

CORTE = date(2025, 12, 31)


def _precios_opuestos(n: int = 900):
    indice = pd.bdate_range("2022-01-03", periods=n)
    signo = np.where(np.arange(n - 1) % 2 == 0, 0.01, -0.008)
    spy = np.empty(n)
    ief = np.empty(n)
    spy[0] = ief[0] = 100.0
    for i, retorno in enumerate(signo):
        spy[i + 1] = spy[i] * (1.0 + retorno)
        ief[i + 1] = ief[i] * (1.0 - retorno)
    return (
        pd.Series(spy, index=indice, name="SPY"),
        pd.Series(ief, index=indice, name="IEF"),
        indice[-1].date(),
    )


def _vix_largo(corte: date) -> pd.Series:
    indice = pd.bdate_range("2014-01-02", corte)
    return pd.Series(np.linspace(12.0, 28.0, len(indice)), index=indice, name="VIX")


class CorrelacionTests(unittest.TestCase):
    def test_retornos_opuestos_dan_correlacion_menos_uno(self):
        spy, ief, corte = _precios_opuestos()
        corr = correlacion_movil(spy, ief, 63)
        self.assertFalse(corr.empty)
        self.assertAlmostEqual(float(corr.iloc[-1]), -1.0, places=8)
        self.assertGreater(_anios(corr), 1.0)
        realizada = vol_realizada(spy, 21)
        self.assertFalse(realizada.empty)
        self.assertGreater(float(realizada.iloc[-1]), 0.0)

    def test_el_tablero_avisa_sin_caerse_y_usa_fred_si_yahoo_no_tiene_vix(self):
        spy, ief, corte = _precios_opuestos()
        vix = _vix_largo(corte)

        def precios(ticker, inicio, fin):
            if ticker == "^VIX":
                return pd.Series(dtype=float)
            if ticker == "TLT":
                raise RuntimeError("tlt caido")
            if ticker == "SPY":
                return spy
            if ticker == "IEF":
                return ief
            return pd.Series(dtype=float)

        def fred(series_id, inicio, fin):
            self.assertEqual(series_id, "VIXCLS")
            return vix

        tablero = construir_correlacion(
            corte, cache=PriceCache(None), fetcher=precios,
            descargador_fred=fred, cache_fred=FredCache(None),
            env={"PORTFOLIO_OUT_DIR": "/tmp/sin-portafolio-correlacion"},
            generado="2026-12-06T15:00:00-05:00",
        )
        por_clave = {fila.clave: fila for fila in tablero.filas}
        self.assertAlmostEqual(por_clave["SPY-IEF-252"].nivel, -1.0, places=6)
        self.assertAlmostEqual(por_clave["SPY-IEF-252"].cambios["ytd"], 0.0, places=6)
        self.assertIsNone(por_clave["SPY-TLT-63"].nivel)
        self.assertEqual(por_clave["vix"].fuente, "FRED VIXCLS")
        self.assertIsNotNone(por_clave["vix"].percentil)
        self.assertTrue(any("TLT" in aviso for aviso in tablero.avisos))
        self.assertNotIn("debería", tablero.texto)
        self.assertNotIn("conviene", tablero.texto)
        self.assertIn("SPY–IEF", tablero.texto)
        self.assertIn("-1.00", tablero.texto)
        html = fragmento_correlacion(tablero)
        self.assertIn("Correlación acciones-bonos y volatilidad", html)
        self.assertIn("Por qué el optimizador sale más cauto o más agresivo", html)
        self.assertIn("<svg", html)
        self.assertIn("n/d", html)
        self.assertNotIn("https://", html)
        self.assertIn("No hay una volatilidad de portafolio guardada", tablero.texto)

    def test_lee_la_volatilidad_guardada_sin_recalcularla(self):
        spy, ief, corte = _precios_opuestos()

        def precios(ticker, inicio, fin):
            if ticker == "^VIX":
                return _vix_largo(corte)
            if ticker == "TLT":
                return ief
            return spy if ticker == "SPY" else ief

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "portfolio_latest.json"
            path.write_text(json.dumps({
                "run_ts": "2026-12-01T10:00:00-05:00",
                "investment_profile": "Crecimiento",
                "metrics": {"volatility": 0.1234},
                "params": {"covariance_halflife_days": 60, "shrinkage": 0.1},
            }), encoding="utf-8")
            tablero = construir_correlacion(
                corte, cache=PriceCache(None), fetcher=precios,
                descargador_fred=lambda *a, **k: (_ for _ in ()).throw(AssertionError("fred")),
                cache_fred=FredCache(None),
                env={"PORTFOLIO_OUT_DIR": tmp},
                generado="2026-12-06T15:00:00-05:00",
            )
        self.assertAlmostEqual(tablero.lectura.volatilidad, 0.1234)
        self.assertIn("12.34%", tablero.texto)
        self.assertIn("no se recalcula", tablero.texto)
        self.assertIn("60 días", tablero.texto)

    def test_si_precios_y_vix_fallan_el_informe_sigue(self):
        def precios(ticker, inicio, fin):
            raise RuntimeError("yahoo caido")

        def fred(series_id, inicio, fin):
            raise RuntimeError("fred caido")

        tablero = construir_correlacion(
            CORTE, cache=PriceCache(None), fetcher=precios,
            descargador_fred=fred, cache_fred=FredCache(None),
            env={"PORTFOLIO_OUT_DIR": "/tmp/no-existe-correlacion"},
            generado="2026-12-06T15:00:00-05:00",
        )
        self.assertTrue(all(fila.nivel is None for fila in tablero.filas))
        html = fragmento_correlacion(tablero)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)


class OrdenYNumerosTests(unittest.TestCase):
    def test_el_bloque_va_despues_de_los_margenes(self):
        def precios(ticker, inicio, fin):
            indice = pd.bdate_range(inicio, fin)
            return pd.Series(np.linspace(100, 110, len(indice)), index=indice)

        def fred(series_id, inicio, fin):
            indice = pd.bdate_range("2016-01-04", fin)
            return pd.Series(1.2, index=indice)

        with mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", lambda *a, **k: pd.Series(dtype=float)), \
                mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", lambda *a, **k: pd.Series(dtype=float)), \
                mock.patch("contexto_mercado.tasas_monedas.bajar_boe", lambda *a, **k: {}):
            bloques = fragmentos_del_informe(
                CORTE, cache=PriceCache(None), fetcher=precios,
                descargador_fred=fred, cache_fred=FredCache(None),
                env={
                    "PORTFOLIO_OUT_DIR": "/tmp/no-existe-correlacion",
                    "UNIVERSE_OUT_DIR": "/tmp/no-existe-universo",
                    "USAA_MEMORIA_DIR": "/tmp/no-existe-memoria",
                    "USAA_FRED_CACHE": "off",
                },
                generado="2026-12-06T15:00:00-05:00",
            )
        html = "\n".join(bloques)
        self.assertLess(html.index("Visión de Isaac"), html.index("Cómo le fue al mercado"))
        self.assertLess(html.index("Cómo le fue al mercado"), html.index("Márgenes de crédito"))
        self.assertLess(html.index("Márgenes de crédito"), html.index("Correlación acciones-bonos"))
        self.assertLess(html.index("Correlación acciones-bonos"), html.index("Memoria entre corridas"))
        self.assertLess(html.index("Memoria entre corridas"), html.index("Curvas de tasas"))
        self.assertIn("Sin corrida anterior.", html)

    def test_no_cambia_el_solve_ni_el_overlay_de_credito(self):
        corp = _load("corp_fr_corr", "Corp_FR_Optimization.py")
        mgr = _load("us_mgr_corr", "US Asset Manager.py")
        antes = _resolver(mgr)
        overlay_antes = _overlay(corp)
        spy, ief, corte = _precios_opuestos()

        def precios(ticker, inicio, fin):
            return spy if ticker == "SPY" else ief

        construir_correlacion(
            corte, cache=PriceCache(None), fetcher=precios, cache_fred=FredCache(None),
            descargador_fred=lambda *a, **k: _vix_largo(corte),
            env={"PORTFOLIO_OUT_DIR": "/tmp/no-existe-correlacion"},
            generado="2026-12-06T15:00:00-05:00",
        )
        despues = _resolver(mgr)
        np.testing.assert_allclose(antes.weights.to_numpy(), despues.weights.to_numpy(), rtol=0, atol=0)
        self.assertEqual(antes.expected_return, despues.expected_return)
        self.assertEqual(antes.volatility, despues.volatility)
        pd.testing.assert_frame_equal(overlay_antes, _overlay(corp))
        self.assertNotIn("debería", texto_explicativo(
            construir_correlacion(
                corte, cache=PriceCache(None), fetcher=precios, cache_fred=FredCache(None),
                descargador_fred=lambda *a, **k: _vix_largo(corte),
                env={"PORTFOLIO_OUT_DIR": "/tmp/no-existe-correlacion"},
                generado="2026-12-06T15:00:00-05:00",
            )
        ))


def _anios(serie: pd.Series) -> float:
    return (serie.index[-1] - serie.index[0]).days / 365.25


def _vix_largo(corte: date) -> pd.Series:
    indice = pd.bdate_range("2014-01-02", corte)
    return pd.Series(np.linspace(12.0, 28.0, len(indice)), index=indice)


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
