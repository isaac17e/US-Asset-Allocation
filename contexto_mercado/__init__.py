"""Contexto de mercado que se antepone a los informes de asignación.

Punto 1: tablero «Cómo le fue al mercado» (retornos por región, sector,
estilo, bonos, bienes raíces y materias primas).

Punto 2: márgenes de crédito FRED (nivel, cambios, percentil y evolución),
detrás del tablero de retornos. El ajuste del yield mínimo del screener
vive en ``ajuste_oas`` y se corre con ``python -m contexto_mercado.credito_oas``.

Punto 3: correlación SPY–IEF / SPY–TLT y VIX, detrás de los márgenes.

Punto 4: memoria entre corridas, detrás de la correlación. Lee los JSON y el
HTML que el pipeline ya guardó.

Punto 5: resumen automático arriba del informe, antes de los retornos.
Reglas fijas sobre los bloques 1 a 4, sin modelo de lenguaje. El punto 6
le añade una frase sobre el dólar frente a la canasta de monedas.

Punto 6: curvas de Alemania y Reino Unido junto a la de EE. UU., y la
matriz de monedas de los ETFs internacionales sin cobertura.
"""

from contexto_mercado.catalogo import CATALOGO, tickers_unicos
from contexto_mercado.enganche import anteponer_si_activo, insertar_en_html, quitar_tablero
from contexto_mercado.informe import componer_fragmentos

__all__ = [
    "CATALOGO",
    "anteponer_si_activo",
    "componer_fragmentos",
    "insertar_en_html",
    "quitar_tablero",
    "tickers_unicos",
]
