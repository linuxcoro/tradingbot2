"""
Detección de 28 patrones de velas japonesas (14 alcistas + 14 bajistas)
Sin dependencias externas, solo operaciones aritméticas simples
"""

import numpy as np
from logger import log_debug

class CandlePatternAnalyzer:
    """
    Analiza patrones de velas japonesas en datos OHLCV
    Retorna score ponderado: positivo = sesgo alcista, negativo = sesgo bajista
    """
    
    # Pesos de patrones (afectan al score final)
    PATTERN_WEIGHTS = {
        # Alcistas
        'bullish_engulfing': 2,
        'bullish_harami': 1,
        'hammer': 1,
        'inverted_hammer': 1,
        'morning_star': 2,
        'piercing_line': 1,
        'three_white_soldiers': 2,
        'tweezer_bottom': 1,
        'doji_bullish': 1,
        'marubozu_bullish': 1,
        'rising_three_methods': 1,
        'abandoned_baby_bull': 2,
        'bullish_kicker': 2,
        'belt_hold_bullish': 1,
        
        # Bajistas
        'bearish_engulfing': -2,
        'bearish_harami': -1,
        'shooting_star': -1,
        'hanging_man': -1,
        'evening_star': -2,
        'dark_cloud_cover': -1,
        'three_black_crows': -2,
        'tweezer_top': -1,
        'doji_bearish': -1,
        'marubozu_bearish': -1,
        'falling_three_methods': -1,
        'abandoned_baby_bear': -2,
        'bearish_kicker': -2,
        'belt_hold_bearish': -1,
    }
    
    def __init__(self, ohlcv_data):
        """
        Args:
            ohlcv_data: DataFrame o array con columnas [timestamp, open, high, low, close, volume]
        """
        self.data = ohlcv_data
        self.detected_patterns = []
        self.score = 0
    
    def get_candle_info(self, index):
        """Obtiene info de una vela específica"""
        row = self.data.iloc[index] if hasattr(self.data, 'iloc') else self.data[index]
        
        # Si es un pandas Series (de DataFrame), usar names de columnas
        if hasattr(row, 'loc'):
            return {
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': float(row['volume']) if 'volume' in row.index else 0
            }
        else:
            # Si es un array o lista
            return {
                'open': float(row[1]),
                'high': float(row[2]),
                'low': float(row[3]),
                'close': float(row[4]),
                'volume': float(row[5]) if len(row) > 5 else 0
            }
    
    def body_size(self, candle):
        """Tamaño del cuerpo de la vela"""
        return abs(candle['close'] - candle['open'])
    
    def upper_wick(self, candle):
        """Tamaño de la mecha superior"""
        return candle['high'] - max(candle['open'], candle['close'])
    
    def lower_wick(self, candle):
        """Tamaño de la mecha inferior"""
        return min(candle['open'], candle['close']) - candle['low']
    
    def is_bullish_candle(self, candle):
        """True si la vela es alcista (cierre > apertura)"""
        return candle['close'] > candle['open']
    
    def is_bearish_candle(self, candle):
        """True si la vela es bajista (cierre < apertura)"""
        return candle['close'] < candle['open']
    
    def is_doji(self, candle, threshold=0.01):
        """True si es una vela Doji (cuerpo muy pequeño)"""
        total_range = candle['high'] - candle['low']
        return self.body_size(candle) < total_range * threshold
    
    def is_marubozu(self, candle, threshold=0.02):
        """True si es Marubozu (sin mechas o muy pequeñas)"""
        return self.upper_wick(candle) < threshold and self.lower_wick(candle) < threshold
    
    # ==================== PATRONES ALCISTAS ====================
    
    def bullish_engulfing(self):
        """Engulfing alcista: vela alcista grande engulle a bajista anterior"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        # Vela anterior bajista, actual alcista
        if not self.is_bearish_candle(prev) or not self.is_bullish_candle(curr):
            return False
        
        # Cuerpo actual engulle anterior
        return (curr['open'] <= prev['close'] and curr['close'] >= prev['open'])
    
    def bullish_harami(self):
        """Harami alcista: vela alcista pequeña dentro de bajista anterior"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        if not self.is_bearish_candle(prev) or not self.is_bullish_candle(curr):
            return False
        
        # Cuerpo actual dentro del anterior
        return (curr['open'] >= prev['close'] and curr['close'] <= prev['open'])
    
    def hammer(self):
        """Hammer: apertura y cierre cercanos arriba, mecha inferior larga"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        # Cuerpo pequeño arriba
        if self.body_size(candle) > (candle['high'] - candle['low']) * 0.3:
            return False
        
        # Mecha inferior debe ser al menos 2x el cuerpo
        return self.lower_wick(candle) >= self.body_size(candle) * 2
    
    def inverted_hammer(self):
        """Hammer invertido: mecha superior larga, cuerpo pequeño abajo"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        # Cuerpo pequeño abajo
        if self.body_size(candle) > (candle['high'] - candle['low']) * 0.3:
            return False
        
        # Mecha superior debe ser al menos 2x el cuerpo
        return self.upper_wick(candle) >= self.body_size(candle) * 2
    
    def morning_star(self):
        """Morning Star: bajista, pequeña gap abajo, alcista cierre alto"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        # Patrón: bajista, pequeña, alcista
        return (self.is_bearish_candle(candle1) and 
                self.body_size(candle2) < (candle1['high'] - candle1['low']) * 0.3 and
                self.is_bullish_candle(candle3) and
                candle3['close'] > candle1['open'])
    
    def piercing_line(self):
        """Piercing Line: bajista seguido de alcista que cierra por encima de 50% del anterior"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        if not self.is_bearish_candle(prev) or not self.is_bullish_candle(curr):
            return False
        
        # Cierre actual en la segunda mitad del cuerpo anterior
        mid_point = prev['open'] - (prev['open'] - prev['close']) / 2
        return curr['close'] > mid_point
    
    def three_white_soldiers(self):
        """Three White Soldiers: 3 velas alcistas sucesivas con máximos progresivos"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        return (self.is_bullish_candle(candle1) and
                self.is_bullish_candle(candle2) and
                self.is_bullish_candle(candle3) and
                candle1['close'] < candle2['close'] < candle3['close'])
    
    def tweezer_bottom(self):
        """Tweezer Bottom: dos velas con mismos mínimos"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        # Mínimos similares
        return abs(prev['low'] - curr['low']) < (prev['high'] - prev['low']) * 0.01
    
    def doji_bullish(self):
        """Doji alcista en contexto bajista o después de bajista"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        return self.is_bearish_candle(prev) and self.is_doji(curr)
    
    def marubozu_bullish(self):
        """Marubozu alcista: cierre = máximo, apertura = mínimo"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        return self.is_bullish_candle(candle) and self.is_marubozu(candle)
    
    def rising_three_methods(self):
        """Rising Three Methods: alcista grande, 3 bajistas pequeñas dentro, alcista grande"""
        if len(self.data) < 5:
            return False
        
        candles = [self.get_candle_info(-5 + i) for i in range(5)]
        
        return (self.is_bullish_candle(candles[0]) and
                self.body_size(candles[0]) > (candles[0]['high'] - candles[0]['low']) * 0.5 and
                all(self.is_bearish_candle(candles[i]) for i in [1, 2, 3]) and
                self.is_bullish_candle(candles[4]) and
                candles[4]['close'] > candles[0]['close'])
    
    def abandoned_baby_bull(self):
        """Abandoned Baby (Bull): bajista, gap down doji, alcista"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        return (self.is_bearish_candle(candle1) and
                self.is_doji(candle2) and
                candle2['low'] < candle1['low'] and
                self.is_bullish_candle(candle3) and
                candle3['high'] > candle2['high'])
    
    def bullish_kicker(self):
        """Bullish Kicker: bajista seguida de alcista con gap al alza"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        return (self.is_bearish_candle(prev) and
                self.is_bullish_candle(curr) and
                curr['open'] > prev['high'])
    
    def belt_hold_bullish(self):
        """Belt Hold (Bull): apertura = mínimo, cierre cerca del máximo"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        return (self.is_bullish_candle(candle) and
                abs(candle['open'] - candle['low']) < (candle['high'] - candle['low']) * 0.01 and
                candle['close'] >= candle['open'] + (candle['high'] - candle['open']) * 0.7)
    
    # ==================== PATRONES BAJISTAS ====================
    
    def bearish_engulfing(self):
        """Engulfing bajista: vela bajista grande engulle a alcista anterior"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        if not self.is_bullish_candle(prev) or not self.is_bearish_candle(curr):
            return False
        
        return (curr['open'] >= prev['close'] and curr['close'] <= prev['open'])
    
    def bearish_harami(self):
        """Harami bajista: vela bajista pequeña dentro de alcista anterior"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        if not self.is_bullish_candle(prev) or not self.is_bearish_candle(curr):
            return False
        
        return (curr['open'] <= prev['close'] and curr['close'] >= prev['open'])
    
    def shooting_star(self):
        """Shooting Star: mecha superior larga, cuerpo pequeño arriba"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        if self.body_size(candle) > (candle['high'] - candle['low']) * 0.3:
            return False
        
        return self.upper_wick(candle) >= self.body_size(candle) * 2
    
    def hanging_man(self):
        """Hanging Man: apertura y cierre cercanos arriba, mecha inferior larga"""
        # Similar a hammer pero en tendencia alcista (contexto es importante)
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        if self.body_size(candle) > (candle['high'] - candle['low']) * 0.3:
            return False
        
        return self.lower_wick(candle) >= self.body_size(candle) * 2
    
    def evening_star(self):
        """Evening Star: alcista, pequeña gap arriba, bajista cierre bajo"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        return (self.is_bullish_candle(candle1) and
                self.body_size(candle2) < (candle1['high'] - candle1['low']) * 0.3 and
                self.is_bearish_candle(candle3) and
                candle3['close'] < candle1['open'])
    
    def dark_cloud_cover(self):
        """Dark Cloud Cover: alcista seguido de bajista que cierra en la primera mitad"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        if not self.is_bullish_candle(prev) or not self.is_bearish_candle(curr):
            return False
        
        mid_point = prev['open'] + (prev['close'] - prev['open']) / 2
        return curr['close'] < mid_point
    
    def three_black_crows(self):
        """Three Black Crows: 3 velas bajistas sucesivas con mínimos progresivos"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        return (self.is_bearish_candle(candle1) and
                self.is_bearish_candle(candle2) and
                self.is_bearish_candle(candle3) and
                candle1['close'] > candle2['close'] > candle3['close'])
    
    def tweezer_top(self):
        """Tweezer Top: dos velas con mismos máximos"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        return abs(prev['high'] - curr['high']) < (prev['high'] - prev['low']) * 0.01
    
    def doji_bearish(self):
        """Doji bajista en contexto alcista o después de alcista"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        return self.is_bullish_candle(prev) and self.is_doji(curr)
    
    def marubozu_bearish(self):
        """Marubozu bajista: apertura = máximo, cierre = mínimo"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        return self.is_bearish_candle(candle) and self.is_marubozu(candle)
    
    def falling_three_methods(self):
        """Falling Three Methods: bajista grande, 3 alcistas pequeñas dentro, bajista grande"""
        if len(self.data) < 5:
            return False
        
        candles = [self.get_candle_info(-5 + i) for i in range(5)]
        
        return (self.is_bearish_candle(candles[0]) and
                self.body_size(candles[0]) > (candles[0]['high'] - candles[0]['low']) * 0.5 and
                all(self.is_bullish_candle(candles[i]) for i in [1, 2, 3]) and
                self.is_bearish_candle(candles[4]) and
                candles[4]['close'] < candles[0]['close'])
    
    def abandoned_baby_bear(self):
        """Abandoned Baby (Bear): alcista, gap up doji, bajista"""
        if len(self.data) < 3:
            return False
        
        candle1 = self.get_candle_info(-3)
        candle2 = self.get_candle_info(-2)
        candle3 = self.get_candle_info(-1)
        
        return (self.is_bullish_candle(candle1) and
                self.is_doji(candle2) and
                candle2['high'] > candle1['high'] and
                self.is_bearish_candle(candle3) and
                candle3['low'] < candle2['low'])
    
    def bearish_kicker(self):
        """Bearish Kicker: alcista seguida de bajista con gap a la baja"""
        if len(self.data) < 2:
            return False
        
        prev = self.get_candle_info(-2)
        curr = self.get_candle_info(-1)
        
        return (self.is_bullish_candle(prev) and
                self.is_bearish_candle(curr) and
                curr['open'] < prev['low'])
    
    def belt_hold_bearish(self):
        """Belt Hold (Bear): apertura = máximo, cierre cerca del mínimo"""
        if len(self.data) < 1:
            return False
        
        candle = self.get_candle_info(-1)
        
        return (self.is_bearish_candle(candle) and
                abs(candle['open'] - candle['high']) < (candle['high'] - candle['low']) * 0.01 and
                candle['close'] <= candle['open'] - (candle['open'] - candle['low']) * 0.7)
    
    # ==================== ANÁLISIS GENERAL ====================
    
    def detect_all_patterns(self):
        """
        Detecta todos los patrones disponibles
        
        Returns:
            Dict con resumen de patrones detectados y score
        """
        self.detected_patterns = []
        self.score = 0
        
        # Patrones alcistas
        bullish_patterns = {
            'bullish_engulfing': self.bullish_engulfing,
            'bullish_harami': self.bullish_harami,
            'hammer': self.hammer,
            'inverted_hammer': self.inverted_hammer,
            'morning_star': self.morning_star,
            'piercing_line': self.piercing_line,
            'three_white_soldiers': self.three_white_soldiers,
            'tweezer_bottom': self.tweezer_bottom,
            'doji_bullish': self.doji_bullish,
            'marubozu_bullish': self.marubozu_bullish,
            'rising_three_methods': self.rising_three_methods,
            'abandoned_baby_bull': self.abandoned_baby_bull,
            'bullish_kicker': self.bullish_kicker,
            'belt_hold_bullish': self.belt_hold_bullish,
        }
        
        # Patrones bajistas
        bearish_patterns = {
            'bearish_engulfing': self.bearish_engulfing,
            'bearish_harami': self.bearish_harami,
            'shooting_star': self.shooting_star,
            'hanging_man': self.hanging_man,
            'evening_star': self.evening_star,
            'dark_cloud_cover': self.dark_cloud_cover,
            'three_black_crows': self.three_black_crows,
            'tweezer_top': self.tweezer_top,
            'doji_bearish': self.doji_bearish,
            'marubozu_bearish': self.marubozu_bearish,
            'falling_three_methods': self.falling_three_methods,
            'abandoned_baby_bear': self.abandoned_baby_bear,
            'bearish_kicker': self.bearish_kicker,
            'belt_hold_bearish': self.belt_hold_bearish,
        }
        
        # Detectar patrones alcistas
        for pattern_name, pattern_func in bullish_patterns.items():
            try:
                if pattern_func():
                    self.detected_patterns.append(pattern_name)
                    weight = self.PATTERN_WEIGHTS.get(pattern_name, 1)
                    self.score += weight
            except Exception as e:
                log_debug(f"Error detectando {pattern_name}: {str(e)}")
        
        # Detectar patrones bajistas
        for pattern_name, pattern_func in bearish_patterns.items():
            try:
                if pattern_func():
                    self.detected_patterns.append(pattern_name)
                    weight = self.PATTERN_WEIGHTS.get(pattern_name, -1)
                    self.score += weight
            except Exception as e:
                log_debug(f"Error detectando {pattern_name}: {str(e)}")
        
        # Determinar fortaleza
        abs_score = abs(self.score)
        if abs_score >= 3:
            strength = "strong"
        elif abs_score >= 1:
            strength = "medium"
        else:
            strength = "weak"
        
        return {
            'patterns': self.detected_patterns,
            'score': self.score,
            'strength': strength,
            'bullish_count': len([p for p in self.detected_patterns if 'bull' in p.lower() or 'hammer' in p.lower()]),
            'bearish_count': len([p for p in self.detected_patterns if 'bear' in p.lower() or 'star' in p.lower()])
        }
