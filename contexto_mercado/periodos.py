"""Ventanas de retorno: YTD, 1 mes, 3 meses, 12 meses y un rango libre.

Los meses son de calendario (``pandas.DateOffset``), no de 21 sesiones.
El ancla de cada ventana es el cierre de esa fecha o, si no hubo sesión,
el último cierre anterior. YTD parte del 31 de diciembre del año previo.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

NUEVA_YORK = ZoneInfo("America/New_York")
_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
# Días de calendario extra hacia atrás para alcanzar el cierre anterior a un festivo.
MARGEN_DESCARGA_DIAS = 14


@dataclass(frozen=True)
class Ventana:
    """Columna del tablero. ``ancla_inicio`` es la fecha cuyo cierre es el precio base."""

    clave: str
    etiqueta: str
    ancla_inicio: date
    ancla_fin: date
    detalle: str = ""


def fecha_corta(dia: date) -> str:
    """Fecha corta en español: ``4 dic 2026``."""
    return f"{dia.day} {_MESES[dia.month - 1]} {dia.year}"


def hoy_nueva_york(momento: datetime | None = None) -> date:
    """Fecha de calendario en Nueva York.

    Un ``momento`` sin zona se lee como hora de Nueva York, no como hora del servidor.
    """
    actual = datetime.now(NUEVA_YORK) if momento is None else momento
    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=NUEVA_YORK)
    return actual.astimezone(NUEVA_YORK).date()


def restar_meses(dia: date, meses: int) -> date:
    """Resta meses de calendario. El 31 mar 2025 menos un mes es el 28 feb 2025."""
    return (pd.Timestamp(dia) - pd.DateOffset(months=int(meses))).date()


def ventanas(hasta: date, inicio: date | None = None, fin: date | None = None) -> tuple[Ventana, ...]:
    """Columnas estándar cerradas en ``hasta``, más el rango libre si vienen las dos fechas."""
    if (inicio is None) != (fin is None):
        raise ValueError("El periodo libre necesita inicio y fin.")
    if inicio is not None and fin is not None and inicio > fin:
        raise ValueError("La fecha de inicio es posterior a la de fin.")
    ancla_ytd = date(hasta.year, 1, 1) - timedelta(days=1)
    columnas = [
        Ventana("ytd", "YTD", ancla_ytd, hasta),
        Ventana("1m", "1 mes", restar_meses(hasta, 1), hasta),
        Ventana("3m", "3 meses", restar_meses(hasta, 3), hasta),
        Ventana("12m", "12 meses", restar_meses(hasta, 12), hasta),
    ]
    if inicio is not None and fin is not None:
        columnas.append(
            Ventana(
                "rango",
                "Personalizado",
                inicio,
                fin,
                detalle=f"{fecha_corta(inicio)} – {fecha_corta(fin)}",
            )
        )
    return tuple(columnas)


def rango_descarga(columnas: tuple[Ventana, ...], margen_dias: int = MARGEN_DESCARGA_DIAS) -> tuple[date, date]:
    """Intervalo inclusive que hay que pedir para poder anclar todas las columnas."""
    if not columnas:
        raise ValueError("No hay ventanas.")
    inicio = min(columna.ancla_inicio for columna in columnas) - timedelta(days=margen_dias)
    fin = max(columna.ancla_fin for columna in columnas)
    return inicio, fin
