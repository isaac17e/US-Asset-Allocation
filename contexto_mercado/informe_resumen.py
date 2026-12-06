"""HTML del resumen automático. Va antes del tablero de retornos."""

from __future__ import annotations

import html

from contexto_mercado.resumen import ENV_CORR, ENV_ENSANCHE, ENV_SALTO_VIX, Resumen

_ESTILO = """
#resumen-mercado { background:#f6f7f9; color:#1b2430; font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
#resumen-mercado * { box-sizing:border-box; }
#resumen-mercado .cm-card { max-width:1200px; margin:0 auto; padding:18px 16px 8px; }
#resumen-mercado h2 { margin:0 0 8px; font-size:22px; }
#resumen-mercado ul { margin:0 0 12px; padding-left:18px; }
#resumen-mercado li { margin:0 0 6px; }
#resumen-mercado .cm-vision { background:#fff; border:1px dashed #9aa6b2; border-radius:10px; min-height:64px; padding:12px 14px; margin:0 0 8px; }
#resumen-mercado .cm-vision strong { display:block; margin-bottom:4px; }
#resumen-mercado .cm-vacio { color:#8b95a1; }
#resumen-mercado .cm-nota { color:#5b6675; font-size:12.5px; margin:0; }
"""


def fragmento_resumen(resumen: Resumen) -> str:
    """Bloque de arriba del informe: frases automáticas y el espacio de Isaac."""
    if resumen.frases:
        items = "\n".join(f"    <li>{html.escape(frase)}</li>" for frase in resumen.frases)
        lista = f'  <ul id="resumen-frases">\n{items}\n  </ul>'
    else:
        lista = '  <p id="resumen-frases">No hay datos suficientes para describir el periodo.</p>'
    if resumen.vision:
        vision = html.escape(resumen.vision).replace("\n", "<br>")
        caja = f'<div class="cm-vision" id="vision-isaac"><strong>Visión de Isaac:</strong>{vision}</div>'
    else:
        caja = (
            '<div class="cm-vision" id="vision-isaac"><strong>Visión de Isaac:</strong>'
            '<span class="cm-vacio">(por completar)</span></div>'
        )
    umbrales = resumen.umbrales
    nota = (
        f"Umbrales de estas frases: un margen se ensancha o se estrecha desde {umbrales.ensanche_pb:.0f} pb "
        f"({ENV_ENSANCHE}); el VIX salta desde {umbrales.salto_vix:.0f} puntos ({ENV_SALTO_VIX}); "
        f"la correlación pasa el umbral desde {umbrales.corr_extremo:.2f} en valor absoluto ({ENV_CORR}). "
        "Solo describen los números de los bloques de abajo."
    )
    return f"""<div id="resumen-mercado">
<style>{_ESTILO}</style>
<div class="cm-card">
  <h2>Resumen</h2>
{lista}
  {caja}
  <p class="cm-nota">{html.escape(nota)}</p>
</div>
</div>"""
