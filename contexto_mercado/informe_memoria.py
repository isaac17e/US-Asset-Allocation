"""HTML de la memoria entre corridas. Sin CDN."""

from __future__ import annotations

import html

from contexto_mercado.memoria import (
    BENCHMARK_ACCIONES,
    BENCHMARK_BONOS,
    PESO_ACCIONES,
    PESO_BONOS,
    TableroMemoria,
)
from contexto_mercado.periodos import fecha_corta

_ESTILO = """
#memoria-corridas { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#memoria-corridas * { box-sizing:border-box; }
#memoria-corridas .cm-card { max-width:1200px; margin:0 auto; padding:8px 16px 18px; }
#memoria-corridas h2 { margin:12px 0 4px; font-size:22px; }
#memoria-corridas h3 { margin:16px 0 6px; font-size:15px; }
#memoria-corridas h4 { margin:12px 0 4px; font-size:14px; }
#memoria-corridas .cm-sub, #memoria-corridas .cm-nota { color:#5b6675; }
#memoria-corridas .cm-nota { font-size:12.5px; margin:8px 0 12px; }
#memoria-corridas .cm-scroll { overflow-x:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; margin:0 0 10px; }
#memoria-corridas table.cm-tabla { border-collapse:collapse; width:100%; font-size:13px; }
#memoria-corridas table.cm-tabla th, #memoria-corridas table.cm-tabla td { padding:6px 10px; border-bottom:1px solid #e3e6eb; text-align:right; white-space:nowrap; }
#memoria-corridas table.cm-tabla thead th { background:#1f2a44; color:#fff; font-weight:600; }
#memoria-corridas table.cm-tabla th:first-child, #memoria-corridas table.cm-tabla td:first-child,
#memoria-corridas table.cm-tabla th:nth-child(2), #memoria-corridas table.cm-tabla td:nth-child(2) { text-align:left; }
#memoria-corridas td.pos { color:#0b7a3b; background:#e8f6ee; }
#memoria-corridas td.neg { color:#b42318; background:#fdecea; }
#memoria-corridas td.nd { color:#8b95a1; }
#memoria-corridas .cm-leyenda { display:flex; flex-wrap:wrap; gap:8px 14px; margin:6px 0 0; font-size:12px; }
#memoria-corridas .cm-muestra { display:inline-block; width:12px; height:12px; border-radius:2px; margin-right:4px; vertical-align:-2px; }
#memoria-corridas .cm-avisos { margin:12px 0; padding:10px 12px; background:#fff8e8; border:1px solid #f0e0b8; border-radius:8px; }
#memoria-corridas .cm-avisos ul { margin:0; padding-left:18px; }
#memoria-corridas svg { width:100%; height:auto; background:#fff; border:1px solid #e3e6eb; border-radius:10px; }
"""

_COLORES = {"Portafolio": "#1f4e79", "SPY": "#833c0c", "60/40": "#548235"}
_NOMBRE_METRICA = {
    "expected_return": "Retorno esperado",
    "volatility": "Volatilidad",
    "sharpe": "Sharpe",
}


def fragmento_memoria(tablero: TableroMemoria) -> str:
    """Bloque que va después de la correlación y el VIX."""
    corte = html.escape(fecha_corta(tablero.corte))
    avisos = _avisos(tablero.avisos)
    return f"""<div id="memoria-corridas">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Memoria entre corridas</h2>
  <p class="cm-sub">Al {corte} · generado {html.escape(tablero.generado)}</p>
  <p class="cm-nota">Historial en {html.escape(tablero.carpeta)}. Fecha, perfil, pesos y métricas salen de los JSON que el pipeline ya guardó; no se recalculan. El pipeline escribe ese JSON después de armar el informe, así que la corrida en curso entra al volver a generar este bloque.</p>
  {_guardadas(tablero)}
  <h3>Qué cambió frente a la corrida anterior</h3>
  {_cambios(tablero)}
  <h3>Cómo le habría ido al portafolio recomendado anterior</h3>
  {_desempeno(tablero)}
  {avisos}
</div>
</div>"""


def _guardadas(tablero: TableroMemoria) -> str:
    if not tablero.etf and not tablero.credito:
        return ""
    bloques = []
    if tablero.etf:
        filas = "\n".join(_fila_etf(corrida) for corrida in tablero.etf)
        bloques.append(
            "<h3>Corridas de ETFs guardadas</h3>"
            '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
            "<th>Fecha</th><th>Perfil</th><th>Pesos</th><th>Retorno esperado</th><th>Volatilidad</th><th>Sharpe</th>"
            f"</tr></thead><tbody>\n{filas}\n</tbody></table></div>"
        )
    if tablero.credito:
        filas = "\n".join(_fila_credito(corrida) for corrida in tablero.credito)
        bloques.append(
            "<h3>Corridas de crédito guardadas</h3>"
            '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
            "<th>Fecha</th><th>Emisores</th><th>Tasas mínimas</th>"
            f"</tr></thead><tbody>\n{filas}\n</tbody></table></div>"
        )
    return "\n".join(bloques)


def _cambios(tablero: TableroMemoria) -> str:
    partes = []
    if tablero.cambios_etf:
        partes.extend(_cambio_etf(cambio) for cambio in tablero.cambios_etf)
    elif tablero.etf:
        cantidad = len(tablero.etf)
        texto = "corrida guardada" if cantidad == 1 else "corridas guardadas"
        partes.append(
            "<p>Sin corrida anterior.</p>"
            f"<p class=\"cm-nota\">Hay {cantidad} {texto} de ETFs. "
            "Hace falta una segunda del mismo perfil para comparar.</p>"
        )
    else:
        partes.append("<p>Sin corrida anterior.</p>")
    partes.append("<h4>Crédito</h4>")
    if tablero.cambio_credito is None:
        partes.append("<p>Sin corrida anterior.</p>")
    else:
        partes.append(_cambio_credito(tablero))
    return "\n".join(partes)


def _cambio_etf(cambio) -> str:
    titulo = html.escape(_perfil(cambio.perfil, cambio.perfil_inversion))
    fechas = f"{html.escape(fecha_corta(cambio.anterior))} → {html.escape(fecha_corta(cambio.actual))}"
    integrantes = (
        f"<p>Entran: {html.escape(_lista(cambio.entran) or 'ninguno')}. "
        f"Salen: {html.escape(_lista(cambio.salen) or 'ninguno')}.</p>"
    )
    filas = "\n".join(
        "<tr>"
        f"<td>{html.escape(ticker)}</td>"
        f"<td>{_peso(antes) if antes else '—'}</td><td>{_peso(ahora) if ahora else '—'}</td>"
        f"<td class=\"{_clase(delta)}\">{html.escape(_pp(delta))}</td></tr>"
        for ticker, antes, ahora, delta in cambio.cambios
    )
    tabla = ""
    if filas:
        tabla = (
            '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
            "<th>ETF</th><th>Antes</th><th>Ahora</th><th>Cambio</th>"
            f"</tr></thead><tbody>\n{filas}\n</tbody></table></div>"
        )
    metricas = "\n".join(_fila_metrica(clave, antes, ahora, delta) for clave, antes, ahora, delta in cambio.metricas)
    return (
        f"<h4>{titulo}</h4><p class=\"cm-nota\">{fechas}</p>{integrantes}{tabla}"
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
        "<th>Métrica</th><th>Antes</th><th>Ahora</th><th>Cambio</th>"
        f"</tr></thead><tbody>\n{metricas}\n</tbody></table></div>"
    )


def _cambio_credito(tablero: TableroMemoria) -> str:
    cambio = tablero.cambio_credito
    fechas = f"{html.escape(fecha_corta(cambio.anterior))} → {html.escape(fecha_corta(cambio.actual))}"
    integrantes = (
        f"<p>Entran: {html.escape(_lista(cambio.entran) or 'ninguno')}. "
        f"Salen: {html.escape(_lista(cambio.salen) or 'ninguno')}.</p>"
    )
    filas = "\n".join(
        "<tr>"
        f"<td>{html.escape(ticker)}</td><td>{html.escape(f'{plazo}Y' if plazo != '—' else '—')}</td>"
        f"<td class=\"{_clase_nivel(antes)}\">{html.escape(_yield(antes))}</td>"
        f"<td class=\"{_clase_nivel(ahora)}\">{html.escape(_yield(ahora))}</td>"
        f"<td class=\"{_clase(delta)}\">{html.escape(_pp(delta, 2))}</td></tr>"
        for ticker, plazo, antes, ahora, delta in cambio.minimos
    )
    tabla = "<p>Sin tasas mínimas guardadas para comparar.</p>"
    if filas:
        tabla = (
            '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
            "<th>Emisor</th><th>Plazo</th><th>Mínimo anterior</th><th>Mínimo actual</th><th>Cambio</th>"
            f"</tr></thead><tbody>\n{filas}\n</tbody></table></div>"
        )
    return f"<p class=\"cm-nota\">{fechas}</p>{integrantes}{tabla}"


def _desempeno(tablero: TableroMemoria) -> str:
    if not tablero.simulaciones:
        return "<p>Sin corrida anterior.</p>"
    filas = "\n".join(_fila_simulacion(fila) for fila in tablero.simulaciones)
    graficos = "\n".join(_grafico(fila) for fila in tablero.simulaciones if fila.camino)
    mezcla = f"{PESO_ACCIONES:.0%} {BENCHMARK_ACCIONES} y {PESO_BONOS:.0%} {BENCHMARK_BONOS}"
    return (
        "<p class=\"cm-nota\">Simulación sin costos. Buy-and-hold aplica los pesos guardados a los cierres "
        "ajustados de Yahoo desde la fecha de esa corrida hasta el corte, sin volver a balancear. El rebalanceo "
        f"mensual vuelve a esos pesos el primer día hábil de cada mes. SPY es el benchmark de acciones. "
        f"60/40 es {html.escape(mezcla)}. No incluye comisiones, impuestos ni slippage.</p>"
        '<div class="cm-scroll"><table class="cm-tabla"><thead><tr>'
        "<th>Fecha</th><th>Perfil</th><th>Buy-and-hold</th><th>Rebalanceo mensual</th>"
        "<th>SPY</th><th>60/40 buy-and-hold</th><th>60/40 rebalanceo</th>"
        f"</tr></thead><tbody>\n{filas}\n</tbody></table></div>{graficos}"
    )


def _fila_etf(corrida) -> str:
    metricas = dict(corrida.metricas)
    return (
        f"<tr><td>{html.escape(fecha_corta(corrida.fecha))}</td>"
        f"<td>{html.escape(_perfil(corrida.perfil, corrida.perfil_inversion))}</td>"
        f"<td>{html.escape(_pesos(corrida.pesos))}</td>"
        f"<td>{html.escape(_nivel_metrica('expected_return', metricas.get('expected_return')))}</td>"
        f"<td>{html.escape(_nivel_metrica('volatility', metricas.get('volatility')))}</td>"
        f"<td>{html.escape(_nivel_metrica('sharpe', metricas.get('sharpe')))}</td></tr>"
    )


def _fila_credito(corrida) -> str:
    emisores = ", ".join(
        f"{ticker} ({nombre})" if nombre else ticker for ticker, nombre in corrida.emisores
    )
    if not corrida.minimos:
        tasas = "n/d"
    else:
        tasas = "; ".join(
            f"{ticker} " + ", ".join(f"{plazo}Y {_yield(valor)}" for plazo, valor in plazos)
            for ticker, plazos in corrida.minimos
        )
    return (
        f"<tr><td>{html.escape(fecha_corta(corrida.fecha))}</td>"
        f"<td>{html.escape(emisores)}</td><td class=\"{'nd' if tasas == 'n/d' else ''}\">{html.escape(tasas)}</td></tr>"
    )


def _fila_metrica(clave: str, antes, ahora, delta) -> str:
    if clave == "sharpe":
        cambio = "n/d" if delta is None else f"{delta:+.2f}"
    else:
        cambio = _pp(delta)
    return (
        f"<tr><td>{html.escape(_NOMBRE_METRICA[clave])}</td>"
        f"<td class=\"{_clase_nivel(antes)}\">{html.escape(_nivel_metrica(clave, antes))}</td>"
        f"<td class=\"{_clase_nivel(ahora)}\">{html.escape(_nivel_metrica(clave, ahora))}</td>"
        f"<td class=\"{_clase(delta)}\">{html.escape(cambio)}</td></tr>"
    )


def _fila_simulacion(fila) -> str:
    celdas = (
        _retorno(fila.buy_hold), _retorno(fila.rebalanceo), _retorno(fila.spy),
        _retorno(fila.mezcla_buy_hold), _retorno(fila.mezcla_rebalanceo),
    )
    pintadas = "".join(f"<td class=\"{_clase(valor)}\">{html.escape(texto)}</td>" for valor, texto in celdas)
    return (
        f"<tr><td>{html.escape(fecha_corta(fila.fecha))}</td><td>{html.escape(fila.perfil)}</td>{pintadas}</tr>"
    )


def _grafico(fila) -> str:
    camino = fila.camino
    if len(camino) < 2:
        return ""
    series = {
        "Portafolio": [punto[1] for punto in camino],
        "SPY": [punto[2] for punto in camino],
        "60/40": [punto[3] for punto in camino],
    }
    finitos = [valor for valores in series.values() for valor in valores if valor is not None]
    if len(finitos) < 2:
        return ""
    bajo, alto = min(finitos), max(finitos)
    if alto == bajo:
        bajo, alto = bajo - 1.0, alto + 1.0
    ancho, alto_px, margen = 720.0, 200.0, 16.0
    n = len(camino)

    def x(i: int) -> float:
        return margen + (ancho - 2 * margen) * (i / (n - 1))

    def y(valor: float) -> float:
        return margen + (alto_px - 2 * margen) * (1 - (valor - bajo) / (alto - bajo))

    lineas = []
    for nombre, valores in series.items():
        if all(valor is None for valor in valores):
            continue
        lineas.append(f'<polyline fill="none" stroke="{_COLORES[nombre]}" stroke-width="2" points="{_tramos(valores, x, y)}"/>')
    leyenda = "".join(
        f'<span><i class="cm-muestra" style="background:{color}"></i>{html.escape(nombre)}</span>'
        for nombre, color in _COLORES.items()
    )
    titulo = html.escape(f"{fila.perfil} · desde {fecha_corta(fila.fecha)} · índice 100 · buy-and-hold")
    return (
        f"<h4>{titulo}</h4>"
        f'<svg viewBox="0 0 {ancho:.0f} {alto_px:.0f}" role="img">'
        f'<title>{titulo}. Simulación sin costos.</title>'
        + "".join(lineas)
        + f"</svg><p class=\"cm-leyenda\">{leyenda}</p>"
    )


def _tramos(valores: list[float | None], x, y) -> str:
    puntos = []
    for i, valor in enumerate(valores):
        if valor is None:
            continue
        puntos.append(f"{x(i):.1f},{y(valor):.1f}")
    return " ".join(puntos)


def _perfil(perfil: str, inversion: str | None) -> str:
    if inversion and inversion != perfil:
        return f"{perfil} ({inversion})"
    return perfil


def _pesos(pesos) -> str:
    return ", ".join(f"{ticker} {_peso(peso)}" for ticker, peso in pesos)


def _peso(valor: float) -> str:
    return f"{valor:.1%}"


def _lista(tickers: tuple[str, ...]) -> str:
    return ", ".join(tickers)


def _nivel_metrica(clave: str, valor: float | None) -> str:
    if valor is None:
        return "n/d"
    if clave == "sharpe":
        return f"{valor:.2f}"
    return f"{valor:.1%}"


def _yield(valor: float | None) -> str:
    if valor is None:
        return "n/d"
    return f"{valor:.2%}"


def _pp(delta: float | None, decimales: int = 1) -> str:
    if delta is None:
        return "n/d"
    return f"{delta * 100:+.{decimales}f} pp"


def _retorno(valor: float | None) -> tuple[float | None, str]:
    if valor is None:
        return None, "n/d"
    return valor, f"{valor:+.1%}"


def _clase(valor: float | None) -> str:
    if valor is None:
        return "nd"
    if valor > 0:
        return "pos"
    if valor < 0:
        return "neg"
    return ""


def _clase_nivel(valor: float | None) -> str:
    return "nd" if valor is None else ""


def _avisos(avisos: tuple[str, ...]) -> str:
    if not avisos:
        return ""
    items = "\n".join(f"<li>{html.escape(aviso)}</li>" for aviso in avisos)
    return f'<div class="cm-avisos"><strong>Avisos</strong><ul>\n{items}\n</ul></div>'
