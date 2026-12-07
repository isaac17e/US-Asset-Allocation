"""CLI del tablero: ``python -m contexto_mercado``."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date
from pathlib import Path

from contexto_mercado.correlacion import construir_correlacion
from contexto_mercado.informe import documento_de_fragmentos, fragmento_html
from contexto_mercado.informe_correlacion import fragmento_correlacion
from contexto_mercado.informe_margenes import fragmento_margenes
from contexto_mercado.enganche import fragmentos_del_informe, escribir_atomico
from contexto_mercado.informe_memoria import fragmento_memoria
from contexto_mercado.margenes import construir_margenes
from contexto_mercado.memoria import construir_memoria
from contexto_mercado.periodos import hoy_nueva_york
from contexto_mercado.informe_tasas_monedas import fragmento_tasas_monedas
from contexto_mercado.precios import enmascarar
from contexto_mercado.tablero import construir
from contexto_mercado.tasas_monedas import construir_tasas_monedas

SALIDA_POR_DEFECTO = "como_le_fue_al_mercado.html"


def main(argv: list[str] | None = None) -> int:
    """Escribe el HTML y devuelve 0. Las fechas mal puestas devuelven 2.

    Un ticker sin precios no cambia el código de salida: el aviso queda en el
    HTML y en el log.
    """
    parser = argparse.ArgumentParser(
        description="Contexto de mercado: resumen, retornos, márgenes, correlación y memoria entre corridas.",
    )
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help=f"HTML de salida (por defecto: {SALIDA_POR_DEFECTO})")
    parser.add_argument("--hasta", help="Corte de YTD, 1 mes, 3 meses y 12 meses (YYYY-MM-DD). Por defecto, hoy en Nueva York.")
    parser.add_argument("--inicio", help="Inicio del periodo libre (YYYY-MM-DD). Hay que pasarlo junto con --fin.")
    parser.add_argument("--fin", help="Fin del periodo libre (YYYY-MM-DD). Hay que pasarlo junto con --inicio.")
    parser.add_argument(
        "--solo",
        choices=("todo", "resumen", "retornos", "margenes", "correlacion_vol", "memoria", "tasas_monedas"),
        default="todo",
        help="Qué tablero escribir. Por defecto, el resumen y los cinco bloques.",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        hasta = hoy_nueva_york() if not args.hasta else date.fromisoformat(args.hasta)
        inicio = date.fromisoformat(args.inicio) if args.inicio else None
        fin = date.fromisoformat(args.fin) if args.fin else None
    except ValueError:
        print("Las fechas deben tener la forma YYYY-MM-DD.", file=sys.stderr)
        return 2
    if (inicio is None) != (fin is None):
        print("Hay que pasar --inicio y --fin juntos.", file=sys.stderr)
        return 2
    if inicio is not None and fin is not None and inicio > fin:
        print("La fecha de inicio es posterior a la de fin.", file=sys.stderr)
        return 2
    titulos = {
        "todo": "Contexto de mercado",
        "resumen": "Resumen",
        "retornos": "Cómo le fue al mercado",
        "margenes": "Márgenes de crédito",
        "correlacion_vol": "Correlación y volatilidad",
        "memoria": "Memoria entre corridas",
        "tasas_monedas": "Curvas de tasas y monedas",
    }
    try:
        if args.solo == "todo":
            bloques = fragmentos_del_informe(hasta, inicio, fin)
        elif args.solo == "resumen":
            bloques = fragmentos_del_informe(hasta, inicio, fin)[:1]
        else:
            bloques = []
            if args.solo == "retornos":
                bloques.append(fragmento_html(construir(hasta, inicio, fin)))
            elif args.solo == "margenes":
                bloques.append(fragmento_margenes(construir_margenes(hasta, inicio, fin)))
            elif args.solo == "correlacion_vol":
                bloques.append(fragmento_correlacion(construir_correlacion(hasta, inicio, fin)))
            elif args.solo == "memoria":
                bloques.append(fragmento_memoria(construir_memoria(hasta)))
            elif args.solo == "tasas_monedas":
                bloques.append(fragmento_tasas_monedas(construir_tasas_monedas(hasta, inicio, fin)))
        escribir_atomico(Path(args.salida), documento_de_fragmentos(titulos[args.solo], bloques))
    except Exception as exc:  # noqa: BLE001 - el CLI informa y no escupe una traza con claves
        print(f"No se pudo escribir el tablero: {enmascarar(exc)}", file=sys.stderr)
        return 1
    print(Path(args.salida).resolve())
    return 0
