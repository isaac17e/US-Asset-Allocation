"""Antepone el tablero a un HTML ya escrito, sin reescribir el resto del archivo.

El optimizador y el screener de crédito generan su informe y, después, llaman
a ``anteponer_si_activo``. Si el tablero falla, el archivo original se queda
como estaba. ``USAA_CONTEXTO_MERCADO=off`` no lo inserta.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
from datetime import date
from pathlib import Path
from typing import Mapping, Optional

from contexto_mercado.correlacion import construir_correlacion
from contexto_mercado.informe import componer_fragmentos, fragmento_html
from contexto_mercado.informe_correlacion import fragmento_correlacion
from contexto_mercado.informe_margenes import fragmento_margenes
from contexto_mercado.informe_memoria import fragmento_memoria
from contexto_mercado.informe_resumen import fragmento_resumen
from contexto_mercado.informe_tasas_monedas import fragmento_tasas_monedas
from contexto_mercado.margenes import construir_margenes
from contexto_mercado.memoria import construir_memoria
from contexto_mercado.resumen import redactar
from contexto_mercado.tasas_monedas import construir_tasas_monedas
from contexto_mercado.periodos import hoy_nueva_york
from contexto_mercado.precios import enmascarar
from contexto_mercado.tablero import construir
from price_cache import Fetcher, PriceCache

log = logging.getLogger("Contexto")

MARCA_INICIO = "<!-- contexto-mercado:inicio -->"
MARCA_FIN = "<!-- contexto-mercado:fin -->"
_APAGADO = {"off", "0", "false", "no"}
_BLOQUE = re.compile(
    "\n?" + re.escape(MARCA_INICIO) + r".*?" + re.escape(MARCA_FIN) + "\n?",
    re.DOTALL,
)
_BODY = re.compile(r"<body[^>]*>", re.IGNORECASE)
INTERRUPTOR = "USAA_CONTEXTO_MERCADO"


def activo(env: Mapping[str, str] | None = None) -> bool:
    """El tablero se inserta salvo que ``USAA_CONTEXTO_MERCADO`` esté apagado."""
    origen = os.environ if env is None else env
    return str(origen.get(INTERRUPTOR, "on")).strip().lower() not in _APAGADO


def quitar_tablero(html: str) -> str:
    """Deja el HTML como antes de insertar el tablero, aunque se haya insertado más de una vez."""
    previo = None
    actual = html
    while previo != actual:
        previo = actual
        actual = _BLOQUE.sub("", actual, count=1)
    return actual


def insertar_en_html(html: str, fragmento: str) -> str:
    """Pega el fragmento justo después de ``<body>``. Si ya había tablero, lo reemplaza.

    Lo que queda fuera de las marcas no se toca.
    """
    limpio = quitar_tablero(html) if MARCA_INICIO in html else html
    bloque = f"\n{MARCA_INICIO}\n{fragmento.strip()}\n{MARCA_FIN}\n"
    coincidencia = _BODY.search(limpio)
    if coincidencia is None:
        return bloque + limpio
    corte = coincidencia.end()
    return limpio[:corte] + bloque + limpio[corte:]


def fragmentos_del_informe(
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    *,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
    descargador_fred=None,
    cache_fred=None,
) -> list[str]:
    """Bloques que se anteponen. El resumen va primero; después, el resto, y al final tasas y monedas.

    Un fallo de un bloque no quita los anteriores.
    El resumen solo lee los tableros ya armados: no pide precios ni FRED por su cuenta.
    """
    corte = hoy_nueva_york() if hasta is None else hasta
    tablero = construir(
        corte, inicio, fin, cache=cache, fetcher=fetcher, generado=generado, env=env,
    )
    margenes, error_margenes = _opcional(
        "Márgenes de crédito omitidos",
        lambda: construir_margenes(
            corte, inicio, fin, cache=cache_fred, descargador=descargador_fred, generado=generado, env=env,
        ),
        env,
    )
    correlacion, error_correlacion = _opcional(
        "Correlación y volatilidad omitidas",
        lambda: construir_correlacion(
            corte, inicio, fin, cache=cache, fetcher=fetcher, descargador_fred=descargador_fred,
            cache_fred=cache_fred, generado=generado, env=env,
        ),
        env,
    )
    memoria, error_memoria = _opcional(
        "Memoria entre corridas omitida",
        lambda: construir_memoria(corte, cache=cache, fetcher=fetcher, generado=generado, env=env),
        env,
    )
    tasas, error_tasas = _opcional(
        "Tasas y monedas omitidas",
        lambda: construir_tasas_monedas(
            corte, inicio, fin, retornos=tablero, cache=cache, fetcher=fetcher,
            cache_fred=cache_fred, descargador_fred=descargador_fred, generado=generado, env=env,
        ),
        env,
    )
    bloques = [_resumen_o_aviso(tablero, margenes, correlacion, memoria, tasas, env)]
    bloques.append(fragmento_html(tablero))
    bloques.append(
        fragmento_margenes(margenes) if margenes is not None else _aviso(
            "margenes-credito", "Márgenes de crédito", error_margenes,
        )
    )
    bloques.append(
        fragmento_correlacion(correlacion) if correlacion is not None else _aviso(
            "correlacion-vol", "Correlación y volatilidad", error_correlacion,
        )
    )
    bloques.append(
        fragmento_memoria(memoria) if memoria is not None else _aviso(
            "memoria-corridas", "Memoria entre corridas", error_memoria,
        )
    )
    bloques.append(
        fragmento_tasas_monedas(tasas) if tasas is not None else _aviso(
            "tasas-monedas", "Curvas de tasas y monedas", error_tasas,
        )
    )
    return bloques


def _opcional(mensaje, funcion, env):
    try:
        return funcion(), ""
    except Exception as exc:  # noqa: BLE001 - el bloque que falla no quita a los demás
        detalle = enmascarar(exc, env)
        log.warning("%s: %s", mensaje, detalle)
        return None, detalle


def _resumen_o_aviso(tablero, margenes, correlacion, memoria, tasas, env) -> str:
    try:
        return fragmento_resumen(redactar(tablero, margenes, correlacion, memoria, tasas, env=env))
    except Exception as exc:  # noqa: BLE001 - el resumen no tumba el resto del informe
        log.warning("Resumen omitido: %s", enmascarar(exc, env))
        return _aviso("resumen-mercado", "Resumen", enmascarar(exc, env))


def _aviso(identificador: str, titulo: str, detalle: str = "") -> str:
    extra = f" {detalle}" if detalle else ""
    return f'<div id="{identificador}"><p>{titulo}: n/d.{extra}</p></div>'


def anteponer_si_activo(
    ruta: str | os.PathLike[str],
    *,
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
    descargador_fred=None,
    cache_fred=None,
) -> bool:
    """Inserta el tablero en ``ruta``. Devuelve True si escribió el archivo.

    Nunca lanza por un ticker ni por un fallo del propio tablero: avisa y deja
    el informe original intacto.
    """
    if not activo(env):
        log.info("Tablero de mercado desactivado (%s=off).", INTERRUPTOR)
        return False
    path = Path(ruta)
    if not path.is_file():
        log.warning("No hay informe en %s; no se antepone el tablero.", path)
        return False
    try:
        original = path.read_text(encoding="utf-8")
        fragmento = componer_fragmentos(
            fragmentos_del_informe(
                hasta, inicio, fin, cache=cache, fetcher=fetcher, generado=generado, env=env,
                descargador_fred=descargador_fred, cache_fred=cache_fred,
            )
        )
        nuevo = insertar_en_html(original, fragmento)
        if nuevo == original:
            return False
        escribir_atomico(path, nuevo)
    except Exception as exc:  # noqa: BLE001 - el informe de asignación ya está escrito
        log.warning("Tablero de mercado omitido: %s", enmascarar(exc, env))
        return False
    log.info("Tablero de mercado antepuesto a %s.", path)
    return True


def escribir_atomico(path: Path, text: str) -> None:
    """Escribe el HTML entero y lo sustituye de una vez. Si falla, el archivo previo sigue."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".html")
    tmp = Path(temporal)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
