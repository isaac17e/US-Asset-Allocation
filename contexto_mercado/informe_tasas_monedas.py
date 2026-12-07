"""HTML de las curvas de tasas y de la matriz de monedas."""

from __future__ import annotations

import html

from contexto_mercado.periodos import fecha_corta
from contexto_mercado.tasas_monedas import NOTAS_SIN_SPLIT, TableroTasasMonedas

_ESTILO = """
#tasas-monedas { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#tasas-monedas * { box-sizing:border-box; }
#tasas-monedas .cm-card { max-width:1200px; margin:0 auto; padding:8px 16px 18px; }
#tasas-monedas h2 { margin:12px 0 4px; font-size:22px; }
#tasas-monedas h3 { margin:16px 0 6px; font-size:15px; }
#tasas-monedas .cm-sub, #tasas-monedas .cm-nota { color:#5b6675; }
#tasas-monedas .cm-nota { font-size:12.5px; margin:8px 0 12px; }
#tasas-monedas .cm-scroll { overflow-x:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; margin:0 0 10px; }
#tasas-monedas table.cm-tabla { border-collapse:collapse; width:100%; font-size:12.5px; }
#tasas-monedas table.cm-tabla th, #tasas-monedas table.cm-tabla td { padding:5px 8px; border-bottom:1px solid #e3e6eb; text-align:right; white-space:nowrap; }
#tasas-monedas table.cm-tabla thead th { background:#1f2a44; color:#fff; font-weight:600; }
#tasas-monedas table.cm-tabla th:first-child, #tasas-monedas table.cm-tabla td:first-child { text-align:left; }
#tasas-monedas td.pos { color:#0b7a3b; }
#tasas-monedas td.neg { color:#b42318; }
#tasas-monedas td.nd { color:#8b95a1; }
#tasas-monedas .cm-avisos { margin:12px 0; padding:10px 12px; background:#fff8e8; border:1px solid #f0e0b8; border-radius:8px; }
#tasas-monedas .cm-avisos ul { margin:0; padding-left:18px; }
#tasas-monedas svg { width:100%; height:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; }
#tasas-monedas .cm-leyenda { display:flex; flex-wrap:wrap; gap:8px 14px; margin:6px 0 0; font-size:12px; }
#tasas-monedas .cm-muestra { display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:4px; vertical-align:-2px; }
"""
_COLORES = {"EE. UU.": "#1f4e79", "Alemania": "#548235", "Reino Unido": "#833c0c"}


def fragmento_tasas_monedas(tablero: TableroTasasMonedas) -> str:
    """Bloque que va después de la memoria."""
    corte = html.escape(fecha_corta(tablero.corte))
    return f"""<div id="tasas-monedas">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Curvas de tasas y monedas</h2>
  <p class="cm-sub">Al {corte} · generado {html.escape(tablero.generado)}</p>
  <h3>Curvas de tasas</h3>
  <p class="cm-nota">Nivel de hoy, en porcentaje, y cambio en puntos básicos desde el inicio del año. Si un plazo no está en la fuente, la celda es n/d.</p>
  {_tabla_curvas(tablero)}
  <h3>Curva de hoy y la de inicio de año</h3>
  {_curvas_svg(tablero)}
  <h3>Evolución del 10 años</h3>
  {_historia_svg(tablero)}
  <h3>Monedas frente al dólar</h3>
  <p class="cm-nota">El cambio es el del valor de la moneda en dólares. Positivo: esa moneda se apreció frente al USD. Los pares inversos de Yahoo (USDJPY=X y similares) se invierten para dejarlos en dólares por unidad.</p>
  {_tabla_monedas(tablero)}
  <h3>Matriz cruzada</h3>
  <p class="cm-nota">Periodo {html.escape(tablero.periodo)}. Cada celda es el cambio del valor de la moneda de la fila medido en la moneda de la columna. La diagonal es cero.</p>
  {_matriz(tablero)}
  <h3>ETFs internacionales sin cobertura</h3>
  <p class="cm-nota">Retorno local aproximado = (1 + retorno en USD) / (1 + efecto moneda) − 1. Usa la moneda principal del ETF, no todas las divisas del índice. El producto de los dos retornos queda dentro de esa cuenta.</p>
  {_tabla_etfs(tablero)}
  <p class="cm-nota">{html.escape(" ".join(NOTAS_SIN_SPLIT))}</p>
  {_avisos(tablero.avisos)}
</div>
</div>"""


def _tabla_curvas(tablero: TableroTasasMonedas) -> str:
    cabeza = "".join(f"<th>{plazo} años</th><th>Δ pb</th>" for plazo in (2, 5, 10, 30))
    filas = "\n".join(_fila_curva(curva) for curva in tablero.curvas)
    return (
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
        f"<th>País</th><th>Fuente</th>{cabeza}</tr></thead><tbody>\n{filas}\n</tbody></table></div>"
    )


def _fila_curva(curva) -> str:
    celdas = []
    for punto in curva.puntos:
        celdas.append(f"<td class=\"{_nd(punto.nivel)}\">{html.escape(_pct_nivel(punto.nivel))}</td>")
        celdas.append(f"<td class=\"{_signo(punto.cambio_pb)}\">{html.escape(_pb(punto.cambio_pb))}</td>")
    return (
        f"<tr><td>{html.escape(curva.pais)}</td>"
        f"<td>{html.escape(curva.fuente + ', ' + curva.frecuencia)}</td>"
        f"{''.join(celdas)}</tr>"
    )


def _tabla_monedas(tablero: TableroTasasMonedas) -> str:
    cabeza = "".join(f"<th>{html.escape(columna.etiqueta)}</th>" for columna in tablero.columnas)
    filas = []
    for fila in tablero.monedas:
        valores = dict(fila.cambios)
        celdas = "".join(
            f"<td class=\"{_signo(valores.get(columna.clave))}\">{html.escape(_ret(valores.get(columna.clave)))}</td>"
            for columna in tablero.columnas
        )
        filas.append(f"<tr><td>{html.escape(fila.codigo)} · {html.escape(fila.nombre)}</td>{celdas}</tr>")
    return (
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr><th>Moneda</th>'
        f"{cabeza}</tr></thead><tbody>\n" + "\n".join(filas) + "\n</tbody></table></div>"
    )


def _matriz(tablero: TableroTasasMonedas) -> str:
    cabeza = "".join(f"<th>{html.escape(codigo)}</th>" for codigo in tablero.columnas_matriz)
    filas = []
    for codigo, celdas in tablero.matriz:
        pintadas = "".join(
            f"<td class=\"{_signo(valor)}\">{html.escape(_ret(valor))}</td>" for valor in celdas
        )
        filas.append(f"<tr><td>{html.escape(codigo)}</td>{pintadas}</tr>")
    return (
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr><th></th>'
        f"{cabeza}</tr></thead><tbody>\n" + "\n".join(filas) + "\n</tbody></table></div>"
    )


def _tabla_etfs(tablero: TableroTasasMonedas) -> str:
    filas = []
    for fila in tablero.etfs:
        nota = f" <span class=\"cm-nota\">{html.escape(fila.nota)}</span>" if fila.nota else ""
        filas.append(
            "<tr>"
            f"<td>{html.escape(fila.etiqueta)} · {html.escape(fila.ticker)}{nota}</td>"
            f"<td>{html.escape(fila.moneda)}</td>"
            f"<td class=\"{_signo(fila.retorno_usd)}\">{html.escape(_ret(fila.retorno_usd))}</td>"
            f"<td class=\"{_signo(fila.efecto_moneda)}\">{html.escape(_ret(fila.efecto_moneda))}</td>"
            f"<td class=\"{_signo(fila.retorno_local)}\">{html.escape(_ret(fila.retorno_local))}</td>"
            "</tr>"
        )
    return (
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
        "<th>ETF</th><th>Moneda</th><th>Retorno en USD</th><th>Efecto moneda</th><th>Retorno local aprox.</th>"
        "</tr></thead><tbody>\n" + "\n".join(filas) + "\n</tbody></table></div>"
    )


def _curvas_svg(tablero: TableroTasasMonedas) -> str:
    trazos = []
    for curva in tablero.curvas:
        hoy = [(punto.plazo, punto.nivel) for punto in curva.puntos if punto.nivel is not None]
        inicio = [
            (punto.plazo, punto.nivel - punto.cambio_pb / 100.0)
            for punto in curva.puntos
            if punto.nivel is not None and punto.cambio_pb is not None
        ]
        color = _COLORES.get(curva.pais, "#1f2a44")
        if len(hoy) >= 2:
            trazos.append((f"{curva.pais} · hoy", hoy, color, False))
        if len(inicio) >= 2:
            trazos.append((f"{curva.pais} · inicio de año", inicio, color, True))
    if not trazos:
        return "<p>n/d</p>"
    return _svg_trazos(trazos)


def _historia_svg(tablero: TableroTasasMonedas) -> str:
    series = {curva.pais: curva.camino for curva in tablero.curvas if len(curva.camino) >= 2}
    if not series:
        return "<p>n/d</p>"
    return _svg_tiempo(series)


def _svg_trazos(trazos: list[tuple]) -> str:
    xs = [x for _nombre, puntos, _color, _raya in trazos for x, _y in puntos]
    ys = [y for _nombre, puntos, _color, _raya in trazos for _x, y in puntos]
    return _dibujo(trazos, min(xs), max(xs), min(ys), max(ys))


def _svg_tiempo(series: dict) -> str:
    fechas = [fecha for puntos in series.values() for fecha, _y in puntos]
    ys = [y for puntos in series.values() for _f, y in puntos]
    orden = sorted(set(fechas))
    indice = {fecha: i for i, fecha in enumerate(orden)}
    trazos = [
        (nombre, [(indice[fecha], nivel) for fecha, nivel in puntos], _COLORES.get(nombre, "#1f2a44"), False)
        for nombre, puntos in series.items()
    ]
    return _dibujo(trazos, 0, max(indice.values()), min(ys), max(ys))


def _dibujo(trazos, xmin, xmax, ymin, ymax) -> str:
    if xmax == xmin:
        xmax += 1
    if ymax == ymin:
        ymin, ymax = ymin - 0.1, ymax + 0.1
    ancho, alto, margen = 720.0, 220.0, 28.0

    def x(valor):
        return margen + (ancho - 2 * margen) * ((valor - xmin) / (xmax - xmin))

    def y(valor):
        return margen + (alto - 2 * margen) * (1 - (valor - ymin) / (ymax - ymin))

    lineas = []
    for _nombre, puntos, color, raya in trazos:
        coords = " ".join(f"{x(px):.1f},{y(py):.1f}" for px, py in puntos)
        trazo = ' stroke-dasharray="5 4"' if raya else ""
        lineas.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2"{trazo} points="{coords}"/>'
        )
    leyenda = "".join(
        f'<span><i class="cm-muestra" style="background:{color}"></i>{html.escape(nombre)}</span>'
        for nombre, _puntos, color, _raya in trazos
    )
    return (
        f'<svg viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img">'
        + "".join(lineas)
        + f'</svg><p class="cm-leyenda">{leyenda}</p>'
    )


def _avisos(avisos: tuple[str, ...]) -> str:
    if not avisos:
        return ""
    items = "\n".join(f"<li>{html.escape(aviso)}</li>" for aviso in avisos)
    return f'<div class="cm-avisos"><strong>Avisos</strong><ul>\n{items}\n</ul></div>'


def _pct_nivel(valor: float | None) -> str:
    return "n/d" if valor is None else f"{valor:.2f}%"


def _pb(valor: float | None) -> str:
    return "n/d" if valor is None else f"{valor:+.0f}"


def _ret(valor: float | None) -> str:
    return "n/d" if valor is None else f"{valor:+.1%}"


def _nd(valor) -> str:
    return "nd" if valor is None else ""


def _signo(valor: float | None) -> str:
    if valor is None:
        return "nd"
    if valor > 0:
        return "pos"
    if valor < 0:
        return "neg"
    return ""
