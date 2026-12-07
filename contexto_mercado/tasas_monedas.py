"""Curvas de Alemania, Reino Unido y EE. UU., y la matriz de monedas.

Alemania: rendimientos diarios de Bundeswertpapiere (Bundesbank, sin clave).
Si esa serie no llega hasta el corte, la curva AAA de la zona euro del BCE,
rotulada como proxy. Reino Unido: curva spot nominal de gilts del Banco de
Inglaterra, fin de mes. EE. UU.: FRED diaria (DGS2, DGS5, DGS10, DGS30).
El 10 años mensual de FRED (``IRLTLT01DEM156N``, ``IRLTLT01GBM156N``) es el
respaldo si las fuentes anteriores fallan. Un plazo sin dato sale en n/d.

Las monedas salen de Yahoo (``EURUSD=X`` y el resto). El cambio es el del
valor de la moneda en dólares. La separación del ETF es aproximada y usa su
moneda principal, no una canasta de las divisas del índice.
"""

from __future__ import annotations

import io
import logging
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable, Mapping, Optional
from xml.etree import ElementTree as ET

import pandas as pd
import requests

import pipeline_io
from contexto_mercado.fred_series import FredCache, limpiar, nivel_en_o_antes, obtener_serie
from contexto_mercado.periodos import Ventana, hoy_nueva_york, ventanas
from contexto_mercado.precios import descargar_precios, enmascarar
from contexto_mercado.retornos import retorno_ventana
from contexto_mercado.tablero import Tablero
from price_cache import Fetcher, PriceCache

log = logging.getLogger("Contexto")

PLAZOS = (2, 5, 10, 30)
DIAS_FUENTE_VIEJA = 14
_EPOCH_EXCEL = datetime(1899, 12, 30)
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_USER_AGENT = "US-Asset-Allocation/contexto"
FRED_EEUU = {2: "DGS2", 5: "DGS5", 10: "DGS10", 30: "DGS30"}
FRED_ALEMANIA_10 = "IRLTLT01DEM156N"
FRED_REINO_10 = "IRLTLT01GBM156N"
_BUND = "BBSIS.D.I.ZAR.ZI.EUR.S1311.B.A604.R{plazo:02d}XX.R.A.A._Z._Z.A"
_ECB = "B.U2.EUR.4F.G_N_A.SV_C_YM.SR_{plazo}Y"
_BOE_ZIP = "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/glcnominalmonthedata.zip"
_PERIODOS = ("ytd", "12m", "3m", "1m", "rango")

# True: el precio de Yahoo ya es dólares por una unidad de la moneda.
MONEDAS = (
    ("EUR", "Euro", "EURUSD=X", True),
    ("GBP", "Libra", "GBPUSD=X", True),
    ("JPY", "Yen", "USDJPY=X", False),
    ("CHF", "Franco", "USDCHF=X", False),
    ("CAD", "Dólar canadiense", "USDCAD=X", False),
    ("AUD", "Dólar australiano", "AUDUSD=X", True),
    ("CNY", "Yuan", "USDCNY=X", False),
    ("HKD", "Dólar de Hong Kong", "USDHKD=X", False),
    ("KRW", "Won", "USDKRW=X", False),
    ("BRL", "Real", "USDBRL=X", False),
    ("INR", "Rupia", "USDINR=X", False),
    ("MXN", "Peso mexicano", "USDMXN=X", False),
)
# COP no entra: ningún ETF del repo tiene a Colombia como moneda principal.
ETFS = (
    ("VGK", "Europa desarrollada", "EUR", "Se usa el euro, la moneda principal del índice; no es una canasta ponderada."),
    ("EWU", "Reino Unido", "GBP", "EWU es el proxy del Reino Unido del tablero de retornos."),
    ("EWJ", "Japón", "JPY", ""),
    ("FXI", "China", "HKD", "Las acciones del FXI cotizan en Hong Kong. La moneda es HKD, no el yuan."),
    ("INDA", "India", "INR", ""),
    ("EWZ", "Brasil", "BRL", ""),
)
NOTAS_SIN_SPLIT = (
    "EFA y EEM mezclan varias monedas; no se les asigna una sola.",
    "EMB es deuda en dólares; no hay un efecto moneda que separar.",
    "COP no entra: ningún ETF del repo tiene a Colombia como moneda principal.",
)


@dataclass(frozen=True)
class PuntoTasa:
    plazo: int
    nivel: float | None
    cambio_pb: float | None


@dataclass(frozen=True)
class Curva:
    pais: str
    fuente: str
    frecuencia: str
    puntos: tuple[PuntoTasa, ...]
    camino: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class FilaMoneda:
    codigo: str
    nombre: str
    cambios: tuple[tuple[str, float | None], ...]


@dataclass(frozen=True)
class FilaEtf:
    ticker: str
    etiqueta: str
    moneda: str
    nota: str
    retorno_usd: float | None
    efecto_moneda: float | None
    retorno_local: float | None


@dataclass(frozen=True)
class TableroTasasMonedas:
    corte: date
    generado: str
    columnas: tuple[Ventana, ...]
    periodo: str
    curvas: tuple[Curva, ...]
    monedas: tuple[FilaMoneda, ...]
    columnas_matriz: tuple[str, ...]
    matriz: tuple[tuple[str, tuple[float | None, ...]], ...]
    etfs: tuple[FilaEtf, ...]
    canasta: tuple[tuple[str, float | None], ...]
    avisos: tuple[str, ...]


def retorno_local(retorno_usd: float, retorno_fx: float) -> float:
    """Retorno en moneda local aproximado: ``(1 + R_usd) / (1 + R_fx) - 1``.

    ``R_fx`` es el cambio del valor de esa moneda en dólares. El cruce
    ``R_usd - R_local - R_fx`` es ``R_local * R_fx`` y no se muestra aparte.
    """
    return (1.0 + retorno_usd) / (1.0 + retorno_fx) - 1.0


def cambio_cruzado(retorno_fila: float, retorno_columna: float) -> float:
    """Cambio del valor de la moneda fila medido en la moneda columna."""
    return (1.0 + retorno_fila) / (1.0 + retorno_columna) - 1.0


def fecha_excel(serial: float) -> date:
    """Fecha de un serial de Excel (época 1899-12-30)."""
    return (_EPOCH_EXCEL + timedelta(days=int(serial))).date()


def parsear_bundesbank(texto: str) -> pd.Series:
    """CSV en inglés del Bundesbank. Un punto o celda vacía no entra."""
    fechas: list[pd.Timestamp] = []
    valores: list[float] = []
    for linea in texto.splitlines():
        limpia = linea.strip().lstrip("\ufeff")
        if len(limpia) < 10 or not limpia[0].isdigit():
            continue
        partes = limpia.split(",")
        fecha = pd.to_datetime(partes[0], errors="coerce")
        if pd.isna(fecha) or len(partes) < 2:
            continue
        bruto = partes[1].strip()
        if bruto in {"", "."}:
            continue
        try:
            numero = float(bruto)
        except ValueError:
            continue
        fechas.append(fecha)
        valores.append(numero)
    return limpiar(pd.Series(valores, index=fechas, dtype=float))


def parsear_ecb(texto: str) -> pd.Series:
    """CSV del Data Portal del BCE (``TIME_PERIOD``, ``OBS_VALUE``)."""
    frame = pd.read_csv(io.StringIO(texto))
    if "TIME_PERIOD" not in frame.columns or "OBS_VALUE" not in frame.columns:
        return pd.Series(dtype=float)
    fechas = pd.to_datetime(frame["TIME_PERIOD"], errors="coerce")
    valores = pd.to_numeric(frame["OBS_VALUE"], errors="coerce")
    return limpiar(pd.Series(valores.to_numpy(), index=fechas))


def parsear_zip_boe(contenido: bytes) -> dict[int, pd.Series]:
    """Curva spot nominal, fin de mes, de los libros del zip del Banco de Inglaterra."""
    archivo = zipfile.ZipFile(io.BytesIO(contenido))
    partes: dict[int, list[pd.Series]] = {plazo: [] for plazo in PLAZOS}
    for nombre in archivo.namelist():
        if not nombre.lower().endswith(".xlsx"):
            continue
        for plazo, serie in _spot_de_xlsx(archivo.read(nombre)).items():
            if not serie.empty:
                partes[plazo].append(serie)
    return {
        plazo: limpiar(pd.concat(trozos)) if trozos else pd.Series(dtype=float)
        for plazo, trozos in partes.items()
    }


def bajar_bundesbank(plazo: int, inicio: date, fin: date) -> pd.Series:
    """Rendimiento diario del Bund a ``plazo`` años, en porcentaje."""
    serie_id = _BUND.format(plazo=plazo)
    url = (
        "https://www.bundesbank.de/statistic-rmi/StatisticDownload"
        f"?tsId={serie_id}&mode=its&its_csvFormat=en"
        f"&its_from={inicio.isoformat()}&its_to={fin.isoformat()}"
    )
    return parsear_bundesbank(_pedir(url, timeout=40).text)


def bajar_ecb(plazo: int, inicio: date, fin: date) -> pd.Series:
    """Spot Svensson AAA de la zona euro, en porcentaje. Proxy de Alemania."""
    clave = _ECB.format(plazo=plazo)
    url = (
        "https://data-api.ecb.europa.eu/service/data/YC/"
        f"{clave}?startPeriod={inicio.isoformat()}&endPeriod={fin.isoformat()}&format=csvdata"
    )
    return parsear_ecb(_pedir(url, timeout=40).text)


def bajar_boe(inicio: date, fin: date) -> dict[int, pd.Series]:
    """Curva spot nominal de gilts, fin de mes. Las fechas filtran después."""
    del inicio, fin
    return parsear_zip_boe(_pedir(_BOE_ZIP, timeout=60).content)


def _pedir(url: str, timeout: int) -> requests.Response:
    """Un reintento si el servidor responde 503."""
    ultimo: Exception | None = None
    for _intento in range(2):
        try:
            respuesta = requests.get(url, timeout=timeout, headers={"User-Agent": _USER_AGENT})
            if respuesta.status_code == 503 and _intento == 0:
                continue
            respuesta.raise_for_status()
            return respuesta
        except requests.RequestException as exc:
            ultimo = exc
    if ultimo is not None:
        raise ultimo
    raise RuntimeError("la fuente no respondió")


def construir_tasas_monedas(
    hasta: date | None = None,
    inicio: date | None = None,
    fin: date | None = None,
    *,
    retornos: Tablero | None = None,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    cache_fred: FredCache | None = None,
    descargador_fred=None,
    descargador_bund: Callable[[int, date, date], pd.Series] | None = None,
    descargador_ecb: Callable[[int, date, date], pd.Series] | None = None,
    descargador_boe: Callable[[date, date], dict[int, pd.Series]] | None = None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
) -> TableroTasasMonedas:
    """Arma curvas y monedas. Una fuente que falla deja n/d y un aviso."""
    corte = hoy_nueva_york() if hasta is None else hasta
    columnas = ventanas(corte, inicio, fin)
    desde = min(columna.ancla_inicio for columna in columnas) - timedelta(days=14)
    desde_grafico = date(corte.year - 10, 1, 1)
    avisos: list[str] = []
    curvas = (
        _eeuu(desde_grafico, corte, columnas, cache_fred, descargador_fred, env, avisos),
        _alemania(
            desde_grafico, corte, columnas,
            descargador_bund or bajar_bundesbank,
            descargador_ecb or bajar_ecb,
            cache_fred, descargador_fred, env, avisos,
        ),
        _reino_unido(
            desde_grafico, corte, columnas,
            descargador_boe or bajar_boe,
            cache_fred, descargador_fred, env, avisos,
        ),
    )
    monedas, series_fx = _monedas(columnas, desde, corte, cache, fetcher, env, avisos)
    periodo = _periodo_principal(monedas, columnas)
    etfs = _etfs(columnas, periodo, retornos, series_fx, desde, corte, cache, fetcher, env, avisos)
    if generado is None:
        generado = pipeline_io.iso_bogota()
    return TableroTasasMonedas(
        corte, generado, columnas, periodo, curvas, monedas,
        ("USD",) + tuple(fila.codigo for fila in monedas),
        _matriz(monedas, periodo),
        etfs,
        _canasta(monedas),
        tuple(_unicos(avisos)),
    )


def _eeuu(desde, corte, columnas, cache_fred, descargador_fred, env, avisos) -> Curva:
    series = {
        plazo: _fred(FRED_EEUU[plazo], desde, corte, cache_fred, descargador_fred, env, avisos)
        for plazo in PLAZOS
    }
    return _curva("EE. UU.", "FRED, Tesoro a vencimiento constante", "diaria", series, columnas, corte)


def _alemania(desde, corte, columnas, bund, ecb, cache_fred, descargador_fred, env, avisos) -> Curva:
    series, avisos_bund = _por_plazo(bund, desde, corte)
    avisos.extend(avisos_bund)
    if _sirve(series.get(10), corte):
        return _curva(
            "Alemania", "Bundesbank, Bundeswertpapiere con cupón anual", "diaria", series, columnas, corte,
        )
    ultimo = _ultimo(series.get(10))
    if ultimo is None:
        avisos.append("Bundesbank no devolvió la curva alemana.")
    else:
        avisos.append(f"El último dato del Bundesbank es {ultimo.isoformat()}, anterior al corte.")
    series_ecb, avisos_ecb = _por_plazo(ecb, desde, corte)
    avisos.extend(avisos_ecb)
    if _sirve(series_ecb.get(10), corte) or any(not _vacia(serie) for serie in series_ecb.values()):
        avisos.append("Se usa la curva AAA de la zona euro del BCE, como proxy de Alemania.")
        return _curva(
            "Alemania", "BCE, curva AAA de la zona euro (proxy de Alemania), spot Svensson",
            "diaria", series_ecb, columnas, corte,
        )
    serie_10 = _fred(FRED_ALEMANIA_10, desde, corte, cache_fred, descargador_fred, env, avisos)
    avisos.append("Alemania queda en el 10 años mensual de FRED. El 2, el 5 y el 30 salen en n/d.")
    return _curva(
        "Alemania", f"FRED {FRED_ALEMANIA_10}, bono de gobierno a largo plazo", "mensual",
        {2: pd.Series(dtype=float), 5: pd.Series(dtype=float), 10: serie_10, 30: pd.Series(dtype=float)},
        columnas, corte,
    )


def _reino_unido(desde, corte, columnas, boe, cache_fred, descargador_fred, env, avisos) -> Curva:
    try:
        series = boe(desde, corte)
    except Exception as exc:  # noqa: BLE001 - el país pasa al respaldo
        avisos.append(f"Banco de Inglaterra: no se pudo leer la curva ({_detalle(exc, env)}).")
        series = {}
    series = {plazo: limpiar(series.get(plazo)) for plazo in PLAZOS}
    if _sirve(series.get(10), corte) or any(not _vacia(serie) for serie in series.values()):
        if not _sirve(series.get(10), corte):
            ultimo = _ultimo(series.get(10))
            if ultimo is not None:
                avisos.append(f"La curva del Banco de Inglaterra llega hasta {ultimo.isoformat()}.")
        return _curva(
            "Reino Unido", "Banco de Inglaterra, curva spot nominal de gilts", "fin de mes",
            series, columnas, corte,
        )
    serie_10 = _fred(FRED_REINO_10, desde, corte, cache_fred, descargador_fred, env, avisos)
    avisos.append("Reino Unido queda en el 10 años mensual de FRED. El 2, el 5 y el 30 salen en n/d.")
    return _curva(
        "Reino Unido", f"FRED {FRED_REINO_10}, bono de gobierno a largo plazo", "mensual",
        {2: pd.Series(dtype=float), 5: pd.Series(dtype=float), 10: serie_10, 30: pd.Series(dtype=float)},
        columnas, corte,
    )


def _curva(pais, fuente, frecuencia, series, columnas, corte) -> Curva:
    ancla = next(columna.ancla_inicio for columna in columnas if columna.clave == "ytd")
    puntos = []
    for plazo in PLAZOS:
        hoy = nivel_en_o_antes(series.get(plazo), corte)
        base = nivel_en_o_antes(series.get(plazo), ancla)
        nivel = None if hoy is None else hoy[1]
        cambio = None if hoy is None or base is None or hoy[0] <= base[0] else (hoy[1] - base[1]) * 100.0
        puntos.append(PuntoTasa(plazo, nivel, cambio))
    camino = _camino(series.get(10), corte)
    return Curva(pais, fuente, frecuencia, tuple(puntos), camino)


def _camino(serie: pd.Series | None, corte: date) -> tuple[tuple[str, float], ...]:
    limpia = limpiar(serie)
    if limpia.empty:
        return ()
    desde = pd.Timestamp(date(corte.year - 10, corte.month, 1))
    recorte = limpia[(limpia.index >= desde) & (limpia.index <= pd.Timestamp(corte))]
    if recorte.empty:
        recorte = limpia
    marcas = list(recorte.index)
    if len(marcas) > 180:
        paso = (len(marcas) - 1) / 179
        marcas = [marcas[int(round(i * paso))] for i in range(180)]
    return tuple((pd.Timestamp(marca).date().isoformat(), float(recorte.loc[marca])) for marca in marcas)


def _monedas(columnas, desde, corte, cache, fetcher, env, avisos):
    simbolos = tuple(simbolo for _codigo, _nombre, simbolo, _directa in MONEDAS)
    try:
        series, avisos_precio = descargar_precios(
            simbolos, desde, corte, cache=cache, fetcher=fetcher, env=env,
        )
    except Exception as exc:  # noqa: BLE001
        avisos.append(f"No se pudieron pedir las monedas: {enmascarar(exc, env)}.")
        series, avisos_precio = {}, []
    avisos.extend(avisos_precio)
    filas = []
    en_dolares: dict[str, pd.Series] = {}
    for codigo, nombre, simbolo, directa in MONEDAS:
        serie = limpiar(series.get(simbolo))
        if not serie.empty and not directa:
            serie = limpiar(1.0 / serie.replace(0, pd.NA))
        en_dolares[codigo] = serie
        cambios = []
        for columna in columnas:
            valor, _motivo = retorno_ventana(serie, columna.ancla_inicio, columna.ancla_fin)
            cambios.append((columna.clave, valor))
        filas.append(FilaMoneda(codigo, nombre, tuple(cambios)))
    return tuple(filas), en_dolares


def _etfs(columnas, periodo, retornos, series_fx, desde, corte, cache, fetcher, env, avisos):
    columna = next((item for item in columnas if item.clave == periodo), columnas[0])
    necesarios = []
    for ticker, _etiqueta, _moneda, _nota in ETFS:
        if _retorno_tablero(retornos, ticker, periodo) is None:
            necesarios.append(ticker)
    precios: dict[str, pd.Series] = {}
    if necesarios:
        try:
            precios, extra = descargar_precios(necesarios, desde, corte, cache=cache, fetcher=fetcher, env=env)
            avisos.extend(extra)
        except Exception as exc:  # noqa: BLE001
            avisos.append(f"No se pudieron pedir los ETFs internacionales: {enmascarar(exc, env)}.")
    filas = []
    for ticker, etiqueta, moneda, nota in ETFS:
        usd = _retorno_tablero(retornos, ticker, periodo)
        if usd is None:
            usd, _motivo = retorno_ventana(precios.get(ticker), columna.ancla_inicio, columna.ancla_fin)
        fx, _motivo_fx = retorno_ventana(series_fx.get(moneda), columna.ancla_inicio, columna.ancla_fin)
        local = None
        if usd is not None and fx is not None and fx != -1:
            local = retorno_local(usd, fx)
        filas.append(FilaEtf(ticker, etiqueta, moneda, nota, usd, fx, local))
    return tuple(filas)


def _matriz(monedas: tuple[FilaMoneda, ...], periodo: str) -> tuple[tuple[str, tuple[float | None, ...]], ...]:
    retornos = {"USD": 0.0}
    for fila in monedas:
        retornos[fila.codigo] = dict(fila.cambios).get(periodo)
    codigos = ("USD",) + tuple(fila.codigo for fila in monedas)
    filas = []
    for fila in codigos:
        celdas = []
        for columna in codigos:
            base = retornos[fila]
            contra = retornos[columna]
            if base is None or contra is None or contra == -1:
                celdas.append(None)
            else:
                celdas.append(cambio_cruzado(base, contra))
        filas.append((fila, tuple(celdas)))
    return tuple(filas)


def _canasta(monedas: tuple[FilaMoneda, ...]) -> tuple[tuple[str, float | None], ...]:
    if not monedas:
        return ()
    claves = [clave for clave, _valor in monedas[0].cambios]
    salida = []
    for clave in claves:
        valores = [dict(fila.cambios).get(clave) for fila in monedas]
        validos = [valor for valor in valores if valor is not None]
        salida.append((clave, None if not validos else sum(validos) / len(validos)))
    return tuple(salida)


def _periodo_principal(monedas, columnas) -> str:
    presentes = {columna.clave for columna in columnas}
    for clave in _PERIODOS:
        if clave not in presentes:
            continue
        if any(dict(fila.cambios).get(clave) is not None for fila in monedas):
            return clave
    return "ytd"


def _por_plazo(bajar, inicio, fin) -> tuple[dict[int, pd.Series], list[str]]:
    series: dict[int, pd.Series] = {}
    avisos = []
    for plazo in PLAZOS:
        try:
            series[plazo] = limpiar(bajar(plazo, inicio, fin))
        except Exception as exc:  # noqa: BLE001 - el plazo sale en n/d
            series[plazo] = pd.Series(dtype=float)
            avisos.append(f"Plazo {plazo} años: {_detalle(exc)}.")
    if avisos and all(_vacia(serie) for serie in series.values()):
        return series, [f"La fuente no devolvió los plazos ({avisos[0]})."]
    return series, avisos


def _fred(series_id, inicio, fin, cache_fred, descargador, env, avisos) -> pd.Series:
    serie, aviso = obtener_serie(
        series_id, inicio, fin, cache=cache_fred, descargador=descargador, env=env,
    )
    if aviso:
        avisos.append(aviso)
    return limpiar(serie)


def _retorno_tablero(retornos: Tablero | None, ticker: str, periodo: str) -> float | None:
    if retornos is None:
        return None
    for fila in retornos.filas:
        if fila.serie.ticker != ticker:
            continue
        celda = fila.celdas.get(periodo)
        if celda is not None and celda.valor is not None:
            return celda.valor
    return None


def _sirve(serie: pd.Series | None, corte: date) -> bool:
    ultimo = _ultimo(serie)
    return ultimo is not None and (corte - ultimo).days <= DIAS_FUENTE_VIEJA


def _ultimo(serie: pd.Series | None) -> date | None:
    limpia = limpiar(serie)
    if limpia.empty:
        return None
    return limpia.index[-1].date()


def _vacia(serie: pd.Series | None) -> bool:
    return limpiar(serie).empty


def _spot_de_xlsx(contenido: bytes) -> dict[int, pd.Series]:
    libro = zipfile.ZipFile(io.BytesIO(contenido))
    ruta = _hoja_spot(libro)
    if ruta is None:
        return {}
    textos = _textos(libro)
    raiz = ET.fromstring(libro.read(ruta))
    filas = []
    for fila in raiz.findall(".//m:sheetData/m:row", _NS):
        celdas = {}
        for celda in fila.findall("m:c", _NS):
            ref = celda.attrib.get("r", "")
            valor = celda.find("m:v", _NS)
            if valor is None or valor.text is None:
                continue
            if celda.attrib.get("t") == "s":
                celdas[_columna(ref)] = textos[int(valor.text)]
            else:
                celdas[_columna(ref)] = valor.text
        if celdas:
            filas.append(celdas)
    columnas = _columnas_plazos(filas)
    if not columnas:
        return {}
    puntos: dict[int, list[tuple[pd.Timestamp, float]]] = {plazo: [] for plazo in columnas}
    for celdas in filas:
        bruto = celdas.get(1)
        try:
            serial = float(bruto)
        except (TypeError, ValueError):
            continue
        if serial < 20000:
            continue
        fecha = pd.Timestamp(fecha_excel(serial))
        for plazo, columna in columnas.items():
            try:
                numero = float(celdas.get(columna, ""))
            except (TypeError, ValueError):
                continue
            puntos[plazo].append((fecha, numero))
    return {
        plazo: limpiar(pd.Series([valor for _fecha, valor in pares], index=[fecha for fecha, _valor in pares]))
        for plazo, pares in puntos.items()
        if pares
    }


def _hoja_spot(libro: zipfile.ZipFile) -> str | None:
    if "xl/workbook.xml" not in libro.namelist():
        return None
    libro_xml = ET.fromstring(libro.read("xl/workbook.xml"))
    relaciones = {}
    if "xl/_rels/workbook.xml.rels" in libro.namelist():
        rel = ET.fromstring(libro.read("xl/_rels/workbook.xml.rels"))
        for nodo in rel:
            relaciones[nodo.attrib.get("Id")] = _ruta_relacion(nodo.attrib.get("Target", ""))
    for hoja in libro_xml.findall("m:sheets/m:sheet", _NS):
        if hoja.attrib.get("name") == "4. spot curve":
            rid = hoja.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            return relaciones.get(rid)
    return None


def _ruta_relacion(target: str) -> str:
    limpio = target.lstrip("/")
    if limpio.startswith("xl/"):
        return limpio
    return "xl/" + limpio


def _textos(libro: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in libro.namelist():
        return []
    raiz = ET.fromstring(libro.read("xl/sharedStrings.xml"))
    return [
        "".join(nodo.text or "" for nodo in item.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
        for item in raiz.findall("m:si", _NS)
    ]


def _columnas_plazos(filas: list[dict[int, str]]) -> dict[int, int]:
    for celdas in filas:
        if str(celdas.get(1, "")).strip().lower().startswith("years"):
            columnas = {}
            for columna, bruto in celdas.items():
                if columna == 1:
                    continue
                try:
                    anio = float(bruto)
                except (TypeError, ValueError):
                    continue
                for plazo in PLAZOS:
                    if abs(anio - plazo) < 0.01:
                        columnas[plazo] = columna
            return columnas
    return {}


def _columna(ref: str) -> int:
    numero = 0
    for caracter in ref:
        if not caracter.isalpha():
            break
        numero = numero * 26 + ord(caracter.upper()) - 64
    return numero


def _detalle(exc: BaseException, env: Mapping[str, str] | None = None) -> str:
    texto = enmascarar(exc, env)
    bajo = texto.lower()
    if "timed out" in bajo or "timeout" in bajo:
        return "la fuente no respondió a tiempo"
    if "503" in texto:
        return "503, servicio no disponible"
    for marca in (" for url:", " url:"):
        if marca in texto:
            texto = texto.split(marca, 1)[0]
    return texto.replace("https://", "").replace("http://", "")[:160]


def _unicos(avisos: list[str]) -> list[str]:
    vistos: list[str] = []
    for aviso in avisos:
        if aviso and aviso not in vistos:
            vistos.append(aviso)
    return vistos
