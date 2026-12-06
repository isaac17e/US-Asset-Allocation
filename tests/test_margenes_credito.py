"""Márgenes FRED y el ajuste OAS del yield mínimo. Sin red: series de mentira."""

from __future__ import annotations

import contextlib
import importlib.util
import io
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

from contexto_mercado import ajuste_oas  # noqa: E402
from contexto_mercado.credito_oas import envolver, inyectar_tabla  # noqa: E402
from contexto_mercado.fred_series import (  # noqa: E402
    FredCache,
    obtener_serie,
    parsear_csv,
    url_csv,
)
from contexto_mercado.informe_margenes import fragmento_margenes  # noqa: E402
from contexto_mercado.margenes import CATALOGO, SerieFred, construir_margenes  # noqa: E402

SECRETO = "SUPERSECRET99"
CORTE = date(2025, 12, 31)


def _load_corp():
    spec = importlib.util.spec_from_file_location("corp_fr_margenes", ROOT / "Corp_FR_Optimization.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["corp_fr_margenes"] = module
    spec.loader.exec_module(module)
    return module


def _serie_oas(nivel: float = 1.20, ultimo: float = 1.50, corte: date = CORTE) -> pd.Series:
    indice = pd.bdate_range("2018-01-02", corte)
    serie = pd.Series(nivel, index=indice)
    serie.iloc[-1] = ultimo
    return serie


class FredSeriesTests(unittest.TestCase):
    def test_el_csv_publico_no_lleva_clave_y_parsea_los_huecos(self):
        url = url_csv("BAMLC0A4CBBB", date(2016, 1, 4), CORTE)
        self.assertNotIn("api_key", url)
        self.assertIn("id=BAMLC0A4CBBB", url)
        serie = parsear_csv(
            "observation_date,BAMLC0A4CBBB\n2024-01-02,1.20\n2024-01-03,.\n2024-01-04,1.50\n",
            "BAMLC0A4CBBB",
        )
        self.assertEqual(list(serie), [1.20, 1.50])

    def test_la_api_rota_cae_al_csv_y_tapa_la_clave(self):
        import contexto_mercado.fred_series as fred_series

        buena = pd.Series([4.1], index=pd.to_datetime(["2025-12-31"]), name="DGS10")
        with mock.patch.dict(os.environ, {"FRED_API_KEY": SECRETO}):
            with mock.patch.object(fred_series, "_bajar_api", side_effect=RuntimeError(f"api_key={SECRETO}")):
                with mock.patch.object(fred_series, "_bajar_csv", return_value=buena) as csv:
                    with self.assertLogs("Contexto", level="WARNING") as logs:
                        serie = fred_series.bajar_serie("DGS10", date(2025, 1, 2), CORTE)
        csv.assert_called_once()
        self.assertEqual(float(serie.iloc[-1]), 4.1)
        self.assertNotIn(SECRETO, "\n".join(logs.output))
        self.assertIn("***", "\n".join(logs.output))

    def test_el_cache_guarda_y_la_segunda_lectura_no_descarga(self):
        llamadas = []

        def bajar(series_id, inicio, fin):
            llamadas.append(series_id)
            indice = pd.bdate_range(inicio, fin)
            return pd.Series(1.1, index=indice, name=series_id)

        with tempfile.TemporaryDirectory() as tmp:
            cache = FredCache(tmp)
            fin = date(2026, 12, 4)
            primera, aviso = obtener_serie(
                "DGS10", date(2024, 1, 2), fin, cache=cache, descargador=bajar,
            )
            segunda, aviso2 = obtener_serie(
                "DGS10", date(2024, 1, 2), fin, cache=cache, descargador=bajar,
            )
            texto = (Path(tmp) / "DGS10.csv").read_text(encoding="utf-8")
        self.assertEqual(aviso, "")
        self.assertEqual(aviso2, "")
        self.assertEqual(llamadas, ["DGS10"])
        self.assertEqual(len(primera), len(segunda))
        self.assertIn("# source=fred", texto)
        self.assertIn("covered_from=2024-01-02", texto)

    def test_un_fallo_sin_cache_no_lanza(self):
        def boom(series_id, inicio, fin):
            raise RuntimeError(f"api_key={SECRETO}")

        with mock.patch.dict(os.environ, {"FRED_API_KEY": SECRETO}):
            with self.assertLogs("Contexto", level="WARNING") as logs:
                serie, aviso = obtener_serie(
                    "BAMLC0A0CM", date(2024, 1, 2), CORTE,
                    cache=FredCache(None), descargador=boom,
                )
        self.assertTrue(serie.empty)
        self.assertIn("BAMLC0A0CM", aviso)
        self.assertNotIn(SECRETO, aviso)
        self.assertNotIn(SECRETO, "\n".join(logs.output))


class MargenTableroTests(unittest.TestCase):
    def test_cambio_en_pb_percentil_largo_y_corto_en_nd(self):
        larga = _serie_oas(1.00, 1.20)
        corta = pd.Series(1.40, index=pd.bdate_range("2024-06-03", CORTE))
        catalogo = (
            SerieFred("Investment grade", "BBB", "BAMLC0A4CBBB", "pb", "#123456"),
            SerieFred("Tesoro", "10 años", "DGS10", "pct", "#806000"),
            SerieFred("High yield", "CCC", "BAMLH0A3HYC", "pb", "#7b2d12"),
        )
        tesoro = pd.Series(4.00, index=pd.bdate_range("2016-01-04", CORTE))
        tesoro.iloc[-1] = 4.25
        tablero = construir_margenes(
            CORTE,
            catalogo=catalogo,
            series={"BAMLC0A4CBBB": larga, "DGS10": tesoro, "BAMLH0A3HYC": corta},
            generado="2026-12-06T12:00:00-05:00",
        )
        por_id = {fila.serie.serie_id: fila for fila in tablero.filas}
        self.assertAlmostEqual(por_id["BAMLC0A4CBBB"].nivel, 120.0)
        self.assertAlmostEqual(por_id["BAMLC0A4CBBB"].cambios["ytd"], 20.0)
        self.assertIsNotNone(por_id["BAMLC0A4CBBB"].percentil)
        self.assertGreaterEqual(por_id["DGS10"].anios_percentil, 5.0)
        self.assertIsNone(por_id["BAMLH0A3HYC"].percentil)
        html = fragmento_margenes(tablero)
        self.assertIn("Márgenes de crédito", html)
        self.assertIn("120 pb", html)
        self.assertIn("+20 pb", html)
        self.assertIn("n/d", html)
        self.assertIn("<svg", html)
        self.assertIn("polyline", html)
        self.assertNotIn("https://", html)
        self.assertLess(html.index(">Investment grade<"), html.index(">Tesoro<"))
        self.assertTrue(any("BAMLH0A3HYC" in aviso for aviso in tablero.avisos))

    def test_el_tablero_no_se_cae_si_fred_no_responde(self):
        def boom(series_id, inicio, fin):
            raise RuntimeError("fred caído")

        tablero = construir_margenes(
            CORTE, catalogo=CATALOGO[:1], cache=FredCache(None), descargador=boom,
            generado="2026-12-06T12:00:00-05:00",
        )
        self.assertIsNone(tablero.filas[0].nivel)
        html = fragmento_margenes(tablero)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)
        self.assertIn("BAMLC0A0CM", html)


class AjusteOasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corp = _load_corp()

    def _top(self, score: float = 0.0, rating: str = "BBB"):
        return pd.DataFrame({
            "symbol": ["ACME"],
            "rating": [rating],
            "ratingBucket": [rating.rstrip("+-")],
            "CompositeScore": [score],
            "companyName": ["Acme"],
            "Rank": [1],
            "ratingSource": ["Sintético"],
            "interestCoverage": [5.0],
            "debtToEbitda": [2.0],
            "fcfCAGR": [0.04],
            "fcfCAGR_used": [0.04],
            "Z_Coverage": [0.1],
            "Z_Debt": [0.1],
            "Z_FCF": [0.1],
            "Z_Rating": [0.1],
            "marketCap": [3e9],
        })

    def _curva(self):
        return self.corp.RiskFreeCurve(
            np.array([1.0, 5.0, 10.0]), np.array([4.2, 4.2, 4.2]),
            {1.0: "2026-01-01", 5.0: "2026-01-01", 10.0: "2026-01-01"},
        )

    def _fijo(self, tenor: float, score: float = 0.0, bucket: str = "BBB") -> float:
        base = self.corp.MIN_SPREAD_BPS_BY_BUCKET[bucket]
        prima = self.corp.TENOR_PREMIUM_BPS[tenor]
        ajuste = self.corp.SCORE_SPREAD_ADJ_BPS_PER_UNIT * score
        spread = max(base + prima + ajuste, 0.0)
        return 0.042 + spread / 10_000.0

    def test_apagado_el_yield_es_el_de_hoy(self):
        top = self._top()
        curva = self._curva()
        with mock.patch.dict(os.environ, {"USAA_OAS_MERCADO": "on"}):
            apagado = self.corp.stage_overlay(top, curva)
        por_defecto = self.corp.stage_overlay(top, curva)
        self.assertEqual(
            list(apagado.columns),
            ["symbol", "rating", "tenor", "Rf", "MinSpread_bps", "YieldTarget"],
        )
        pd.testing.assert_frame_equal(apagado, por_defecto)
        for tenor in (3.0, 5.0, 10.0):
            fila = apagado[apagado["tenor"] == tenor].iloc[0]
            self.assertAlmostEqual(fila.YieldTarget, self._fijo(tenor), places=8)
        self.assertFalse(ajuste_oas.pedido(False, env={"USAA_OAS_MERCADO": "on"}))
        self.assertTrue(ajuste_oas.pedido(None, env={}, argv=["prog", "--oas-mercado"]))

    def test_encendido_suma_el_desvio_y_el_fijo_no_se_mueve(self):
        """BBB, score 0, Rf 4.20%. OAS 1.50% frente a mediana 1.20% → +30 pb.

        A 10 años el fijo es 5.85% y el ajustado 6.15%.
        """
        top = self._top()
        curva = self._curva()
        fijo = self.corp.stage_overlay(top, curva)
        ajustado = ajuste_oas.aplicar(fijo, {"BBB": 30.0}, "ejemplo")
        pd.testing.assert_series_equal(
            fijo["YieldTarget"].reset_index(drop=True),
            ajustado["YieldTarget"].reset_index(drop=True),
            check_names=False,
        )
        diez = ajustado[ajustado["tenor"] == 10.0].iloc[0]
        self.assertAlmostEqual(diez.YieldTarget, 0.0585, places=6)
        self.assertAlmostEqual(diez.YieldTargetAjustado, 0.0615, places=6)
        self.assertAlmostEqual(diez.MinSpreadAjustado_bps, 195.0, places=6)
        suelo = ajuste_oas.aplicar(fijo, {"BBB": -10_000.0}, "suelo")
        self.assertAlmostEqual(suelo[suelo["tenor"] == 10.0].iloc[0].YieldTargetAjustado, 0.042, places=6)

    def test_la_mediana_de_la_serie_da_el_desvio_del_ejemplo(self):
        serie = _serie_oas(1.20, 1.50)
        desvios, nota = ajuste_oas.calcular_desvios(
            CORTE, series={"BAMLC0A4CBBB": serie}, env={"USAA_OAS_VENTANA_ANIOS": "5"},
        )
        self.assertAlmostEqual(desvios["BBB"], 30.0, places=6)
        self.assertIn("mediana de 5 años", nota)
        self.assertNotIn("AAA", desvios)

    def test_si_fred_falla_el_ajustado_vuelve_al_fijo(self):
        def boom(series_id, inicio, fin, env=None):
            raise RuntimeError(f"api_key={SECRETO}")

        top = self._top()
        curva = self._curva()
        with mock.patch("contexto_mercado.fred_series.bajar_serie", boom):
            with mock.patch.dict(os.environ, {"FRED_API_KEY": SECRETO, "USAA_FRED_CACHE": "off"}):
                with self.assertLogs("Contexto", level="WARNING") as logs:
                    frame = ajuste_oas.aplicar_si_corresponde(self.corp.stage_overlay(top, curva), ajuste=True)
        pd.testing.assert_series_equal(
            frame["YieldTarget"].reset_index(drop=True),
            frame["YieldTargetAjustado"].reset_index(drop=True),
            check_names=False,
        )
        self.assertIn("mínimos fijos", frame["AjusteNota"].iloc[0])
        self.assertNotIn(SECRETO, frame["AjusteNota"].iloc[0])
        self.assertNotIn(SECRETO, "\n".join(logs.output))

    def test_el_informe_muestra_fijo_y_ajustado_solo_si_esta_encendido(self):
        top = self.corp.stage_weights(self._top())
        curva = self._curva()
        fijo = self.corp.stage_overlay(top, curva)
        resumen = self.corp.portfolio_summary(top, fijo)
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "credito.html"
            with mock.patch.object(self.corp, "HTML_OUTPUT_PATH", str(salida)):
                self.corp.build_html_report(curva, [("Inicial", 1)], top, fijo, resumen, 0)
            apagado = salida.read_text(encoding="utf-8")
        ajustado = ajuste_oas.aplicar(fijo, {"BBB": 30.0}, "ejemplo")
        envuelto = envolver(self.corp, ajuste=False)
        resumen_aj = envuelto.portfolio_summary(top, ajustado)
        encendido = inyectar_tabla(apagado, ajustado)
        self.assertNotIn("Yield mínimo: fijo y ajustado por OAS", apagado)
        self.assertEqual(apagado.count('class="plotly-graph-div"'), 6)
        self.assertIn("Yield mínimo: fijo y ajustado por OAS", encendido)
        self.assertIn("5.85%", encendido)
        self.assertIn("6.15%", encendido)
        self.assertEqual(encendido.count('class="plotly-graph-div"'), 6)
        self.assertIn("<h2>Yield Target mínimo por emisor y tenor (%)</h2>", encendido)
        self.assertNotIn("Yield Target ajustado 10Y", resumen.index)
        self.assertIn("Yield Target ajustado 10Y", resumen_aj.index)

    def test_corp_fr_es_identico_a_main(self):
        resultado = subprocess.run(
            ["git", "diff", "--exit-code", "origin/main", "--", "Corp_FR_Optimization.py"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout)
        self.assertEqual(resultado.stdout, "")


class CliMargenesTests(unittest.TestCase):
    def test_solo_margenes_no_pide_precios_y_solo_retornos_no_pide_fred(self):
        from contexto_mercado.cli import main

        def yahoo(ticker, inicio, fin):
            raise AssertionError("no debía pedir Yahoo")

        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "margenes.html"
            with mock.patch.dict(os.environ, {"USAA_FRED_CACHE": "off", "USAA_PRICE_CACHE": "off"}):
                with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", yahoo):
                    with mock.patch("contexto_mercado.fred_series.bajar_serie", _serie_descarga):
                        with contextlib.redirect_stdout(io.StringIO()):
                            codigo = main(["--solo", "margenes", "--hasta", "2025-12-31", "--salida", str(salida)])
            html = salida.read_text(encoding="utf-8")
        self.assertEqual(codigo, 0)
        self.assertIn("Márgenes de crédito", html)
        self.assertNotIn("Cómo le fue al mercado", html)

        def fred_prohibido(series_id, inicio, fin, env=None):
            raise AssertionError("no debía pedir FRED")

        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "retornos.html"
            with mock.patch.dict(os.environ, {"USAA_PRICE_CACHE": "off"}):
                with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", _precio):
                    with mock.patch("contexto_mercado.fred_series.bajar_serie", fred_prohibido):
                        with contextlib.redirect_stdout(io.StringIO()):
                            codigo = main(["--solo", "retornos", "--hasta", "2025-12-31", "--salida", str(salida)])
        self.assertEqual(codigo, 0)


def _serie_descarga(series_id, inicio, fin, env=None):
    indice = pd.bdate_range("2016-01-04", fin)
    nivel = 4.0 if str(series_id).startswith("DGS") else 1.2
    return pd.Series(nivel, index=indice, name=series_id)


def _precio(ticker, inicio, fin):
    indice = pd.bdate_range(inicio, fin)
    return pd.Series(100.0, index=indice)


if __name__ == "__main__":
    unittest.main()
