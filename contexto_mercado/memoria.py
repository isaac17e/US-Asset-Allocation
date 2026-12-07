"""Historial entre corridas, leído de los JSON y del HTML que el pipeline ya guarda.

No recalcula el optimizador ni el crédito. Los pesos, el retorno esperado, la
volatilidad y el Sharpe salen de ``portfolio_*.json``. Los emisores salen de
``corp_fr_*.json``. Las tasas mínimas no están en ese JSON: se leen del mapa
de calor del último ``reporte_portafolio_renta_fija.html`` y, si coinciden con
una corrida cuyo JSON ya está en disco, se copian aquí. Una corrida vieja cuyo
HTML se sobrescribió y que esta carpeta no alcanzó a guardar queda con mínimos
en n/d.

La carpeta es ``USAA_MEMORIA_DIR`` (por defecto ``/workspace/pipeline/memoria``).
El pipeline escribe su JSON después de armar el informe, así que la corrida que
se está generando entra en el historial al volver a correr este bloque.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Mapping, Optional

import pandas as pd

import pipeline_io
from contexto_mercado.periodos import hoy_nueva_york
from contexto_mercado.precios import descargar_precios, enmascarar
from price_cache import Fetcher, PriceCache

log = logging.getLogger("Contexto")

DIR_MEMORIA = "USAA_MEMORIA_DIR"
DIR_POR_DEFECTO = "/workspace/pipeline/memoria"
DIR_PORTAFOLIO = "PORTFOLIO_OUT_DIR"
DIR_UNIVERSO = "UNIVERSE_OUT_DIR"
HTML_CREDITO = "USAA_CREDITO_HTML"
HTML_POR_DEFECTO = "reporte_portafolio_renta_fija.html"
BENCHMARK_ACCIONES = "SPY"
BENCHMARK_BONOS = "AGG"
PESO_ACCIONES = 0.6
PESO_BONOS = 0.4
_METRICAS = ("expected_return", "volatility", "sharpe")
_TENOR = re.compile(r"^(\d+(?:\.\d+)?)Y$")
_TOPE_AVISOS = 12
_TOPE_CAMBIOS = 8
_VENTANA_HEATMAP = 8000


@dataclass(frozen=True)
class CorridaEtf:
    run_ts: str
    fecha: date
    perfil: str
    perfil_inversion: str | None
    pesos: tuple[tuple[str, float], ...]
    metricas: tuple[tuple[str, float | None], ...]


@dataclass(frozen=True)
class CorridaCredito:
    run_ts: str
    fecha: date
    emisores: tuple[tuple[str, str], ...]
    minimos: tuple[tuple[str, tuple[tuple[str, float], ...]], ...] | None


@dataclass(frozen=True)
class CambioEtf:
    perfil: str
    perfil_inversion: str | None
    anterior: date
    actual: date
    entran: tuple[str, ...]
    salen: tuple[str, ...]
    cambios: tuple[tuple[str, float, float, float], ...]
    metricas: tuple[tuple[str, float | None, float | None, float | None], ...]


@dataclass(frozen=True)
class CambioCredito:
    anterior: date
    actual: date
    entran: tuple[str, ...]
    salen: tuple[str, ...]
    minimos: tuple[tuple[str, str, float | None, float | None, float | None], ...]


@dataclass(frozen=True)
class FilaSimulacion:
    perfil: str
    fecha: date
    buy_hold: float | None
    rebalanceo: float | None
    spy: float | None
    mezcla_buy_hold: float | None
    mezcla_rebalanceo: float | None
    camino: tuple[tuple[str, float | None, float | None, float | None], ...]


@dataclass(frozen=True)
class TableroMemoria:
    corte: date
    generado: str
    carpeta: str
    etf: tuple[CorridaEtf, ...]
    credito: tuple[CorridaCredito, ...]
    cambios_etf: tuple[CambioEtf, ...]
    cambio_credito: CambioCredito | None
    simulaciones: tuple[FilaSimulacion, ...]
    avisos: tuple[str, ...]


def extraer_minimos_html(html: str) -> dict[str, dict[str, float]] | None:
    """Lee el mapa de calor de yields. El ``z`` del reporte está en porcentaje.

    Devuelve ticker → tenor (``"3"``, ``"5"``, ``"10"``) → yield en fracción.
    ``None`` si no hay un heatmap con plazos ``3Y``/``5Y``/``10Y``.
    """
    candidatos: list[dict[str, dict[str, float]]] = []
    inicio = 0
    while True:
        posiciones = [html.find(marca, inicio) for marca in ('"type":"heatmap"', '"type": "heatmap"')]
        validas = [pos for pos in posiciones if pos >= 0]
        if not validas:
            break
        pos = min(validas)
        inicio = pos + 1
        leido = _heatmap_en(html[max(0, pos - _VENTANA_HEATMAP):pos])
        if leido:
            candidatos.append(leido)
    if not candidatos:
        return None
    return candidatos[-1]


def retorno_compra_y_mantiene(precios: pd.DataFrame, pesos: Mapping[str, float]) -> float | None:
    """Retorno total de la primera fila a la última, con los pesos tal cual."""
    cuadro = _normalizar_precios(precios)
    if len(cuadro) < 2 or not pesos:
        return None
    return _crecimiento(cuadro.iloc[0], cuadro.iloc[-1], pesos)


def retorno_rebalanceo_mensual(precios: pd.DataFrame, pesos: Mapping[str, float]) -> float | None:
    """Vuelve a los pesos el primer día de cada mes presente y compone los tramos."""
    cuadro = _normalizar_precios(precios)
    if len(cuadro) < 2 or not pesos:
        return None
    marcas: list[pd.Timestamp] = []
    vistos: set[tuple[int, int]] = set()
    for marca in cuadro.index:
        clave = (int(marca.year), int(marca.month))
        if clave not in vistos:
            vistos.add(clave)
            marcas.append(marca)
    if marcas[-1] != cuadro.index[-1]:
        marcas.append(cuadro.index[-1])
    if len(marcas) < 2:
        return None
    valor = 1.0
    for salida, llegada in zip(marcas, marcas[1:]):
        tramo = _crecimiento(cuadro.loc[salida], cuadro.loc[llegada], pesos)
        if tramo is None:
            return None
        valor *= 1.0 + tramo
    if not math.isfinite(valor):
        return None
    return valor - 1.0


def construir_memoria(
    hasta: date | None = None,
    *,
    cache: PriceCache | None = None,
    fetcher: Optional[Fetcher] = None,
    generado: str | None = None,
    env: Mapping[str, str] | None = None,
) -> TableroMemoria:
    """Arma el bloque. Sin historial no falla: el informe dice que no hay corrida anterior."""
    corte = hoy_nueva_york() if hasta is None else hasta
    origen = os.environ if env is None else env
    carpeta = Path(str(origen.get(DIR_MEMORIA) or DIR_POR_DEFECTO))
    avisos: list[str] = []
    guardadas = _leer_carpeta(carpeta, avisos)
    nuevas = _leer_fuentes(origen, avisos)
    corridas = _fusionar(guardadas, nuevas)
    _aplicar_minimos(corridas, origen, avisos)
    _guardar(carpeta, corridas, avisos)
    etf = tuple(sorted((_corrida_etf(item) for item in corridas if item["tipo"] == "etf"), key=_orden))
    credito = tuple(sorted((_corrida_credito(item) for item in corridas if item["tipo"] == "credito"), key=_orden))
    if generado is None:
        generado = pipeline_io.iso_bogota()
    cambios = _cambios_etf(etf)
    cambio_credito = _cambio_credito(credito)
    simulaciones = _simular(etf, corte, cache, fetcher, env, avisos) if _hay_anterior(etf) else ()
    log.info(
        "Memoria: %d %s de ETFs y %d %s de crédito en %s.",
        len(etf), "corrida" if len(etf) == 1 else "corridas",
        len(credito), "corrida" if len(credito) == 1 else "corridas",
        carpeta,
    )
    return TableroMemoria(
        corte, generado, str(carpeta), etf, credito, cambios, cambio_credito, simulaciones,
        _recortar(_unicos(avisos)),
    )


def _heatmap_en(ventana: str) -> dict[str, dict[str, float]] | None:
    equis = _array_de(ventana, "x")
    yes = _array_de(ventana, "y")
    zeta = _array_de(ventana, "z")
    if not isinstance(equis, list) or not isinstance(yes, list) or not isinstance(zeta, list):
        return None
    if not equis or not all(isinstance(item, str) for item in equis):
        return None
    plazos = []
    for etiqueta in yes:
        if not isinstance(etiqueta, str):
            return None
        coincidencia = _TENOR.fullmatch(etiqueta.strip())
        if coincidencia is None:
            return None
        plazos.append(coincidencia.group(1))
    if not any(plazo in {"3", "5", "10"} for plazo in plazos):
        return None
    if len(zeta) != len(plazos) or any(not isinstance(fila, list) or len(fila) != len(equis) for fila in zeta):
        return None
    resultado: dict[str, dict[str, float]] = {}
    for columna, ticker in enumerate(equis):
        nombre = ticker.strip()
        if not nombre or nombre in resultado:
            continue
        celdas: dict[str, float] = {}
        for fila, plazo in enumerate(plazos):
            numero = _numero(zeta[fila][columna])
            if numero is None:
                continue
            celdas[plazo] = round(numero / 100.0, 8)
        if celdas:
            resultado[nombre] = celdas
    return resultado or None


def _array_de(ventana: str, clave: str):
    for token in (f'"{clave}":', f'"{clave}": '):
        pos = ventana.rfind(token)
        if pos < 0:
            continue
        i = pos + len(token)
        while i < len(ventana) and ventana[i] in " \n\r\t":
            i += 1
        if i >= len(ventana) or ventana[i] != "[":
            continue
        fin = _cerrar(ventana, i)
        if fin is None:
            continue
        try:
            return json.loads(ventana[i:fin])
        except json.JSONDecodeError:
            continue
    return None


def _cerrar(texto: str, inicio: int) -> int | None:
    profundidad = 0
    en_cadena = False
    escape = False
    for i in range(inicio, len(texto)):
        caracter = texto[i]
        if en_cadena:
            if escape:
                escape = False
            elif caracter == "\\":
                escape = True
            elif caracter == '"':
                en_cadena = False
            continue
        if caracter == '"':
            en_cadena = True
        elif caracter == "[":
            profundidad += 1
        elif caracter == "]":
            profundidad -= 1
            if profundidad == 0:
                return i + 1
    return None


def _leer_carpeta(carpeta: Path, avisos: list[str]) -> list[dict]:
    if not carpeta.is_dir():
        return []
    corridas = []
    for path in sorted(carpeta.glob("*.json")):
        registro = _leer_archivo(path, avisos)
        if registro is None or registro.get("tipo") not in {"etf", "credito"} or not registro.get("run_ts"):
            continue
        registro["_path"] = path
        corridas.append(registro)
    return corridas


def _leer_fuentes(env: Mapping[str, str], avisos: list[str]) -> list[dict]:
    portafolio = Path(str(env.get(DIR_PORTAFOLIO) or "/workspace/pipeline/portfolio"))
    universo = Path(str(env.get(DIR_UNIVERSO) or "/workspace/pipeline/universe"))
    corridas: list[dict] = []
    vistas: set[tuple[str, str]] = set()
    for path in _jsons(portafolio, "portfolio_*.json"):
        registro = _etf_de_archivo(path, avisos)
        if registro is None or ("etf", registro["run_ts"]) in vistas:
            continue
        vistas.add(("etf", registro["run_ts"]))
        corridas.append(registro)
    for path in _jsons(universo, "corp_fr_*.json"):
        registro = _credito_de_archivo(path, avisos)
        if registro is None or ("credito", registro["run_ts"]) in vistas:
            continue
        vistas.add(("credito", registro["run_ts"]))
        corridas.append(registro)
    return corridas


def _jsons(carpeta: Path, patron: str) -> list[Path]:
    if not carpeta.is_dir():
        return []
    return sorted(carpeta.glob(patron), key=lambda path: (path.name.endswith("_latest.json") or path.name.endswith("latest.json"), path.name))


def _leer_archivo(path: Path, avisos: list[str]) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        avisos.append(f"No se pudo leer {path.name}: {enmascarar(exc)}.")
        return None
    if not isinstance(data, dict):
        avisos.append(f"{path.name} no es un objeto JSON.")
        return None
    return data


def _etf_de_archivo(path: Path, avisos: list[str]) -> dict | None:
    data = _leer_archivo(path, avisos)
    if data is None:
        return None
    fecha = _fecha_de(data.get("run_ts"))
    pesos = _pesos(data.get("weights"))
    if fecha is None or not pesos:
        avisos.append(f"{path.name} no tiene fecha o pesos; no entra en la memoria.")
        return None
    perfil = str(data.get("risk_profile") or data.get("investment_profile") or "sin perfil").strip() or "sin perfil"
    inversion = data.get("investment_profile")
    return {
        "schema_version": 1,
        "tipo": "etf",
        "run_ts": str(data["run_ts"]),
        "fecha": fecha.isoformat(),
        "perfil": perfil,
        "perfil_inversion": str(inversion).strip() if inversion else None,
        "pesos": pesos,
        "metricas": {clave: _numero(data.get("metrics", {}).get(clave)) if isinstance(data.get("metrics"), dict) else None for clave in _METRICAS},
        "_mtime": path.stat().st_mtime,
    }


def _credito_de_archivo(path: Path, avisos: list[str]) -> dict | None:
    data = _leer_archivo(path, avisos)
    if data is None:
        return None
    fecha = _fecha_de(data.get("run_ts"))
    tickers = data.get("tickers")
    if fecha is None or not isinstance(tickers, list) or not tickers:
        avisos.append(f"{path.name} no tiene fecha o emisores; no entra en la memoria.")
        return None
    nombres = {}
    for fila in data.get("details") or []:
        if isinstance(fila, dict) and fila.get("ticker"):
            nombres[str(fila["ticker"]).strip()] = str(fila.get("name") or "").strip()
    emisores = []
    for ticker in tickers:
        nombre = str(ticker).strip()
        if nombre and nombre not in emisores:
            emisores.append(nombre)
    if not emisores:
        avisos.append(f"{path.name} no tiene emisores; no entra en la memoria.")
        return None
    return {
        "schema_version": 1,
        "tipo": "credito",
        "run_ts": str(data["run_ts"]),
        "fecha": fecha.isoformat(),
        "emisores": emisores,
        "nombres": {ticker: nombres.get(ticker, "") for ticker in emisores},
        "minimos": None,
        "_mtime": path.stat().st_mtime,
    }


def _pesos(valor) -> dict[str, float]:
    if not isinstance(valor, dict):
        return {}
    pesos = {}
    for ticker, peso in valor.items():
        numero = _numero(peso)
        if numero is None or numero <= 0:
            continue
        nombre = str(ticker).strip()
        if nombre:
            pesos[nombre] = numero
    return pesos


def _fusionar(guardadas: list[dict], nuevas: list[dict]) -> list[dict]:
    por_clave = {(item["tipo"], item["run_ts"]): item for item in guardadas}
    for nuevo in nuevas:
        clave = (nuevo["tipo"], nuevo["run_ts"])
        if clave not in por_clave:
            por_clave[clave] = nuevo
            continue
        por_clave[clave]["_mtime"] = nuevo.get("_mtime")
    return list(por_clave.values())


def _aplicar_minimos(corridas: list[dict], env: Mapping[str, str], avisos: list[str]) -> None:
    creditos = [item for item in corridas if item["tipo"] == "credito"]
    if not creditos or all(item.get("minimos") for item in creditos):
        return
    ruta = Path(str(env.get(HTML_CREDITO) or HTML_POR_DEFECTO))
    if not ruta.is_file():
        avisos.append(f"No está el HTML del crédito ({ruta}); los mínimos salen n/d.")
        return
    try:
        texto = ruta.read_text(encoding="utf-8", errors="replace")
        html_mtime = ruta.stat().st_mtime
    except OSError as exc:
        avisos.append(f"No se pudo leer el HTML del crédito: {enmascarar(exc)}.")
        return
    minimos = extraer_minimos_html(texto)
    if not minimos:
        avisos.append("No se pudieron leer los mínimos del HTML del crédito; salen n/d.")
        return
    simbolos = set(minimos)
    orden = sorted(creditos, key=lambda item: (item["fecha"], item["run_ts"]))
    for corrida in reversed(orden):
        if set(corrida["emisores"]) != simbolos:
            continue
        mtime = corrida.get("_mtime")
        if mtime is None or mtime < html_mtime:
            continue
        if not corrida.get("minimos"):
            corrida["minimos"] = minimos
        return
    if any(not item.get("minimos") for item in creditos):
        avisos.append(
            "El HTML del crédito no coincide con un JSON ya escrito (o es más nuevo que ese JSON); "
            "los mínimos que faltan salen n/d."
        )


def _guardar(carpeta: Path, corridas: list[dict], avisos: list[str]) -> None:
    if not corridas:
        return
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        avisos.append(f"No se pudo crear la carpeta de memoria ({carpeta}): {enmascarar(exc)}.")
        return
    for registro in corridas:
        destino = registro.get("_path") or (carpeta / _nombre(registro))
        limpio = _persistible(registro)
        previo = None
        if Path(destino).is_file():
            previo = _leer_archivo(Path(destino), avisos)
        if isinstance(previo, dict) and previo.get("run_ts") == limpio["run_ts"]:
            if previo.get("minimos") or not limpio.get("minimos"):
                continue
            previo["minimos"] = limpio["minimos"]
            limpio = previo
        try:
            _escribir(Path(destino), limpio)
            registro["_path"] = Path(destino)
        except OSError as exc:
            avisos.append(f"No se pudo guardar {Path(destino).name}: {enmascarar(exc)}.")


def _persistible(registro: dict) -> dict:
    if registro["tipo"] == "etf":
        return {
            "schema_version": 1,
            "tipo": "etf",
            "run_ts": registro["run_ts"],
            "fecha": registro["fecha"],
            "perfil": registro["perfil"],
            "perfil_inversion": registro.get("perfil_inversion"),
            "pesos": {ticker: registro["pesos"][ticker] for ticker in sorted(registro["pesos"])},
            "metricas": {clave: registro["metricas"].get(clave) for clave in _METRICAS},
        }
    minimos = registro.get("minimos")
    if isinstance(minimos, dict):
        minimos = {
            ticker: {plazo: minimos[ticker][plazo] for plazo in sorted(minimos[ticker], key=_clave_plazo)}
            for ticker in sorted(minimos)
        }
    return {
        "schema_version": 1,
        "tipo": "credito",
        "run_ts": registro["run_ts"],
        "fecha": registro["fecha"],
        "emisores": list(registro["emisores"]),
        "nombres": {ticker: registro.get("nombres", {}).get(ticker, "") for ticker in registro["emisores"]},
        "minimos": minimos,
    }


def _escribir(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporal = path.with_suffix(".json.tmp")
    temporal.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporal, path)


def _nombre(registro: dict) -> str:
    sello = re.sub(r"[^0-9A-Za-z._-]+", "-", str(registro["run_ts"])).strip("-")
    if registro["tipo"] == "etf":
        perfil = re.sub(r"[^0-9A-Za-z._-]+", "-", str(registro["perfil"])).strip("-") or "sin-perfil"
        return f"etf-{perfil}-{sello}.json"
    return f"credito-{sello}.json"


def _corrida_etf(item: dict) -> CorridaEtf:
    pesos = tuple(sorted(item["pesos"].items(), key=lambda par: (-par[1], par[0])))
    crudas = item.get("metricas") if isinstance(item.get("metricas"), dict) else {}
    metricas = tuple((clave, _numero(crudas.get(clave))) for clave in _METRICAS)
    return CorridaEtf(
        item["run_ts"], date.fromisoformat(item["fecha"]), item["perfil"], item.get("perfil_inversion"), pesos, metricas,
    )


def _corrida_credito(item: dict) -> CorridaCredito:
    nombres = item.get("nombres") or {}
    emisores = tuple((ticker, str(nombres.get(ticker) or "")) for ticker in item["emisores"])
    minimos = item.get("minimos")
    convertido = None
    if isinstance(minimos, dict):
        convertido = tuple(
            (ticker, tuple(sorted(minimos[ticker].items(), key=lambda par: _clave_plazo(par[0]))))
            for ticker in sorted(minimos)
        )
    return CorridaCredito(item["run_ts"], date.fromisoformat(item["fecha"]), emisores, convertido)


def _cambios_etf(corridas: tuple[CorridaEtf, ...]) -> tuple[CambioEtf, ...]:
    cambios = []
    for perfil in _perfiles(corridas):
        grupo = [corrida for corrida in corridas if corrida.perfil == perfil]
        if len(grupo) < 2:
            continue
        anterior, actual = grupo[-2], grupo[-1]
        antes = dict(anterior.pesos)
        ahora = dict(actual.pesos)
        entran = tuple(ticker for ticker, _peso in actual.pesos if ticker not in antes)
        salen = tuple(ticker for ticker, _peso in anterior.pesos if ticker not in ahora)
        filas = []
        for ticker in sorted(set(antes) | set(ahora)):
            delta = ahora.get(ticker, 0.0) - antes.get(ticker, 0.0)
            if abs(delta) <= 1e-12:
                continue
            filas.append((ticker, antes.get(ticker, 0.0), ahora.get(ticker, 0.0), delta))
        filas.sort(key=lambda fila: (-abs(fila[3]), fila[0]))
        metricas = []
        antes_m = dict(anterior.metricas)
        ahora_m = dict(actual.metricas)
        for clave in _METRICAS:
            viejo, nuevo = antes_m.get(clave), ahora_m.get(clave)
            delta = None if viejo is None or nuevo is None else nuevo - viejo
            metricas.append((clave, viejo, nuevo, delta))
        cambios.append(CambioEtf(
            perfil, actual.perfil_inversion, anterior.fecha, actual.fecha, entran, salen,
            tuple(filas[:_TOPE_CAMBIOS]), tuple(metricas),
        ))
    return tuple(cambios)


def _cambio_credito(corridas: tuple[CorridaCredito, ...]) -> CambioCredito | None:
    if len(corridas) < 2:
        return None
    anterior, actual = corridas[-2], corridas[-1]
    antes = [ticker for ticker, _nombre in anterior.emisores]
    ahora = [ticker for ticker, _nombre in actual.emisores]
    entran = tuple(ticker for ticker in ahora if ticker not in set(antes))
    salen = tuple(ticker for ticker in antes if ticker not in set(ahora))
    viejos = _mapa_minimos(anterior.minimos)
    nuevos = _mapa_minimos(actual.minimos)
    filas = []
    for ticker in list(dict.fromkeys([*antes, *ahora])):
        plazos = sorted(set(viejos.get(ticker, {})) | set(nuevos.get(ticker, {})), key=_clave_plazo)
        if not plazos and ticker in set(antes) & set(ahora):
            filas.append((ticker, "—", None, None, None))
            continue
        for plazo in plazos:
            viejo = viejos.get(ticker, {}).get(plazo)
            nuevo = nuevos.get(ticker, {}).get(plazo)
            delta = None if viejo is None or nuevo is None else nuevo - viejo
            filas.append((ticker, plazo, viejo, nuevo, delta))
    return CambioCredito(anterior.fecha, actual.fecha, entran, salen, tuple(filas))


def _mapa_minimos(minimos) -> dict[str, dict[str, float]]:
    if not minimos:
        return {}
    return {ticker: dict(plazos) for ticker, plazos in minimos}


def _hay_anterior(corridas: tuple[CorridaEtf, ...]) -> bool:
    return any(len([corrida for corrida in corridas if corrida.perfil == perfil]) >= 2 for perfil in _perfiles(corridas))


def _simular(corridas, corte, cache, fetcher, env, avisos: list[str]) -> tuple[FilaSimulacion, ...]:
    pasadas = []
    for perfil in _perfiles(corridas):
        grupo = [corrida for corrida in corridas if corrida.perfil == perfil]
        if len(grupo) < 2:
            continue
        pasadas.extend(grupo[:-1])
    if not pasadas:
        return ()
    tickers = [BENCHMARK_ACCIONES, BENCHMARK_BONOS]
    for corrida in pasadas:
        for ticker, _peso in corrida.pesos:
            if ticker not in tickers:
                tickers.append(ticker)
    try:
        series, avisos_precio = descargar_precios(
            tickers, min(corrida.fecha for corrida in pasadas), corte,
            cache=cache, fetcher=fetcher, env=env,
        )
    except Exception as exc:  # noqa: BLE001 - el bloque sigue con n/d
        avisos.append(f"No se pudieron pedir los precios: {enmascarar(exc, env)}.")
        series, avisos_precio = {}, []
    avisos.extend(avisos_precio)
    limpias = {ticker: _limpiar_serie(serie) for ticker, serie in series.items()}
    filas = []
    for corrida in sorted(pasadas, key=_orden, reverse=True):
        inmediata = corrida == [item for item in corridas if item.perfil == corrida.perfil][-2]
        filas.append(_fila_simulacion(corrida, corte, limpias, inmediata, avisos))
    return tuple(filas)


def _fila_simulacion(corrida: CorridaEtf, corte: date, series, inmediata: bool, avisos: list[str]) -> FilaSimulacion:
    vacia = FilaSimulacion(corrida.perfil, corrida.fecha, None, None, None, None, None, ())
    if corrida.fecha >= corte:
        avisos.append(f"{corrida.perfil} ({corrida.fecha.isoformat()}): la corrida no es anterior al corte.")
        return vacia
    pesos = _pesos_con_precio(dict(corrida.pesos), series, f"{corrida.perfil} {corrida.fecha.isoformat()}", avisos)
    if not pesos:
        return vacia
    cuadro = _alinear(series, list(pesos), corrida.fecha, corte)
    if cuadro is None:
        avisos.append(f"{corrida.perfil} ({corrida.fecha.isoformat()}): no hay dos precios entre esa fecha y el corte.")
        return vacia
    spy = _columna(series.get(BENCHMARK_ACCIONES), cuadro.index)
    bonos = _columna(series.get(BENCHMARK_BONOS), cuadro.index)
    mezcla = None
    if spy is not None and bonos is not None:
        mezcla = pd.DataFrame({BENCHMARK_ACCIONES: spy, BENCHMARK_BONOS: bonos})
    pesos_mezcla = {BENCHMARK_ACCIONES: PESO_ACCIONES, BENCHMARK_BONOS: PESO_BONOS}
    camino = _camino(cuadro, pesos, spy, mezcla) if inmediata else ()
    return FilaSimulacion(
        corrida.perfil,
        corrida.fecha,
        retorno_compra_y_mantiene(cuadro, pesos),
        retorno_rebalanceo_mensual(cuadro, pesos),
        retorno_compra_y_mantiene(spy.to_frame(BENCHMARK_ACCIONES), {BENCHMARK_ACCIONES: 1.0}) if spy is not None else None,
        retorno_compra_y_mantiene(mezcla, pesos_mezcla) if mezcla is not None else None,
        retorno_rebalanceo_mensual(mezcla, pesos_mezcla) if mezcla is not None else None,
        camino,
    )


def _pesos_con_precio(pesos: dict[str, float], series, contexto: str, avisos: list[str]) -> dict[str, float]:
    presentes = {}
    faltan = []
    for ticker, peso in pesos.items():
        serie = series.get(ticker)
        if serie is None or len(serie) == 0:
            faltan.append(ticker)
        else:
            presentes[ticker] = peso
    if not faltan:
        return presentes
    if presentes:
        total = sum(presentes.values())
        presentes = {ticker: peso / total for ticker, peso in presentes.items()}
        avisos.append(f"{contexto}: sin precio de {', '.join(faltan)}; su peso se repartió entre los que sí tienen.")
        return presentes
    avisos.append(f"{contexto}: sin precio de {', '.join(faltan)}; la simulación sale n/d.")
    return {}


def _alinear(series, tickers: list[str], inicio: date, fin: date) -> pd.DataFrame | None:
    partes = []
    for ticker in tickers:
        serie = series.get(ticker)
        if serie is None or len(serie) == 0:
            return None
        partes.append(serie.rename(ticker))
    cuadro = pd.concat(partes, axis=1, join="inner").sort_index()
    cuadro = cuadro[(cuadro.index >= pd.Timestamp(inicio)) & (cuadro.index <= pd.Timestamp(fin))]
    cuadro = cuadro.dropna(how="any")
    cuadro = cuadro[(cuadro > 0).all(axis=1)]
    if len(cuadro) < 2:
        return None
    return cuadro


def _columna(serie: pd.Series | None, indice: pd.Index) -> pd.Series | None:
    if serie is None or len(serie) == 0:
        return None
    alineada = serie.reindex(indice)
    if alineada.isna().any() or (alineada <= 0).any():
        return None
    return alineada


def _camino(cuadro, pesos, spy, mezcla) -> tuple[tuple[str, float | None, float | None, float | None], ...]:
    base = cuadro.iloc[0]
    portafolio = sum(float(pesos[ticker]) * (cuadro[ticker] / float(base[ticker])) for ticker in pesos) * 100.0
    spy_indice = (spy / float(spy.iloc[0]) * 100.0) if spy is not None else None
    mezcla_indice = None
    if mezcla is not None:
        origen = mezcla.iloc[0]
        mezcla_indice = (
            PESO_ACCIONES * (mezcla[BENCHMARK_ACCIONES] / float(origen[BENCHMARK_ACCIONES]))
            + PESO_BONOS * (mezcla[BENCHMARK_BONOS] / float(origen[BENCHMARK_BONOS]))
        ) * 100.0
    puntos = []
    for marca in _muestra(list(cuadro.index)):
        puntos.append((
            pd.Timestamp(marca).date().isoformat(),
            _finito(portafolio.loc[marca]),
            _finito(None if spy_indice is None else spy_indice.loc[marca]),
            _finito(None if mezcla_indice is None else mezcla_indice.loc[marca]),
        ))
    return tuple(puntos)


def _muestra(marcas: list, tope: int = 240) -> list:
    if len(marcas) <= tope:
        return marcas
    paso = (len(marcas) - 1) / (tope - 1)
    indices = sorted({0, len(marcas) - 1, *(int(round(i * paso)) for i in range(tope))})
    return [marcas[i] for i in indices]


def _crecimiento(salida: pd.Series, llegada: pd.Series, pesos: Mapping[str, float]) -> float | None:
    """Retorno del tramo. ``None`` si falta un precio o no es positivo."""
    total = 0.0
    for ticker, peso in pesos.items():
        base = _numero(salida[ticker])
        ultimo = _numero(llegada[ticker])
        if base is None or ultimo is None or base <= 0 or ultimo <= 0:
            return None
        total += float(peso) * (ultimo / base)
    if not math.isfinite(total):
        return None
    return total - 1.0


def _normalizar_precios(precios: pd.DataFrame) -> pd.DataFrame:
    cuadro = precios.copy()
    cuadro.index = _sin_zona(cuadro.index)
    return cuadro[~cuadro.index.duplicated(keep="last")].sort_index()


def _limpiar_serie(serie: pd.Series | None) -> pd.Series:
    if serie is None or len(serie) == 0:
        return pd.Series(dtype=float)
    limpia = pd.to_numeric(serie, errors="coerce").dropna()
    limpia.index = _sin_zona(limpia.index)
    return limpia[~limpia.index.duplicated(keep="last")].sort_index()


def _sin_zona(valores) -> pd.DatetimeIndex:
    indice = pd.DatetimeIndex(pd.to_datetime(valores))
    if indice.tz is not None:
        indice = indice.tz_localize(None)
    return indice


def _fecha_de(valor) -> date | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        momento = datetime.fromisoformat(valor.strip())
    except ValueError:
        return None
    if isinstance(momento, datetime):
        return momento.date()
    return momento


def _numero(valor) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def _finito(valor) -> float | None:
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def _orden(corrida) -> tuple:
    return (corrida.fecha, corrida.run_ts)


def _perfiles(corridas: tuple[CorridaEtf, ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(corrida.perfil for corrida in corridas))


def _clave_plazo(plazo: str) -> float:
    try:
        return float(plazo)
    except ValueError:
        return 0.0


def _unicos(avisos: list[str]) -> list[str]:
    vistos: list[str] = []
    for aviso in avisos:
        if aviso not in vistos:
            vistos.append(aviso)
    return vistos


def _recortar(avisos: list[str]) -> tuple[str, ...]:
    if len(avisos) <= _TOPE_AVISOS:
        return tuple(avisos)
    extra = len(avisos) - _TOPE_AVISOS
    return tuple([*avisos[:_TOPE_AVISOS], f"Y {extra} avisos más."])
