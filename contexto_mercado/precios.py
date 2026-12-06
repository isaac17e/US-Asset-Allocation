"""Precios del tablero: solo Yahoo, y el caché en disco si está activo.

yfinance 1.7 ajusta el OHLC por defecto (``auto_adjust=True``). Este repo no
usa ese modo: ``price_cache.fetch_yahoo_adjusted_close`` pide
``auto_adjust=False`` y se queda con la columna ``Adj Close``, que es la base
del caché compartido con el optimizador. El tablero llama a esa función para
no mezclar dos ajustes en el mismo CSV.

No se consulta FMP ni Polygon/Massive. Un ticker que falla no corta al resto:
queda un aviso en el log (con las claves tapadas) y la fila sale en n/d.
"""

from __future__ import annotations

import logging
import os
from datetime import date
from typing import Mapping, Optional

import pandas as pd

from fmp_client import redact_secrets
from price_cache import Fetcher, PriceCache, cache_dir_from_env, fetch_yahoo_adjusted_close

log = logging.getLogger("Contexto")

# Claves que este repo lee. Si una excepción las repite, se tapan.
_CLAVES_ENTORNO = ("FMP_API_KEY", "FRED_API_KEY", "POLYGON_API_KEY")
_TOPE_DETALLE = 300


def claves_entorno(env: Mapping[str, str] | None = None) -> tuple[str, ...]:
    """Valores de API key presentes en el entorno, para taparlos en un mensaje."""
    origen = os.environ if env is None else env
    return tuple(
        valor
        for nombre in _CLAVES_ENTORNO
        if len(valor := str(origen.get(nombre, "")).strip()) >= 4
    )


def enmascarar(texto: object, env: Mapping[str, str] | None = None) -> str:
    """Tapa ``api_key=...`` y las claves literales del entorno."""
    return redact_secrets(texto, *claves_entorno(env))


def descargar_precios(
    tickers: tuple[str, ...] | list[str],
    inicio: date,
    fin: date,
    *,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    env: Mapping[str, str] | None = None,
) -> tuple[dict[str, pd.Series], list[str]]:
    """Cierre ajustado por ticker. ``cache=None`` usa el directorio del entorno.

    Para no escribir caché hay que pasar ``PriceCache(None)``. El fetcher por
    defecto es Yahoo; ``USAA_PRICE_SOURCE`` no cambia esta elección.
    """
    almacen = cache if cache is not None else PriceCache(cache_dir_from_env(env))
    base = fetcher or fetch_yahoo_adjusted_close
    errores: dict[str, str] = {}

    def envuelto(ticker: str, desde: date, hasta: date) -> pd.Series:
        try:
            return base(ticker, desde, hasta)
        except Exception as exc:  # noqa: BLE001 - se aísla este ticker y se sigue
            texto = _detalle(exc, env)
            errores[ticker] = texto
            raise RuntimeError(texto) from None

    unicos = tuple(dict.fromkeys(tickers))
    log.info(
        "Precios de contexto: %d %s en Yahoo.",
        len(unicos), "ticker" if len(unicos) == 1 else "tickers",
    )
    series: dict[str, pd.Series] = {}
    avisos: list[str] = []
    for ticker in unicos:
        try:
            serie, _fuente = almacen.get(ticker, inicio, fin, [("yahoo", envuelto)])
        except Exception as exc:  # noqa: BLE001 - el caché ya atrapa casi todo; esto es el cinturón
            avisos.append(_aviso(ticker, _detalle(exc, env)))
            log.warning("%s", avisos[-1])
            continue
        if serie is None or len(serie) == 0:
            detalle = errores.get(ticker, "sin datos")
            avisos.append(_aviso(ticker, detalle))
            log.warning("%s", avisos[-1])
            continue
        series[ticker] = serie
    log.info("Precios de contexto: %d con datos, %d avisos.", len(series), len(avisos))
    return series, avisos


def _detalle(exc: BaseException, env: Mapping[str, str] | None) -> str:
    texto = enmascarar(exc, env).replace("\n", " ").strip()
    if len(texto) > _TOPE_DETALLE:
        return texto[:_TOPE_DETALLE] + "…"
    return texto or "error sin mensaje"


def _aviso(ticker: str, detalle: str) -> str:
    return f"{ticker}: no se pudieron obtener precios ({detalle})."
