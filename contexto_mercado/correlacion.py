"""Correlación acciones-bonos y volatilidad.

El par de referencia es SPY contra IEF (Tesoro de EE.UU. a 7–10 años). Los dos
están en la lista maestra, igual que TLT (Tesoro largo): TLT se muestra al
lado para ver la misma cuenta con más duración. La correlación es la de
Pearson de los retornos diarios, en ventanas de 63 y 252 sesiones.

El VIX se pide primero a Yahoo (``^VIX``) y, si no hay datos, a FRED
(``VIXCLS``). La volatilidad realizada de SPY es la desviación estándar de 21
retornos diarios, anualizada con raíz de 252.

Nada de esto recalcula el optimizador. Si existe ``portfolio_latest.json``, se
lee la volatilidad que esa corrida ya guardó.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd

import pipeline_io
from contexto_mercado.fred_series import limpiar, nivel_en_o_antes, obtener_serie
from contexto_mercado.periodos import Ventana, hoy_nueva_york, rango_descarga, restar_meses, ventanas
from contexto_mercado.precios import descargar_precios

log = logging.getLogger("Contexto")

ACCION = "SPY"
BONO = "IEF"
BONO_LARGO = "TLT"
VENTANAS_CORR = (63, 252)
VENTANA_REALIZADA = 21
VIX_YAHOO = "^VIX"
VIX_FRED = "VIXCLS"
ANIOS_HISTORIA = 11  # 10 años de gráfico más una ventana de 252 sesiones
ANIOS_PERCENTIL = 10
MIN_ANIOS_PERCENTIL = 5


@dataclass(frozen=True)
class SerieNivel:
    """Una fila: correlación o volatilidad, con su nivel y sus cambios."""

    clave: str
    etiqueta: str
    unidad: str  # "corr" | "puntos" | "vol"
    nivel: float | None
    cambios: dict[str, float | None]
    percentil: float | None
    anios_percentil: float | None
    ultimo: date | None
    fuente: str


@dataclass(frozen=True)
class LecturaOptimizador:
    """Lo que el JSON de la última corrida ya trae. No se recalcula."""

    ruta: str
    run_ts: str | None
    perfil: str | None
    volatilidad: float | None
    semivida_dias: int | None
    encogimiento: float | None


@dataclass(frozen=True)
class TableroCorrelacion:
    corte: date
    generado: str
    columnas: tuple[Ventana, ...]
    filas: tuple[SerieNivel, ...]
    caminos: dict[str, pd.Series]
    avisos: tuple[str, ...]
    texto: str
    lectura: LecturaOptimizador | None


def construir_correlacion(
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    *,
    cache=None,
    fetcher=None,
    descargador_fred=None,
    cache_fred=None,
    env: Mapping[str, str] | None = None,
    generado: str | None = None,
    portafolio_json: Path | None = None,
) -> TableroCorrelacion:
    """Arma el bloque. Precios y VIX se inyectan en las pruebas; no hace falta red."""
    corte = hoy_nueva_york() if hasta is None else hasta
    columnas = ventanas(corte, inicio, fin)
    desde_hist = restar_meses(corte, ANIOS_HISTORIA * 12)
    desde_per, hasta_desc = rango_descarga(columnas)
    desde = min(desde_hist, desde_per)
    precios, avisos_pre = descargar_precios(
        (ACCION, BONO, BONO_LARGO, VIX_YAHOO),
        desde,
        hasta_desc,
        cache=cache,
        fetcher=fetcher,
        env=env,
    )
    avisos = list(avisos_pre)
    vix, fuente_vix, aviso_vix = _vix(precios.get(VIX_YAHOO), desde, hasta_desc, descargador_fred, cache_fred, env)
    if aviso_vix:
        avisos.append(aviso_vix)
    caminos: dict[str, pd.Series] = {}
    filas: list[SerieNivel] = []
    for bono in (BONO, BONO_LARGO):
        for ventana in VENTANAS_CORR:
            clave = f"{ACCION}-{bono}-{ventana}"
            serie = _correlacion(precios.get(ACCION), precios.get(bono), ventana)
            caminos[clave] = serie
            filas.append(_fila_nivel(
                clave, f"{ACCION}–{bono} · {ventana} días", "corr", serie, columnas, corte, "Yahoo",
            ))
            if serie.empty:
                avisos.append(f"{ACCION}–{bono} a {ventana} días: n/d (faltan precios o sesiones).")
            else:
                anios = _anios(serie)
                if anios is not None and anios < MIN_ANIOS_PERCENTIL:
                    avisos.append(
                        f"{ACCION}–{bono} a {ventana} días cubre {anios:.1f} años, menos de 5."
                    )
    realizada = _vol_realizada(precios.get(ACCION), VENTANA_REALIZADA)
    caminos["realizada-21"] = realizada
    filas.append(_fila_nivel(
        "realizada-21", "SPY realizada 21 días", "vol", realizada, columnas, corte,
        "Yahoo SPY", percentil=True,
    ))
    if realizada.empty:
        avisos.append("Volatilidad realizada de SPY: n/d.")
    caminos["vix"] = vix
    filas.append(_fila_nivel(
        "vix", "VIX", "puntos", vix, columnas, corte, fuente_vix or "n/d", percentil=True,
    ))
    if vix.empty:
        avisos.append("VIX: n/d. Fallaron Yahoo (^VIX) y FRED (VIXCLS).")
    lectura = leer_optimizador(env, portafolio_json)
    if generado is None:
        generado = pipeline_io.iso_bogota()
    tablero = TableroCorrelacion(
        corte, generado, columnas, tuple(filas), caminos, tuple(avisos), "", lectura,
    )
    return TableroCorrelacion(
        corte, generado, columnas, tuple(filas), caminos, tuple(avisos),
        texto_explicativo(tablero), lectura,
    )


def correlacion_movil(precios_a: pd.Series | None, precios_b: pd.Series | None, ventana: int) -> pd.Series:
    """Correlación rodante de retornos diarios. Vacía si no hay ``ventana`` sesiones comunes."""
    return _correlacion(precios_a, precios_b, ventana)


def vol_realizada(precios: pd.Series | None, ventana: int = VENTANA_REALIZADA) -> pd.Series:
    """Desviación estándar rodante de retornos diarios, anualizada con raíz de 252."""
    return _vol_realizada(precios, ventana)


def leer_optimizador(
    env: Mapping[str, str] | None = None, ruta: Path | None = None,
) -> LecturaOptimizador | None:
    """Lee ``portfolio_latest.json`` si existe. No calcula nada."""
    path = ruta
    if path is None:
        origen = os.environ if env is None else env
        base = str(origen.get("PORTFOLIO_OUT_DIR") or "/workspace/pipeline/portfolio")
        path = Path(base) / "portfolio_latest.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("No se pudo leer %s: %s", path, exc)
        return None
    metrics = data.get("metrics") if isinstance(data, dict) else None
    params = data.get("params") if isinstance(data, dict) else None
    metrics = metrics if isinstance(metrics, dict) else {}
    params = params if isinstance(params, dict) else {}
    return LecturaOptimizador(
        str(path),
        data.get("run_ts") if isinstance(data, dict) else None,
        data.get("investment_profile") if isinstance(data, dict) else None,
        _numero(metrics.get("volatility")),
        _entero(params.get("covariance_halflife_days")),
        _numero(params.get("shrinkage")),
    )


def texto_explicativo(tablero: TableroCorrelacion) -> str:
    """Relata los números. No recomienda ni recalcula el optimizador."""
    por_clave = {fila.clave: fila for fila in tablero.filas}
    ref = por_clave.get(f"{ACCION}-{BONO}-252")
    corta = por_clave.get(f"{ACCION}-{BONO}-63")
    vix = por_clave.get("vix")
    realizada = por_clave.get("realizada-21")
    partes = [
        _frase_correlacion(corta, ref),
        (
            "La correlación es la de Pearson de los retornos diarios. "
            "Negativa: en esa ventana, acciones y bonos se movieron en sentidos opuestos, "
            "y la covarianza resta en la volatilidad de una mezcla. "
            "Positiva: se movieron en el mismo sentido y esa resta no está en los datos. "
            "Cerca de cero: no se compensaron ni se reforzaron de forma marcada."
        ),
        _frase_vix(vix, realizada),
        _frase_optimizador(tablero.lectura),
    ]
    return " ".join(parte for parte in partes if parte)


def _correlacion(precios_a: pd.Series | None, precios_b: pd.Series | None, ventana: int) -> pd.Series:
    a = limpiar(precios_a).pct_change()
    b = limpiar(precios_b).pct_change()
    par = pd.concat([a, b], axis=1).dropna()
    if len(par) < ventana:
        return pd.Series(dtype=float)
    return par.iloc[:, 0].rolling(ventana, min_periods=ventana).corr(par.iloc[:, 1]).dropna()


def _vol_realizada(precios: pd.Series | None, ventana: int) -> pd.Series:
    retornos = limpiar(precios).pct_change().dropna()
    if len(retornos) < ventana:
        return pd.Series(dtype=float)
    return (retornos.rolling(ventana, min_periods=ventana).std() * np.sqrt(252)).dropna()


def _vix(yahoo, desde, hasta, descargador, cache_fred, env) -> tuple[pd.Series, str, str]:
    serie = limpiar(yahoo)
    if not serie.empty:
        return serie, "Yahoo ^VIX", ""
    obtenida, aviso = obtener_serie(
        VIX_FRED, desde, hasta, cache=cache_fred, descargador=descargador, env=env,
    )
    if not limpiar(obtenida).empty:
        extra = f" Yahoo ^VIX sin datos; se usa FRED {VIX_FRED}."
        return limpiar(obtenida), f"FRED {VIX_FRED}", (aviso + extra).strip()
    return pd.Series(dtype=float), "", aviso


def _fila_nivel(
    clave: str, etiqueta: str, unidad: str, serie: pd.Series, columnas, corte: date, fuente: str,
    percentil: bool = False,
) -> SerieNivel:
    hoy = nivel_en_o_antes(serie, corte)
    nivel = None if hoy is None else hoy[1]
    ultimo = None if hoy is None else hoy[0]
    cambios = {columna.clave: _cambio(serie, columna.ancla_inicio, columna.ancla_fin) for columna in columnas}
    pct = anios = None
    if percentil:
        pct, anios = _percentil(serie, corte)
    return SerieNivel(clave, etiqueta, unidad, nivel, cambios, pct, anios, ultimo, fuente)


def _cambio(serie: pd.Series, inicio: date, fin: date) -> float | None:
    base = nivel_en_o_antes(serie, inicio)
    final = nivel_en_o_antes(serie, fin)
    if base is None or final is None or final[0] <= base[0]:
        return None
    return final[1] - base[1]


def _percentil(serie: pd.Series, corte: date) -> tuple[float | None, float | None]:
    """Misma regla que los márgenes: últimos 10 años, mínimo 5."""
    limpia = limpiar(serie)
    hoy = nivel_en_o_antes(limpia, corte)
    if hoy is None:
        return None, None
    desde = pd.Timestamp(restar_meses(corte, ANIOS_PERCENTIL * 12))
    ventana = limpia[(limpia.index >= desde) & (limpia.index <= pd.Timestamp(corte))]
    if ventana.empty:
        return None, None
    anios = (ventana.index[-1] - ventana.index[0]).days / 365.25
    if anios < MIN_ANIOS_PERCENTIL:
        return None, anios
    return float((ventana <= hoy[1]).mean()), anios


def _anios(serie: pd.Series) -> float | None:
    limpia = limpiar(serie)
    if len(limpia) < 2:
        return None
    return (limpia.index[-1] - limpia.index[0]).days / 365.25


def _frase_correlacion(corta: SerieNivel | None, larga: SerieNivel | None) -> str:
    c63 = None if corta is None else corta.nivel
    c252 = None if larga is None else larga.nivel
    if c63 is None and c252 is None:
        return f"No hay correlación calculable entre {ACCION} y {BONO}."
    texto = f"Correlación {ACCION}–{BONO}"
    if c63 is not None:
        texto += f" a 63 días: {c63:+.2f}"
    if c252 is not None:
        texto += f"{';' if c63 is not None else ''} a 252 días: {c252:+.2f}"
    return texto + "."


def _frase_vix(vix: SerieNivel | None, realizada: SerieNivel | None) -> str:
    partes = []
    if vix is not None and vix.nivel is not None:
        frase = f"El VIX ({vix.fuente}) está en {vix.nivel:.1f}"
        if vix.percentil is not None and vix.anios_percentil is not None:
            frase += (
                f", por encima del {vix.percentil * 100:.0f}% de las observaciones "
                f"de los últimos {vix.anios_percentil:.1f} años"
            )
        partes.append(frase + ".")
    else:
        partes.append("El VIX no tiene nivel en esta corrida.")
    if realizada is not None and realizada.nivel is not None:
        partes.append(
            "La volatilidad realizada de 21 días de SPY, anualizada con raíz de 252, "
            f"es {realizada.nivel:.1%}."
        )
    return " ".join(partes)


def _frase_optimizador(lectura: LecturaOptimizador | None) -> str:
    if lectura is None or lectura.volatilidad is None:
        return (
            "No hay una volatilidad de portafolio guardada en portfolio_latest.json. "
            "Este bloque no calcula una."
        )
    perfil = lectura.perfil or "sin perfil"
    cuando = lectura.run_ts or "sin fecha"
    extra = ""
    if lectura.semivida_dias is not None or lectura.encogimiento is not None:
        extra = (
            " La matriz de covarianza no está en el JSON. "
            f"Sí están la semivida ({lectura.semivida_dias} días) y el encogimiento ({lectura.encogimiento})."
        )
    return (
        f"La última corrida guardada ({perfil}, {cuando}) trae una volatilidad de portafolio "
        f"de {lectura.volatilidad:.2%}. Es una lectura de {lectura.ruta}; aquí no se recalcula."
        + extra
    )


def _numero(valor) -> float | None:
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(numero):
        return None
    return numero


def _entero(valor) -> int | None:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None
