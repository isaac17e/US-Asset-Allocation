"""Contexto de mercado que se antepone a los informes de asignación.

Punto 1: tablero «Cómo le fue al mercado» (retornos por región, sector,
estilo, bonos, bienes raíces y materias primas).

Los puntos 2 a 6 entran como módulos hermanos y se concatenan en
``informe.componer_fragmentos``, sin tocar el optimizador ni el crédito:

- márgenes de crédito (FRED)
- correlación acciones-bonos con VIX
- memoria entre corridas
- resumen automático
- curvas de Alemania y Reino Unido, con matriz de monedas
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
