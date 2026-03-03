# Binance Futures Trading Bot - Plan del Proyecto

## 📋 Objetivo General

Crear un bot de trading automatizado para **Binance Futures Testnet** que ejecute operaciones basadas en análisis técnico (SMA) y detección de patrones de velas japonesas con gestión dinámica de Stop Loss.

## 🎯 Especificaciones del Bot

### Estrategia de Trading
- **Indicadores Técnicos:**
  - SMA (Simple Moving Averages): 30, 50, 100, 200 períodos
  - RSI (14 períodos) - confirmación
  - Volatilidad (desviación estándar 20 períodos)
  - Momentum (cambio % 10 períodos)

- **Señales de Entrada:**
  - **LONG**: Precio > SMA200 AND SMA30 > SMA50 > SMA100 AND patrón bullish
  - **SHORT**: Precio < SMA200 AND SMA30 < SMA50 < SMA100 AND patrón bearish
  - **Requisito**: Patrones de velas son OBLIGATORIOS para confirmar entrada

- **Detección de Patrones**: 28 patrones de velas japonesas
  - 14 Bullish: Engulfing, Harami, Hammer, Inverted Hammer, Morning Star, Piercing Line, Three White Soldiers, Tweezer Bottom, Doji Bullish, Marubozu Bullish, Rising Three Methods, Abandoned Baby Bull, Bullish Kicker, Belt Hold Bullish
  - 14 Bearish: equivalentes bearish

### Gestión de Posiciones
- **Stop Loss Dinámico** basado en volatilidad:
  - Volatilidad < 33º percentil → SL = 5%
  - Volatilidad 33-66º percentil → SL = 10%
  - Volatilidad > 66º percentil → SL = 15%
- **Take Profit**: Fijo en 15%
- **Leverage**: 30x
- **Tamaño de posición**: $0.30 USDT por trade
- **Máximo**: 1 posición por par simultáneamente

### Configuración Técnica
- **Timeframe**: 15 minutos
- **Ciclo de análisis**: Cada 5 minutos
- **Candles históricos**: 250 velas (mín. 200 para SMA200)
- **Pares tradadeados**: 25 pares principales
- **Red**: Binance Futures Testnet (NO mainnet)
- **Autenticación**: Variables de entorno (.env)

## 📁 Estructura del Proyecto

```
tradingbot2/
├── .env                    # Credenciales API (NO en git)
├── .gitignore              # Archivos a ignorar
├── requirements.txt        # Dependencias Python
├── config.py               # Configuración centralizada
├── logger.py               # Sistema de logging coloreado
├── exchange.py             # Cliente API Binance
├── candle_patterns.py      # 28 patrones de velas
├── strategy.py             # Análisis técnico y señales
├── trade_manager.py        # Gestión de posiciones
├── bot.py                  # Orquestador principal
├── PROJECT_PLAN.md         # Este archivo
└── README.md               # Instrucciones setup
```

## 🔧 Componentes Principales

### 1. **config.py** (Configuración)
- Parámetros SMA, RSI, volatilidad
- URLs de API, pares, símbolos
- Modo dry-run vs live trading
- Configuración de leverage y tamaño de posición

### 2. **logger.py** (Logging)
- Colores ANSI para CLI
- Niveles: INFO, WARNING, ERROR, SUCCESS, PATTERN
- Timestamps en todos los logs

### 3. **exchange.py** (API Binance)
- Cliente HTTP directo (no CCXT - testnet discontinued)
- Firmado con HMAC-SHA256
- Funciones:
  - `get_ohlcv()` - Obtener candles
  - `get_account_balance()` - Saldo disponible
  - `open_position()` - Abrir trade
  - `close_position()` - Cerrar trade
  - `get_open_positions()` - Posiciones activas

### 4. **candle_patterns.py** (Patrones)
- 28 funciones de detección (sin librerías externas)
- Scoring system: +2 (fuerte bullish) a -2 (fuerte bearish)
- Input: Series OHLC individual
- Output: Score y fuerza del patrón

### 5. **strategy.py** (Análisis)
- `calculate_sma()` - SMA 30/50/100/200
- `calculate_rsi()` - RSI 14
- `calculate_volatility()` - Desviación estándar
- `calculate_momentum()` - Cambio %
- `analyze_signals()` - Combina todos los indicadores
- Retorna: LONG/SHORT/NO_SIGNAL

### 6. **trade_manager.py** (Posiciones)
- Gestión del ciclo de vida de trades
- Cálculo dinámico de SL/TP
- Tracking P&L
- Estadísticas del portfolio

### 7. **bot.py** (Orquestador)
- Loop principal (cada 5 minutos)
- Coordina: análisis → signal detection → order execution
- Monitoreo de posiciones abiertas
- Modo dry-run para testing

## 🚀 Roadmap de Implementación

### Fase 1: Implementación Base ✅ COMPLETADA
- [x] Setup inicial del proyecto
- [x] Cliente API Binance directo (testnet)
- [x] Sistema de logging
- [x] 28 patrones de velas
- [x] Indicadores técnicos (SMA, RSI, volatilidad, momentum)
- [x] Estrategia de señales
- [x] Gestor de posiciones
- [x] Bot principal en dry-run
- [x] Testing y validación

### Fase 2: Optimización y Características Adicionales 🔄 PRÓXIMAS
- [ ] **Notificaciones**: Telegram/Discord webhooks
- [ ] **Database**: Persistencia de trades
- [ ] **Backtesting**: Framework de testing histórico
- [ ] **Multi-timeframe**: Análisis 1h, 4h para confirmación
- [ ] **Dynamic Sizing**: Tamaño % del balance vs fijo
- [ ] **Risk Management**: Drawdown máximo, Win rate tracking
- [ ] **Paper Trading**: Modo simulación realista

### Fase 3: Producción 📈 FUTURO
- [ ] Dashboard web real-time
- [ ] API REST del bot
- [ ] Múltiples estrategias seleccionables
- [ ] Performance analytics
- [ ] Escalamiento a mainnet
- [ ] Integración con otras exchanges

## 📊 Parámetros Calibrables

Todos estos valores están en `config.py` para fácil ajuste sin tocar código:

```python
# SMA periods
SMA_PERIODS = [30, 50, 100, 200]

# Risk management
DYNAMIC_SL_PERCENTAGES = [5, 10, 15]  # 5%, 10%, 15%
TAKE_PROFIT_PERCENTAGE = 15  # 15%
LEVERAGE = 30
POSITION_SIZE_USDT = 0.30

# Ciclos
ANALYSIS_INTERVAL_MINUTES = 5
CANDLE_TIMEFRAME = "15m"
LOOKBACK_CANDLES = 250
```

## 🔐 Seguridad

- ✅ `.env` en `.gitignore` - credenciales nunca en git
- ✅ HMAC-SHA256 para firmar requests a Binance
- ✅ Modo dry-run para testing sin riesgo
- ✅ Testnet solamente (NO mainnet)
- ✅ Validación de saldos antes de cada trade

## 🧪 Testing

Bot validado correctamente en:
- ✅ Conexión a Binance Testnet
- ✅ Recuperación de balance ($7,887.48 USDT disponible)
- ✅ Obtención de 250 candles para 25 pares
- ✅ Cálculo correcto de SMA, RSI, volatilidad, momentum
- ✅ Detección de 28 patrones funcional
- ✅ Generación de señales correcta
- ✅ Modo dry-run operacional

## 📖 Cómo Usar

### Setup Inicial
```bash
# Clonar repositorio
git clone https://github.com/tu-usuario/tradingbot2.git
cd tradingbot2

# Instalar dependencias
pip install -r requirements.txt

# Crear .env con credenciales
echo "BINANCE_API_KEY=tu_key_aqui" > .env
echo "BINANCE_API_SECRET=tu_secret_aqui" >> .env
```

### Ejecutar en Dry-Run (Recomendado primero)
```bash
# .env ya tiene ENABLE_TRADING = False por defecto
python3 bot.py
```

### Ejecutar en Live Trading
```bash
# Cambiar en config.py: ENABLE_TRADING = True
# O en .env: ENABLE_TRADING=True
python3 bot.py
```

## 📝 Logs y Salida

El bot genera logs coloreados en tiempo real:
```
[2026-03-03 14:30:05] INFO: Bot iniciado - Testnet Binance
[2026-03-03 14:30:06] INFO: Balance: $7,887.48 USDT
[2026-03-03 14:30:10] PATTERN: BTCUSDT - Bearish Engulfing detectado (fuerza: MEDIUM)
[2026-03-03 14:30:11] INFO: SIGNAL: BTCUSDT SHORT (patrón + SMA confirmados)
[2026-03-03 14:30:12] SUCCESS: Posición abierta - BTCUSDT SHORT, SL: 5%, TP: 15%
```

## 🤝 Contribuciones y Mejoras

Ideas para mejorar:
1. Agregar más indicadores (Bollinger Bands, MACD, Stochastic)
2. Machine Learning para pattern recognition
3. Análisis de volumen
4. Gestión de múltiples cuentas
5. Integration con TradingView webhooks

## 📞 Soporte

- Revisar logs en consola
- Verificar .env tiene credenciales correctas
- Asegurar que BINANCE_API_KEY y BINANCE_API_SECRET sean válidos
- Testnet URL: https://testnet.binancefuture.com

## 📄 Licencia

MIT License - Úsalo libremente

---

**Última actualización**: Marzo 3, 2026  
**Estado**: Fase 1 completada ✅ - Listo para Fase 2
