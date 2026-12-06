"""HTML de la correlación acciones-bonos y de la volatilidad. SVG, sin CDN."""

from __future__ import annotations

import html

import pandas as pd

from contexto_mercado.correlacion import TableroCorrelacion
from contexto_mercado.fred_series import limpiar
from contexto_mercado.periodos import fecha_corta

_ESTILO = """
#correlacion-vol { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#correlacion-vol * { box-sizing:border-box; }
#correlacion-vol .cm-card { max-width:1200px; margin:0 auto; padding:8px 16px 18px; }
#correlacion-vol h2 { margin:12px 0 4px; font-size:22px; }
#correlacion-vol h3 { margin:14px 0 6px; font-size:15px; }
#correlacion-vol .cm-sub, #correlacion-vol .cm-nota, #correlacion-vol .cm-ventana { color:#5b6675; }
#correlacion-vol .cm-nota { font-size:12.5px; margin:8px 0 12px; }
#correlacion-vol .cm-texto { background:#fff; border:1px solid #e3e6eb; border-radius:10px; padding:12px 14px; }
#correlacion-vol .cm-scroll { overflow-x:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; }
#correlacion-vol table.cm-tabla { border-collapse:collapse; width:100%; font-size:13px; }
#correlacion-vol table.cm-tabla th, #correlacion-vol table.cm-tabla td { padding:6px 10px; border-bottom:1px solid #e3e6eb; text-align:right; white-space:nowrap; }
#correlacion-vol table.cm-tabla thead th { background:#1f2a44; color:#fff; font-weight:600; }
#correlacion-vol table.cm-tabla th:first-child, #correlacion-vol table.cm-tabla td:first-child { text-align:left; }
#correlacion-vol .cm-subcol { display:block; font-weight:400; font-size:11px; color:#d5dbe3; }
#correlacion-vol td.nd { color:#8b95a1; }
#correlacion-vol .cm-leyenda { display:flex; flex-wrap:wrap; gap:8px 14px; margin:6px 0 0; font-size:12px; }
#correlacion-vol .cm-muestra { display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:4px; vertical-align:-2px; }
#correlacion-vol .cm-avisos { margin:12px 0; padding:10px 12px; background:#fff8e8; border:1px solid #f0e0b8; border-radius:8px; }
#correlacion-vol .cm-avisos ul { margin:0; padding-left:18px; }
#correlacion-vol svg { width:100%; height:auto; background:#fff; }
"""

_COLORES = {
    "SPY-IEF-63": "#1f4e79",
    "SPY-IEF-252": "#5b9bd5",
    "SPY-TLT-63": "#833c0c",
    "SPY-TLT-252": "#ed7d31",
    "vix": "#1f2a44",
    "realizada-21": "#548235",
}


def fragmento_correlacion(tablero: TableroCorrelacion) -> str:
    """Bloque que va después de los márgenes de crédito."""
    columnas = "".join(_th(col.etiqueta, col.detalle) for col in tablero.columnas)
    filas = "\n".join(_fila(fila, tablero) for fila in tablero.filas)
    avisos = _avisos(tablero.avisos)
    corte = html.escape(fecha_corta(tablero.corte))
    return f"""<div id="correlacion-vol">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Correlación acciones-bonos y volatilidad</h2>
  <p class="cm-sub">Al {corte} · generado {html.escape(tablero.generado)}</p>
  <p class="cm-nota">Par de referencia: SPY contra IEF (Tesoro 7–10 años, en la lista maestra). TLT (Tesoro largo, también en la lista) va al lado. Retornos diarios, ventanas de 63 y 252 sesiones.</p>
  <div class="cm-scroll">
    <table class="cm-tabla">
      <thead><tr><th>Serie</th><th>Nivel</th>{columnas}<th>Percentil 5–10a</th></tr></thead>
      <tbody>
{filas}
      </tbody>
    </table>
  </div>
  <h3>Evolución de la correlación</h3>
  {_grafico(tablero, [k for k in _COLORES if k.startswith("SPY-")], "Correlación", -1.0, 1.0)}
  <h3>VIX y volatilidad realizada de SPY</h3>
  {_grafico(tablero, ["vix"], "VIX", None, None)}
  {_grafico(tablero, ["realizada-21"], "Volatilidad realizada de SPY (anualizada)", None, None)}
  <h3>Por qué el optimizador sale más cauto o más agresivo</h3>
  <div class="cm-texto">{html.escape(tablero.texto)}</div>
  {avisos}
  <p class="cm-nota">El cambio de la correlación y del VIX es la diferencia de niveles, no un retorno. La volatilidad realizada es la desviación estándar de 21 retornos diarios por raíz de 252. El percentil usa hasta 10 años y exige al menos 5. Este texto describe los números; no cambia el optimizador ni el crédito.</p>
</div>
</div>"""


def _th(etiqueta: str, detalle: str) -> str:
    extra = f'<span class="cm-subcol">{html.escape(detalle)}</span>' if detalle else ""
    return f"<th>{html.escape(etiqueta)}{extra}</th>"


def _fila(fila, tablero: TableroCorrelacion) -> str:
    celdas = []
    for columna in tablero.columnas:
        valor = fila.cambios.get(columna.clave)
        celdas.append(f"<td class=\"{'nd' if valor is None else ''}\">{html.escape(_cambio(valor, fila.unidad))}</td>")
    percentil = "n/d"
    if fila.percentil is not None and fila.anios_percentil is not None:
        percentil = f"{fila.percentil * 100:.0f}% · {fila.anios_percentil:.1f}a"
    elif fila.unidad == "corr":
        percentil = "—"
    return (
        f"<tr><td>{html.escape(fila.etiqueta)}</td><td>{html.escape(_nivel(fila.nivel, fila.unidad))}</td>"
        f"{''.join(celdas)}<td class=\"{'nd' if percentil == 'n/d' else ''}\">{html.escape(percentil)}</td></tr>"
    )


def _nivel(valor: float | None, unidad: str) -> str:
    if valor is None:
        return "n/d"
    if unidad == "corr":
        return f"{valor:+.2f}"
    if unidad == "vol":
        return f"{valor:.1%}"
    return f"{valor:.1f}"


def _cambio(valor: float | None, unidad: str) -> str:
    if valor is None:
        return "n/d"
    if unidad == "corr":
        return f"{valor:+.2f}"
    if unidad == "vol":
        return f"{valor * 100:+.1f} pp"
    return f"{valor:+.1f}"


def _avisos(avisos: tuple[str, ...]) -> str:
    if not avisos:
        return ""
    items = "\n".join(f"<li>{html.escape(aviso)}</li>" for aviso in avisos)
    return f'<div class="cm-avisos"><h3>Avisos</h3><ul>{items}</ul></div>'


def _grafico(tablero: TableroCorrelacion, claves: list[str], titulo: str, y_min, y_max) -> str:
    series = []
    for clave in claves:
        serie = tablero.caminos.get(clave)
        if serie is None or limpiar(serie).empty:
            continue
        valores = limpiar(serie)
        if clave == "realizada-21":
            valores = valores * 100.0
        series.append((clave, _COLORES.get(clave, "#333"), valores))
    if not series:
        return f'<p class="cm-nota">{html.escape(titulo)}: n/d.</p>'
    return _svg(series, titulo, y_min, y_max, "%" if claves == ["realizada-21"] else "")


def _svg(series, titulo: str, y_min, y_max, sufijo: str) -> str:
    ancho, alto, margen_x, margen_y = 1080, 240, 46, 24
    fechas = [i for _, _, s in series for i in s.index]
    valores = [float(v) for _, _, s in series for v in s.to_numpy()]
    x0, x1 = min(fechas), max(fechas)
    if y_min is None or y_max is None:
        y0, y1 = min(valores), max(valores)
        if y1 <= y0:
            y0, y1 = y0 - 1.0, y1 + 1.0
    else:
        y0, y1 = float(y_min), float(y_max)
    if x1 == x0:
        x1 = x0 + pd.Timedelta(days=7)
    span_x = (x1 - x0).total_seconds() or 1.0
    span_y = y1 - y0 or 1.0

    def x_de(momento) -> float:
        return margen_x + (momento - x0).total_seconds() / span_x * (ancho - margen_x - 12)

    def y_de(valor: float) -> float:
        return margen_y + (1.0 - (valor - y0) / span_y) * (alto - margen_y - 16)

    lineas = []
    for _, color, serie in series:
        puntos = " ".join(f"{x_de(m):.1f},{y_de(float(v)):.1f}" for m, v in serie.items())
        lineas.append(f'<polyline fill="none" stroke="{color}" stroke-width="1.6" points="{puntos}"/>')
    leyenda = "".join(
        f'<span><i class="cm-muestra" style="background:{color}"></i>{html.escape(nombre)}</span>'
        for nombre, color, _ in series
    )
    return (
        f'<div class="cm-scroll"><svg viewBox="0 0 {ancho} {alto}" role="img" aria-label="{html.escape(titulo)}">'
        f'<text x="{margen_x}" y="14" font-size="12" fill="#5b6675">{html.escape(titulo)}</text>'
        f'<text x="4" y="{margen_y + 4}" font-size="11" fill="#5b6675">{y1:.1f}{html.escape(sufijo)}</text>'
        f'<text x="4" y="{alto - 6}" font-size="11" fill="#5b6675">{y0:.1f}{html.escape(sufijo)}</text>'
        f'{"".join(lineas)}</svg></div><p class="cm-leyenda">{leyenda}</p>'
    )
