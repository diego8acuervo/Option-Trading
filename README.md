# Option Trading

Simuladores de estrategias de opciones (para una serie en Substack) y skills de Claude Code para trabajar con datos y órdenes de opciones vía Interactive Brokers.

## Estructura

- `notebooks/` — notebooks de simulación de estrategias, construidos sobre `aqmRisk.py` (Black-Scholes, Monte Carlo, stats de riesgo) y datos en vivo de Interactive Brokers.
  - `PMCC Simulator.ipynb` — Poor Man's Covered Call sobre un universo de acciones.
  - `Risk Reversal Simulator.ipynb` — Risk Reversal (long call OTM + short put OTM) sobre AAPL, con cadena de opciones e IV en vivo desde IBKR.
- `.claude/skills/` — skills de Claude Code para este repo.
  - `option_data_ib/` — referencia de contratos de opciones de IBKR, estructura de la API y arquitectura eficiente para consumir esos datos. Base de conocimiento para la futura skill `option_trader` (posteo/modificación/cancelación de órdenes límite y de mercado, con troubleshooting de errores comunes).

## Notas

Los notebooks requieren TWS o IB Gateway corriendo localmente con la API habilitada (puerto `7496` live / `7497` paper) para las secciones que traen datos en vivo.
