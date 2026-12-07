"""Resumen automático del informe. Reglas fijas, sin modelo de lenguaje y sin red.

Lee los tableros que ya armaron los puntos 1 a 4. Si un dato no está, esa
frase no se escribe. Los umbrales dicen cuándo un movimiento se nombra
«ensanchó», «estrechó» o «saltó»; por debajo, se informa el número y nada más.

``USAA_UMBRAL_ENSANCHE_PB`` (10): cambio del OAS, en puntos básicos, a partir
del cual el investment grade o el high yield «se ensanchó» o «se estrechó».
``USAA_UMBRAL_SALTO_VIX`` (3): cambio del VIX, en puntos, a partir del cual
una subida «saltó».
``USAA_UMBRAL_CORR_EXTREMO`` (0.50): valor absoluto de la correlación
SPY–IEF a 252 sesiones a partir del cual se dice que pasa el umbral.

El periodo principal es el primero de YTD, 12 meses, 3 meses, 1 mes y el
rango libre que tenga al menos un retorno. La visión de Isaac no sale de
estas reglas: ``USAA_VISION_ISAAC`` o, si no hay texto, el archivo
``USAA_VISION_ARCHIVO``.
"""

from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from contexto_mercado.correlacion import TableroCorrelacion
from contexto_mercado.margenes import TableroMargenes
from contexto_mercado.memoria import TableroMemoria
from contexto_mercado.tablero import Tablero
from contexto_mercado.tasas_monedas import TableroTasasMonedas

log = logging.getLogger("Contexto")

UMBRAL_ENSANCHE_PB = 10.0
UMBRAL_SALTO_VIX = 3.0
UMBRAL_CORR_EXTREMO = 0.50
ENV_ENSANCHE = "USAA_UMBRAL_ENSANCHE_PB"
ENV_SALTO_VIX = "USAA_UMBRAL_SALTO_VIX"
ENV_CORR = "USAA_UMBRAL_CORR_EXTREMO"
ENV_VISION = "USAA_VISION_ISAAC"
ENV_VISION_ARCHIVO = "USAA_VISION_ARCHIVO"
TOPE_VISION = 2000
SERIE_IG = "BAMLC0A0CM"
SERIE_HY = "BAMLH0A0HYM2"
_PERIODOS = ("ytd", "12m", "3m", "1m", "rango")
_INTRO = {
    "ytd": "En lo que va del año",
    "12m": "En 12 meses",
    "3m": "En 3 meses",
    "1m": "En 1 mes",
    "rango": "En el periodo personalizado",
}
# Subcadenas que estas reglas no pueden escribir. No alcanzan a un nombre
# de perfil que venga de un JSON (por ejemplo «agresivo»).
PALABRAS_PROHIBIDAS = (
    "atractivo",
    "preocupante",
    "conviene",
    "debería",
    "deberia",
    "recomend",
    "comprar",
    "vender",
    "oportunidad",
    "favorable",
    "desfavorable",
    "prudente",
    "alcista",
    "bajista",
    "barato",
    "caro",
    "suger",
    "creemos",
    "esperamos",
    "probablemente",
    "subirá",
    "bajará",
    "subira",
    "bajara",
)


@dataclass(frozen=True)
class Umbrales:
    ensanche_pb: float = UMBRAL_ENSANCHE_PB
    salto_vix: float = UMBRAL_SALTO_VIX
    corr_extremo: float = UMBRAL_CORR_EXTREMO


@dataclass(frozen=True)
class Resumen:
    """Frases ya cerradas y la visión, si alguien la escribió."""

    frases: tuple[str, ...]
    periodo: str
    umbrales: Umbrales
    vision: str


def palabra_prohibida(texto: str) -> str | None:
    """La primera palabra de la lista que aparece, en minúsculas. Si no hay, None."""
    plano = texto.casefold()
    for palabra in PALABRAS_PROHIBIDAS:
        if palabra.casefold() in plano:
            return palabra
    return None


def redactar(
    retornos: Tablero | None = None,
    margenes: TableroMargenes | None = None,
    correlacion: TableroCorrelacion | None = None,
    memoria: TableroMemoria | None = None,
    monedas: TableroTasasMonedas | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> Resumen:
    """Arma las frases. Cualquier tablero puede faltar; no lanza por un dato vacío."""
    origen = os.environ if env is None else env
    umbrales = umbrales_desde(origen)
    clave = _periodo(retornos, margenes, correlacion)
    frases = [
        frase
        for frase in (
            _frase_retornos(retornos, clave),
            _frase_credito(margenes, clave, umbrales.ensanche_pb),
            _frase_volatilidad(correlacion, clave, umbrales.salto_vix),
            _frase_correlacion(correlacion, clave, umbrales.corr_extremo),
            _frase_memoria(memoria),
            _frase_dolar(monedas, clave),
        )
        if frase
    ]
    return Resumen(tuple(frases[:6]), clave, umbrales, _vision(origen))


def umbrales_desde(env: Mapping[str, str] | None) -> Umbrales:
    """Lee los tres umbrales. Un valor vacío, no numérico o no positivo se ignora."""
    origen = os.environ if env is None else env
    return Umbrales(
        _positivo(origen, ENV_ENSANCHE, UMBRAL_ENSANCHE_PB),
        _positivo(origen, ENV_SALTO_VIX, UMBRAL_SALTO_VIX),
        _positivo(origen, ENV_CORR, UMBRAL_CORR_EXTREMO),
    )


def _positivo(env: Mapping[str, str], nombre: str, defecto: float) -> float:
    bruto = env.get(nombre)
    if bruto is None or str(bruto).strip() == "":
        return defecto
    try:
        valor = float(str(bruto).strip().replace(",", "."))
    except ValueError:
        log.warning("Umbral %s=%r no es un número; se usa %.2f.", nombre, bruto, defecto)
        return defecto
    if not math.isfinite(valor) or valor <= 0:
        log.warning("Umbral %s=%r no es positivo; se usa %.2f.", nombre, bruto, defecto)
        return defecto
    return valor


def _periodo(retornos, margenes, correlacion) -> str:
    columnas: list[str] = []
    for tablero in (retornos, margenes, correlacion):
        if tablero is not None and getattr(tablero, "columnas", None):
            columnas = [columna.clave for columna in tablero.columnas]
            break
    for clave in _PERIODOS:
        if columnas and clave not in columnas:
            continue
        if retornos is not None and _hay_retorno(retornos, clave):
            return clave
    for clave in _PERIODOS:
        if not columnas or clave in columnas:
            return clave
    return "ytd"


def _hay_retorno(tablero: Tablero, clave: str) -> bool:
    for fila in tablero.filas:
        celda = fila.celdas.get(clave)
        if celda is not None and celda.valor is not None:
            return True
    return False


def _frase_retornos(tablero: Tablero | None, clave: str) -> str | None:
    if tablero is None:
        return None
    vistos: set[str] = set()
    puntos: list[tuple[str, float]] = []
    for fila in tablero.filas:
        if fila.serie.ticker in vistos:
            continue
        vistos.add(fila.serie.ticker)
        celda = fila.celdas.get(clave)
        if celda is None or celda.valor is None or celda.valor == 0:
            continue
        puntos.append((fila.serie.etiqueta, celda.valor))
    suben = sorted((item for item in puntos if item[1] > 0), key=lambda item: (-item[1], item[0]))[:2]
    bajan = sorted((item for item in puntos if item[1] < 0), key=lambda item: (item[1], item[0]))[:2]
    if not suben and not bajan:
        return None
    intro = _INTRO.get(clave, "En el periodo")
    partes = []
    if suben:
        partes.append(f"{intro}, lo que más subió fue {_nombres(suben)}")
    if bajan:
        partes.append(f"Lo que más bajó fue {_nombres(bajan)}")
    return ". ".join(partes) + "."


def _nombres(pares: list[tuple[str, float]]) -> str:
    textos = [f"{etiqueta} ({valor:+.1%})" for etiqueta, valor in pares]
    if len(textos) == 1:
        return textos[0]
    return f"{textos[0]} y {textos[1]}"


def _frase_credito(tablero: TableroMargenes | None, clave: str, umbral: float) -> str | None:
    if tablero is None:
        return None
    por_id = {fila.serie.serie_id: fila for fila in tablero.filas}
    clausulas = []
    cruzo = False
    for serie_id, nombre in ((SERIE_IG, "investment grade"), (SERIE_HY, "high yield")):
        fila = por_id.get(serie_id)
        cambio = None if fila is None else fila.cambios.get(clave)
        if cambio is None:
            continue
        if abs(cambio) >= umbral:
            cruzo = True
            verbo = "se ensanchó" if cambio > 0 else "se estrechó"
            clausulas.append(f"el {nombre} {verbo} {_pb(abs(cambio))} pb")
        else:
            clausulas.append(f"el {nombre} cambió {cambio:+.0f} pb")
    if not clausulas:
        return None
    intro = _INTRO.get(clave, "En el periodo")
    texto = f"{intro}, " + " y ".join(clausulas)
    if not cruzo:
        texto += f". Los dos quedan por debajo del umbral de {_pb(umbral)} pb" if len(clausulas) == 2 else (
            f", por debajo del umbral de {_pb(umbral)} pb"
        )
    elif any("cambió" in clausula for clausula in clausulas):
        texto += f". El que no llega al umbral de {_pb(umbral)} pb no se cuenta como ensanche ni estrechamiento"
    return texto + "."


def _frase_volatilidad(tablero: TableroCorrelacion | None, clave: str, umbral: float) -> str | None:
    if tablero is None:
        return None
    por_clave = {fila.clave: fila for fila in tablero.filas}
    vix = por_clave.get("vix")
    realizada = por_clave.get("realizada-21")
    partes: list[str] = []
    if vix is not None and vix.nivel is not None:
        cambio = vix.cambios.get(clave)
        if cambio is None:
            partes.append(f"El VIX está en {vix.nivel:.1f}")
        elif cambio >= umbral:
            partes.append(
                f"El VIX saltó: está en {vix.nivel:.1f} y subió {cambio:.1f} puntos, "
                f"por encima del umbral de {_num(umbral)}"
            )
        elif cambio <= -umbral:
            partes.append(
                f"El VIX está en {vix.nivel:.1f} y bajó {abs(cambio):.1f} puntos, "
                f"por encima del umbral de {_num(umbral)}"
            )
        else:
            partes.append(
                f"El VIX está en {vix.nivel:.1f} y cambió {cambio:+.1f} puntos, "
                f"por debajo del umbral de salto de {_num(umbral)}"
            )
        if vix.percentil is not None:
            partes.append(f"Su percentil es {vix.percentil * 100:.0f}%")
    if realizada is not None and realizada.nivel is not None:
        partes.append(f"La volatilidad realizada de SPY a 21 días es {realizada.nivel:.1%}")
    if not partes:
        return None
    return ". ".join(partes) + "."


def _frase_correlacion(tablero: TableroCorrelacion | None, clave: str, umbral: float) -> str | None:
    if tablero is None:
        return None
    por_clave = {fila.clave: fila for fila in tablero.filas}
    fila = None
    sesiones = ""
    for candidata, nombre in (("SPY-IEF-252", "252 sesiones"), ("SPY-IEF-63", "63 sesiones")):
        if por_clave.get(candidata) is not None and por_clave[candidata].nivel is not None:
            fila = por_clave[candidata]
            sesiones = nombre
            break
    if fila is None or fila.nivel is None:
        return None
    texto = f"La correlación SPY–IEF a {sesiones} es {fila.nivel:+.2f}"
    cambio = fila.cambios.get(clave)
    if cambio is not None:
        texto += f" (cambio {cambio:+.2f})"
    cierre = []
    if cambio is not None and (fila.nivel - cambio) * fila.nivel < 0:
        cierre.append(f"cambió de signo (antes era {fila.nivel - cambio:+.2f})")
    elif cambio is not None:
        cierre.append("no cambió de signo")
    if abs(fila.nivel) >= umbral:
        cierre.append(f"su valor absoluto está por encima del umbral de {umbral:.2f}")
    else:
        cierre.append(f"su valor absoluto está por debajo del umbral de {umbral:.2f}")
    if cierre:
        texto += ". " + _mayuscula(_y(cierre))
    return texto + "."


def _frase_dolar(tablero: TableroTasasMonedas | None, clave: str) -> str | None:
    """El dólar frente a la canasta. Negativo en la canasta: las monedas valen menos dólares."""
    if tablero is None:
        return None
    cambio = dict(tablero.canasta).get(clave)
    if cambio is None:
        return None
    intro = _INTRO.get(clave, "En el periodo")
    if cambio < 0:
        return (
            f"{intro}, el dólar se fortaleció frente a la canasta: "
            f"el valor medio de las monedas en dólares bajó {abs(cambio):.1%}."
        )
    if cambio > 0:
        return (
            f"{intro}, el dólar se debilitó frente a la canasta: "
            f"el valor medio de las monedas en dólares subió {cambio:.1%}."
        )
    return f"{intro}, el dólar no cambió frente a la canasta."


def _frase_memoria(tablero: TableroMemoria | None) -> str | None:
    if tablero is None or not tablero.cambios_etf and tablero.cambio_credito is None:
        return None
    if tablero.cambios_etf:
        cambio = max(tablero.cambios_etf, key=lambda item: _mayor_delta(item))
        return _frase_cambio_etf(cambio)
    return _frase_cambio_credito(tablero.cambio_credito)


def _mayor_delta(cambio) -> float:
    if not cambio.cambios:
        return 0.0
    return max(abs(delta) for _ticker, _antes, _ahora, delta in cambio.cambios)


def _frase_cambio_etf(cambio) -> str | None:
    if not cambio.cambios and not cambio.entran and not cambio.salen:
        return None
    perfil = cambio.perfil
    if cambio.perfil_inversion and cambio.perfil_inversion != cambio.perfil:
        perfil = f"{cambio.perfil} ({cambio.perfil_inversion})"
    texto = f"Frente a la corrida anterior del perfil {perfil}"
    if cambio.cambios:
        ticker, antes, ahora, delta = max(cambio.cambios, key=lambda fila: abs(fila[3]))
        texto += (
            f", el mayor cambio de peso fue {ticker}, de {antes:.1%} a {ahora:.1%} ({delta * 100:+.1f} pp)"
        )
    extras = []
    if cambio.entran:
        extras.append(("Entró" if len(cambio.entran) == 1 else "Entraron") + " " + _y(list(cambio.entran)))
    if cambio.salen:
        extras.append(("Salió" if len(cambio.salen) == 1 else "Salieron") + " " + _y(list(cambio.salen)))
    if extras:
        texto += ". " + ". ".join(extras)
    return texto + "."


def _frase_cambio_credito(cambio) -> str | None:
    if cambio is None or (not cambio.entran and not cambio.salen):
        return None
    partes = []
    if cambio.entran:
        partes.append(("entró " if len(cambio.entran) == 1 else "entraron ") + _y(list(cambio.entran)))
    if cambio.salen:
        partes.append(("salió " if len(cambio.salen) == 1 else "salieron ") + _y(list(cambio.salen)))
    return "Frente a la corrida anterior de crédito, " + " y ".join(partes) + "."


def _mayuscula(texto: str) -> str:
    if not texto:
        return texto
    return texto[0].upper() + texto[1:]


def _y(partes: list[str]) -> str:
    if len(partes) == 1:
        return partes[0]
    if len(partes) == 2:
        return f"{partes[0]} y {partes[1]}"
    return ", ".join(partes[:-1]) + " y " + partes[-1]


def _vision(env: Mapping[str, str]) -> str:
    texto = str(env.get(ENV_VISION, "") or "").strip()
    if texto:
        return texto[:TOPE_VISION]
    ruta = str(env.get(ENV_VISION_ARCHIVO, "") or "").strip()
    if not ruta:
        return ""
    try:
        contenido = Path(ruta).read_text(encoding="utf-8")
    except OSError as exc:
        log.warning("No se pudo leer la visión de Isaac en %s: %s", ruta, exc)
        return ""
    return contenido.strip()[:TOPE_VISION]


def _pb(valor: float) -> str:
    if abs(valor - round(valor)) < 0.05:
        return f"{valor:.0f}"
    return f"{valor:.1f}"


def _num(valor: float) -> str:
    if abs(valor - round(valor)) < 0.05:
        return f"{valor:.0f}"
    return f"{valor:.1f}"
