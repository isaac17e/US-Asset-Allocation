"""Tablero «Cómo le fue al mercado». Sin red: precios de mentira y el caché en un temporal."""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import price_cache  # noqa: E402
from contexto_mercado.fred_series import FredCache  # noqa: E402
from contexto_mercado.catalogo import CATALOGO, tickers_unicos  # noqa: E402
from contexto_mercado.cli import main  # noqa: E402
from contexto_mercado.enganche import (  # noqa: E402
    MARCA_FIN,
    MARCA_INICIO,
    activo,
    anteponer_si_activo,
    insertar_en_html,
    quitar_tablero,
)
from contexto_mercado.informe import clase_retorno, documento_html, formato_retorno, fragmento_html  # noqa: E402
from contexto_mercado.periodos import fecha_corta, hoy_nueva_york, rango_descarga, restar_meses, ventanas  # noqa: E402
from contexto_mercado.precios import descargar_precios  # noqa: E402
from contexto_mercado.retornos import armar, retorno_ventana  # noqa: E402
from contexto_mercado.tablero import construir  # noqa: E402

SECRETO = "SUPERSECRET99"
CORTE = date(2025, 12, 31)


def _load(alias: str, filename: str):
    spec = importlib.util.spec_from_file_location(alias, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


def _fuente(path: Path, nombre: str, clase: str | None = None) -> str:
    texto = path.read_text(encoding="utf-8")
    arbol = ast.parse(texto)
    nodos = arbol.body
    if clase is not None:
        for nodo in nodos:
            if isinstance(nodo, ast.ClassDef) and nodo.name == clase:
                nodos = nodo.body
                break
        else:
            raise AssertionError(clase)
    for nodo in nodos:
        if isinstance(nodo, ast.FunctionDef) and nodo.name == nombre:
            return ast.get_source_segment(texto, nodo) or ""
    raise AssertionError(nombre)


def _serie_manual() -> pd.Series:
    """Tres cierres con retornos que se pueden hacer a mano."""
    return pd.Series(
        [100.0, 110.0, 121.0],
        index=pd.to_datetime(["2024-12-31", "2025-02-28", "2025-03-31"]),
    )


def _laborables(inicio: date, fin: date, nivel: float = 100.0) -> pd.Series:
    indice = pd.bdate_range(inicio, fin)
    return pd.Series(nivel + np.arange(len(indice), dtype=float), index=indice)


def _fred_plano(series_id, inicio, fin, env=None):
    """Serie FRED de mentira, larga, para no salir a la red."""
    indice = pd.bdate_range("2014-01-02", fin)
    nivel = 4.0 if str(series_id).startswith("DGS") else 1.2
    return pd.Series(nivel, index=indice, name=series_id)


class PeriodoTests(unittest.TestCase):
    def test_anclas_de_calendario_y_fin_de_mes(self):
        hasta = date(2025, 3, 31)
        columnas = {columna.clave: columna for columna in ventanas(hasta)}
        self.assertEqual(columnas["ytd"].ancla_inicio, date(2024, 12, 31))
        self.assertEqual(columnas["1m"].ancla_inicio, date(2025, 2, 28))
        self.assertEqual(columnas["3m"].ancla_inicio, date(2024, 12, 31))
        self.assertEqual(columnas["12m"].ancla_inicio, date(2024, 3, 31))
        self.assertNotIn("rango", columnas)
        self.assertEqual(restar_meses(date(2024, 2, 29), 12), date(2023, 2, 28))

    def test_rango_libre_y_descarga_con_margen(self):
        columnas = ventanas(date(2025, 3, 31), date(2020, 1, 2), date(2025, 6, 30))
        self.assertEqual(columnas[-1].clave, "rango")
        self.assertEqual(columnas[-1].etiqueta, "Personalizado")
        self.assertIn("2 ene 2020", columnas[-1].detalle)
        desde, hasta = rango_descarga(columnas)
        self.assertEqual(desde, date(2019, 12, 19))  # 2 ene 2020 menos 14 días
        self.assertEqual(hasta, date(2025, 6, 30))

    def test_inicio_posterior_al_fin_falla(self):
        with self.assertRaises(ValueError):
            ventanas(CORTE, date(2025, 6, 1), date(2025, 1, 1))
        with self.assertRaises(ValueError):
            ventanas(CORTE, date(2025, 1, 1), None)

    def test_hoy_en_nueva_york_no_usa_la_zona_del_servidor(self):
        # 06:00 UTC del 6 dic 2026 todavía es 5 dic en Nueva York (UTC−5).
        momento = datetime(2026, 12, 6, 2, 30, tzinfo=timezone.utc)
        self.assertEqual(hoy_nueva_york(momento), date(2026, 12, 5))
        self.assertEqual(fecha_corta(date(2026, 12, 4)), "4 dic 2026")


class RetornoTests(unittest.TestCase):
    def test_retornos_a_mano_ytd_un_mes_y_historial_corto(self):
        serie = _serie_manual()
        hasta = date(2025, 3, 31)
        ytd, motivo = retorno_ventana(serie, date(2024, 12, 31), hasta)
        self.assertEqual(motivo, "")
        self.assertAlmostEqual(ytd, 0.21)
        un_mes, motivo = retorno_ventana(serie, date(2025, 2, 28), hasta)
        self.assertEqual(motivo, "")
        self.assertAlmostEqual(un_mes, 0.10)
        # 12 meses cae antes del primer cierre: no se inventa un retorno con lo que haya.
        valor, motivo = retorno_ventana(serie, date(2024, 3, 31), hasta)
        self.assertIsNone(valor)
        self.assertEqual(motivo, "sin_historial")

    def test_el_cierre_de_un_domingo_es_el_del_viernes_anterior(self):
        # 30 mar 2025 fue domingo. El último cierre en la serie, en o antes, es el 28 feb.
        _valor_fecha = retorno_ventana(_serie_manual(), date(2024, 12, 31), date(2025, 3, 30))
        self.assertAlmostEqual(_valor_fecha[0], 0.10)

    def test_sin_sesion_nueva_no_es_un_fallo_de_historial(self):
        # El 1 ene 2025 no hubo sesión: YTD todavía no tiene un cierre posterior al de entrada.
        valor, motivo = retorno_ventana(_serie_manual(), date(2024, 12, 31), date(2025, 1, 1))
        self.assertIsNone(valor)
        self.assertEqual(motivo, "sin_sesion")

    def test_un_ticker_corto_avisa_una_vez_y_el_repetido_no_duplica(self):
        from contexto_mercado.catalogo import SerieMercado

        serie = _laborables(date(2025, 6, 2), CORTE)
        catalogo = (
            SerieMercado("Región", "EE.UU.", "SPY"),
            SerieMercado("Estilo", "Large cap", "SPY"),
            SerieMercado("Región", "Brasil", "EWZ"),
        )
        filas, avisos = armar(catalogo, {"SPY": serie, "EWZ": serie}, ventanas(CORTE), CORTE)
        self.assertEqual(len(filas), 3)
        self.assertEqual(filas[0].celdas["ytd"].motivo, "sin_historial")
        self.assertEqual(filas[0].celdas["1m"].motivo, "")
        self.assertEqual(sum("SPY:" in aviso for aviso in avisos), 1)
        self.assertIn("no alcanza para YTD, 12 meses", avisos[0])


class PrecioTests(unittest.TestCase):
    def test_guarda_en_el_cache_y_un_fallo_no_borra_al_resto(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = price_cache.PriceCache(tmp)

            def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
                if ticker == "EWU":
                    raise RuntimeError(f"falló api_key={SECRETO} al pedir {ticker}")
                return _laborables(inicio, fin)

            with mock.patch.dict(os.environ, {"FMP_API_KEY": SECRETO}):
                with self.assertLogs("Contexto", level="WARNING") as logs:
                    series, avisos = descargar_precios(
                        ("SPY", "EWU"), date(2025, 1, 2), CORTE, cache=cache, fetcher=fetch,
                    )
            self.assertIn("SPY", series)
            self.assertNotIn("EWU", series)
            texto = (Path(tmp) / "SPY.csv").read_text(encoding="utf-8")
            self.assertIn("# source=yahoo", texto)
            self.assertIn("adj_close", texto)
            self.assertIn("# covered_from=", texto)
            joined = "\n".join(logs.output + avisos)
            self.assertNotIn(SECRETO, joined)
            self.assertIn("api_key=***", joined)
            self.assertIn("EWU:", joined)

    def test_solo_yahoo_aunque_el_optimizador_pida_fmp(self):
        llamadas: list[str] = []

        def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
            llamadas.append(ticker)
            return _laborables(inicio, fin, 50.0)

        with mock.patch.dict(os.environ, {"USAA_PRICE_SOURCE": "fmp", "USAA_PRICE_CACHE": "off"}):
            with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", fetch):
                series, avisos = descargar_precios(("TLT",), date(2025, 6, 2), CORTE)
        self.assertEqual(llamadas, ["TLT"])
        self.assertIn("TLT", series)
        self.assertEqual(avisos, [])

    def test_sin_datos_avisa_y_no_lanza(self):
        def vacio(ticker: str, inicio: date, fin: date) -> pd.Series:
            return pd.Series(dtype=float)

        with self.assertLogs("Contexto", level="WARNING") as logs:
            series, avisos = descargar_precios(
                ("GLD",), CORTE, CORTE, cache=price_cache.PriceCache(None), fetcher=vacio,
            )
        self.assertEqual(series, {})
        self.assertIn("sin datos", avisos[0])
        self.assertIn("GLD", "\n".join(logs.output))


class InformeTests(unittest.TestCase):
    def test_el_html_esta_en_espanol_colorea_y_no_pide_red(self):
        from contexto_mercado.catalogo import SerieMercado

        def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
            if ticker == "EWU":
                raise RuntimeError(f"token {SECRETO}")
            if ticker == "VTV":
                indice = pd.bdate_range(date(2024, 1, 2), fin)
                return pd.Series(np.linspace(200.0, 80.0, len(indice)), index=indice)
            return _serie_manual()

        catalogo = (
            SerieMercado("Región", "EE.UU.", "SPY"),
            SerieMercado("Región", "Reino Unido", "EWU", proxy=True, nota="proxy de prueba"),
            SerieMercado("Estilo", "Valor", "VTV"),
        )
        with mock.patch.dict(os.environ, {"FMP_API_KEY": SECRETO}):
            tablero = construir(
                date(2025, 3, 31),
                date(2025, 2, 28),
                date(2025, 3, 31),
                catalogo=catalogo,
                cache=price_cache.PriceCache(None),
                fetcher=fetch,
                generado="2026-12-06T12:00:00-05:00",
            )
        html = documento_html(tablero)
        self.assertIn('lang="es"', html)
        self.assertIn("Cómo le fue al mercado", html)
        self.assertIn("31 mar 2025", html)
        self.assertIn("Personalizado", html)
        self.assertIn("28 feb 2025 – 31 mar 2025", html)
        self.assertIn("+21.00%", html)  # 121/100 - 1 de SPY en YTD
        self.assertIn("+10.00%", html)  # 121/110 - 1 en el mes y en el rango
        self.assertIn('class="pos"', html)
        self.assertIn('class="neg"', html)
        self.assertIn("n/d", html)
        self.assertIn("Avisos", html)
        self.assertIn("proxy de prueba", html)
        self.assertNotIn(SECRETO, html)
        self.assertNotIn("https://", html)
        self.assertNotIn("cdn.plot.ly", html)
        self.assertEqual(clase_retorno(-0.1), "neg")
        self.assertEqual(formato_retorno(-0.1), "-10.00%")
        self.assertLess(html.index(">Región<"), html.index(">Estilo<"))

    def test_cierre_viejo_se_avisa_sin_borrar_el_retorno(self):
        from contexto_mercado.catalogo import SerieMercado

        serie = _laborables(date(2024, 1, 2), date(2025, 10, 31))
        ultimo = serie.index[-1].date()
        self.assertGreater((CORTE - ultimo).days, 7)
        tablero = construir(
            CORTE,
            catalogo=(SerieMercado("Bonos", "Tesoro largo", "TLT"),),
            cache=price_cache.PriceCache(None),
            fetcher=lambda ticker, inicio, fin: serie,
            generado="2026-12-06T12:00:00-05:00",
        )
        html = fragmento_html(tablero)
        self.assertIn(f"el último cierre es {ultimo.isoformat()}", html)
        # YTD sigue teniendo número. 1 mes no: su ancla (30 nov) es posterior al último cierre.
        self.assertRegex(html, r'<td class="pos">\+[0-9.]+%</td><td class="nd">n/d</td><td class="pos">')


class EngancheTests(unittest.TestCase):
    def test_se_inserta_al_inicio_y_al_quitarlo_el_html_queda_igual(self):
        original = '<html><body class="x"><h1>Informe</h1><p>4.25%</p></body></html>'
        nuevo = insertar_en_html(original, "<p>tablero de prueba</p>")
        self.assertLess(nuevo.index("tablero de prueba"), nuevo.index("<h1>"))
        self.assertEqual(nuevo.count("4.25%"), 1)
        self.assertEqual(quitar_tablero(nuevo), original)
        self.assertEqual(nuevo.count(MARCA_INICIO), 1)
        otra_vez = insertar_en_html(nuevo, "<p>tablero de prueba</p>")
        self.assertEqual(otra_vez.count(MARCA_INICIO), 1)
        self.assertEqual(quitar_tablero(otra_vez), original)
        self.assertEqual(quitar_tablero("<p>4.25%</p>"), "<p>4.25%</p>")

    def test_apagado_no_toca_el_archivo_ni_descarga(self):
        self.assertTrue(activo({}))
        self.assertFalse(activo({"USAA_CONTEXTO_MERCADO": "OFF"}))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "informe.html"
            original = "<html><body><p>12.50%</p></body></html>"
            path.write_text(original, encoding="utf-8")

            def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
                raise AssertionError("no debía descargar")

            cambio = anteponer_si_activo(
                path, fetcher=fetch, env={"USAA_CONTEXTO_MERCADO": "off"},
            )
            self.assertFalse(cambio)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_un_error_del_tablero_deja_el_informe_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "informe.html"
            original = "<html><body><p>8.00%</p></body></html>"
            path.write_text(original, encoding="utf-8")
            with mock.patch(
                "contexto_mercado.enganche.construir",
                side_effect=RuntimeError(f"api_key={SECRETO}"),
            ):
                with mock.patch.dict(os.environ, {"FMP_API_KEY": SECRETO}):
                    with self.assertLogs("Contexto", level="WARNING") as logs:
                        cambio = anteponer_si_activo(path, env=os.environ)
            self.assertFalse(cambio)
            self.assertEqual(path.read_text(encoding="utf-8"), original)
            self.assertNotIn(SECRETO, "\n".join(logs.output))
            self.assertIn("***", "\n".join(logs.output))

    def test_anteponer_deja_el_cuerpo_original_intacto(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "informe.html"
            original = "<html><body><h1>Portafolio</h1><p>4.10%</p></body></html>"
            path.write_text(original, encoding="utf-8")

            def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
                return _laborables(inicio, fin)

            with mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", lambda *a, **k: pd.Series(dtype=float)), \
                    mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", lambda *a, **k: pd.Series(dtype=float)), \
                    mock.patch("contexto_mercado.tasas_monedas.bajar_boe", lambda *a, **k: {}):
                self.assertTrue(anteponer_si_activo(
                    path, hasta=CORTE, cache=price_cache.PriceCache(None), fetcher=fetch,
                    generado="2026-12-06T12:00:00-05:00",
                    descargador_fred=_fred_plano, cache_fred=FredCache(None),
                    env={
                        "PORTFOLIO_OUT_DIR": str(Path(tmp) / "port"),
                        "UNIVERSE_OUT_DIR": str(Path(tmp) / "uni"),
                        "USAA_MEMORIA_DIR": str(Path(tmp) / "mem"),
                        "USAA_FRED_CACHE": "off",
                    },
                ))
            texto = path.read_text(encoding="utf-8")
            self.assertLess(texto.index("Visión de Isaac"), texto.index("Cómo le fue al mercado"))
            self.assertLess(texto.index("Cómo le fue al mercado"), texto.index("Márgenes de crédito"))
            self.assertLess(texto.index("Correlación acciones-bonos"), texto.index("Memoria entre corridas"))
            self.assertLess(texto.index("Memoria entre corridas"), texto.index("Curvas de tasas"))
            self.assertLess(texto.index("Curvas de tasas"), texto.index("<h1>"))
            self.assertEqual(quitar_tablero(texto), original)
            self.assertEqual(texto.count(MARCA_FIN), 1)


class CatalogoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mgr = _load("us_asset_manager_ctx", "US Asset Manager.py")

    def test_solo_ewu_esta_fuera_de_la_lista_maestra(self):
        proxies = [serie for serie in CATALOGO if serie.proxy]
        self.assertEqual([serie.ticker for serie in proxies], ["EWU"])
        for serie in CATALOGO:
            if serie.proxy:
                self.assertNotIn(serie.ticker, self.mgr.MASTER_ETF_LIST)
                self.assertIn("Yahoo", serie.nota)
            else:
                self.assertIn(serie.ticker, self.mgr.MASTER_ETF_LIST)
        grupos = [serie.grupo for serie in CATALOGO]
        self.assertEqual(list(dict.fromkeys(grupos)), [
            "Región", "Sector", "Estilo", "Bonos", "Bienes raíces", "Materias primas",
        ])
        estilo = {serie.etiqueta for serie in CATALOGO if serie.grupo == "Estilo"}
        self.assertTrue({"Crecimiento", "Valor", "Small cap", "Large cap"} <= estilo)
        sectores = {serie.ticker for serie in CATALOGO if serie.grupo == "Sector"}
        self.assertEqual(sectores, {"XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"})
        self.assertEqual(len(tickers_unicos()), len(set(tickers_unicos())))
        self.assertEqual(tickers_unicos().count("SPY"), 1)


class InvarianzaTests(unittest.TestCase):
    """Pegar el tablero no cambia un número del optimizador ni del informe de crédito."""

    @classmethod
    def setUpClass(cls):
        cls.mgr = _load("us_asset_manager_invarianza", "US Asset Manager.py")
        cls.corp = _load("corp_fr_invarianza", "Corp_FR_Optimization.py")

    def test_los_generadores_no_descargan_el_tablero(self):
        manager = _fuente(ROOT / "US Asset Manager.py", "build", "DashboardBuilder")
        corp = _fuente(ROOT / "Corp_FR_Optimization.py", "build_html_report")
        self.assertNotIn("anteponer_si_activo", manager)
        self.assertNotIn("anteponer_si_activo", corp)
        corrida = _fuente(ROOT / "US Asset Manager.py", "run", "PassiveETFAllocationPipeline")
        pipeline = _fuente(ROOT / "Corp_FR_Optimization.py", "run_pipeline")
        self.assertLess(corrida.index("anteponer_si_activo"), corrida.index("export_report_pdf"))
        self.assertNotIn("anteponer_si_activo", pipeline)

    def test_el_html_de_credito_y_el_del_optimizador_quedan_igual_fuera_del_tablero(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            credito = self._html_credito(carpeta / "credito.html")
            optimizador = self._html_optimizador(carpeta / "optimizador.html")
        for original, marca in (
            (credito, "Portafolio de Renta Fija"),
            (optimizador, "Passive ETF Allocation"),
        ):
            nuevo = insertar_en_html(original, "<p>tablero de prueba</p>")
            self.assertEqual(quitar_tablero(nuevo), original)
            self.assertLess(nuevo.index("tablero de prueba"), nuevo.index(marca))
            numeros = __import__("re").compile(r"-?\d+\.\d+")
            self.assertEqual(numeros.findall(original), numeros.findall(quitar_tablero(nuevo)))

    def test_resolver_y_el_overlay_dan_los_mismos_numeros_despues_del_tablero(self):
        lista = dict(self.mgr.MASTER_ETF_LIST)
        pesos = dict(self.corp.SCORE_WEIGHTS)
        antes = self._resolver()
        overlay_antes = self._overlay()
        construir(
            CORTE,
            catalogo=CATALOGO[:1],
            cache=price_cache.PriceCache(None),
            fetcher=lambda ticker, inicio, fin: _laborables(inicio, fin),
            generado="2026-12-06T12:00:00-05:00",
        )
        despues = self._resolver()
        np.testing.assert_allclose(antes.weights.to_numpy(), despues.weights.to_numpy(), rtol=0, atol=0)
        self.assertEqual(antes.expected_return, despues.expected_return)
        self.assertEqual(antes.volatility, despues.volatility)
        self.assertEqual(antes.utility, despues.utility)
        pd.testing.assert_frame_equal(overlay_antes, self._overlay())
        self.assertEqual(self.mgr.MASTER_ETF_LIST, lista)
        self.assertEqual(self.corp.SCORE_WEIGHTS, pesos)

    def _resolver(self):
        rng = np.random.default_rng(7)
        tickers = [f"E{i}" for i in range(8)]
        mu = pd.Series(rng.uniform(0.04, 0.12, 8), index=tickers)
        factor = rng.normal(size=(8, 8))
        cov = pd.DataFrame(factor @ factor.T / 8 * 0.02 + np.eye(8) * 0.01, index=tickers, columns=tickers)
        factores = pd.DataFrame(
            rng.uniform(0.1, 0.9, (8, len(self.mgr.FACTORS))),
            index=tickers,
            columns=list(self.mgr.FACTORS),
        )
        perfil = self.mgr.ProfileConfig(
            "test", 4.0, 0.4, {nombre: 0.0 for nombre in self.mgr.FACTORS},
        )
        return self.mgr.PortfolioOptimizer(mu, cov, factores, perfil).solve("scipy")

    def _overlay(self) -> pd.DataFrame:
        curve, top, overlay, _summary = self._corporativo()
        return overlay

    def _corporativo(self):
        symbols = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
        top = pd.DataFrame({
            "Rank": range(1, 7), "symbol": symbols,
            "companyName": [f"Issuer {symbol}" for symbol in symbols],
            "rating": ["BBB"] * 6, "ratingSource": ["Sintético"] * 6,
            "ratingBucket": ["BBB"] * 6, "interestCoverage": np.linspace(3, 8, 6),
            "debtToEbitda": np.linspace(3, 1.5, 6), "fcfCAGR": np.linspace(0.02, 0.08, 6),
            "fcfCAGR_used": np.linspace(0.02, 0.08, 6), "CompositeScore": np.linspace(0.1, 0.9, 6),
            "Z_Coverage": np.linspace(-1, 1, 6), "Z_Debt": np.linspace(1, -1, 6),
            "Z_FCF": np.linspace(-0.5, 0.8, 6), "Z_Rating": np.linspace(0.2, 0.7, 6),
            "marketCap": np.linspace(2e9, 8e9, 6),
        })
        curve = self.corp.RiskFreeCurve(
            np.array([1.0, 5.0, 10.0]), np.array([4.1, 4.0, 4.2]),
            {1.0: "2026-10-01", 5.0: "2026-10-01", 10.0: "2026-10-01"},
        )
        top = self.corp.stage_weights(top)
        overlay = self.corp.stage_overlay(top, curve)
        return curve, top, overlay, self.corp.portfolio_summary(top, overlay)

    def _html_credito(self, path: Path) -> str:
        curve, top, overlay, summary = self._corporativo()
        with mock.patch.object(self.corp, "HTML_OUTPUT_PATH", str(path)):
            self.corp.build_html_report(
                curve, [("Initial", 40), ("Selected", 6)], top, overlay, summary, 0,
            )
        return path.read_text(encoding="utf-8")

    def _html_optimizador(self, path: Path) -> str:
        tickers = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG", "HHH"]
        factores = list(self.mgr.FACTORS)
        weights = pd.Series(np.full(len(tickers), 1 / len(tickers)), index=tickers)
        perfil = self.mgr.ProfileConfig("Prueba", 4.0, 0.4, {factor: 0.4 for factor in factores})
        result = self.mgr.OptimizationResult(
            "synthetic", weights, 0.08, 0.15, 0.5,
            pd.Series({factor: 0.5 for factor in factores}), 0.0, "optimal", 0.0,
        )
        rng = np.random.default_rng(7)
        moments = pd.DataFrame({
            "MFIV": rng.uniform(0.1, 0.3, len(tickers)),
            "MFIS": rng.uniform(-0.5, 0.5, len(tickers)),
            "MFIK": rng.uniform(2.0, 5.0, len(tickers)),
            "Fuente": ["Sintético"] * len(tickers),
        }, index=tickers)
        mu = pd.DataFrame({"Mu_Base": rng.uniform(0.04, 0.12, len(tickers))}, index=tickers)
        risk = pd.Series(np.full(len(tickers), 1 / len(tickers)), index=tickers)
        self.mgr.DashboardBuilder().build(
            str(path), perfil, result, np.full(len(factores), 0.4), moments, mu, risk,
        )
        return path.read_text(encoding="utf-8")


class CliTests(unittest.TestCase):
    def test_fechas_mal_puestas_no_descargan(self):
        def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
            raise AssertionError("no debía descargar")

        with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", fetch):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--inicio", "2025-06-01"]), 2)
                self.assertEqual(main(["--inicio", "2025-06-01", "--fin", "2025-01-01"]), 2)
                self.assertEqual(main(["--hasta", "2025/01/01"]), 2)

    def test_escribe_el_html_con_el_periodo_libre_y_solo_yahoo(self):
        llamadas: list[str] = []

        def fetch(ticker: str, inicio: date, fin: date) -> pd.Series:
            llamadas.append(ticker)
            if ticker == "EWU":
                raise RuntimeError(f"api_key={SECRETO}")
            return _laborables(inicio, fin)

        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "tablero.html"
            entorno = {
                "USAA_PRICE_CACHE": "off", "USAA_PRICE_SOURCE": "fmp", "FMP_API_KEY": SECRETO,
                "USAA_FRED_CACHE": "off",
                "PORTFOLIO_OUT_DIR": str(Path(tmp) / "port"),
                "UNIVERSE_OUT_DIR": str(Path(tmp) / "uni"),
                "USAA_MEMORIA_DIR": str(Path(tmp) / "mem"),
            }
            with mock.patch.dict(os.environ, entorno):
                with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", fetch):
                    with mock.patch("contexto_mercado.fred_series.bajar_serie", _fred_plano):
                        with mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", lambda *a, **k: pd.Series(dtype=float)):
                            with mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", lambda *a, **k: pd.Series(dtype=float)):
                                with mock.patch("contexto_mercado.tasas_monedas.bajar_boe", lambda *a, **k: {}):
                                    with self.assertLogs("Contexto", level="WARNING"):
                                        with contextlib.redirect_stdout(io.StringIO()):
                                            codigo = main([
                                                "--salida", str(salida),
                                                "--hasta", "2025-12-31",
                                                "--inicio", "2025-01-02",
                                                "--fin", "2025-12-31",
                                            ])
            self.assertEqual(codigo, 0)
            html = salida.read_text(encoding="utf-8")
            self.assertIn("Cómo le fue al mercado", html)
            self.assertIn("Personalizado", html)
            self.assertIn("2 ene 2025 – 31 dic 2025", html)
            self.assertIn("Reino Unido", html)
            self.assertNotIn(SECRETO, html)
            self.assertNotIn("https://", html)
            self.assertGreaterEqual(llamadas.count("SPY"), 1)
            self.assertTrue(set(tickers_unicos()) <= set(llamadas))
            self.assertIn("^VIX", llamadas)
            self.assertIn("Correlación acciones-bonos", html)
            self.assertIn("EWU", llamadas)


if __name__ == "__main__":
    unittest.main()
