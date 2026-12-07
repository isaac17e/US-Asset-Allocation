# Limitations

[README](../README.md) · [Data sources](fuentes_de_datos.md) · [Credit](credito.md) · [Market context](contexto_mercado.md)

## Disclaimer

This project is for **educational and research purposes only** and is **not investment advice**, an offer, or a solicitation to buy or sell any security. Model outputs depend on third-party data that may be incomplete or delayed, and on assumptions that may not hold. Past performance does not guarantee future results. You are solely responsible for any investment decision; consult a licensed financial professional first. The software is provided "as is", without warranty of any kind.

Synthetic ratings are a quantitative proxy and do not replace S&P, Moody's or Fitch ratings. Third-party data providers are not affiliated with or endorsing this project.

## License

[MIT](../LICENSE) © 2026 Isaac Echeverri. The license covers this code only; data from third-party providers remains subject to their own terms.

## Data

This repository ships code only: no market data and no credentials. Data returned by Financial Modeling Prep, FRED, Polygon / Massive and Yahoo Finance is subject to their terms of use: do not commit or redistribute it. The [`.gitignore`](../.gitignore) already excludes the generated reports and the `pipeline/` folder. Keys are masked in logs and error messages (`redact_secrets` in [`fmp_client.py`](../fmp_client.py)).

Some FMP endpoints depend on the plan. If one is unavailable the script disables it and uses neutral or fallback values.

FRED has published only about three years of the ICE BofA OAS series since April 2026, so the 5-to-10-year percentile on those series is `n/d` until the history reaches five years, and the report says so. The Treasury series still have a long history.

A failed ticker or FRED series is named in the market-context report and in the log; the report is still written. The same is true of a missing previous run: the memory block says **Sin corrida anterior**.

The memory block's "how the previous portfolio would have done" line is a simulation without costs. It does not recompute the optimizer or the credit screen.

The rules-based **Resumen** has no house view. The box **Visión de Isaac: (por completar)** stays empty until `USAA_VISION_ISAAC` or `USAA_VISION_ARCHIVO` fills it.

## Synthetic ratings and the "IG" label

Synthetic ratings in `Corp_FR_Optimization.py` are a quantitative proxy. Issuers rated below BBB- survive only if the rating selection includes them. The old README called the pipeline "IG corporate bonds"; the file can select high-yield letters when `RATING_SELECTION` says so. See [texto a revisar](texto_a_revisar.md) and [crédito](credito.md).
