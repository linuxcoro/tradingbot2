"""
Configuración centralizada del Trading Bot Binance Futures Testnet
"""

# ============= API & CONEXIÓN =============
BINANCE_TESTNET_URL = "https://testnet.binancefuture.com"
BINANCE_TESTNET_WS = "wss://stream.testnet.binancefuture.com"
ENABLE_TRADING = True  # Si es False, solo simula (dry-run)

# ============= TIMEFRAME & ANÁLISIS =============
TIMEFRAME = "15m"
ANALYSIS_INTERVAL_SECONDS = 300  # 5 minutos entre análisis
CANDLES_LOOKBACK = 250  # Número de velas históricas para indicadores (necesita 200+ para SMA200)

# ============= INDICADORES TÉCNICOS =============
SMA_PERIODS = [30, 50, 100, 200]
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
VOLATILITY_PERIOD = 20
MOMENTUM_PERIOD = 10

# ============= PARÁMETROS DE TRADING =============
LEVERAGE = 30
TRADE_SIZE_USDT = 10.0  # Tamaño fijo por operación (aumentado de $0.30 para cumplir notional mínimo)
TP_PERCENT = 0.15  # Take Profit 15%

# SL Dinámico basado en volatilidad percentiles
SL_PERCENT_LOW = 0.05    # Volatilidad baja (< percentil 33)
SL_PERCENT_MID = 0.10    # Volatilidad media (33-66 percentil)
SL_PERCENT_HIGH = 0.15   # Volatilidad alta (> percentil 66)

# ============= GESTIÓN DE POSICIONES =============
MAX_POSITIONS_PER_PAIR = 1
MAX_TOTAL_POSITIONS = 10  # Límite global de posiciones simultáneas
CANDLE_PATTERNS_REQUIRED = True  # Patrones deben confirmar SMA

# ============= PARES A OPERAR =============
# Se filtran automáticamente en runtime basado en:
# - Notional mínimo: 0.30 USDT * 30x = $9 de posición nominal
# - Volumen suficiente (último 24h)
# - Estabilidad de precio (no pump/dump)
MINIMUM_NOTIONAL_VALUE = 9.0  # En USDT
MINIMUM_24H_VOLUME = 10000000  # 10M USDT
TRADING_PAIRS_WHITELIST = None  # None = autodetectar. Lista = usar estos específicos
# Ejemplo whitelist: ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"]

# ============= FILTROS DE ENTRADA =============
PATTERNS_WEIGHT_THRESHOLD = 1  # Score mínimo de patrones para entrada
MIN_RSI_CONFIRMATION = False  # Si True, RSI debe confirmar tendencia
MIN_MOMENTUM_CHANGE = 0.001  # 0.1% cambio mínimo en momentum

# ============= LOGGING & OUTPUT =============
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_TO_FILE = False
LOG_FILE_PATH = "trading_bot.log"
VERBOSE = True  # Mostrar todos los análisis en consola

# ============= RETRY & ERROR HANDLING =============
API_MAX_RETRIES = 3
API_RETRY_DELAY_SECONDS = 2
CONNECTION_TIMEOUT_SECONDS = 10

# ============= HORARIOS (UTC) =============
TRADING_START_HOUR = 0  # Hora UTC inicio (0 = 00:00)
TRADING_END_HOUR = 23   # Hora UTC fin (23 = 23:59)
TRADING_DAYS = [0, 1, 2, 3, 4, 5, 6]  # 0=Lunes, 6=Domingo (Binance 24/7, todos los días)

# ============= ESTADÍSTICAS & TRACKING =============
TRACK_PNL = True
TRACK_TRADES_IN_DB = False
STATS_RESET_DAILY = False

# ============= ALERTAS =============
DISCORD_WEBHOOK_URL = None  # Opcional: webhook para notificaciones
TELEGRAM_BOT_TOKEN = None  # Opcional: token Telegram
TELEGRAM_CHAT_ID = None  # Opcional: ID chat Telegram

print("[CONFIG] Configuración cargada exitosamente")
print(f"[CONFIG] Timeframe: {TIMEFRAME} | Intervalo análisis: {ANALYSIS_INTERVAL_SECONDS}s")
print(f"[CONFIG] SMA períodos: {SMA_PERIODS}")
print(f"[CONFIG] Tamaño operación: ${TRADE_SIZE_USDT} × {LEVERAGE}x apalancamiento")
print(f"[CONFIG] TP: {TP_PERCENT*100}% | SL dinámico: {SL_PERCENT_LOW*100}%-{SL_PERCENT_HIGH*100}%")
