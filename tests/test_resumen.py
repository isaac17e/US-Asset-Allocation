"""Resumen automático. Sin red: los tableros se arman a mano."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from contexto_mercado.catalogo import SerieMercado  # noqa: E402
from contexto_mercado.cli import main  # noqa: E402
from contexto_mercado.correlacion import SerieNivel, TableroCorrelacion  # noqa: E402
from contexto_mercado.informe_resumen import fragmento_resumen  # noqa: E402
from contexto_mercado.margenes import FilaMargen, SerieFred, TableroMargenes  # noqa: E402
from contexto_mercado.memoria import CambioCredito, CambioEtf, TableroMemoria  # noqa: E402
from contexto_mercado.periodos import Ventana  # noqa: E402
from contexto_mercado.resumen import (  # noqa: E402
    PALABRAS_PROHIBIDAS,
    UMBRAL_CORR_EXTREMO,
    UMBRAL_ENSANCHE_PB,
    UMBRAL_SALTO_VIX,
    palabra_prohibida,
    redactar,
)
from contexto_mercado.retornos import Celda, Fila  # noqa: E402
from contexto_mercado.tablero import Tablero  # noqa: E402

CORTE = date(2025, 12, 31)
_COLUMNAS = (Ventana("ytd", "YTD", date(2024, 12, 31), CORTE),)


class ReglaRetornosTests(unittest.TestCase):
    def test_nombra_las_dos_que_mas_suben_y_las_dos_que_mas_bajan(self):
        tablero = _retornos([
            ("Sector", "Tecnología", "XLK", 0.12),
            ("Sector", "Energía", "XLE", 0.08),
            ("Sector", "Salud", "XLV", 0.01),
            ("Región", "EE.UU.", "SPY", 0.05),
            ("Estilo", "Large cap", "SPY", 0.05),
            ("Materias primas", "Oro", "GLD", -0.03),
            ("Materias primas", "Petróleo", "USO", -0.06),
        ])
        frase = redactar(tablero, env={}).frases[0]
        self.assertIn("En lo que va del año", frase)
        self.assertIn("Tecnología (+12.0%)", frase)
        self.assertIn("Energía (+8.0%)", frase)
        self.assertNotIn("Salud", frase)
        self.assertNotIn("Large cap", frase)
        self.assertLess(frase.index("Petróleo"), frase.index("Oro"))
        self.assertIn("Petróleo (-6.0%)", frase)


class ReglaCreditoTests(unittest.TestCase):
    def test_ensancha_y_estrecha_cuando_pasa_el_umbral(self):
        frase = _frase_credito(15.0, -22.0)
        self.assertIn("investment grade se ensanchó 15 pb", frase)
        self.assertIn("high yield se estrechó 22 pb", frase)

    def test_bajo_el_umbral_no_dice_ensancho_ni_estrecho(self):
        frase = _frase_credito(4.0, -3.0)
        self.assertNotIn("ensanchó", frase)
        self.assertNotIn("estrechó", frase)
        self.assertIn("+4 pb", frase)
        self.assertIn("-3 pb", frase)
        self.assertIn(f"umbral de {UMBRAL_ENSANCHE_PB:.0f} pb", frase)


class ReglaVolatilidadTests(unittest.TestCase):
    def test_el_vix_salta_e_informa_percentil_y_volatilidad_realizada(self):
        frase = _frase_vol(18.2, 4.1, 0.62, 0.164)
        self.assertIn("El VIX saltó", frase)
        self.assertIn("18.2", frase)
        self.assertIn("4.1 puntos", frase)
        self.assertIn("62%", frase)
        self.assertIn("16.4%", frase)
        self.assertIn(f"umbral de {UMBRAL_SALTO_VIX:.0f}", frase)

    def test_un_cambio_chico_no_se_llama_salto(self):
        frase = _frase_vol(14.5, 0.4, None, None)
        self.assertNotIn("saltó", frase)
        self.assertIn("por debajo del umbral de salto", frase)
        self.assertNotIn("%", frase.split("puntos")[-1])


class ReglaCorrelacionTests(unittest.TestCase):
    def test_cambia_de_signo_sin_llegar_al_extremo(self):
        # Antes: -0.10 - (-0.30) = +0.20. Ahora: -0.10.
        frase = _frase_corr(-0.10, -0.30)
        self.assertIn("Cambió de signo", frase)
        self.assertIn("+0.20", frase)
        self.assertIn("por debajo del umbral", frase)
        self.assertNotIn("por encima del umbral", frase)

    def test_en_el_extremo_sin_cambiar_de_signo(self):
        frase = _frase_corr(0.72, 0.05)
        self.assertIn("No cambió de signo", frase)
        self.assertIn(f"umbral de {UMBRAL_CORR_EXTREMO:.2f}", frase)
        self.assertIn("por encima del umbral", frase)


class ReglaMemoriaTests(unittest.TestCase):
    def test_el_cambio_principal_es_el_peso_mas_grande(self):
        memoria = _memoria_etf()
        frases = redactar(memoria=memoria, env={}).frases
        self.assertEqual(len(frases), 1)
        self.assertIn("perfil moderado", frases[0])
        self.assertIn("AGG", frases[0])
        self.assertIn("de 0.0% a 60.0%", frases[0])
        self.assertIn("Entró AGG", frases[0])
        self.assertIn("Salió IEF", frases[0])

    def test_sin_portafolio_usa_los_emisores_de_credito(self):
        credito = CambioCredito(date(2025, 1, 2), date(2025, 6, 2), ("CCC",), ("AAA",), ())
        memoria = _memoria_vacia(cambio_credito=credito)
        frase = redactar(memoria=memoria, env={}).frases[0]
        self.assertIn("entró CCC", frase)
        self.assertIn("salió AAA", frase)


class HuecosYOpinionTests(unittest.TestCase):
    def test_sin_datos_omite_frases_y_no_falla(self):
        resumen = redactar(None, None, None, None, env={})
        self.assertEqual(resumen.frases, ())
        html = fragmento_resumen(resumen)
        self.assertIn("No hay datos suficientes", html)
        self.assertIn("Visión de Isaac:", html)
        self.assertIn("(por completar)", html)
        self.assertNotIn("ensanchó", html)
        self.assertNotIn("saltó", html)
        self.assertNotIn("SPY–IEF", html)

    def test_no_aparecen_palabras_de_recomendacion(self):
        completo = redactar(
            _retornos([("Sector", "Tecnología", "XLK", 0.12), ("Materias primas", "Petróleo", "USO", -0.06)]),
            _margenes(15.0, -22.0),
            _correlacion(18.2, 4.1, 0.62, 0.164, -0.63, -0.80),
            _memoria_etf(),
            env={},
        ).frases
        self.assertGreaterEqual(len(completo), 3)
        self.assertLessEqual(len(completo), 6)
        textos = [
            " ".join(completo),
            " ".join(redactar(margenes=_margenes(4.0, -3.0), env={}).frases),
            " ".join(redactar(correlacion=_correlacion(14.5, 0.4, None, None, 0.72, 0.05), env={}).frases),
            " ".join(redactar(correlacion=_correlacion(None, None, None, None, -0.10, -0.30), env={}).frases),
        ]
        for texto in textos:
            self.assertIsNone(palabra_prohibida(texto), texto)
        for palabra in PALABRAS_PROHIBIDAS:
            self.assertNotIn(palabra.casefold(), " ".join(textos).casefold())

    def test_la_vision_sale_de_la_variable_o_del_archivo(self):
        por_variable = redactar(env={"USAA_VISION_ISAAC": "Nota de Isaac."})
        self.assertEqual(por_variable.vision, "Nota de Isaac.")
        self.assertIn("Nota de Isaac.", fragmento_resumen(por_variable))
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "vision.txt"
            ruta.write_text("Desde el archivo.\n", encoding="utf-8")
            por_archivo = redactar(env={"USAA_VISION_ARCHIVO": str(ruta), "USAA_VISION_ISAAC": "  "})
            self.assertEqual(por_archivo.vision, "Desde el archivo.")
            ausente = redactar(env={"USAA_VISION_ARCHIVO": str(Path(tmp) / "no-esta.txt")})
        self.assertEqual(ausente.vision, "")
        self.assertIn("(por completar)", fragmento_resumen(ausente))

    def test_un_umbral_mas_alto_cambia_el_verbo(self):
        bajo = _frase_credito(15.0, -22.0, {"USAA_UMBRAL_ENSANCHE_PB": "20"})
        self.assertNotIn("ensanchó", bajo)
        self.assertIn("umbral de 20 pb", bajo)
        self.assertEqual(redactar(env={"USAA_UMBRAL_SALTO_VIX": "no-es-numero"}).umbrales.salto_vix, UMBRAL_SALTO_VIX)


class OrdenYCliTests(unittest.TestCase):
    def test_solo_resumen_no_abre_red_y_no_trae_los_otros_titulos(self):
        def yahoo(ticker, inicio, fin):
            indice = pd.bdate_range("2024-01-02", fin)
            return pd.Series(100.0, index=indice)

        def fred(series_id, inicio, fin, env=None):
            return pd.Series(1.2, index=pd.bdate_range("2016-01-04", fin))

        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "resumen.html"
            entorno = {
                "USAA_PRICE_CACHE": "off",
                "USAA_FRED_CACHE": "off",
                "PORTFOLIO_OUT_DIR": str(Path(tmp) / "port"),
                "UNIVERSE_OUT_DIR": str(Path(tmp) / "uni"),
                "USAA_MEMORIA_DIR": str(Path(tmp) / "mem"),
                "USAA_CREDITO_HTML": str(Path(tmp) / "no.html"),
            }
            with mock.patch.dict(os.environ, entorno):
                with mock.patch("contexto_mercado.precios.fetch_yahoo_adjusted_close", yahoo):
                    with mock.patch("contexto_mercado.fred_series.bajar_serie", fred):
                        with mock.patch("contexto_mercado.tasas_monedas.bajar_bundesbank", lambda *a, **k: pd.Series(dtype=float)):
                            with mock.patch("contexto_mercado.tasas_monedas.bajar_ecb", lambda *a, **k: pd.Series(dtype=float)):
                                with mock.patch("contexto_mercado.tasas_monedas.bajar_boe", lambda *a, **k: {}):
                                    with mock.patch("sys.stdout"):
                                        codigo = main(["--solo", "resumen", "--hasta", "2025-12-31", "--salida", str(salida)])
            html = salida.read_text(encoding="utf-8")
        self.assertEqual(codigo, 0)
        self.assertIn("Visión de Isaac:", html)
        self.assertIn("Resumen", html)
        self.assertNotIn("Cómo le fue al mercado", html)
        self.assertNotIn("Márgenes de crédito", html)
        self.assertIsNone(palabra_prohibida(html))


class ArchivosProtegidosTests(unittest.TestCase):
    def test_corp_fr_sigue_igual_y_el_manager_solo_tiene_el_enganche(self):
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


def _frase_credito(ig: float, hy: float, env: dict | None = None) -> str:
    return redactar(margenes=_margenes(ig, hy), env=env or {}).frases[0]


def _frase_vol(nivel, cambio, percentil, realizada) -> str:
    return redactar(correlacion=_correlacion(nivel, cambio, percentil, realizada, None, None), env={}).frases[0]


def _frase_corr(nivel: float, cambio: float) -> str:
    frases = redactar(correlacion=_correlacion(None, None, None, None, nivel, cambio), env={}).frases
    return next(frase for frase in frases if "correlación" in frase)


def _retornos(filas) -> Tablero:
    armadas = tuple(
        Fila(SerieMercado(grupo, etiqueta, ticker), {"ytd": Celda(valor, "")}, CORTE)
        for grupo, etiqueta, ticker, valor in filas
    )
    return Tablero(CORTE, "t", _COLUMNAS, armadas, ())


def _margenes(ig: float, hy: float) -> TableroMargenes:
    filas = (
        FilaMargen(SerieFred("Investment grade", "IG total", "BAMLC0A0CM", "pb", "#000"), 100.0, {"ytd": ig}, None, None, CORTE),
        FilaMargen(SerieFred("High yield", "HY total", "BAMLH0A0HYM2", "pb", "#000"), 300.0, {"ytd": hy}, None, None, CORTE),
    )
    return TableroMargenes(CORTE, "t", _COLUMNAS, filas, (), {})


def _correlacion(vix, cambio_vix, percentil, realizada, corr, cambio_corr) -> TableroCorrelacion:
    filas = []
    if vix is not None or cambio_vix is not None:
        filas.append(SerieNivel(
            "vix", "VIX", "puntos", vix, {"ytd": cambio_vix}, percentil, 8.0, CORTE, "Yahoo",
        ))
    if realizada is not None:
        filas.append(SerieNivel(
            "realizada-21", "SPY realizada 21 días", "vol", realizada, {"ytd": None}, None, None, CORTE, "Yahoo",
        ))
    if corr is not None:
        filas.append(SerieNivel(
            "SPY-IEF-252", "SPY–IEF · 252 días", "corr", corr, {"ytd": cambio_corr}, None, None, CORTE, "Yahoo",
        ))
    return TableroCorrelacion(CORTE, "t", _COLUMNAS, tuple(filas), {}, (), "", None)


def _memoria_etf() -> TableroMemoria:
    cambio = CambioEtf(
        "moderado", None, date(2025, 1, 2), date(2025, 6, 2), ("AGG",), ("IEF",),
        (("IEF", 0.4, 0.0, -0.4), ("AGG", 0.0, 0.6, 0.6), ("SPY", 0.6, 0.4, -0.2)),
        (),
    )
    return _memoria_vacia(cambios_etf=(cambio,))


def _memoria_vacia(cambios_etf=(), cambio_credito=None) -> TableroMemoria:
    return TableroMemoria(CORTE, "t", "/tmp/mem", (), (), cambios_etf, cambio_credito, (), ())


if __name__ == "__main__":
    unittest.main()
