"""HTML en español del tablero. Sin CDN y sin Plotly: así no altera los gráficos ya existentes."""

from __future__ import annotations

import html
import math
from typing import Iterable

from contexto_mercado.periodos import fecha_corta
from contexto_mercado.retornos import Fila
from contexto_mercado.tablero import Tablero

_METODO = (
    "Retorno total del cierre ajustado por dividendos y splits: el cierre del día de corte "
    "(o el hábil anterior) dividido por el cierre de la fecha de inicio (o el hábil anterior), menos uno. "
    "YTD parte del último cierre del año anterior. 1 mes, 3 meses y 12 meses son meses de calendario. "
    "Fuente de precios: Yahoo Finance. Si un ticker falla, la celda queda en n/d y el resto del informe sigue. "
    "No es asesoría de inversión."
)

_ESTILO = """
#contexto-mercado { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#contexto-mercado * { box-sizing:border-box; }
#contexto-mercado .cm-card { max-width:1200px; margin:0 auto; padding:22px 16px 8px; }
#contexto-mercado h2 { margin:0 0 4px; font-size:22px; }
#contexto-mercado .cm-sub, #contexto-mercado .cm-nota, #contexto-mercado .cm-ventana { color:#5b6675; }
#contexto-mercado .cm-sub { margin:0 0 4px; }
#contexto-mercado .cm-ventana { margin:0 0 12px; font-size:12.5px; }
#contexto-mercado .cm-scroll { overflow-x:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; }
#contexto-mercado table.cm-tabla { border-collapse:collapse; width:100%; font-size:13px; }
#contexto-mercado table.cm-tabla th, #contexto-mercado table.cm-tabla td { padding:6px 10px; border-bottom:1px solid #e3e6eb; text-align:right; white-space:nowrap; }
#contexto-mercado table.cm-tabla thead th { background:#1f2a44; color:#fff; font-weight:600; text-align:right; }
#contexto-mercado table.cm-tabla th:nth-child(-n+2), #contexto-mercado table.cm-tabla td:nth-child(-n+2) { text-align:left; }
#contexto-mercado .cm-subcol { display:block; font-weight:400; font-size:11px; color:#d5dbe3; }
#contexto-mercado tr.cm-grupo th { background:#e8edf5; color:#1f2a44; text-align:left; font-size:12px; letter-spacing:.04em; text-transform:uppercase; }
#contexto-mercado td.cm-ticker { font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-weight:600; }
#contexto-mercado td.pos { color:#0b7a3b; background:#e8f6ee; }
#contexto-mercado td.neg { color:#b42318; background:#fdecea; }
#contexto-mercado td.cero { color:#5b6675; }
#contexto-mercado td.nd { color:#8b95a1; }
#contexto-mercado .cm-avisos { margin:12px 0; padding:10px 12px; background:#fff8e8; border:1px solid #f0e0b8; border-radius:8px; }
#contexto-mercado .cm-avisos h3 { margin:0 0 6px; font-size:13px; }
#contexto-mercado .cm-avisos ul { margin:0; padding-left:18px; }
#contexto-mercado .cm-nota { font-size:12px; margin:8px 0 18px; }
#contexto-mercado caption { caption-side:bottom; text-align:left; padding:8px 10px; white-space:normal; }
@media print {
  #contexto-mercado table.cm-tabla { break-inside:auto !important; }
  #contexto-mercado table.cm-tabla tr { break-inside:avoid; page-break-inside:avoid; }
  #contexto-mercado table.cm-tabla thead { display:table-header-group; }
}
"""


def componer_fragmentos(fragmentos: Iterable[str]) -> str:
    """Une bloques de contexto, en orden. Los puntos 2 a 6 añaden el suyo a esta lista."""
    return "\n".join(parte.strip() for parte in fragmentos if parte and parte.strip())


def fragmento_html(tablero: Tablero) -> str:
    """Bloque autónomo para anteponer a un informe que ya existe."""
    columnas = "".join(_th(columna.etiqueta, columna.detalle) for columna in tablero.columnas)
    cuerpo = _filas(tablero)
    avisos = _avisos(tablero.avisos)
    notas = _notas(tablero)
    pie = html.escape(_METODO) if not notas else f"{html.escape(_METODO)} {notas}"
    corte = html.escape(fecha_corta(tablero.corte))
    generado = html.escape(tablero.generado)
    ventanas = html.escape(_texto_ventanas(tablero))
    return f"""<div id="contexto-mercado">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Cómo le fue al mercado</h2>
  <p class="cm-sub">Retorno total al {corte} (cierre de Nueva York) · generado {generado}</p>
  <p class="cm-ventana">{ventanas}</p>
  <div class="cm-scroll">
    <table class="cm-tabla">
      <caption class="cm-nota">Retornos del periodo por región, sector, estilo, bonos, bienes raíces y materias primas.</caption>
      <thead><tr><th>Categoría</th><th>ETF</th>{columnas}</tr></thead>
      <tbody>
{cuerpo}
      </tbody>
    </table>
  </div>
  {avisos}
  <p class="cm-nota">{pie}</p>
</div>
</div>"""


def documento_html(tablero: Tablero) -> str:
    """Página completa del tablero de retornos."""
    return documento_de_fragmentos("Cómo le fue al mercado", [fragmento_html(tablero)])


def documento_de_fragmentos(titulo: str, fragmentos: Iterable[str]) -> str:
    """Página con uno o más bloques de contexto, en el orden recibido."""
    cuerpo = componer_fragmentos(fragmentos)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<style>body {{ margin:0; background:#f6f7f9; }}</style>
</head><body>
{cuerpo}
</body></html>
"""


def formato_retorno(valor: float | None) -> str:
    """Porcentaje con signo, o ``n/d`` si no hay dato."""
    if valor is None or not math.isfinite(valor):
        return "n/d"
    return f"{valor:+.2%}"


def clase_retorno(valor: float | None) -> str:
    """Clase CSS: ``pos``, ``neg``, ``cero`` o ``nd``."""
    if valor is None or not math.isfinite(valor):
        return "nd"
    if abs(valor) < 5e-5:
        return "cero"
    return "pos" if valor > 0 else "neg"


def _th(etiqueta: str, detalle: str) -> str:
    extra = f'<span class="cm-subcol">{html.escape(detalle)}</span>' if detalle else ""
    return f"<th>{html.escape(etiqueta)}{extra}</th>"


def _filas(tablero: Tablero) -> str:
    lineas: list[str] = []
    grupo = ""
    span = 2 + len(tablero.columnas)
    for fila in tablero.filas:
        if fila.serie.grupo != grupo:
            grupo = fila.serie.grupo
            lineas.append(f'        <tr class="cm-grupo"><th colspan="{span}">{html.escape(grupo)}</th></tr>')
        lineas.append(_fila(fila, tablero))
    return "\n".join(lineas)


def _fila(fila: Fila, tablero: Tablero) -> str:
    celdas = []
    for columna in tablero.columnas:
        celda = fila.celdas[columna.clave]
        celdas.append(
            f'<td class="{clase_retorno(celda.valor)}">{html.escape(formato_retorno(celda.valor))}</td>'
        )
    etiqueta = html.escape(fila.serie.etiqueta)
    ticker = html.escape(fila.serie.ticker)
    return f'        <tr><td>{etiqueta}</td><td class="cm-ticker">{ticker}</td>{"".join(celdas)}</tr>'


def _avisos(avisos: tuple[str, ...]) -> str:
    if not avisos:
        return ""
    items = "\n".join(f"    <li>{html.escape(aviso)}</li>" for aviso in avisos)
    return f'<div class="cm-avisos" id="cm-avisos"><h3>Avisos</h3>\n  <ul>\n{items}\n  </ul></div>'


def _notas(tablero: Tablero) -> str:
    vistas: list[str] = []
    for fila in tablero.filas:
        nota = fila.serie.nota.strip()
        if nota and nota not in vistas:
            vistas.append(nota)
    if not vistas:
        return ""
    return " ".join(html.escape(nota) for nota in vistas)


def _texto_ventanas(tablero: Tablero) -> str:
    partes = []
    for columna in tablero.columnas:
        if columna.clave == "rango" and columna.detalle:
            partes.append(f"Personalizado {columna.detalle}")
        else:
            partes.append(f"{columna.etiqueta} desde el cierre del {fecha_corta(columna.ancla_inicio)}")
    return " · ".join(partes)
