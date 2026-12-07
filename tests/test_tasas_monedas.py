"""Curvas y monedas. Sin red: CSV, series y precios de mentira."""

from __future__ import annotations

import os
import subprocess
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

from contexto_mercado.cli import main  # noqa: E402
from contexto_mercado.informe_tasas_monedas import fragmento_tasas_monedas  # noqa: E402
from contexto_mercado.resumen import palabra_prohibida, redactar  # noqa: E402
from contexto_mercado.tasas_monedas import (  # noqa: E402
    cambio_cruzado,
    construir_tasas_monedas,
    fecha_excel,
    parsear_bundesbank,
    parsear_ecb,
    retorno_local,
)
from price_cache import PriceCache  # noqa: E402

CORTE = date(2025, 12, 31)
_BUND = """unit,PROZENT,
2024-01-02,2.10,
2025-01-02,.,
2025-12-30,2.40,
"""
_ECB = """KEY,TIME_PERIOD,OBS_VALUE
YC.X,2025-01-02,1.80
YC.X,2025-12-30,2.10
"""


class ParserTests(unittest.TestCase):
    def test_bundesbank_ignora_puntos_y_deja_el_porcentaje(self):
        serie = parsear_bundesbank(_BUND)
        self.assertEqual(len(serie), 2)
        self.assertAlmostEqual(float(serie.iloc[-1]), 2.40)

    def test_ecb_lee_time_period(self):
        serie = parsear_ecb(_ECB)
        self.assertAlmostEqual(float(serie.iloc[-1]), 2.10)

    def test_fecha_excel(self):
        self.assertEqual(fecha_excel(46356), date(2026, 11, 30))


class ReglaTests(unittest.TestCase):
    def test_el_retorno_local_separa_el_efecto_moneda(self):
        # 10% en USD y la moneda subió 4% en dólares -> local ≈ 5.77%.
        self.assertAlmostEqual(retorno_local(0.10, 0.04), 1.10 / 1.04 - 1)
        self.assertAlmostEqual(cambio_cruzado(0.10, 0.04), 1.10 / 1.04 - 1)
        self.assertAlmostEqual(cambio_cruzado(0.0, 0.0), 0.0)

    def test_alemania_vieja_pasa_al_proxy_del_bce_y_un_plazo_roto_es_nd(self):
        def bund(plazo, inicio, fin):
            return pd.Series([1.5], index=pd.to_datetime(["2020-01-02"]))

        def ecb(plazo, inicio, fin):
            if plazo == 30:
                raise RuntimeError("sin 30 años")
            indice = pd.bdate_range(inicio, fin)
            return pd.Series(2.5, index=indice)

        tablero = _construir(bund=bund, ecb=ecb, boe=_boe_plano)
        alemania = tablero.curvas[1]
        self.assertIn("proxy", alemania.fuente)
        niveles = {punto.plazo: punto.nivel for punto in alemania.puntos}
        self.assertAlmostEqual(niveles[10], 2.5)
        self.assertIsNone(niveles[30])
        html = fragmento_tasas_monedas(tablero)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)

    def test_reino_unido_sin_banco_cae_al_fred_de_10_anos(self):
        def boe(inicio, fin):
            raise RuntimeError("zip caido")

        tablero = _construir(bund=_bund_fresco, ecb=_ecb_fresco, boe=boe, fred=_fred)
        reino = tablero.curvas[2]
        self.assertIn("FRED", reino.fuente)
        self.assertEqual(reino.frecuencia, "mensual")
        niveles = {punto.plazo: punto.nivel for punto in reino.puntos}
        self.assertIsNone(niveles[2])
        self.assertIsNotNone(niveles[10])
        self.assertTrue(any("10 años mensual" in aviso for aviso in tablero.avisos))

    def test_si_todo_falla_el_bloque_no_se_cae(self):
        def explota(*_args, **_kwargs):
            raise RuntimeError("fuente caida")

        tablero = construir_tasas_monedas(
            CORTE, cache=PriceCache(None), fetcher=_precio_vacio,
            descargador_fred=explota, descargador_bund=explota, descargador_ecb=explota, descargador_boe=explota,
            generado="2026-12-06T12:00:00-05:00", env={"USAA_FRED_CACHE": "off", "USAA_PRICE_CACHE": "off"},
        )
        html = fragmento_tasas_monedas(tablero)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)

    def test_la_matriz_y_el_dolar_describen_sin_opinar(self):
        tablero = _construir(bund=_bund_fresco, ecb=_ecb_fresco, boe=_boe_plano, fred=_fred, fx=_fx)
        eurusd = dict(tablero.monedas[0].cambios)["ytd"]
        self.assertAlmostEqual(eurusd, 0.10)
        fila_eur = dict(tablero.matriz)["EUR"]
        # Columna 0 es USD: el euro subió 10% en dólares.
        self.assertAlmostEqual(fila_eur[0], 0.10)
        # Contra sí mismo, cero.
        self.assertAlmostEqual(fila_eur[1], 0.0)
        frase = redactar(monedas=tablero, env={}).frases[0]
        self.assertIn("dólar", frase)
        self.assertTrue("fortaleció" in frase or "debilitó" in frase)
        self.assertIsNone(palabra_prohibida(frase))
        vgk = next(fila for fila in tablero.etfs if fila.ticker == "VGK")
        self.assertAlmostEqual(vgk.retorno_usd, 0.10)
        self.assertAlmostEqual(vgk.efecto_moneda, 0.10)
        self.assertAlmostEqual(vgk.retorno_local, 0.0)


class OrdenYCliTests(unittest.TestCase):
    def test_solo_tasas_no_abre_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "tasas.html"
            with mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", _bund_fresco):
                with mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", _ecb_fresco):
                    with mock.patch("contexto_mercado.tasas_monedas.bajar_boe", _boe_plano):
                        with mock.patch("contexto_mercado.fred_series.bajar_serie", _fred):
                            with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", _yahoo):
                                with mock.patch.dict(os.environ, {"USAA_FRED_CACHE": "off", "USAA_PRICE_CACHE": "off"}):
                                    with mock.patch("sys.stdout"):
                                        codigo = main([
                                            "--solo", "tasas_monedas", "--hasta", "2025-12-31", "--salida", str(salida),
                                        ])
            html = salida.read_text(encoding="utf-8")
        self.assertEqual(codigo, 0)
        self.assertIn("Curvas de tasas", html)
        self.assertIn("Matriz cruzada", html)
        self.assertNotIn("Cómo le fue al mercado", html)
        self.assertIsNone(palabra_prohibida(html))


class InvarianzaTests(unittest.TestCase):
    def test_no_cambia_el_solve_ni_el_overlay(self):
        import importlib.util
        corp = _load("corp_fr_tasas", "Corp_FR_Optimization.py")
        mgr = _load("us_mgr_tasas", "US Asset Manager.py")
        antes = _resolver(mgr)
        overlay = _overlay(corp)
        _construir(bund=_bund_fresco, ecb=_ecb_fresco, boe=_boe_plano, fred=_fred)
        despues = _resolver(mgr)
        np.testing.assert_allclose(antes.weights.to_numpy(), despues.weights.to_numpy(), rtol=0, atol=0)
        self.assertEqual(antes.expected_return, despues.expected_return)
        pd.testing.assert_frame_equal(overlay, _overlay(corp))


class ArchivosProtegidosTests(unittest.TestCase):
    def test_los_dos_archivos_siguen_como_pidio_isaac(self):
        corp = subprocess.run(
            ["git", "diff", "--exit-code", "origin/main", "--", "Corp_FR_Optimization.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(corp.returncode, 0, corp.stdout)
        numstat = subprocess.run(
            ["git", "diff", "--numstat", "origin/main", "--", "US Asset Manager.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        added, deleted, _path = numstat.stdout.strip().split(maxsplit=2)
        self.assertEqual((added, deleted), ("8", "1"))


def _construir(bund, ecb, boe, fred=None, fx=None):
    return construir_tasas_monedas(
        CORTE, cache=PriceCache(None), fetcher=fx or _precio_plano,
        descargador_fred=fred or _fred, descargador_bund=bund, descargador_ecb=ecb, descargador_boe=boe,
        generado="2026-12-06T12:00:00-05:00",
        env={"USAA_FRED_CACHE": "off", "USAA_PRICE_CACHE": "off"},
    )


def _serie_corte(inicio, fin, nivel):
    indice = pd.bdate_range(min(inicio, date(2024, 1, 2)), fin)
    return pd.Series(nivel, index=indice)


def _bund_fresco(plazo, inicio, fin):
    return _serie_corte(inicio, fin, 2.2)


def _ecb_fresco(plazo, inicio, fin):
    return _serie_corte(inicio, fin, 2.4)


def _boe_plano(inicio, fin):
    return {plazo: _serie_corte(inicio, fin, 4.0) for plazo in (2, 5, 10, 30)}


def _fred(series_id, inicio, fin, env=None):
    return _serie_corte(inicio, fin, 4.2)


def _precio_plano(ticker, inicio, fin):
    return _serie_corte(inicio, fin, 100.0)


def _precio_vacio(ticker, inicio, fin):
    raise RuntimeError("sin precios")


def _fx(ticker, inicio, fin):
    indice = pd.to_datetime(["2024-12-31", "2025-12-31"])
    if ticker == "EURUSD=X":
        return pd.Series([1.0, 1.1], index=indice)
    if ticker == "VGK":
        return pd.Series([100.0, 110.0], index=indice)
    return pd.Series([100.0, 100.0], index=indice)


def _yahoo(ticker, inicio, fin):
    return _precio_plano(ticker, inicio, fin)


def _load(alias, filename):
    import importlib.util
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
