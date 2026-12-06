"""Mismo pipeline de crédito, con el ajuste OAS y el tablero de contexto.

``Corp_FR_Optimization.py`` no se modifica. Este módulo lo importa, envuelve
sus funciones en memoria y llama a ``run_pipeline``. Con la opción apagada el
yield fijo es el de ese archivo. Encendida (``--oas-mercado`` o
``USAA_OAS_MERCADO=on``), el informe muestra el mínimo fijo y el ajustado.

Uso::

    python -m contexto_mercado.credito_oas
    python -m contexto_mercado.credito_oas --oas-mercado
"""

from __future__ import annotations

import argparse
import importlib.util
import logging
import sys
from pathlib import Path

from contexto_mercado.ajuste_oas import METODO, aplicar_si_corresponde, tabla_ajuste_html
from contexto_mercado.enganche import anteponer_si_activo

log = logging.getLogger("Contexto")
_ARCHIVO = Path(__file__).resolve().parents[1] / "Corp_FR_Optimization.py"
_MARCA_YIELD = "<h2>Yield Target mínimo por emisor y tenor (%)</h2>"


def cargar():
    """Importa el script de crédito por ruta, sin alterar el archivo."""
    spec = importlib.util.spec_from_file_location("corp_fr_optimization_cli", _ARCHIVO)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar {_ARCHIVO}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def inyectar_tabla(html: str, overlay) -> str:
    """Inserta la tabla fijo/ajustado detrás del yield mínimo. Si no aplica, devuelve el HTML igual."""
    tabla = tabla_ajuste_html(overlay)
    if not tabla:
        return html
    indice = html.find(_MARCA_YIELD)
    if indice < 0:
        return html.replace("</main>", tabla + "\n</main>", 1)
    cierre = html.find("</section>", indice)
    if cierre < 0:
        return html + tabla
    corte = cierre + len("</section>")
    return html[:corte] + tabla + html[corte:]


def envolver(corp, *, ajuste: bool | None = None, env=None):
    """Sustituye, solo en este proceso, las salidas del crédito.

    ``ajuste=False`` no mira la variable de entorno: el overlay queda igual.
    ``ajuste=None`` la respeta. ``ajuste=True`` lo enciende.
    """
    original_overlay = corp.stage_overlay
    original_build = corp.build_html_report
    original_print = corp.print_overlay
    original_ref = corp.print_refinitiv_instructions
    original_summary = corp.portfolio_summary

    def stage_overlay(top, curve):
        return aplicar_si_corresponde(original_overlay(top, curve), ajuste=ajuste, env=env)

    def portfolio_summary(top, overlay):
        base = original_summary(top, overlay)
        if "YieldTargetAjustado" not in overlay.columns:
            return base
        for tenor in corp.BENCHMARK_TENORS:
            sub = overlay[overlay["tenor"] == tenor].set_index("symbol")["YieldTargetAjustado"]
            fila = {}
            for esquema, columna in (("Equal Weight", "W_Equal"), ("Credit-Score Weight", "W_Score")):
                pesos = top.set_index("symbol")[columna]
                fila[esquema] = float((pesos * sub.reindex(pesos.index)).sum())
            base.loc[f"Yield Target ajustado {tenor:g}Y"] = fila
        return base

    def print_overlay(overlay):
        original_print(overlay)
        if "YieldTargetAjustado" not in overlay.columns:
            return
        ya = corp._overlay_pivot(overlay, "YieldTargetAjustado")
        print("\nYield mínimo ajustado por OAS (el fijo queda en la tabla de arriba)")
        for tenor in corp.BENCHMARK_TENORS:
            print("  " + " | ".join(f"{sym} {tenor:g}Y {ya.loc[sym, tenor] * 100:.2f}%" for sym in ya.index))
        print(METODO)
        if "AjusteNota" in overlay.columns:
            print(overlay["AjusteNota"].iloc[0])

    def print_refinitiv_instructions(top, overlay):
        original_ref(top, overlay)
        if "YieldTargetAjustado" not in overlay.columns:
            return
        print("    • Con el ajuste OAS encendido, la compra usa el YTW ajustado. El mínimo fijo queda arriba.")
        ya = corp._overlay_pivot(overlay, "YieldTargetAjustado")
        for fila in top.itertuples(index=False):
            texto = " | ".join(
                f"{tenor:g}Y: YTW≥{ya.loc[fila.symbol, tenor] * 100:.2f}%" for tenor in corp.BENCHMARK_TENORS
            )
            print(f"       ajustado por OAS {fila.symbol}: {texto}")

    def build_html_report(curve, funnel, top, overlay, summary, fmp_calls):
        path = original_build(curve, funnel, top, overlay, summary, fmp_calls)
        if overlay is not None and "YieldTargetAjustado" in overlay.columns:
            archivo = Path(path)
            archivo.write_text(inyectar_tabla(archivo.read_text(encoding="utf-8"), overlay), encoding="utf-8")
        anteponer_si_activo(path)
        return path

    corp.stage_overlay = stage_overlay
    corp.portfolio_summary = portfolio_summary
    corp.print_overlay = print_overlay
    corp.print_refinitiv_instructions = print_refinitiv_instructions
    corp.build_html_report = build_html_report
    return corp


def main(argv: list[str] | None = None) -> int:
    """Corre el crédito. El flag enciende el ajuste; sin él manda ``USAA_OAS_MERCADO``."""
    parser = argparse.ArgumentParser(
        description="Crédito IG con el informe de contexto y, si se pide, el yield mínimo ajustado por OAS.",
    )
    parser.add_argument("--oas-mercado", action="store_true", help="Mueve el mínimo con el OAS de ICE BofA. Apagado por defecto.")
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    corp = cargar()
    envolver(corp, ajuste=True if args.oas_mercado else None)
    try:
        corp.run_pipeline()
    except SystemExit as exc:
        codigo = exc.code
        return int(codigo) if isinstance(codigo, int) else 1
    except KeyboardInterrupt:
        log.warning("Ejecución interrumpida.")
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
