"""HTML del tablero de márgenes. El gráfico es SVG, sin CDN y sin otro plotly.js."""

from __future__ import annotations

import html
from datetime import date

import pandas as pd

from contexto_mercado.fred_series import limpiar
from contexto_mercado.informe import clase_retorno
from contexto_mercado.margenes import FilaMargen, TableroMargenes
from contexto_mercado.periodos import fecha_corta

_ESTILO = """
#margenes-credito { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#margenes-credito * { box-sizing:border-box; }
#margenes-credito .cm-card { max-width:1200px; margin:0 auto; padding:8px 16px 18px; }
#margenes-credito h2 { margin:12px 0 4px; font-size:22px; }
#margenes-credito h3 { margin:14px 0 6px; font-size:15px; }
#margenes-credito .cm-sub, #margenes-credito .cm-nota, #margenes-credito .cm-ventana { color:#5b6675; }
#margenes-credito .cm-sub { margin:0 0 4px; }
#margenes-credito .cm-ventana, #margenes-credito .cm-nota { font-size:12.5px; margin:0 0 12px; }
#margenes-credito .cm-scroll { overflow-x:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; }
#margenes-credito table.cm-tabla { border-collapse:collapse; width:100%; font-size:13px; }
#margenes-credito table.cm-tabla th, #margenes-credito table.cm-tabla td { padding:6px 10px; border-bottom:1px solid #e3e6eb; text-align:right; white-space:nowrap; }
#margenes-credito table.cm-tabla thead th { background:#1f2a44; color:#fff; font-weight:600; }
#margenes-credito table.cm-tabla th:nth-child(-n+2), #margenes-credito table.cm-tabla td:nth-child(-n+2) { text-align:left; }
#margenes-credito .cm-subcol { display:block; font-weight:400; font-size:11px; color:#d5dbe3; }
#margenes-credito tr.cm-grupo th { background:#e8edf5; color:#1f2a44; text-align:left; font-size:12px; letter-spacing:.04em; text-transform:uppercase; }
#margenes-credito td.cm-ticker { font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-weight:600; }
#margenes-credito td.pos { color:#b42318; background:#fdecea; }
#margenes-credito td.neg { color:#0b7a3b; background:#e8f6ee; }
#margenes-credito td.cero, #margenes-credito td.plano { color:#5b6675; }
#margenes-credito td.nd { color:#8b95a1; }
#margenes-credito .cm-leyenda { display:flex; flex-wrap:wrap; gap:8px 14px; margin:6px 0 0; font-size:12px; }
#margenes-credito .cm-muestra { display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:4px; vertical-align:-2px; }
#margenes-credito .cm-avisos { margin:12px 0; padding:10px 12px; background:#fff8e8; border:1px solid #f0e0b8; border-radius:8px; }
#margenes-credito .cm-avisos h3 { margin:0 0 6px; font-size:13px; }
#margenes-credito .cm-avisos ul { margin:0; padding-left:18px; }
#margenes-credito svg { width:100%; height:auto; background:#fff; }
@media print {
  #margenes-credito table.cm-tabla { break-inside:auto !important; }
  #margenes-credito table.cm-tabla tr { break-inside:avoid; }
}
"""

_NOTA = (
    "OAS de los índices ICE BofA, en puntos básicos (FRED los publica en porcentaje; aquí van ×100). "
    "El cambio es la diferencia de niveles, no un retorno. Un OAS que se amplía va en rojo. "
    "El percentil es la fracción de observaciones de los últimos 10 años (mínimo 5) que están "
    "en o por debajo del nivel actual. El Tesoro a 3, 5 y 10 años va en porcentaje y su cambio, en pb. "
    "Fuente: FRED. Si una serie falla, la celda queda en n/d y el resto del informe sigue."
)


def fragmento_margenes(tablero: TableroMargenes) -> str:
    """Bloque que va después del tablero de retornos."""
    columnas = "".join(_th(columna.etiqueta, columna.detalle) for columna in tablero.columnas)
    span = 4 + len(tablero.columnas)
    cuerpo = _filas(tablero, span)
    avisos = _avisos(tablero.avisos)
    corte = html.escape(fecha_corta(tablero.corte))
    generado = html.escape(tablero.generado)
    ventanas = html.escape(_texto_ventanas(tablero))
    grafico_oas = "\n".join(
        _grafico(tablero, "pb", f"OAS · {grupo} (pb)", grupo)
        for grupo in ("Investment grade", "High yield")
    )
    grafico_tesoro = _grafico(tablero, "pct", "Tesoro a 3, 5 y 10 años (%)", "Tesoro")
    return f"""<div id="margenes-credito">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Márgenes de crédito</h2>
  <p class="cm-sub">Nivel al {corte} · generado {generado}</p>
  <p class="cm-ventana">{ventanas}</p>
  <div class="cm-scroll">
    <table class="cm-tabla">
      <caption class="cm-nota">OAS por calificación y curva del Tesoro.</caption>
      <thead><tr><th>Serie</th><th>Id</th><th>Nivel</th>{columnas}<th>Percentil 5–10a</th></tr></thead>
      <tbody>
{cuerpo}
      </tbody>
    </table>
  </div>
  <h3>Evolución del OAS</h3>
  {grafico_oas}
  <h3>Evolución del Tesoro</h3>
  {grafico_tesoro}
  {avisos}
  <p class="cm-nota">{html.escape(_NOTA)}</p>
</div>
</div>"""


def _th(etiqueta: str, detalle: str) -> str:
    extra = f'<span class="cm-subcol">{html.escape(detalle)}</span>' if detalle else ""
    return f"<th>{html.escape(etiqueta)}{extra}</th>"


def _filas(tablero: TableroMargenes, span: int) -> str:
    lineas: list[str] = []
    grupo = ""
    for fila in tablero.filas:
        if fila.serie.grupo != grupo:
            grupo = fila.serie.grupo
            lineas.append(f'        <tr class="cm-grupo"><th colspan="{span}">{html.escape(grupo)}</th></tr>')
        lineas.append(_fila(fila, tablero))
    return "\n".join(lineas)


def _fila(fila: FilaMargen, tablero: TableroMargenes) -> str:
    celdas = []
    for columna in tablero.columnas:
        valor = fila.cambios[columna.clave]
        # Un OAS que se amplía va en rojo (clase pos, redefinida en este bloque). El Tesoro no se colorea.
        clase = clase_retorno(valor) if fila.serie.unidad == "pb" else ("nd" if valor is None else "plano")
        celdas.append(f'<td class="{clase}">{html.escape(_pb(valor))}</td>')
    percentil = "n/d" if fila.percentil is None else f"{fila.percentil * 100:.0f}%"
    if fila.percentil is not None and fila.anios_percentil is not None:
        percentil += f" · {fila.anios_percentil:.1f}a"
    return (
        f'        <tr><td>{html.escape(fila.serie.etiqueta)}</td>'
        f'<td class="cm-ticker">{html.escape(fila.serie.serie_id)}</td>'
        f'<td>{html.escape(_nivel(fila))}</td>{"".join(celdas)}'
        f'<td class="{"nd" if fila.percentil is None else "plano"}">{html.escape(percentil)}</td></tr>'
    )


def _nivel(fila: FilaMargen) -> str:
    if fila.nivel is None:
        return "n/d"
    if fila.serie.unidad == "pb":
        return f"{fila.nivel:.0f} pb"
    return f"{fila.nivel:.2f}%"


def _pb(valor: float | None) -> str:
    if valor is None:
        return "n/d"
    return f"{valor:+.0f} pb"


def _avisos(avisos: tuple[str, ...]) -> str:
    if not avisos:
        return ""
    items = "\n".join(f"    <li>{html.escape(aviso)}</li>" for aviso in avisos)
    return f'<div class="cm-avisos" id="cm-avisos-margenes"><h3>Avisos</h3>\n  <ul>\n{items}\n  </ul></div>'


def _texto_ventanas(tablero: TableroMargenes) -> str:
    partes = []
    for columna in tablero.columnas:
        if columna.clave == "rango" and columna.detalle:
            partes.append(f"Personalizado {columna.detalle}")
        else:
            partes.append(f"{columna.etiqueta} desde {fecha_corta(columna.ancla_inicio)}")
    return " · ".join(partes)


def _grafico(tablero: TableroMargenes, unidad: str, titulo: str, grupo: str | None = None) -> str:
    series = []
    for fila in tablero.filas:
        if fila.serie.unidad != unidad or (grupo is not None and fila.serie.grupo != grupo):
            continue
        serie = tablero.series.get(fila.serie.serie_id)
        if serie is None:
            continue
        limpia = _semanal(limpiar(serie), tablero.corte)
        if limpia.empty:
            continue
        valores = limpia * (100.0 if unidad == "pb" else 1.0)
        series.append((fila.serie.etiqueta, fila.serie.color, valores))
    if not series:
        return f'<p class="cm-nota">{html.escape(titulo)}: n/d.</p>'
    return _svg(series, titulo, "pb" if unidad == "pb" else "%")


def _semanal(serie: pd.Series, corte: date) -> pd.Series:
    if serie.empty:
        return serie
    recorte = serie.loc[: pd.Timestamp(corte)]
    if recorte.empty:
        return recorte
    return recorte.resample("W-FRI").last().dropna()


def _svg(series: list[tuple[str, str, pd.Series]], titulo: str, sufijo: str) -> str:
    ancho, alto, margen_x, margen_y = 1080, 280, 48, 28
    fechas = [indice for _, _, serie in series for indice in serie.index]
    valores = [float(valor) for _, _, serie in series for valor in serie.to_numpy()]
    x0, x1 = min(fechas), max(fechas)
    y0, y1 = min(valores), max(valores)
    if x1 == x0:
        x1 = x0 + pd.Timedelta(days=7)
    if y1 <= y0:
        y0 -= 1.0
        y1 += 1.0
    span_x = (x1 - x0).total_seconds() or 1.0
    span_y = y1 - y0

    def x_de(momento: pd.Timestamp) -> float:
        return margen_x + (momento - x0).total_seconds() / span_x * (ancho - margen_x - 12)

    def y_de(valor: float) -> float:
        return margen_y + (1.0 - (valor - y0) / span_y) * (alto - margen_y - 16)

    lineas = []
    for _, color, serie in series:
        puntos = " ".join(f"{x_de(momento):.1f},{y_de(float(valor)):.1f}" for momento, valor in serie.items())
        lineas.append(f'<polyline fill="none" stroke="{color}" stroke-width="1.6" points="{puntos}"/>')
    leyenda = "".join(
        f'<span><i class="cm-muestra" style="background:{color}"></i>{html.escape(nombre)}</span>'
        for nombre, color, _ in series
    )
    formato = ".1f" if sufijo == "%" else ".0f"
    etiqueta_y0 = html.escape(f"{y0:{formato}} {sufijo}")
    etiqueta_y1 = html.escape(f"{y1:{formato}} {sufijo}")
    return (
        f'<div class="cm-scroll"><svg viewBox="0 0 {ancho} {alto}" role="img" aria-label="{html.escape(titulo)}">'
        f'<text x="{margen_x}" y="16" font-size="12" fill="#5b6675">{html.escape(titulo)}</text>'
        f'<text x="4" y="{margen_y + 4}" font-size="11" fill="#5b6675">{etiqueta_y1}</text>'
        f'<text x="4" y="{alto - 8}" font-size="11" fill="#5b6675">{etiqueta_y0}</text>'
        f'{"".join(lineas)}</svg></div>'
        f'<p class="cm-leyenda">{leyenda}</p>'
    )
