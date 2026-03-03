"""
Gestor de posiciones y órdenes
Maneja apertura, cierre, SL dinámico y TP
"""

import time
from datetime import datetime
from logger import log_info, log_warning, log_error, log_position_opened, log_position_closed

class TradeManager:
    """
    Gestiona posiciones de trading abiertas
    Controla SL dinámico basado en volatilidad
    Monitorea TP y cierre automático
    """
    
    def __init__(self, exchange_client, config):
        """
        Args:
            exchange_client: Instancia de ExchangeClient
            config: Módulo de configuración
        """
        self.exchange = exchange_client
        self.config = config
        
        # Diccionario de posiciones abiertas: {symbol: {info}}
        self.open_positions = {}
        
        # Histórico de posiciones cerradas
        self.closed_trades = []
    
    def calculate_dynamic_sl(self, volatility_percentile):
        """
        Calcula SL dinámico basado en percentil de volatilidad
        
        Args:
            volatility_percentile: Percentil de volatilidad (0-100)
            
        Returns:
            SL en porcentaje (0.05, 0.10 o 0.15)
        """
        if volatility_percentile < 33:
            return self.config.SL_PERCENT_LOW  # 5%
        elif volatility_percentile < 66:
            return self.config.SL_PERCENT_MID  # 10%
        else:
            return self.config.SL_PERCENT_HIGH  # 15%
    
    def open_trade(self, symbol, signal, indicators, pattern_analysis):
        """
        Abre una nueva posición si hay señal
        
        Args:
            symbol: Par (ej: "BTCUSDT")
            signal: "long" o "short"
            indicators: Dict con indicadores técnicos
            pattern_analysis: Dict con análisis de patrones
            
        Returns:
            Dict con resultado de la operación
        """
        # Validar que no hay posición abierta ya
        if symbol in self.open_positions:
            return {
                'status': 'rejected',
                'reason': f'Ya hay posición abierta en {symbol}'
            }
        
        # Validar límite de posiciones globales
        if len(self.open_positions) >= self.config.MAX_TOTAL_POSITIONS:
            return {
                'status': 'rejected',
                'reason': f'Límite de posiciones alcanzado ({self.config.MAX_TOTAL_POSITIONS})'
            }
        
        try:
            entry_price = indicators['price']
            volatility = indicators.get('volatility', 15)  # Default 15%
            
            # Calcular volatilidad percentil para SL dinámico
            # Usamos volatilidad directa como proxy de percentil
            vol_percentile = min(100, volatility * 2)  # Escala simple
            sl_percent = self.calculate_dynamic_sl(vol_percentile)
            tp_percent = self.config.TP_PERCENT
            
            # Calcular precios
            if signal == "long":
                sl_price = entry_price * (1 - sl_percent)
                tp_price = entry_price * (1 + tp_percent)
                side = "buy"
            else:  # short
                sl_price = entry_price * (1 + sl_percent)
                tp_price = entry_price * (1 - tp_percent)
                side = "sell"
            
            # Calcular cantidad basada en USDT
            quantity = self.config.TRADE_SIZE_USDT / entry_price
            
            # Calcular P&L potencial en TP
            if signal == "long":
                pnl_at_tp = (tp_price - entry_price) * quantity
            else:
                pnl_at_tp = (entry_price - tp_price) * quantity
            
            # ENVIAR ORDEN A BINANCE
            order_side = "BUY" if signal == "long" else "SELL"
            order_result = self.exchange.place_order(
                symbol, 
                order_side, 
                quantity,
                leverage=self.config.LEVERAGE
            )
            
            # Si la orden falló, no registrar posición
            if order_result is None:
                return {
                    'status': 'failed',
                    'reason': f'Order placement failed for {symbol}'
                }
            
            # Log de apertura
            log_position_opened(
                symbol, signal, entry_price, quantity,
                sl_price, tp_price, pnl_at_tp
            )
            
            # Registrar posición abierta
            self.open_positions[symbol] = {
                'symbol': symbol,
                'side': signal,
                'entry_price': entry_price,
                'entry_time': datetime.now(),
                'quantity': quantity,
                'sl_price': sl_price,
                'tp_price': tp_price,
                'sl_percent': sl_percent,
                'tp_percent': tp_percent,
                'volatility_percentile': vol_percentile,
                'indicators_at_entry': indicators,
                'pattern_analysis_at_entry': pattern_analysis,
                'status': 'open',
                'pnl': 0,
                'pnl_percent': 0,
                'order_id': order_result.get('orderId', None)
            }
            
            return {
                'status': 'success',
                'symbol': symbol,
                'side': signal,
                'entry_price': entry_price,
                'quantity': quantity,
                'sl_price': sl_price,
                'tp_price': tp_price,
                'sl_percent': sl_percent * 100,
                'tp_percent': tp_percent * 100,
                'pnl_at_tp': pnl_at_tp,
                'order_id': order_result.get('orderId', None)
            }
            
        except Exception as e:
            log_error(f"Error abriendo posición en {symbol}: {str(e)}")
            return {
                'status': 'failed',
                'reason': str(e)
            }
    
    def monitor_positions(self, current_prices):
        """
        Monitorea posiciones abiertas y cierra si TP/SL se alcanzan
        
        Args:
            current_prices: Dict {symbol: current_price}
            
        Returns:
            Lista de posiciones cerradas en este ciclo
        """
        closed_this_cycle = []
        
        symbols_to_check = list(self.open_positions.keys())
        
        for symbol in symbols_to_check:
            if symbol not in current_prices:
                continue
            
            position = self.open_positions[symbol]
            current_price = current_prices[symbol]
            entry_price = position['entry_price']
            
            # Calcular P&L
            if position['side'] == 'long':
                pnl = (current_price - entry_price) * position['quantity']
                pnl_percent = ((current_price - entry_price) / entry_price) * 100
            else:  # short
                pnl = (entry_price - current_price) * position['quantity']
                pnl_percent = ((entry_price - current_price) / entry_price) * 100
            
            # Actualizar P&L en posición
            position['pnl'] = pnl
            position['pnl_percent'] = pnl_percent
            position['current_price'] = current_price
            
            # Verificar TP (ganancia)
            if position['side'] == 'long':
                if current_price >= position['tp_price']:
                    closed_this_cycle.append(self._close_position(symbol, current_price, 'TP'))
                    continue
                # Verificar SL (pérdida)
                elif current_price <= position['sl_price']:
                    closed_this_cycle.append(self._close_position(symbol, current_price, 'SL'))
                    continue
            
            else:  # short
                if current_price <= position['tp_price']:
                    closed_this_cycle.append(self._close_position(symbol, current_price, 'TP'))
                    continue
                # Verificar SL
                elif current_price >= position['sl_price']:
                    closed_this_cycle.append(self._close_position(symbol, current_price, 'SL'))
                    continue
        
        return closed_this_cycle
    
    def _close_position(self, symbol, exit_price, reason='MANUAL'):
        """
        Cierra una posición (interna)
        
        Args:
            symbol: Par
            exit_price: Precio de salida
            reason: Razón del cierre (TP, SL, MANUAL, etc)
            
        Returns:
            Dict con info del cierre
        """
        if symbol not in self.open_positions:
            return None
        
        position = self.open_positions[symbol]
        
        # Calcular P&L final
        entry_price = position['entry_price']
        
        if position['side'] == 'long':
            pnl = (exit_price - entry_price) * position['quantity']
            pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        else:  # short
            pnl = (entry_price - exit_price) * position['quantity']
            pnl_percent = ((entry_price - exit_price) / entry_price) * 100
        
        # Registrar cierre
        closed_trade = {
            'symbol': symbol,
            'side': position['side'],
            'entry_price': entry_price,
            'exit_price': exit_price,
            'entry_time': position['entry_time'],
            'exit_time': datetime.now(),
            'quantity': position['quantity'],
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'reason': reason,
            'duration': (datetime.now() - position['entry_time']).total_seconds() / 60  # en minutos
        }
        
        self.closed_trades.append(closed_trade)
        
        # Log de cierre
        log_position_closed(
            symbol, position['side'], entry_price, exit_price,
            position['quantity'], pnl, pnl_percent, reason
        )
        
        # Eliminar de posiciones abiertas
        del self.open_positions[symbol]
        
        return closed_trade
    
    def get_open_positions_count(self):
        """Retorna número de posiciones abiertas"""
        return len(self.open_positions)
    
    def get_open_position(self, symbol):
        """Obtiene info de posición abierta si existe"""
        return self.open_positions.get(symbol, None)
    
    def get_all_open_positions(self):
        """Retorna lista de todas las posiciones abiertas"""
        return list(self.open_positions.values())
    
    def get_portfolio_stats(self):
        """
        Calcula estadísticas del portfolio
        
        Returns:
            Dict con stats
        """
        if len(self.open_positions) == 0:
            total_pnl = 0
            total_pnl_percent = 0
        else:
            total_pnl = sum([p['pnl'] for p in self.open_positions.values()])
            total_exposure = sum([p['entry_price'] * p['quantity'] for p in self.open_positions.values()])
            total_pnl_percent = (total_pnl / total_exposure * 100) if total_exposure > 0 else 0
        
        # Estadísticas de trades cerrados
        winning_trades = len([t for t in self.closed_trades if t['pnl'] > 0])
        losing_trades = len([t for t in self.closed_trades if t['pnl'] < 0])
        total_trades = winning_trades + losing_trades
        
        if total_trades > 0:
            win_rate = (winning_trades / total_trades) * 100
        else:
            win_rate = 0
        
        total_closed_pnl = sum([t['pnl'] for t in self.closed_trades])
        
        return {
            'open_positions': len(self.open_positions),
            'open_pnl': total_pnl,
            'open_pnl_percent': total_pnl_percent,
            'closed_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_realized_pnl': total_closed_pnl,
            'total_pnl': total_pnl + total_closed_pnl
        }
    
    def close_all_positions(self, current_prices):
        """
        Cierra todas las posiciones abiertas
        
        Args:
            current_prices: Dict {symbol: current_price}
            
        Returns:
            Lista de posiciones cerradas
        """
        closed = []
        
        for symbol in list(self.open_positions.keys()):
            if symbol in current_prices:
                closed.append(self._close_position(symbol, current_prices[symbol], 'SHUTDOWN'))
        
        return closed
