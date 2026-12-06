"""Tablero de márgenes de crédito: nivel, cambios, percentil y serie para el gráfico.

Los OAS de ICE BofA llegan de FRED en porcentaje y aquí se muestran en puntos
básicos. El Tesoro (DGS3, DGS5, DGS10) se queda en porcentaje. El cambio de
ambos, en puntos básicos.

FRED, desde abril de 2026, publica solo unos tres años de estos OAS. El
percentil de 5 a 10 años queda en n/d cuando el historial no llega a 5 años,
y el aviso lo dice. Si la serie trae entre 5 y 10 años, el percentil usa esa
ventana, con tope de 10.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Mapping, Optional

import pandas as pd

import pipeline_io
from contexto_mercado.fred_series import limpiar, nivel_en_o_antes, obtener_serie
from contexto_mercado.periodos import Ventana, hoy_nueva_york, rango_descarga, restar_meses, ventanas

log = logging.getLogger("Contexto")

ANIOS_PERCENTIL = 10
MIN_ANIOS_PERCENTIL = 5


@dataclass(frozen=True)
class SerieFred:
    grupo: str
    etiqueta: str
    serie_id: str
    unidad: str  # "pb" para OAS, "pct" para el Tesoro
    color: str


CATALOGO: tuple[SerieFred, ...] = (
    SerieFred("Investment grade", "IG total", "BAMLC0A0CM", "pb", "#1f4e79"),
    SerieFred("Investment grade", "AAA", "BAMLC0A1CAAA", "pb", "#2e75b6"),
    SerieFred("Investment grade", "AA", "BAMLC0A2CAA", "pb", "#5b9bd5"),
    SerieFred("Investment grade", "A", "BAMLC0A3CA", "pb", "#8faadc"),
    SerieFred("Investment grade", "BBB", "BAMLC0A4CBBB", "pb", "#1a365d"),
    SerieFred("High yield", "HY total", "BAMLH0A0HYM2", "pb", "#833c0c"),
    SerieFred("High yield", "BB", "BAMLH0A1HYBB", "pb", "#c65911"),
    SerieFred("High yield", "B", "BAMLH0A2HYB", "pb", "#ed7d31"),
    SerieFred("High yield", "CCC", "BAMLH0A3HYC", "pb", "#7b2d12"),
    SerieFred("Tesoro", "3 años", "DGS3", "pct", "#1f2a44"),
    SerieFred("Tesoro", "5 años", "DGS5", "pct", "#548235"),
    SerieFred("Tesoro", "10 años", "DGS10", "pct", "#806000"),
)


@dataclass(frozen=True)
class FilaMargen:
    serie: SerieFred
    nivel: float | None
    cambios: dict[str, float | None]
    percentil: float | None
    anios_percentil: float | None
    ultimo: date | None


@dataclass(frozen=True)
class TableroMargenes:
    corte: date
    generado: str
    columnas: tuple[Ventana, ...]
    filas: tuple[FilaMargen, ...]
    avisos: tuple[str, ...]
    series: dict[str, pd.Series]


def construir_margenes(
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    *,
    catalogo: tuple[SerieFred, ...] = CATALOGO,
    series: Mapping[str, pd.Series] | None = None,
    cache=None,
    descargador=None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
) -> TableroMargenes:
    """Arma el tablero. ``series`` (id → valores en %) evita la red en las pruebas."""
    corte = hoy_nueva_york() if hasta is None else hasta
    columnas = ventanas(corte, inicio, fin)
    desde_periodos, hasta_descarga = rango_descarga(columnas)
    desde_percentil = restar_meses(corte, ANIOS_PERCENTIL * 12)
    desde = min(desde_periodos, desde_percentil)
    avisos: list[str] = []
    descargadas: dict[str, pd.Series] = {}
    if series is None:
        for serie in dict.fromkeys(item.serie_id for item in catalogo):
            obtenida, aviso = obtener_serie(
                serie, desde, hasta_descarga, cache=cache, descargador=descargador, env=env,
            )
            if aviso:
                avisos.append(aviso)
            if not limpiar(obtenida).empty:
                descargadas[serie] = obtenida
    else:
        descargadas = {clave: limpiar(valor) for clave, valor in series.items()}
    filas = []
    cortas: list[str] = []
    for item in catalogo:
        fila, extra, corta = _fila(item, descargadas.get(item.serie_id), columnas, corte)
        filas.append(fila)
        avisos.extend(extra)
        if corta:
            cortas.append(item.serie_id)
    if cortas:
        texto = "El percentil de 5 a 10 años queda en n/d para " + ", ".join(cortas) + "."
        if any(serie_id.startswith("BAML") for serie_id in cortas):
            texto += " Desde abril de 2026 FRED solo publica unos 3 años de los OAS de ICE BofA."
        avisos.append(texto)
    if generado is None:
        generado = pipeline_io.iso_bogota()
    return TableroMargenes(corte, generado, columnas, tuple(filas), tuple(avisos), descargadas)


def _fila(
    item: SerieFred,
    serie: pd.Series | None,
    columnas: tuple[Ventana, ...],
    corte: date,
) -> tuple[FilaMargen, list[str], bool]:
    avisos: list[str] = []
    if serie is None or limpiar(serie).empty:
        vacios = {columna.clave: None for columna in columnas}
        return FilaMargen(item, None, vacios, None, None, None), avisos, False
    hoy = nivel_en_o_antes(serie, corte)
    nivel = None if hoy is None else _a_unidad(hoy[1], item.unidad)
    ultimo = None if hoy is None else hoy[0]
    cambios: dict[str, float | None] = {}
    for columna in columnas:
        cambios[columna.clave] = _cambio_pb(serie, columna.ancla_inicio, columna.ancla_fin)
    percentil, anios = _percentil(serie, corte)
    corta = percentil is None and anios is not None
    if ultimo is not None and (corte - ultimo).days > 7:
        avisos.append(
            f"{item.serie_id}: el último dato es {ultimo.isoformat()}, anterior al corte {corte.isoformat()}."
        )
    return FilaMargen(item, nivel, cambios, percentil, anios, ultimo), avisos, corta


def _cambio_pb(serie: pd.Series, inicio: date, fin: date) -> float | None:
    """Diferencia de niveles, en puntos básicos. No es un retorno."""
    base = nivel_en_o_antes(serie, inicio)
    final = nivel_en_o_antes(serie, fin)
    if base is None or final is None or final[0] <= base[0]:
        return None
    return (final[1] - base[1]) * 100.0


def _percentil(serie: pd.Series, corte: date) -> tuple[float | None, float | None]:
    """Percentil del nivel actual en los últimos 10 años, si hay al menos 5."""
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
    percentil = float((ventana <= hoy[1]).mean())
    return percentil, anios


def _a_unidad(valor_pct: float, unidad: str) -> float:
    return valor_pct * 100.0 if unidad == "pb" else valor_pct
