# Binance Futures Trading Bot

Bot de trading automatizado para **Binance Futures Testnet** con análisis técnico (SMA) y detección de 28 patrones de velas japonesas.

## 🎯 Características

- **Estrategia SMA-based**: SMA 30, 50, 100, 200 períodos
- **28 Patrones de Velas**: 14 bullish + 14 bearish (sin librerías externas)
- **Dynamic Stop Loss**: Basado en volatilidad (5%, 10%, 15%)
- **Take Profit Fijo**: 15%
- **Leverage**: 30x
- **25 Pares**: Principales criptomonedas
- **Testnet Only**: Modo dry-run + live trading disponible
- **Logging Coloreado**: CLI con ANSI colors en tiempo real

## 📋 Requisitos

- Python 3.8+
- pip (gestor de paquetes)
- Cuenta en Binance Testnet Futures (gratis)

## 🚀 Setup Rápido

### 1. Clonar repositorio
```bash
git clone https://github.com/tu-usuario/tradingbot2.git
cd tradingbot2
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Configurar credenciales
Crear archivo `.env` en la raíz del proyecto:
```bash
BINANCE_API_KEY=tu_api_key_aqui
BINANCE_API_SECRET=tu_api_secret_aqui
```

**⚠️ IMPORTANTE**: Nunca hagas commit del archivo `.env` - contiene credenciales sensibles.

### 4. Obtener credenciales Testnet
1. Ir a https://testnet.binancefuture.com
2. Crear cuenta o loguear
3. Ir a API Management
4. Crear API Key (sin permisos de withdraw)
5. Copiar API Key y Secret al `.env`

### 5. Ejecutar en modo dry-run (recomendado primero)
```bash
python3 bot.py
```

Este modo simula trades sin ejecutarlos. Perfecto para verificar que todo funciona.

### 6. Ejecutar en modo live (opcional)
En `config.py`, cambia:
```python
ENABLE_TRADING = False  # Cambiar a True
```

O agrega a `.env`:
```
ENABLE_TRADING=True
```

Luego:
```bash
python3 bot.py
```

## 📁 Estructura del Proyecto

```
tradingbot2/
├── bot.py                 # Orquestador principal
├── config.py              # Configuración centralizada
├── logger.py              # Sistema de logging coloreado
├── exchange.py            # Cliente API Binance
├── candle_patterns.py     # 28 patrones de velas
├── strategy.py            # Análisis técnico y señales
├── trade_manager.py       # Gestión de posiciones
├── requirements.txt       # Dependencias Python
├── .env                   # Credenciales (NO en git)
├── .gitignore             # Archivos ignorados por git
├── PROJECT_PLAN.md        # Plan detallado del proyecto
└── README.md              # Este archivo
```

## ⚙️ Configuración

Todos los parámetros están centralizados en `config.py`:

```python
# SMA periods
SMA_PERIODS = [30, 50, 100, 200]

# Stop Loss dinámico (basado en volatilidad)
DYNAMIC_SL_PERCENTAGES = [5, 10, 15]  # 5%, 10%, 15%

# Take Profit fijo
TAKE_PROFIT_PERCENTAGE = 15

# Leverage y tamaño
LEVERAGE = 30
POSITION_SIZE_USDT = 0.30  # $0.30 por trade

# Ciclos
ANALYSIS_INTERVAL_MINUTES = 5
CANDLE_TIMEFRAME = "15m"
LOOKBACK_CANDLES = 250

# Trading
ENABLE_TRADING = False  # True para live trading
```

## 📊 Estrategia de Trading

### Señales de Entrada

**LONG Signal** (Compra):
- Precio > SMA200
- SMA30 > SMA50 > SMA100
- Patrón de velas bullish detectado

**SHORT Signal** (Venta):
- Precio < SMA200
- SMA30 < SMA50 < SMA100
- Patrón de velas bearish detectado

### Patrones Detectados

**Bullish (14)**:
Engulfing, Harami, Hammer, Inverted Hammer, Morning Star, Piercing Line, Three White Soldiers, Tweezer Bottom, Doji Bullish, Marubozu Bullish, Rising Three Methods, Abandoned Baby Bull, Bullish Kicker, Belt Hold Bullish

**Bearish (14)**:
Equivalentes bearish de todos los anteriores

### Gestión de Riesgo

**Stop Loss Dinámico**:
- Volatilidad baja (< 33º percentil) → SL = 5%
- Volatilidad media (33-66º percentil) → SL = 10%
- Volatilidad alta (> 66º percentil) → SL = 15%

**Take Profit**: Fijo en 15%

**Límites**:
- 1 posición máximo por par
- $0.30 USDT por trade
- 30x leverage

## 🔍 Monitoreando el Bot

Cuando ejecutas el bot, ves logs como:

```
[2026-03-03 14:30:05] INFO: Bot iniciado - Binance Testnet Futures
[2026-03-03 14:30:06] INFO: Balance disponible: $7,887.48 USDT
[2026-03-03 14:30:10] INFO: Analizando 25 pares...
[2026-03-03 14:30:15] PATTERN: BTCUSDT - Bearish Engulfing detectado (MEDIUM)
[2026-03-03 14:30:16] INFO: SIGNAL DETECTED - BTCUSDT SHORT
[2026-03-03 14:30:17] SUCCESS: Posición abierta - BTCUSDT SHORT, SL: 5%, TP: 15%
[2026-03-03 14:35:00] INFO: Ciclo de análisis completado
```

**Colores**:
- 🟢 GREEN: INFO, SUCCESS
- 🟡 YELLOW: WARNING
- 🔴 RED: ERROR
- 🟣 PURPLE: PATTERN

## 🧪 Testing

El bot fue validado correctamente en:
- ✅ Conexión a Binance Testnet
- ✅ Recuperación de balance y posiciones
- ✅ Cálculo de indicadores técnicos
- ✅ Detección de 28 patrones
- ✅ Generación correcta de señales
- ✅ Modo dry-run operacional

## 📈 Próximas Mejoras (Roadmap)

- [ ] Notificaciones Telegram/Discord
- [ ] Database para persistencia de trades
- [ ] Backtesting framework
- [ ] Análisis multi-timeframe (1h, 4h)
- [ ] Tamaño dinámico (% del balance)
- [ ] Dashboard web en tiempo real
- [ ] Machine Learning para patterns

## 🔐 Seguridad

- ✅ `.env` ignorado por git (credenciales seguras)
- ✅ HMAC-SHA256 para requests autenticados
- ✅ Testnet solamente (NO mainnet)
- ✅ Validación de saldos
- ✅ Modo dry-run para testing sin riesgo

## ⚠️ Disclaimer

**Este bot es para propósitos educativos**. Trading en cripto es riesgoso:
- Puede perder dinero
- No es garantía de ganancias
- Testea bien antes de usar dinero real
- Entiende completamente la estrategia
- Monitorea el bot regularmente

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Para cambios significativos:
1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## 📝 Licencia

MIT License - Libre para usar, modificar y distribuir.

## 📞 Soporte

- Revisar `PROJECT_PLAN.md` para documentación completa
- Verificar logs de consola para errores
- Confirmar credenciales `.env` correctas
- URL Testnet: https://testnet.binancefuture.com

---

**Creado**: Marzo 2026  
**Estado**: Fase 1 Completada ✅  
**Próximo**: Fase 2 - Notificaciones y Database
