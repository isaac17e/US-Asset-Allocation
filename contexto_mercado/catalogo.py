"""Universo del tablero de retornos.

Casi todos los tickers salen de ``MASTER_ETF_LIST`` en ``US Asset Manager.py``.
La única incorporación es EWU (Reino Unido): la lista maestra no tiene un
ETF de esa plaza. Las megatendencias (SMH, ARKK, IBB, …) no entran: no son
región, sector GICS, estilo, bonos, bienes raíces ni materias primas.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SerieMercado:
    """Una fila del tablero: grupo visible, etiqueta en español y ticker."""

    grupo: str
    etiqueta: str
    ticker: str
    proxy: bool = False
    nota: str = ""


GRUPOS: tuple[str, ...] = (
    "Región",
    "Sector",
    "Estilo",
    "Bonos",
    "Bienes raíces",
    "Materias primas",
)

# Notas que se imprimen una sola vez al pie, no en cada fila.
_NOTA_LARGE = (
    "Large cap es SPY (S&P 500), el mismo ETF de la fila EE.UU. "
    "La lista maestra no trae un Russell 1000 aparte; small cap es IWM (Russell 2000)."
)
_NOTA_EWU = (
    "La lista maestra no tiene un ETF del Reino Unido. "
    "EWU (iShares MSCI United Kingdom) es un proxy líquido con precios gratis en Yahoo."
)
_NOTA_VNQ = "VNQ es el índice de REITs de EE.UU. El sector inmobiliario del GICS está en XLRE."

CATALOGO: tuple[SerieMercado, ...] = (
    SerieMercado("Región", "EE.UU.", "SPY"),
    SerieMercado("Región", "Europa desarrollada", "VGK"),
    SerieMercado("Región", "Reino Unido", "EWU", proxy=True, nota=_NOTA_EWU),
    SerieMercado("Región", "Japón", "EWJ"),
    SerieMercado("Región", "China", "FXI"),
    SerieMercado("Región", "India", "INDA"),
    SerieMercado("Región", "Brasil", "EWZ"),
    SerieMercado("Región", "Desarrollados ex-EE.UU.", "EFA"),
    SerieMercado("Región", "Emergentes", "EEM"),
    SerieMercado("Sector", "Tecnología", "XLK"),
    SerieMercado("Sector", "Financiero", "XLF"),
    SerieMercado("Sector", "Salud", "XLV"),
    SerieMercado("Sector", "Energía", "XLE"),
    SerieMercado("Sector", "Industrial", "XLI"),
    SerieMercado("Sector", "Consumo discrecional", "XLY"),
    SerieMercado("Sector", "Consumo básico", "XLP"),
    SerieMercado("Sector", "Servicios públicos", "XLU"),
    SerieMercado("Sector", "Materiales", "XLB"),
    SerieMercado("Sector", "Inmobiliario", "XLRE"),
    SerieMercado("Sector", "Comunicaciones", "XLC"),
    SerieMercado("Estilo", "Crecimiento", "VUG"),
    SerieMercado("Estilo", "Valor", "VTV"),
    SerieMercado("Estilo", "Small cap", "IWM"),
    SerieMercado("Estilo", "Large cap", "SPY", nota=_NOTA_LARGE),
    SerieMercado("Estilo", "Momentum", "MTUM"),
    SerieMercado("Estilo", "Calidad", "QUAL"),
    SerieMercado("Estilo", "Mínima volatilidad", "USMV"),
    SerieMercado("Bonos", "Tesoro largo", "TLT"),
    SerieMercado("Bonos", "Tesoro intermedio", "IEF"),
    SerieMercado("Bonos", "Tesoro corto", "SHY"),
    SerieMercado("Bonos", "Agregado EE.UU.", "AGG"),
    SerieMercado("Bonos", "Crédito investment grade", "LQD"),
    SerieMercado("Bonos", "High yield", "HYG"),
    SerieMercado("Bonos", "TIPS", "TIP"),
    SerieMercado("Bonos", "Deuda emergente", "EMB"),
    SerieMercado("Bienes raíces", "REITs EE.UU.", "VNQ", nota=_NOTA_VNQ),
    SerieMercado("Materias primas", "Oro", "GLD"),
    SerieMercado("Materias primas", "Plata", "SLV"),
    SerieMercado("Materias primas", "Petróleo", "USO"),
    SerieMercado("Materias primas", "Canasta", "DBC"),
)


def tickers_unicos(catalogo: tuple[SerieMercado, ...] | list[SerieMercado] = CATALOGO) -> tuple[str, ...]:
    """Tickers en el orden del catálogo, sin repetir (SPY está en región y en estilo)."""
    return tuple(dict.fromkeys(serie.ticker for serie in catalogo))
