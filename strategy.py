"""
Estrategia de Trading: SMA + RSI + Patrones de Velas
Calcula indicadores técnicos y genera señales de entrada/salida
"""

import pandas as pd
import numpy as np
from candle_patterns import CandlePatternAnalyzer
from logger import log_debug

class TradingStrategy:
    """
    Estrategia basada en:
    - SMA (30, 50, 100, 200)
    - RSI (14)
    - Volatilidad (20)
    - Momentum (10)
    - Patrones de velas japonesas (28 patrones)
    """
    
    def __init__(self, sma_periods=[30, 50, 100, 200], rsi_period=14, 
                 volatility_period=20, momentum_period=10):
        """
        Args:
            sma_periods: Lista de periodos SMA
            rsi_period: Periodo RSI
            volatility_period: Periodo para calcular volatilidad
            momentum_period: Periodo para momentum
        """
        self.sma_periods = sma_periods
        self.rsi_period = rsi_period
        self.volatility_period = volatility_period
        self.momentum_period = momentum_period
    
    def calculate_sma(self, data, period):
        """Calcula SMA para un periodo específico"""
        return data['close'].rolling(window=period).mean()
    
    def calculate_rsi(self, data, period=14):
        """
        Calcula RSI (Relative Strength Index)
        
        Args:
            data: DataFrame con columna 'close'
            period: Periodo RSI (default 14)
            
        Returns:
            Serie con valores RSI
        """
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def calculate_volatility(self, data, period=20):
        """
        Calcula volatilidad como desviación estándar
        
        Args:
            data: DataFrame con columna 'close'
            period: Periodo (default 20)
            
        Returns:
            Serie con volatilidad (desviación estándar en %)
        """
        returns = data['close'].pct_change()
        volatility = returns.rolling(window=period).std() * 100
        return volatility
    
    def calculate_momentum(self, data, period=10):
        """
        Calcula Momentum como cambio porcentual
        
        Args:
            data: DataFrame con columna 'close'
            period: Periodo (default 10)
            
        Returns:
            Serie con momentum en %
        """
        momentum = ((data['close'] - data['close'].shift(period)) / data['close'].shift(period)) * 100
        return momentum
    
    def convert_ohlcv_to_dataframe(self, ohlcv_data):
        """
        Convierte lista OHLCV a DataFrame
        
        Args:
            ohlcv_data: Lista de [timestamp, open, high, low, close, volume]
            
        Returns:
            DataFrame con columnas nombradas
        """
        if isinstance(ohlcv_data, pd.DataFrame):
            return ohlcv_data
        
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    
    def analyze_signal(self, symbol, ohlcv_data):
        """
        Analiza señal de trading para un par
        
        Args:
            symbol: Par (ej: "BTCUSDT")
            ohlcv_data: Lista OHLCV o DataFrame
            
        Returns:
            Dict con análisis completo
        """
        try:
            # Convertir a DataFrame
            df = self.convert_ohlcv_to_dataframe(ohlcv_data)
            
            if len(df) < 200:  # Necesitamos mínimo 200 velas para SMA200
                return {
                    'signal': 'none',
                    'confidence': 0,
                    'reason': 'Datos insuficientes',
                    'indicators': {}
                }
            
            # Calcular indicadores
            df['sma30'] = self.calculate_sma(df, 30)
            df['sma50'] = self.calculate_sma(df, 50)
            df['sma100'] = self.calculate_sma(df, 100)
            df['sma200'] = self.calculate_sma(df, 200)
            df['rsi'] = self.calculate_rsi(df, self.rsi_period)
            df['volatility'] = self.calculate_volatility(df, self.volatility_period)
            df['momentum'] = self.calculate_momentum(df, self.momentum_period)
            
            # Obtener últimos valores y convertir a float
            price = float(df['close'].iloc[-1])
            sma30 = float(df['sma30'].iloc[-1])
            sma50 = float(df['sma50'].iloc[-1])
            sma100 = float(df['sma100'].iloc[-1])
            sma200 = float(df['sma200'].iloc[-1])
            rsi = float(df['rsi'].iloc[-1])
            volatility = float(df['volatility'].iloc[-1]) if pd.notna(df['volatility'].iloc[-1]) else 0.0
            momentum = float(df['momentum'].iloc[-1]) if pd.notna(df['momentum'].iloc[-1]) else 0.0
            
            # Detectar patrones de velas
            analyzer = CandlePatternAnalyzer(df)
            pattern_analysis = analyzer.detect_all_patterns()
            pattern_score = pattern_analysis['score']
            patterns_detected = pattern_analysis['patterns']
            
            # Validar valores
            if pd.isna(sma30) or pd.isna(sma200) or pd.isna(rsi):
                return {
                    'signal': 'none',
                    'confidence': 0,
                    'reason': 'Indicadores NaN',
                    'indicators': {}
                }
            
            # Lógica de señal LONG (todos deben cumplirse)
            long_sma_aligned = (price > sma200) and (sma30 > sma50) and (sma50 > sma100)
            long_pattern_confirmed = (pattern_score > 0)
            long_signal = long_sma_aligned and long_pattern_confirmed
            
            # Lógica de señal SHORT (todos deben cumplirse)
            short_sma_aligned = (price < sma200) and (sma30 < sma50) and (sma50 < sma100)
            short_pattern_confirmed = (pattern_score < 0)
            short_signal = short_sma_aligned and short_pattern_confirmed
            
            # Determinar señal final
            if long_signal:
                signal = 'long'
                confidence = min(90, int(50 + abs(pattern_score) * 10))
            elif short_signal:
                signal = 'short'
                confidence = min(90, int(50 + abs(pattern_score) * 10))
            else:
                signal = 'none'
                confidence = 0
            
            # Preparar resultado
            indicators = {
                'price': price,
                'sma30': sma30,
                'sma50': sma50,
                'sma100': sma100,
                'sma200': sma200,
                'rsi': rsi,
                'volatility': volatility,
                'momentum': momentum,
            }
            
            return {
                'signal': signal,
                'confidence': confidence,
                'indicators': indicators,
                'pattern_analysis': {
                    'score': pattern_score,
                    'patterns': patterns_detected,
                    'strength': pattern_analysis['strength'],
                    'bullish_count': pattern_analysis['bullish_count'],
                    'bearish_count': pattern_analysis['bearish_count']
                },
                'sma_alignment': {
                    'long_aligned': long_sma_aligned,
                    'short_aligned': short_sma_aligned
                }
            }
            
        except Exception as e:
            log_debug(f"Error en analyze_signal({symbol}): {str(e)}")
            return {
                'signal': 'none',
                'confidence': 0,
                'reason': f'Error: {str(e)}',
                'indicators': {}
            }
    
    def get_volatility_percentile(self, volatility_values, current_volatility):
        """
        Calcula percentil de volatilidad actual respecto a histórico
        
        Args:
            volatility_values: Lista de volatilidades históricas
            current_volatility: Volatilidad actual
            
        Returns:
            Percentil (0-100)
        """
        try:
            valid_vol = [v for v in volatility_values if not pd.isna(v) and v > 0]
            if len(valid_vol) == 0:
                return 50  # Default si no hay datos válidos
            
            percentile = (len([v for v in valid_vol if v <= current_volatility]) / len(valid_vol)) * 100
            return percentile
            
        except Exception as e:
            log_debug(f"Error calculando percentil: {str(e)}")
            return 50
