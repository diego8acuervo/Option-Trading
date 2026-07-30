---
name: option_data_ib
description: |-
  Referencia de conocimiento sobre contratos de opciones en Interactive Brokers (IBKR): estructura de los objetos Contract/Option, los servicios de la API (TWS/Gateway, vía ib_insync/ib_async) para descubrir cadenas de opciones, precios, IV y griegas, y la arquitectura recomendada para que un agente manipule esa información de forma eficiente (rate limiting, caching de contratos, líneas de market data, snapshot vs streaming). Es la base de conocimiento sobre la que se construirá la skill "option_trader" (posteo, modificación y cancelación de órdenes límite y de mercado sobre opciones) e incluye troubleshooting de los errores más comunes de la API de IBKR relacionados con opciones.
  Relevante cuando:
    1. Se trabaja con contratos de opciones de Interactive Brokers (cadenas, strikes, vencimientos, griegas, IV).
    2. Se diseña o depura código que usa ib_insync/ib_async contra TWS o IB Gateway para datos de opciones.
    3. Se va a construir o extender la futura skill "option_trader" (órdenes sobre opciones).
    4. Aparecen errores de la API de IBKR (códigos 1xx-5xx) relacionados con contratos, market data o permisos.
metadata:
  version: v1
  publisher: diego8acuervo
---

# option_data_ib

Conocimiento de referencia sobre cómo IBKR expone contratos de opciones y datos de mercado vía su API, y cómo estructurar el acceso a esa información de forma eficiente. Este documento es la base de datos/conocimiento para la futura skill `option_trader`, que usará esta misma capa de datos para decidir qué órdenes postear, modificar o cancelar.

Los notebooks en `notebooks/` (`PMCC Simulator.ipynb`, `Risk Reversal Simulator.ipynb`) son los casos de uso de referencia: ambos usan `aqmRisk.py` para pricing/Monte Carlo, y (el segundo) usa la API de IB en vivo para traer cadenas de opciones y griegas — es el ejemplo concreto de los patrones descritos abajo.

## 1. El contrato de opción (`Contract` / `Option`)

En `ib_insync`/`ib_async`, un contrato de opción es un `Contract` con `secType='OPT'`, o el atajo `Option(symbol, lastTradeDateOrContractMonth, strike, right, exchange, currency, multiplier, tradingClass)`.

Campos clave:

| Campo | Descripción | Notas |
|---|---|---|
| `symbol` | Ticker del subyacente | ej. `'AAPL'` |
| `secType` | Tipo de instrumento | `'OPT'` para opciones |
| `lastTradeDateOrContractMonth` | Fecha de vencimiento | formato `'YYYYMMDD'` (o `'YYYYMM'` para futuros, no opciones) |
| `strike` | Precio de ejercicio | `float` |
| `right` | Tipo de opción | `'C'` (call) o `'P'` (put) |
| `exchange` | Bolsa de routing | `'SMART'` casi siempre para equities/ETFs US |
| `currency` | Moneda | `'USD'` |
| `multiplier` | Multiplicador del contrato | `'100'` para equity options estándar |
| `tradingClass` | Clase de trading | necesario cuando el símbolo tiene múltiples clases (ej. opciones semanales vs mensuales del mismo subyacente) |
| `conId` | ID único de IB | se obtiene al calificar (`qualifyContracts`), identifica el contrato de forma inequívoca — cachear siempre |

**Contratos sin ambigüedad ("qualified"):** un `Contract` construido a mano puede ser ambiguo (varias bolsas, varias `tradingClass`). Siempre pasar por `ib.qualifyContracts(contract)` antes de pedir market data o mandar una orden — resuelve `conId` y completa campos faltantes. Un contrato no calificado que se manda a `reqMktData` o `placeOrder` puede fallar silenciosamente o pegarle al contrato equivocado.

## 2. Servicios de la API relevantes para datos de opciones

### 2.1 Descubrir la cadena de opciones
```python
chains = ib.reqSecDefOptParams(underlying.symbol, '', underlying.secType, underlying.conId)
chain = next(c for c in chains if c.exchange == 'SMART')
expirations = sorted(chain.expirations)   # ['20260821', '20260918', ...]
strikes = sorted(chain.strikes)           # [150.0, 155.0, 160.0, ...]
```
Una sola llamada trae **todas** las combinaciones de expiración/strike disponibles para el subyacente — no hay que iterar contrato por contrato para saber qué existe. Es la llamada más barata y debe ser el primer paso siempre.

### 2.2 Detalles de contrato específicos
```python
details = ib.reqContractDetails(option_contract)
```
Útil para validar que un strike/expiry puntual efectivamente cotiza y para traer `minTick`, `tradingClass`, reglas de tamaño de orden por bolsa.

### 2.3 Precios y griegas en vivo
```python
ticker = ib.reqMktData(option_contract, genericTickList='106', snapshot=False)
ib.sleep(2)  # dar tiempo a que lleguen los ticks
iv = ticker.modelGreeks.impliedVol
delta = ticker.modelGreeks.delta
gamma = ticker.modelGreeks.gamma
theta = ticker.modelGreeks.theta
vega = ticker.modelGreeks.vega
opt_price = ticker.modelGreeks.optPrice
```
- `genericTickList='106'` = *Option Implied Volatility* (que trae `modelGreeks` con IV + todas las griegas del modelo de IB). Otros generic ticks útiles: `'100'` (volumen de opciones), `'101'` (open interest), `'104'` (IV histórica del subyacente), `'105'` (IV promedio), `'106'` (griegas del modelo de opción — el que más se usa).
- `modelGreeks` viene `None` hasta que llegan los ticks — **siempre esperar** (`ib.sleep(n)` o suscribirse a `ib.pendingTickersEvent`) antes de leerlo.
- `modelGreeks` requiere **suscripción de market data en vivo (OPRA)** activa en la cuenta. Sin ella, `modelGreeks` se queda en `None` indefinidamente y hay que usar un fallback (ver §4).
- `snapshot=True` pide un solo tick y se auto-cancela; `snapshot=False` deja una suscripción streaming que **cuenta contra el límite de líneas de market data simultáneas de la cuenta** (típicamente 100 en cuentas retail básicas) — siempre `ib.cancelMktData(contract)` cuando ya no se necesita el stream.

### 2.4 Datos históricos
```python
bars = ib.reqHistoricalData(contract, endDateTime='', durationStr='1 Y',
                             barSizeSetting='1 day', whatToShow='MIDPOINT',
                             formatDate=2, useRTH=False)
```
Funciona igual para acciones que para contratos de opción individuales (aunque la liquididad/calidad de datos históricos de una opción puntual suele ser mucho más pobre que la del subyacente). `whatToShow='MIDPOINT'` es razonable por defecto; para volumen/OI usar `'TRADES'` u `'OPTION_IMPLIED_VOLATILITY'` según el caso.

### 2.5 Pedidos en batch
```python
tickers = ib.reqTickers(*list_of_contracts)  # snapshot síncrono de varios contratos a la vez
```
Más eficiente que loopear `reqMktData` + `sleep` contrato por contrato cuando se necesita un snapshot de una cadena completa (ej. todos los strikes de un vencimiento para armar una superficie de skew).

## 3. Arquitectura eficiente para un agente/skill

Estos son los patrones que debería seguir `option_trader` (y cualquier código que consuma esta skill) para no pelear con los límites de la API de IB:

1. **Una sola conexión por sesión, `clientId` aleatorio.** Reutilizar el patrón de los notebooks: `client_id = np.random.randint(100, 200)`. Evita colisiones si hay varias sesiones corriendo contra la misma instancia de TWS/Gateway.
2. **Cachear `conId` y resultados de `reqSecDefOptParams`.** La cadena de opciones de un subyacente no cambia intra-día (salvo nuevos vencimientos listados ocasionalmente) — no volver a pedirla en cada ciclo del agente. Cachear en memoria o en disco (ej. parquet/pickle con timestamp) con TTL de varias horas.
3. **Pacing:** IB limita ~50 mensajes/segundo y tiene reglas específicas de espaciado para `reqHistoricalData` (no más de 6 requests idénticos por 10 min, y límites por tipo de bar). `ib_insync` ya serializa los requests en su loop de eventos, pero si se paralelizan muchas cadenas/subyacentes hay que introducir un `ib.sleep()` o un rate limiter propio entre bloques de requests.
4. **Snapshot vs streaming:** para un agente que evalúa una estructura una vez y decide, usar `snapshot=True` o `reqTickers` (más barato, no consume línea de market data). Reservar `snapshot=False` (streaming) solo para el tiempo en que se está gestionando activamente una posición abierta, y cancelar (`cancelMktData`) apenas se deja de necesitar.
5. **Límite de líneas de market data:** cuentas retail tienen un techo de suscripciones simultáneas (verificar en `Account Management → Market Data Subscriptions`). Un agente que recorre muchos strikes debe pedir, leer y cancelar en lotes pequeños en vez de abrir cientos de streams a la vez.
6. **Separar la capa de datos (esta skill) de la capa de decisión/ejecución (`option_trader`).** `option_data_ib` debe exponer funciones puras que devuelven dicts/DataFrames (contrato, strike, expiry, precio, IV, griegas, fuente del dato) — sin side effects de trading. `option_trader` consume esa capa y decide qué orden mandar. Esto es exactamente el patrón `fetch_option_leg(...)` usado en `Risk Reversal Simulator.ipynb` (`notebooks/Risk Reversal Simulator.ipynb`): construye, califica, pide market data, y devuelve un dict con `iv`, `delta`, `price` y un flag `source` que indica si el dato vino de `modelGreeks` en vivo o de un fallback Black-Scholes.
7. **Fallback declarado explícitamente, nunca silencioso.** Si `modelGreeks` no llega (falta de suscripción, contrato ilíquido), no fallar ni usar un `None` silencioso — degradar a un IV implícito calculado localmente (Black-Scholes sobre el último precio operado, o volatilidad histórica del subyacente) y **etiquetar la fuente del dato** (`ib_model_greeks` / `ib_price_bs_iv` / `bs_theoretical`). Cualquier decisión de trading de `option_trader` debe poder inspeccionar esa etiqueta antes de actuar sobre datos degradados.
8. **Desconectar siempre al final** (`ib.disconnect()`), incluso en el path de error (usar `try/finally`). Una sesión colgada con un `clientId` bloquea reconexiones posteriores hasta que expira o se cierra manualmente.

## 4. Órdenes sobre opciones (conocimiento base para `option_trader`)

Esta sección resume lo que `option_trader` necesitará para postear, modificar y cancelar órdenes límite y de mercado sobre contratos de opciones vía la API de IB. `option_data_ib` no ejecuta órdenes — esto queda documentado aquí como contexto para cuando se construya esa skill.

### 4.1 Postear una orden
```python
from ib_insync import LimitOrder, MarketOrder

order = LimitOrder('BUY', totalQuantity=1, lmtPrice=2.35)   # o MarketOrder('BUY', 1)
trade = ib.placeOrder(qualified_option_contract, order)
ib.sleep(1)
trade.orderStatus.status   # 'PendingSubmit' -> 'Submitted' -> 'Filled' / 'Cancelled' / ...
```
- El contrato debe estar **calificado** (`qualifyContracts`) antes de `placeOrder`.
- `order.transmit = False` permite armar la orden y revisarla (útil para *what-if*) sin enviarla todavía; `ib.whatIfOrder(contract, order)` devuelve el impacto en margen/comisión estimado sin ejecutar nada — recomendable como paso de validación antes de transmitir órdenes reales.
- El estado de la orden se seguye vía `trade.orderStatus` o suscribiéndose a `ib.orderStatusEvent` / `ib.execDetailsEvent` en vez de hacer polling.

### 4.2 Modificar una orden
IB no tiene un "modify" explícito: se **reenvía la misma orden con el mismo `orderId`** y los campos cambiados (ej. nuevo `lmtPrice`).
```python
order.lmtPrice = 2.20
ib.placeOrder(qualified_option_contract, order)  # mismo order.orderId => IB lo trata como modificación
```

### 4.3 Cancelar una orden
```python
ib.cancelOrder(order)
# o para limpiar todo:
ib.reqGlobalCancel()
```

## 5. Troubleshooting — errores comunes de la API de IB en opciones

| Código | Mensaje típico | Causa habitual | Mitigación |
|---|---|---|---|
| 200 | No security definition has been found for the request | Contrato mal formado (strike/expiry que no existe, `tradingClass` faltante en subyacentes con múltiples clases) | Verificar strikes/expirations reales vía `reqSecDefOptParams` antes de construir el contrato; siempre `qualifyContracts` |
| 201 | Order rejected - reason: ... | Margen insuficiente, tamaño de orden inválido, mercado cerrado para ese tipo de orden | Revisar mensaje completo; usar `whatIfOrder` antes de transmitir para detectar problemas de margen |
| 202 | Order cancelled | Cancelación confirmada (informativo, no siempre un error) | Solo actuar si la cancelación fue inesperada |
| 354 | Requested market data is not subscribed | Falta suscripción OPRA (o la del exchange correspondiente) para opciones en la cuenta | Activar la suscripción en Account Management, o degradar a datos delayed/fallback teórico (§3.7) |
| 10167 | Requested market data is not subscribed. Displaying delayed market data | Igual que 354 pero IB sí entrega datos delayed | Aceptar el delay o tratarlo como señal de baja confianza (`source='delayed'`) |
| 162 | Historical Market Data Service error message: ... | Pacing violation en `reqHistoricalData`, o el contrato no tiene histórico disponible | Espaciar requests, revisar reglas de pacing por `barSizeSetting` |
| 321 | Error validating request: ... invalid combination of ... | Combinación de campos del contrato inválida (ej. `exchange` incompatible con `secType='OPT'`) | Revisar que `exchange='SMART'` y que `tradingClass`/`multiplier` correspondan al contrato real |
| 322 | Error processing request: ... duplicate ticker id | Se reutilizó un `reqId`/ticker sin cancelar el anterior | Cancelar (`cancelMktData`) antes de re-suscribir, o dejar que `ib_insync` gestione los IDs automáticamente |
| 399 | Order Message: ... (warning, no reject) | Advertencias de la orden (ej. fuera de horario regular) que no bloquean el envío | Revisar el mensaje; suele ser informativo |
| 502 | Couldn't connect to TWS | TWS/Gateway no está corriendo, puerto equivocado, o API no habilitada en Configure → API → Settings | Confirmar TWS activo, puerto (`7496` live / `7497` paper), "Enable ActiveX and Socket Clients" activado |
| 504 | Not connected | Se perdió la conexión (TWS cerrado, reinicio de sesión) a mitad de una operación | Reconectar con `ib.connect(...)`; envolver llamadas críticas en retry con backoff |
| (sin código) `clientId already in use` | Dos sesiones intentando conectar con el mismo `clientId` | Usar `clientId` aleatorio por sesión (patrón ya usado en los notebooks) |

## 6. Ver también
- `notebooks/PMCC Simulator.ipynb` — pricing Black-Scholes puro (sin greeks en vivo de IB), ejemplo de conexión y `reqHistoricalData`.
- `notebooks/Risk Reversal Simulator.ipynb` — ejemplo completo de §2 y §3 en acción: `reqSecDefOptParams`, selección de expiry/strike, `fetch_option_leg` con fallback declarado.
