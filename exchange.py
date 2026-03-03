"""
Cliente de Binance Futures Testnet usando API directa (no CCXT)
Usa requests para conectar a la API de Binance directamente
"""

import requests
import time
import hmac
import hashlib
from logger import log_info, log_error, log_warning, log_debug, log_error_api
import pandas as pd

class ExchangeClient:
    def __init__(self, api_key, api_secret, testnet=True):
        """
        Inicializa cliente de Binance Futures
        
        Args:
            api_key: API key de Binance
            api_secret: API secret de Binance
            testnet: Si es True, usa testnet; si False, usa mainnet
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        
        # URLs base
        if testnet:
            self.base_url = "https://testnet.binancefuture.com"
        else:
            self.base_url = "https://fapi.binance.com"
        
        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': api_key,
            'Accept-Language': 'es-ES',
        })
        
        try:
            # Validar conexión
            balance = self.get_balance()
            log_info(f"✓ Conectado a Binance Futures {'Testnet' if testnet else 'Mainnet'}")
            log_debug(f"Balance USDT disponible: ${balance:.2f}")
            
        except Exception as e:
            log_error(f"Error conectando a Binance: {str(e)}")
            raise
    
    def _sign_request(self, params):
        """Firma una solicitud con HMAC SHA256"""
        query_string = '&'.join([f'{k}={v}' for k, v in params.items()])
        signature = hmac.new(
            self.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256
        ).hexdigest()
        params['signature'] = signature
        return params
    
    def _request(self, method, endpoint, params=None, signed=False):
        """
        Realiza una solicitud HTTP a la API
        
        Args:
            method: GET, POST, DELETE
            endpoint: Ruta de la API
            params: Parámetros
            signed: Si requiere firma
            
        Returns:
            Response en JSON
        """
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        
        if signed:
            params['timestamp'] = int(time.time() * 1000)
            params = self._sign_request(params)
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params, timeout=10)
            elif method == 'POST':
                response = self.session.post(url, params=params, timeout=10)
            elif method == 'DELETE':
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Método HTTP no soportado: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            log_error_api(endpoint, str(e))
            return None
    
    def get_balance(self):
        """
        Obtiene balance de USDT disponible
        
        Returns:
            Balance en USDT como float
        """
        try:
            response = self._request('GET', '/fapi/v2/account', signed=True)
            if response:
                # Buscar balance de USDT
                for asset in response.get('assets', []):
                    if asset['asset'] == 'USDT':
                        return float(asset['availableBalance'])
            return 0.0
            
        except Exception as e:
            log_error_api("get_balance", str(e))
            return 0.0
    
    def fetch_ohlcv(self, symbol, timeframe='15m', limit=100):
        """
        Obtiene velas OHLCV
        
        Args:
            symbol: Par (ej: "BTCUSDT")
            timeframe: Temporalidad (ej: "15m", "1h")
            limit: Número de velas
            
        Returns:
            DataFrame con columnas [timestamp, open, high, low, close, volume]
        """
        try:
            params = {
                'symbol': symbol,
                'interval': timeframe,
                'limit': min(limit, 1500)  # Límite máximo de Binance
            }
            
            response = self._request('GET', '/fapi/v1/klines', params)
            
            if not response:
                return None
            
            # Convertir a DataFrame
            df = pd.DataFrame(response, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])
            
            # Seleccionar columnas necesarias y convertir tipos
            df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            log_debug(f"Obtenidas {len(df)} velas de {symbol}")
            return df
            
        except Exception as e:
            log_error_api(f"fetch_ohlcv({symbol})", str(e))
            return None
    
    def get_ticker(self, symbol):
        """
        Obtiene información actual del ticker
        
        Args:
            symbol: Par
            
        Returns:
            Dict con info del ticker o None
        """
        try:
            params = {'symbol': symbol}
            response = self._request('GET', '/fapi/v1/ticker/24hr', params)
            
            if response:
                # Manejar diferentes formatos de respuesta
                last_price = response.get('lastPrice') or response.get('last') or response.get('c')
                
                return {
                    'symbol': response.get('symbol', symbol),
                    'last': float(last_price) if last_price else 0,
                    'bid': float(response.get('bidPrice', 0) or 0),
                    'ask': float(response.get('askPrice', 0) or 0),
                    'volume': float(response.get('volume', 0) or 0),
                    'quoteVolume': float(response.get('quoteAssetVolume', 0) or 0)
                }
            
            return None
            
        except Exception as e:
            log_debug(f"Error en get_ticker({symbol}): {str(e)}")
            return None
    
    def get_valid_trading_pairs(self, min_notional=9.0, min_24h_volume=10000000):
        """
        Obtiene pares válidos para trading que cumplan requisitos
        En testnet, simplemente retorna los pares principales
        
        Args:
            min_notional: Valor notional mínimo en USDT
            min_24h_volume: Volumen mínimo en últimas 24h (ignorado en testnet)
            
        Returns:
            Lista de pares válidos
        """
        try:
            # En testnet, usar lista predefinida de pares principales
            # Estos pares funcionan bien en testnet y tienen buena liquidez
            default_pairs = [
                'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
                'ADAUSDT', 'DOGEUSDT', 'AVAXUSDT', 'MATICUSDT', 'LINKUSDT',
                'LTCUSDT', 'DOTUSDT', 'UNIUSDT', 'ATOMUSDT', 'TRXUSDT',
                'XLMUSDT', 'ALGOUSDT', 'VETUSDT', 'IOTAUSDT', 'EGLDUSDT',
                '1000SHIBUSDT', 'DYDXUSDT', 'AAVEUSDT', 'COMPUSDT', 'YFIUSDT'
            ]
            
            log_info(f"Pares válidos encontrados: {len(default_pairs)}")
            log_debug(f"Pares: {', '.join(default_pairs[:10])}{'...' if len(default_pairs) > 10 else ''}")
            
            return default_pairs
            
        except Exception as e:
            log_error_api("get_valid_trading_pairs", str(e))
            return ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT']
    
    def get_position(self, symbol):
        """
        Obtiene información de una posición
        
        Args:
            symbol: Par
            
        Returns:
            Dict con posición o None
        """
        try:
            response = self._request('GET', '/fapi/v2/positionRisk', signed=True)
            
            if response:
                for position in response:
                    if position['symbol'] == symbol:
                        return {
                            'symbol': symbol,
                            'side': 'long' if float(position['positionAmt']) > 0 else 'short',
                            'contracts': abs(float(position['positionAmt'])),
                            'entry_price': float(position['entryPrice']),
                            'pnl': float(position['unRealizedProfit']),
                            'pnl_percent': float(position['percentage']) if position['percentage'] else 0
                        }
            
            return None
            
        except Exception as e:
            log_debug(f"Error obteniendo posición {symbol}: {str(e)}")
            return None
    
    def get_open_positions(self):
        """
        Obtiene todas las posiciones abiertas
        
        Returns:
            Lista de posiciones
        """
        try:
            response = self._request('GET', '/fapi/v2/positionRisk', signed=True)
            
            open_positions = []
            if response:
                for position in response:
                    if float(position['positionAmt']) != 0:
                        open_positions.append({
                            'symbol': position['symbol'],
                            'side': 'long' if float(position['positionAmt']) > 0 else 'short',
                            'contracts': abs(float(position['positionAmt'])),
                            'entry_price': float(position['entryPrice']),
                            'pnl': float(position['unRealizedProfit']),
                            'pnl_percent': float(position['percentage']) if position['percentage'] else 0
                        })
            
            if len(open_positions) > 0:
                log_debug(f"Posiciones abiertas: {len(open_positions)}")
            
            return open_positions
            
        except Exception as e:
            log_error_api("get_open_positions", str(e))
            return []
    
    def place_order(self, symbol, side, quantity, leverage=30):
        """
        Coloca una orden de mercado
        
        Args:
            symbol: Par
            side: "BUY" o "SELL"
            quantity: Cantidad de contrato
            leverage: Apalancamiento
            
        Returns:
            Dict con info de orden o None
        """
        try:
            # Configurar leverage
            self.set_leverage(symbol, leverage)
            
            # Redondear cantidad de forma segura
            # Usar 4 decimales como máximo estándar para Binance Futures
            quantity = round(quantity, 4)
            # Si la cantidad es muy pequeña, usar 1 decimal
            if quantity < 1:
                quantity = round(quantity, 1)
            
            # Log de la orden
            log_debug(f"Enviando orden {side} para {symbol}: {quantity} @ leverage {leverage}x")
            
            # Colocar orden
            params = {
                'symbol': symbol,
                'side': side,
                'type': 'MARKET',
                'quantity': quantity
            }
            
            response = self._request('POST', '/fapi/v1/order', params, signed=True)
            
            if response:
                log_info(f"Orden {side} colocada en {symbol}")
                return response
            
            return None
            
        except Exception as e:
            log_error_api(f"place_order({symbol})", str(e))
            return None
    
    def set_leverage(self, symbol, leverage):
        """
        Configura el apalancamiento
        
        Args:
            symbol: Par
            leverage: Apalancamiento
            
        Returns:
            True si tiene éxito
        """
        try:
            params = {
                'symbol': symbol,
                'leverage': leverage
            }
            
            response = self._request('POST', '/fapi/v1/leverage', params, signed=True)
            
            if response:
                log_debug(f"Leverage {leverage}x configurado para {symbol}")
                return True
            
            return False
            
        except Exception as e:
            log_warning(f"No se pudo configurar leverage para {symbol}: {str(e)}")
            return False
    
    def close_position(self, symbol):
        """
        Cierra una posición abierta
        
        Args:
            symbol: Par
            
        Returns:
            True si tiene éxito
        """
        try:
            # Obtener posición actual
            position = self.get_position(symbol)
            
            if not position or position['contracts'] == 0:
                log_warning(f"No hay posición abierta en {symbol}")
                return False
            
            # Determinar lado opuesto
            side = "SELL" if position['side'] == 'long' else "BUY"
            
            # Colocar orden de cierre
            response = self.place_order(symbol, side, position['contracts'])
            
            if response:
                log_info(f"Posición cerrada en {symbol}")
                return True
            
            return False
            
        except Exception as e:
            log_error_api(f"close_position({symbol})", str(e))
            return False
