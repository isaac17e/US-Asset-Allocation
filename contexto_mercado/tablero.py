"""Arma el tablero: ventanas, precios y retornos. No sabe de HTML."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Mapping, Optional, Sequence

import pipeline_io
from contexto_mercado.catalogo import CATALOGO, SerieMercado, tickers_unicos
from contexto_mercado.periodos import Ventana, hoy_nueva_york, rango_descarga, ventanas
from contexto_mercado.precios import descargar_precios
from contexto_mercado.retornos import Fila, armar
from price_cache import Fetcher, PriceCache

log = logging.getLogger("Contexto")


@dataclass(frozen=True)
class Tablero:
    """Foto de retornos lista para renderizar."""

    corte: date
    generado: str
    columnas: tuple[Ventana, ...]
    filas: tuple[Fila, ...]
    avisos: tuple[str, ...]


def construir(
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    *,
    catalogo: Sequence[SerieMercado] = CATALOGO,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
) -> Tablero:
    """Tablero al corte ``hasta`` (hoy en Nueva York si no se pasa).

    Un ticker sin precios no lanza: entra como aviso y sus celdas quedan vacías.
    """
    corte = hoy_nueva_york() if hasta is None else hasta
    columnas = ventanas(corte, inicio, fin)
    desde, hasta_descarga = rango_descarga(columnas)
    series, avisos_precio = descargar_precios(
        tickers_unicos(tuple(catalogo)),
        desde,
        hasta_descarga,
        cache=cache,
        fetcher=fetcher,
        env=env,
    )
    filas, avisos_historial = armar(tuple(catalogo), series, columnas, corte)
    for aviso in avisos_historial:
        log.warning("%s", aviso)
    if generado is None:
        generado = pipeline_io.iso_bogota()
    return Tablero(corte, generado, columnas, tuple(filas), tuple(avisos_precio + avisos_historial))
