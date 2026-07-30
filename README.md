# Option Trading

Simuladores de estrategias de opciones (para una serie en Substack) y skills de Claude Code para trabajar con datos y órdenes de opciones vía Interactive Brokers.

## Estructura

- `notebooks/` — notebooks de simulación de estrategias, construidos sobre `aqmRisk.py` (Black-Scholes, Monte Carlo, stats de riesgo) y datos en vivo de Interactive Brokers.
  - `PMCC Simulator.ipynb` — Poor Man's Covered Call sobre un universo de acciones.
  - `Risk Reversal Simulator.ipynb` — Risk Reversal (long call OTM + short put OTM) sobre AAPL, con cadena de opciones e IV en vivo desde IBKR.
- `.claude/skills/` — skills de Claude Code para este repo.
  - `option_data_ib/` — referencia de contratos de opciones de IBKR, estructura de la API y arquitectura eficiente para consumir esos datos. Base de conocimiento para la futura skill `option_trader` (posteo/modificación/cancelación de órdenes límite y de mercado, con troubleshooting de errores comunes).

## Setup

Al abrir `Option-Trading.code-workspace` en VS Code, una tarea (`.vscode/tasks.json`, `runOn: folderOpen`) corre automáticamente `make setup` la primera vez — VS Code pedirá confirmación para permitirla (es una medida de seguridad estándar, solo la primera vez). Esa tarea:

1. Crea un virtualenv en `.venv/`.
2. Instala `requirements.txt`.
3. Registra el kernel de Jupyter `option-trading` para los notebooks.

Si prefieres hacerlo a mano (o no usas el `.code-workspace`):

```bash
make setup
```

Luego abre cualquier notebook en `notebooks/` y selecciona el kernel **Python (option-trading)**. `python.defaultInterpreterPath` en `.vscode/settings.json` ya apunta a `.venv/bin/python`, así que la terminal y el intérprete de VS Code también quedan correctos sin selección manual.

Otros targets del `Makefile`: `make notebook` / `make lab` (levantan Jupyter directo), `make clean` (borra el venv y el kernel registrado).

## Notas

- Los notebooks requieren TWS o IB Gateway corriendo localmente con la API habilitada (puerto `7496` live / `7497` paper) para las secciones que traen datos en vivo.
- `aqmRisk.py` está copiado dentro de `notebooks/` (junto a los `.ipynb`) porque los notebooks lo importan como módulo plano (`import aqmRisk as ark`) desde el mismo directorio — no es un paquete instalable.
