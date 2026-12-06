"""Series de FRED para los márgenes de crédito.

La vía sin clave es el CSV público ``fredgraph.csv?id=...``. Si ``FRED_API_KEY``
está definida se usa la API de observaciones, y cualquier error se registra con
la clave tapada. Si la API falla, se intenta el CSV.

El caché en disco sigue el mismo patrón que los precios: un CSV por serie,
``USAA_FRED_CACHE_DIR`` lo mueve y ``USAA_FRED_CACHE=off`` lo apaga.
"""

from __future__ import annotations

import io
import logging
import os
import re
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Mapping, Optional

import pandas as pd
import requests

from contexto_mercado.precios import enmascarar

log = logging.getLogger("Contexto")

CSV_PUBLICO = "https://fred.stlouisfed.org/graph/fredgraph.csv"
API_OBSERVACIONES = "https://api.stlouisfed.org/fred/series/observations"
CACHE_DIR_DEFECTO = "/workspace/pipeline/state/fred"
CACHE_DIR_ENV = "USAA_FRED_CACHE_DIR"
CACHE_SWITCH_ENV = "USAA_FRED_CACHE"
_APAGADO = {"off", "0", "false", "no"}
_ID = re.compile(r"^[A-Z0-9]+$")
DIAS_CACHE_FRESCO = 5
USER_AGENT = "US-Asset-Allocation/contexto"

Descargador = Callable[[str, date, date], pd.Series]


def cache_dir_from_env(env: Mapping[str, str] | None = None) -> Optional[Path]:
    """Directorio del caché FRED, o ``None`` si está apagado."""
    origen = os.environ if env is None else env
    if str(origen.get(CACHE_SWITCH_ENV, "")).strip().lower() in _APAGADO:
        return None
    return Path(str(origen.get(CACHE_DIR_ENV) or CACHE_DIR_DEFECTO)).expanduser()


def url_csv(series_id: str, inicio: date, fin: date) -> str:
    """URL del CSV público. El id tiene que ser letras y números: no lleva clave."""
    _validar_id(series_id)
    return f"{CSV_PUBLICO}?id={series_id}&cosd={inicio.isoformat()}&coed={fin.isoformat()}"


def parsear_csv(texto: str, series_id: str) -> pd.Series:
    """Lee el CSV de FRED. Un punto (dato faltante) queda fuera de la serie."""
    frame = pd.read_csv(io.StringIO(texto))
    if frame.empty or frame.shape[1] < 2:
        return pd.Series(dtype=float, name=series_id)
    fecha = frame.columns[0]
    valor = series_id if series_id in frame.columns else frame.columns[1]
    indice = pd.to_datetime(frame[fecha], errors="coerce")
    numeros = pd.to_numeric(frame[valor].replace(".", pd.NA), errors="coerce")
    serie = pd.Series(numeros.to_numpy(), index=indice, name=series_id)
    return limpiar(serie)


def limpiar(serie: pd.Series | None) -> pd.Series:
    """Índice de fechas naive, ordenado, sin duplicados ni valores no finitos."""
    if serie is None or len(serie) == 0:
        return pd.Series(dtype=float)
    indice = pd.DatetimeIndex(pd.to_datetime(serie.index, errors="coerce"))
    if indice.tz is not None:
        indice = indice.tz_localize(None)
    numeros = pd.to_numeric(pd.Series(serie.to_numpy()), errors="coerce")
    limpia = pd.Series(numeros.to_numpy(), index=indice.normalize())
    limpia = limpia[limpia.index.notna() & limpia.notna()].sort_index()
    return limpia[~limpia.index.duplicated(keep="last")]


def nivel_en_o_antes(serie: pd.Series | None, dia: date) -> tuple[date, float] | None:
    """Última observación con fecha menor o igual a ``dia``."""
    limpia = limpiar(serie)
    if limpia.empty:
        return None
    corte = limpia.loc[: pd.Timestamp(dia)]
    if corte.empty:
        return None
    return corte.index[-1].date(), float(corte.iloc[-1])


def bajar_serie(
    series_id: str, inicio: date, fin: date, env: Mapping[str, str] | None = None,
) -> pd.Series:
    """Baja la serie. Con clave usa la API y, si falla, el CSV público."""
    _validar_id(series_id)
    origen = os.environ if env is None else env
    clave = str(origen.get("FRED_API_KEY", "")).strip()
    if len(clave) >= 4:
        try:
            return _bajar_api(series_id, inicio, fin, clave, origen)
        except Exception as exc:  # noqa: BLE001 - el CSV público sigue siendo válido
            log.warning("FRED API %s: %s. Se intenta el CSV público.", series_id, enmascarar(exc, origen))
    return _bajar_csv(series_id, inicio, fin, origen)


class FredCache:
    """CSV por serie. ``directory=None`` no lee ni escribe."""

    def __init__(self, directory: Optional[os.PathLike[str] | str]) -> None:
        self.directory = Path(directory) if directory else None

    def path(self, series_id: str) -> Optional[Path]:
        if self.directory is None:
            return None
        nombre = re.sub(r"[^A-Za-z0-9_.-]+", "_", series_id)
        return self.directory / f"{nombre}.csv"

    def read(self, series_id: str) -> tuple[pd.Series, Optional[date]]:
        path = self.path(series_id)
        if path is None or not path.is_file():
            return pd.Series(dtype=float, name=series_id), None
        try:
            texto = path.read_text(encoding="utf-8")
            cubierto = None
            hallado = re.search(r"^# covered_from=(\d{4}-\d{2}-\d{2})\s*$", texto, flags=re.M)
            if hallado:
                cubierto = date.fromisoformat(hallado.group(1))
            frame = pd.read_csv(io.StringIO(texto), comment="#", parse_dates=["date"])
            serie = limpiar(pd.Series(frame["value"].to_numpy(), index=frame["date"], name=series_id))
            return serie, cubierto
        except Exception as exc:  # noqa: BLE001 - un caché roto se vuelve a bajar
            log.warning("Caché FRED ilegible para %s (%s); se descarga de nuevo.", series_id, enmascarar(exc))
            return pd.Series(dtype=float, name=series_id), None

    def write(self, series_id: str, serie: pd.Series, covered_from: date, source: str) -> None:
        path = self.path(series_id)
        limpia = limpiar(serie)
        if path is None or limpia.empty:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            cuerpo = pd.DataFrame({"date": limpia.index.strftime("%Y-%m-%d"), "value": limpia.to_numpy()})
            texto = f"# covered_from={covered_from.isoformat()}\n# source={source}\n" + cuerpo.to_csv(index=False)
            fd, temporal = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".csv")
            tmp = Path(temporal)
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                    handle.write(texto)
                os.replace(tmp, path)
            finally:
                if tmp.exists():
                    tmp.unlink()
        except OSError as exc:
            log.warning("No se pudo escribir el caché FRED de %s: %s", series_id, enmascarar(exc))


def obtener_serie(
    series_id: str,
    inicio: date,
    fin: date,
    *,
    cache: FredCache | None = None,
    descargador: Descargador | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[pd.Series, str]:
    """Serie entre ``inicio`` y ``fin``, y un aviso vacío si no hubo problema.

    Un fallo de la fuente no lanza: devuelve el caché si sirve y, si no, una serie vacía.
    """
    almacen = cache if cache is not None else FredCache(cache_dir_from_env(env))
    guardada, cubierto = almacen.read(series_id)
    if _cache_sirve(guardada, cubierto, inicio, fin):
        return guardada.loc[guardada.index >= pd.Timestamp(inicio)], ""
    bajar = descargador or (lambda sid, desde, hasta: bajar_serie(sid, desde, hasta, env))
    try:
        nueva = limpiar(bajar(series_id, inicio, fin))
    except Exception as exc:  # noqa: BLE001 - una serie no puede tumbar el informe
        detalle = enmascarar(exc, env)
        if not guardada.empty:
            aviso = f"{series_id}: no se pudo actualizar ({detalle}); se usa el caché."
            log.warning("%s", aviso)
            return guardada, aviso
        aviso = f"{series_id}: no se pudieron obtener datos ({detalle})."
        log.warning("%s", aviso)
        return pd.Series(dtype=float, name=series_id), aviso
    if nueva.empty:
        if not guardada.empty:
            aviso = f"{series_id}: la fuente no devolvió datos; se usa el caché."
            log.warning("%s", aviso)
            return guardada, aviso
        aviso = f"{series_id}: la fuente no devolvió datos."
        log.warning("%s", aviso)
        return pd.Series(dtype=float, name=series_id), aviso
    almacen.write(series_id, nueva, inicio, "fred")
    return nueva, ""


def _cache_sirve(serie: pd.Series, cubierto: Optional[date], inicio: date, fin: date) -> bool:
    if serie.empty or cubierto is None:
        return False
    if cubierto > inicio + timedelta(days=7):
        return False
    return (fin - serie.index[-1].date()).days <= DIAS_CACHE_FRESCO


def _bajar_csv(series_id: str, inicio: date, fin: date, env: Mapping[str, str]) -> pd.Series:
    try:
        respuesta = requests.get(
            url_csv(series_id, inicio, fin), timeout=30, headers={"User-Agent": USER_AGENT},
        )
        respuesta.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(enmascarar(exc, env)) from None
    return parsear_csv(respuesta.text, series_id)


def _bajar_api(
    series_id: str, inicio: date, fin: date, clave: str, env: Mapping[str, str],
) -> pd.Series:
    try:
        respuesta = requests.get(
            API_OBSERVACIONES,
            params={
                "series_id": series_id,
                "api_key": clave,
                "file_type": "json",
                "observation_start": inicio.isoformat(),
                "observation_end": fin.isoformat(),
            },
            timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        respuesta.raise_for_status()
        payload = respuesta.json()
    except Exception as exc:  # noqa: BLE001 - el mensaje puede traer la URL con la clave
        raise RuntimeError(enmascarar(exc, env)) from None
    observaciones = payload.get("observations") if isinstance(payload, dict) else None
    if not isinstance(observaciones, list):
        raise RuntimeError(enmascarar(payload.get("error_message", "respuesta FRED sin observaciones"), env)
                           if isinstance(payload, dict) else "respuesta FRED sin observaciones")
    indice = []
    valores = []
    for fila in observaciones:
        if not isinstance(fila, dict):
            continue
        indice.append(fila.get("date"))
        valores.append(fila.get("value"))
    return limpiar(pd.Series(valores, index=pd.to_datetime(indice, errors="coerce"), name=series_id))


def _validar_id(series_id: str) -> None:
    if not _ID.fullmatch(series_id):
        raise ValueError(f"Id de FRED inválido: {series_id!r}.")
