"""
Trading Bot Binance Futures Testnet
Loop principal que ejecuta la estrategia de trading
"""

import os
import sys
import time
from datetime import datetime
from dotenv import load_dotenv

# Importar módulos propios
import config
from exchange import ExchangeClient
from strategy import TradingStrategy
from trade_manager import TradeManager
from logger import (log_info, log_success, log_error, log_warning, 
                   log_separator, log_status, log_signal, log_debug)

class TradingBot:
    """
    Bot principal de trading para Binance Futures Testnet
    """
    
    def __init__(self, api_key, api_secret):
        """
        Inicializa el bot
        
        Args:
            api_key: API key de Binance
            api_secret: API secret de Binance
        """
        log_separator("INICIALIZANDO BOT DE TRADING")
        
        try:
            # Inicializar cliente de exchange
            self.exchange = ExchangeClient(api_key, api_secret, testnet=True)
            
            # Obtener pares válidos para trading
            self.valid_pairs = self.exchange.get_valid_trading_pairs(
                min_notional=config.MINIMUM_NOTIONAL_VALUE,
                min_24h_volume=config.MINIMUM_24H_VOLUME
            )
            
            if len(self.valid_pairs) == 0:
                log_warning("No se encontraron pares válidos para trading")
                self.valid_pairs = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]  # Fallback
                log_info(f"Usando pares por defecto: {self.valid_pairs}")
            
            # Inicializar estrategia
            self.strategy = TradingStrategy(
                sma_periods=config.SMA_PERIODS,
                rsi_period=config.RSI_PERIOD,
                volatility_period=config.VOLATILITY_PERIOD,
                momentum_period=config.MOMENTUM_PERIOD
            )
            
            # Inicializar gestor de posiciones
            self.trade_manager = TradeManager(self.exchange, config)
            
            # Variables de control
            self.running = True
            self.last_analysis_time = 0
            self.analysis_count = 0
            self.total_trades = 0
            
            log_success("Bot inicializado correctamente")
            log_info(f"Pares monitoreados: {len(self.valid_pairs)}")
            log_info(f"Intervalo de análisis: {config.ANALYSIS_INTERVAL_SECONDS}s")
            log_info(f"Timeframe: {config.TIMEFRAME}")
            
        except Exception as e:
            log_error(f"Error inicializando bot: {str(e)}")
            raise
    
    def run(self):
        """Loop principal del bot"""
        log_separator("INICIANDO LOOP DE TRADING")
        log_info("El bot está ahora monitoreando el mercado...")
        
        try:
            while self.running:
                try:
                    current_time = time.time()
                    
                    # Ejecutar análisis cada N segundos
                    if current_time - self.last_analysis_time >= config.ANALYSIS_INTERVAL_SECONDS:
                        self.analysis_count += 1
                        self.execute_analysis()
                        self.last_analysis_time = current_time
                    
                    # Monitorear posiciones cada ciclo
                    self.monitor_open_positions()
                    
                    # Mostrar estado
                    self.print_status()
                    
                    # Sleep corto para no saturar CPU
                    time.sleep(5)
                    
                except KeyboardInterrupt:
                    log_warning("Bot interrumpido por usuario (Ctrl+C)")
                    self.shutdown()
                    break
                    
                except Exception as e:
                    log_error(f"Error en loop principal: {str(e)}")
                    time.sleep(10)
        
        except Exception as e:
            log_error(f"Error crítico: {str(e)}")
            self.shutdown()
    
    def execute_analysis(self):
        """Ejecuta análisis de todos los pares"""
        log_separator(f"ANÁLISIS #{self.analysis_count} - {datetime.now().strftime('%H:%M:%S')}")
        
        try:
            # Obtener balance
            balance = self.exchange.get_balance()
            
            for symbol in self.valid_pairs:
                try:
                    # Obtener velas históricas
                    ohlcv = self.exchange.fetch_ohlcv(
                        symbol,
                        config.TIMEFRAME,
                        limit=config.CANDLES_LOOKBACK
                    )
                    
                    if ohlcv is None or len(ohlcv) < 100:
                        log_debug(f"{symbol}: No hay suficientes velas")
                        continue
                    
                    # Analizar señal
                    analysis = self.strategy.analyze_signal(symbol, ohlcv)
                    signal = analysis.get('signal', 'none')
                    
                    # Si hay señal y no hay posición abierta
                    if signal != 'none' and signal in ['long', 'short']:
                        if self.trade_manager.get_open_position(symbol) is None:
                            # Log de la señal
                            log_signal(
                                symbol,
                                signal,
                                analysis.get('confidence', 0),
                                analysis.get('indicators', {})
                            )
                            
                            # Mostrar análisis de patrones
                            pattern_info = analysis.get('pattern_analysis', {})
                            if pattern_info.get('patterns'):
                                patterns_str = ', '.join(pattern_info.get('patterns', [])[:3])
                                if len(pattern_info.get('patterns', [])) > 3:
                                    patterns_str += f"... (+{len(pattern_info.get('patterns', [])) - 3})"
                                log_debug(f"  Patrones: {patterns_str} (Score: {pattern_info.get('score')})")
                            
                            # Abrir posición
                            if config.ENABLE_TRADING:
                                result = self.trade_manager.open_trade(
                                    symbol,
                                    signal,
                                    analysis.get('indicators', {}),
                                    analysis.get('pattern_analysis', {})
                                )
                                
                                if result['status'] == 'success':
                                    self.total_trades += 1
                                    log_success(f"Posición abierta: {result['pnl_at_tp']:+.2f} USDT potencial en TP")
                                else:
                                    log_warning(f"No se abrió posición: {result.get('reason', 'Desconocido')}")
                            else:
                                log_info(f"[DRY-RUN] Señal {signal.upper()} en {symbol} detectada")
                
                except Exception as e:
                    log_debug(f"Error analizando {symbol}: {str(e)}")
                    import traceback
                    log_debug(f"Traceback: {traceback.format_exc()}")
                    continue
            
            # Mostrar stats finales del análisis
            stats = self.trade_manager.get_portfolio_stats()
            if stats['open_positions'] > 0:
                log_info(f"Posiciones abiertas: {stats['open_positions']} | P&L: {stats['open_pnl']:+.2f} USDT ({stats['open_pnl_percent']:+.2f}%)")
            
            if stats['closed_trades'] > 0:
                log_info(f"Trades cerrados: {stats['closed_trades']} | Win rate: {stats['win_rate']:.1f}% | P&L realizado: {stats['total_realized_pnl']:+.2f} USDT")
        
        except Exception as e:
            log_error(f"Error en execute_analysis: {str(e)}")
    
    def monitor_open_positions(self):
        """Monitorea posiciones abiertas"""
        open_positions = self.trade_manager.get_all_open_positions()
        
        if len(open_positions) == 0:
            return
        
        try:
            # Obtener precios actuales
            current_prices = {}
            for position in open_positions:
                symbol = position['symbol']
                ticker = self.exchange.get_ticker(symbol)
                if ticker:
                    current_prices[symbol] = ticker['last']
            
            # Monitorear y cerrar si corresponde
            closed_trades = self.trade_manager.monitor_positions(current_prices)
            
            # Log de cada cierre
            for trade in closed_trades:
                if trade and trade['pnl'] >= 0:
                    log_success(f"Ganancia realizada: {trade['pnl']:+.2f} USDT")
                else:
                    log_error(f"Pérdida realizada: {trade['pnl']:+.2f} USDT")
        
        except Exception as e:
            log_debug(f"Error monitoreando posiciones: {str(e)}")
    
    def print_status(self):
        """Imprime estado actual del bot"""
        try:
            stats = self.trade_manager.get_portfolio_stats()
            balance = self.exchange.get_balance()
            
            log_status(
                active_pairs=len(self.valid_pairs),
                open_positions=stats['open_positions'],
                balance=balance,
                last_update=datetime.now().strftime("%H:%M:%S")
            )
        
        except Exception as e:
            log_debug(f"Error en print_status: {str(e)}")
    
    def shutdown(self):
        """Cierra el bot y reporta estadísticas"""
        log_separator("APAGANDO BOT")
        
        try:
            # Cerrar todas las posiciones si está configurado
            if config.ENABLE_TRADING:
                open_positions = self.trade_manager.get_all_open_positions()
                if len(open_positions) > 0:
                    log_warning(f"Hay {len(open_positions)} posiciones abiertas")
                    # En este punto no cerramos automáticamente, solo notificamos
            
            # Mostrar estadísticas finales
            stats = self.trade_manager.get_portfolio_stats()
            log_info(f"Total de trades ejecutados: {self.total_trades}")
            log_info(f"Trades cerrados: {stats['closed_trades']}")
            log_info(f"Win rate: {stats['win_rate']:.1f}%")
            log_info(f"P&L total: {stats['total_pnl']:+.2f} USDT")
            
            log_success("Bot apagado correctamente")
        
        except Exception as e:
            log_error(f"Error en shutdown: {str(e)}")
        
        self.running = False


def main():
    """Función principal"""
    # Cargar .env
    load_dotenv()
    
    api_key = os.getenv('api_key')
    api_secret = os.getenv('api_secret')
    
    if not api_key or not api_secret:
        log_error("Credenciales no encontradas en .env")
        print("Asegúrate de que .env contiene:")
        print("  api_key=<tu_api_key>")
        print("  api_secret=<tu_api_secret>")
        sys.exit(1)
    
    # Crear e iniciar bot
    try:
        bot = TradingBot(api_key, api_secret)
        bot.run()
    except KeyboardInterrupt:
        log_warning("Bot interrumpido")
        sys.exit(0)
    except Exception as e:
        log_error(f"Error fatal: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()
