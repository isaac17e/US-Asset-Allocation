"""Retorno total entre dos cierres. No descarga nada.

El precio de cada ancla es el último cierre con fecha menor o igual a esa
ancla. El retorno es ``P_fin / P_inicio - 1``. Si el cierre de salida no es
posterior al de entrada, la celda queda vacía (la ventana no tuvo sesión).
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from contexto_mercado.catalogo import SerieMercado
from contexto_mercado.periodos import Ventana

# Más de esto entre el último cierre y el corte se avisa: el dato está viejo.
DIAS_CIERRE_VIEJO = 7


def limpiar(serie: pd.Series | None) -> pd.Series:
    """Cierres positivos, índice de fechas naive, ordenado y sin duplicados."""
    if serie is None or len(serie) == 0:
        return pd.Series(dtype=float)
    indice = pd.DatetimeIndex(pd.to_datetime(serie.index))
    if indice.tz is not None:
        indice = indice.tz_localize(None)
    valores = pd.to_numeric(pd.Series(serie.to_numpy()), errors="coerce")
    limpia = pd.Series(valores.to_numpy(), index=indice.normalize())
    limpia = limpia[limpia.notna() & (limpia > 0)].sort_index()
    return limpia[~limpia.index.duplicated(keep="last")]


def retorno_ventana(serie: pd.Series | None, inicio: date, fin: date) -> tuple[float | None, str]:
    """``(retorno, motivo)``. Motivo vacío si hay número; si no, ``sin_historial`` o ``sin_sesion``."""
    limpia = limpiar(serie)
    if limpia.empty or fin < inicio:
        return None, "sin_historial"
    hasta_inicio = limpia.loc[: pd.Timestamp(inicio)]
    hasta_fin = limpia.loc[: pd.Timestamp(fin)]
    if hasta_inicio.empty or hasta_fin.empty:
        return None, "sin_historial"
    fecha_inicio = hasta_inicio.index[-1]
    fecha_fin = hasta_fin.index[-1]
    if fecha_fin <= fecha_inicio:
        return None, "sin_sesion"
    base = float(hasta_inicio.iloc[-1])
    if base <= 0:
        return None, "sin_historial"
    return float(hasta_fin.iloc[-1]) / base - 1.0, ""


def armar(
    catalogo: tuple[SerieMercado, ...] | list[SerieMercado],
    precios: dict[str, pd.Series],
    columnas: tuple[Ventana, ...],
    corte: date,
) -> tuple[list[Fila], list[str]]:
    """Una fila por serie del catálogo y avisos de historial corto o cierre viejo.

    Un ticker repetido (SPY en región y en estilo) avisa una sola vez.
    """
    evaluado: dict[str, tuple[dict[str, Celda], date | None, list[str]]] = {}
    for serie in catalogo:
        if serie.ticker not in evaluado:
            evaluado[serie.ticker] = _evaluar(serie.ticker, precios.get(serie.ticker), columnas, corte)
    filas = [
        Fila(serie, dict(evaluado[serie.ticker][0]), evaluado[serie.ticker][1])
        for serie in catalogo
    ]
    avisos: list[str] = []
    vistos: set[str] = set()
    for serie in catalogo:
        if serie.ticker in vistos:
            continue
        vistos.add(serie.ticker)
        avisos.extend(evaluado[serie.ticker][2])
    return filas, avisos


class Celda:
    """Valor de una celda. ``motivo`` documenta por qué no hay número."""

    __slots__ = ("valor", "motivo")

    def __init__(self, valor: float | None, motivo: str) -> None:
        self.valor = valor
        self.motivo = motivo


class Fila:
    """Fila ya calculada, lista para el HTML."""

    __slots__ = ("serie", "celdas", "ultimo_cierre")

    def __init__(self, serie: SerieMercado, celdas: dict[str, Celda], ultimo_cierre: date | None) -> None:
        self.serie = serie
        self.celdas = celdas
        self.ultimo_cierre = ultimo_cierre


def _evaluar(
    ticker: str,
    serie: pd.Series | None,
    columnas: tuple[Ventana, ...],
    corte: date,
) -> tuple[dict[str, Celda], date | None, list[str]]:
    if serie is None:
        return {columna.clave: Celda(None, "sin_datos") for columna in columnas}, None, []
    limpia = limpiar(serie)
    if limpia.empty:
        return (
            {columna.clave: Celda(None, "sin_datos") for columna in columnas},
            None,
            [f"{ticker}: no se pudieron obtener precios (sin datos)."],
        )
    celdas: dict[str, Celda] = {}
    faltan: list[str] = []
    for columna in columnas:
        valor, motivo = retorno_ventana(limpia, columna.ancla_inicio, columna.ancla_fin)
        celdas[columna.clave] = Celda(valor, motivo)
        if motivo == "sin_historial":
            faltan.append(columna.etiqueta)
    avisos: list[str] = []
    primera = limpia.index[0].date()
    ultimo = limpia.index[-1].date()
    if faltan:
        etiquetas = ", ".join(faltan)
        avisos.append(
            f"{ticker}: el historial empieza el {primera.isoformat()}; no alcanza para {etiquetas}."
        )
    if (corte - ultimo).days > DIAS_CIERRE_VIEJO:
        avisos.append(
            f"{ticker}: el último cierre es {ultimo.isoformat()}, anterior al corte {corte.isoformat()}."
        )
    return celdas, ultimo, avisos
