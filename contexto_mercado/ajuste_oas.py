"""Ajuste opcional del yield mínimo de crédito con el OAS de mercado.

Método, apagado por defecto
---------------------------
El mínimo fijo de hoy no se toca::

    spread_fijo = bucket + prima de plazo + ajuste por score
    yield_fijo  = Rf(plazo) + spread_fijo / 10_000

Con la opción encendida (``--oas-mercado`` o ``USAA_OAS_MERCADO=on``) se suma
el desvío del OAS ICE BofA de esa calificación frente a una referencia::

    desvio_pb       = (OAS_hoy - OAS_referencia) × 100
    spread_ajustado = max(0, spread_fijo + desvio_pb)
    yield_ajustado  = Rf(plazo) + spread_ajustado / 10_000

``OAS`` llega de FRED en porcentaje (1.50 = 150 pb). La referencia por defecto
es la mediana de los últimos ``USAA_OAS_VENTANA_ANIOS`` años (5, entre 5 y 10).
``USAA_OAS_REFERENCIA=YYYY-MM-DD`` usa el OAS de esa fecha en vez de la mediana.

Si el OAS de hoy es la mediana, el ajustado coincide con el fijo. Si FRED no
responde, el ajustado se deja igual al fijo y queda escrito el motivo. El
yield fijo no se reescribe en ningún caso.

Ejemplo (BBB, score 0, 10 años, Rf 4.20%, OAS hoy 1.50%, mediana 1.20%):

    spread fijo     = 140 + 25 = 165 pb,  yield fijo     = 5.85%
    desvío          = 30 pb
    spread ajustado = 195 pb,             yield ajustado = 6.15%
"""

from __future__ import annotations

import html as html_lib
import logging
import os
import sys
from datetime import date
from typing import Mapping

import pandas as pd

from contexto_mercado.fred_series import FredCache, limpiar, nivel_en_o_antes, obtener_serie
from contexto_mercado.periodos import hoy_nueva_york, restar_meses
from contexto_mercado.precios import enmascarar

log = logging.getLogger("Contexto")

INTERRUPTOR = "USAA_OAS_MERCADO"
FLAG = "--oas-mercado"
REFERENCIA_ENV = "USAA_OAS_REFERENCIA"
VENTANA_ENV = "USAA_OAS_VENTANA_ANIOS"
_ENCENDIDO = {"on", "1", "true", "yes", "si", "sí"}

# Calificación del mínimo fijo → OAS ICE BofA. CC y C usan el OAS CCC.
SERIE_POR_BUCKET = {
    "AAA": "BAMLC0A1CAAA",
    "AA": "BAMLC0A2CAA",
    "A": "BAMLC0A3CA",
    "BBB": "BAMLC0A4CBBB",
    "BB": "BAMLH0A1HYBB",
    "B": "BAMLH0A2HYB",
    "CCC": "BAMLH0A3HYC",
}
METODO = (
    "El mínimo ajustado es el spread fijo (calificación + plazo + score) más el desvío, "
    "en puntos básicos, del OAS ICE BofA de esa calificación frente a su referencia. "
    "La referencia por defecto es la mediana de los últimos 5 años "
    "(USAA_OAS_VENTANA_ANIOS, entre 5 y 10; o USAA_OAS_REFERENCIA=YYYY-MM-DD). "
    "El spread ajustado no baja de 0. Si FRED falla, el ajustado queda igual al fijo."
)


def pedido(
    ajuste: bool | None = None,
    env: Mapping[str, str] | None = None,
    argv: list[str] | None = None,
) -> bool:
    """True solo con ``ajuste=True``, el flag ``--oas-mercado`` o la variable en on."""
    if ajuste is True:
        return True
    if ajuste is False:
        return False
    argumentos = sys.argv if argv is None else argv
    if FLAG in argumentos:
        return True
    origen = os.environ if env is None else env
    return str(origen.get(INTERRUPTOR, "off")).strip().lower() in _ENCENDIDO


def bucket_de_rating(rating: object) -> str | None:
    """``BBB+`` → ``BBB``. ``CC`` y ``C`` usan el cubo CCC. Si no hay serie, None."""
    base = str(rating or "").strip().upper().rstrip("+-")
    if base in {"CC", "C"}:
        return "CCC"
    return base if base in SERIE_POR_BUCKET else None


def ventana_anios(env: Mapping[str, str] | None = None) -> int:
    """Años de la mediana. Fuera de 5–10 se recorta a ese rango."""
    origen = os.environ if env is None else env
    crudo = str(origen.get(VENTANA_ENV, "5")).strip()
    try:
        anios = int(crudo)
    except ValueError:
        return 5
    return min(10, max(5, anios))


def referencia_pedida(env: Mapping[str, str] | None = None) -> str:
    """``mediana`` o una fecha ``YYYY-MM-DD``."""
    origen = os.environ if env is None else env
    texto = str(origen.get(REFERENCIA_ENV, "mediana")).strip().lower()
    if texto in {"", "mediana"}:
        return "mediana"
    date.fromisoformat(texto)  # lanza ValueError si no es una fecha
    return texto


def desvio_pb(
    serie: pd.Series | None,
    corte: date,
    referencia: str,
    anios: int,
) -> float | None:
    """Desvío en pb del nivel de hoy frente a la referencia. None si no alcanza."""
    hoy = nivel_en_o_antes(serie, corte)
    if hoy is None:
        return None
    if referencia == "mediana":
        ref = _mediana(serie, corte, anios)
    else:
        ref = nivel_en_o_antes(serie, date.fromisoformat(referencia))
        ref = None if ref is None else ref[1]
    if ref is None:
        return None
    return (hoy[1] - ref) * 100.0


def calcular_desvios(
    corte: date | None = None,
    *,
    env: Mapping[str, str] | None = None,
    series: Mapping[str, pd.Series] | None = None,
    cache: FredCache | None = None,
    descargador=None,
) -> tuple[dict[str, float], str]:
    """Desvío en pb por cubo, y una nota en español de qué referencia se usó.

    ``series`` mapea el id de FRED a la serie en porcentaje. Si no se pasa, se descarga.
    Un cubo sin datos no entra en el diccionario: ese emisor conserva el spread fijo.
    """
    dia = hoy_nueva_york() if corte is None else corte
    try:
        anios = ventana_anios(env)
        referencia = referencia_pedida(env)
    except ValueError:
        return {}, "USAA_OAS_REFERENCIA no es 'mediana' ni una fecha YYYY-MM-DD. Se mantienen los mínimos fijos."
    avisos: list[str] = []
    descargadas: dict[str, pd.Series] = {}
    if series is None:
        inicio = restar_meses(dia, anios * 12)
        for serie_id in dict.fromkeys(SERIE_POR_BUCKET.values()):
            serie, aviso = obtener_serie(
                serie_id, inicio, dia, cache=cache, descargador=descargador, env=env,
            )
            if aviso:
                avisos.append(aviso)
            if not limpiar(serie).empty:
                descargadas[serie_id] = serie
    else:
        descargadas = {clave: valor for clave, valor in series.items()}
    desvios: dict[str, float] = {}
    faltan: list[str] = []
    for bucket, serie_id in SERIE_POR_BUCKET.items():
        valor = desvio_pb(descargadas.get(serie_id), dia, referencia, anios)
        if valor is None:
            faltan.append(bucket)
            continue
        desvios[bucket] = valor
    if not desvios:
        detalle = " ".join(avisos)
        nota = "FRED no disponible: se mantienen los mínimos fijos."
        if detalle:
            nota = f"{nota} {detalle}"
        log.warning("%s", nota)
        return {}, nota
    if referencia == "mediana":
        como = f"la mediana de {anios} años"
    else:
        como = f"el OAS del {referencia}"
    nota = f"Desvío del OAS frente a {como}."
    if faltan:
        nota += " Sin OAS para " + ", ".join(faltan) + ": esos mínimos se quedan en el fijo."
    if avisos:
        nota += " " + " ".join(avisos)
    log.info("Ajuste OAS (%s): %s", como, ", ".join(f"{k} {v:+.1f} pb" for k, v in desvios.items()))
    return desvios, nota


def aplicar(frame: pd.DataFrame, desvios: Mapping[str, float], nota: str) -> pd.DataFrame:
    """Copia el overlay y añade el yield ajustado. No modifica ``YieldTarget``."""
    salida = frame.copy()
    desvio_fila = []
    spread_fila = []
    yield_fila = []
    for fila in salida.itertuples(index=False):
        bucket = bucket_de_rating(getattr(fila, "rating", ""))
        desvio = float(desvios[bucket]) if bucket in desvios else 0.0
        spread = max(0.0, float(fila.MinSpread_bps) + desvio)
        desvio_fila.append(desvio if bucket in desvios else float("nan"))
        spread_fila.append(spread)
        yield_fila.append(float(fila.Rf) + spread / 10_000.0)
    salida["DesvioOas_bps"] = desvio_fila
    salida["MinSpreadAjustado_bps"] = spread_fila
    salida["YieldTargetAjustado"] = yield_fila
    salida["AjusteNota"] = nota
    return salida


def aplicar_si_corresponde(
    frame: pd.DataFrame,
    ajuste: bool | None = None,
    desvios: Mapping[str, float] | None = None,
    nota: str | None = None,
    env: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Devuelve ``frame`` tal cual si la opción está apagada.

    Con ``desvios`` ya calculados no hay red. Si hay que descargar y FRED falla,
    el ajustado queda igual al fijo y la nota lo dice.
    """
    if desvios is None and not pedido(ajuste, env):
        return frame
    if desvios is None:
        try:
            desvios, nota_fred = calcular_desvios(env=env)
        except Exception as exc:  # noqa: BLE001 - la opción no puede tumbar el informe
            log.warning("Ajuste OAS omitido: %s. Se mantienen los mínimos fijos.", enmascarar(exc, env))
            desvios, nota_fred = {}, "FRED no disponible: se mantienen los mínimos fijos."
        nota = nota_fred if nota is None else nota
    return aplicar(frame, desvios, nota or "")


def tabla_ajuste_html(overlay: pd.DataFrame) -> str:
    """Tabla fijo vs ajustado para el informe de crédito. Vacía si la opción está apagada."""
    if overlay is None or overlay.empty or "YieldTargetAjustado" not in overlay.columns:
        return ""
    nota = html_lib.escape(str(overlay["AjusteNota"].iloc[0]))
    tenores = list(dict.fromkeys(overlay["tenor"].tolist()))
    cabecera = "".join(
        f"<th>Fijo {t:g}Y</th><th>Ajustado {t:g}Y</th>" for t in tenores
    )
    filas = []
    vistos: set[str] = set()
    for fila in overlay.itertuples(index=False):
        if fila.symbol in vistos:
            continue
        vistos.add(fila.symbol)
        celdas = []
        for tenor in tenores:
            trozo = overlay[(overlay["symbol"] == fila.symbol) & (overlay["tenor"] == tenor)].iloc[0]
            celdas.append(f"<td>{_pct(trozo.YieldTarget)}</td><td>{_pct(trozo.YieldTargetAjustado)}</td>")
        filas.append(
            f"<tr><td>{html_lib.escape(str(fila.symbol))}</td>"
            f"<td>{html_lib.escape(str(fila.rating))}</td>{''.join(celdas)}</tr>"
        )
    cuerpo = "\n".join(filas)
    return (
        '\n  <section class="card wide"><h2>Yield mínimo: fijo y ajustado por OAS</h2>'
        f'<div class="tblwrap"><table class="tbl"><thead><tr><th>Emisor</th><th>Calificación</th>{cabecera}</tr></thead>'
        f"<tbody>\n{cuerpo}\n</tbody></table></div>"
        f'<p class="note">{html_lib.escape(METODO)} {nota}</p></section>'
    )


def _pct(valor: float) -> str:
    return f"{valor * 100:.2f}%"


def _mediana(serie: pd.Series | None, corte: date, anios: int) -> float | None:
    limpia = limpiar(serie)
    if limpia.empty:
        return None
    desde = pd.Timestamp(restar_meses(corte, anios * 12))
    ventana = limpia[(limpia.index >= desde) & (limpia.index <= pd.Timestamp(corte))]
    if len(ventana) < 60:
        return None
    return float(ventana.median())
