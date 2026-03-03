"""
Logger colorido para CLI del Trading Bot
Colores ANSI para diferentes tipos de mensajes
"""

from datetime import datetime

# Códigos de color ANSI
class Colors:
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    MAGENTA = '\033[95m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

def timestamp():
    """Retorna timestamp actual formateado"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_info(message):
    """Log informativo general (blanco)"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.WHITE}{message}{Colors.RESET}")

def log_success(message):
    """Log de éxito (verde) - Típicamente LONG abierto"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.GREEN}[✓ LONG]{Colors.RESET} {Colors.GREEN}{message}{Colors.RESET}")

def log_error(message):
    """Log de error (rojo) - Típicamente SHORT abierto o error"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.RED}[✗ SHORT]{Colors.RESET} {Colors.RED}{message}{Colors.RESET}")

def log_warning(message):
    """Log de advertencia (amarillo)"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.YELLOW}[!]{Colors.RESET} {Colors.YELLOW}{message}{Colors.RESET}")

def log_debug(message):
    """Log de debug (azul, atenuado)"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.DIM}{Colors.BLUE}[DEBUG]{Colors.RESET} {Colors.DIM}{message}{Colors.RESET}")

def log_signal(symbol, signal, confidence, indicators):
    """Log detallado de señal de trading"""
    if signal == "long":
        symbol_color = Colors.GREEN
        signal_color = Colors.GREEN
        emoji = "📈"
    elif signal == "short":
        symbol_color = Colors.RED
        signal_color = Colors.RED
        emoji = "📉"
    else:
        symbol_color = Colors.YELLOW
        signal_color = Colors.YELLOW
        emoji = "➖"
    
    msg = f"{emoji} {symbol_color}{symbol}{Colors.RESET} | Señal: {signal_color}{signal.upper()}{Colors.RESET} | Confianza: {confidence}%"
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {msg}")
    print(f"  {Colors.CYAN}└─ Precio: {indicators.get('price', 'N/A'):.2f} | SMA30: {indicators.get('sma30', 'N/A'):.2f} | RSI: {indicators.get('rsi', 'N/A'):.1f}")

def log_position_opened(symbol, side, entry_price, quantity, sl_price, tp_price, pnl_at_tp):
    """Log de posición abierta"""
    side_text = "LONG 🚀" if side == "long" else "SHORT 📉"
    side_color = Colors.GREEN if side == "long" else Colors.RED
    
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {side_color}[POSICIÓN ABIERTA]{Colors.RESET}")
    print(f"  {Colors.BOLD}Par{Colors.RESET}: {symbol}")
    print(f"  {Colors.BOLD}Tipo{Colors.RESET}: {side_color}{side_text}{Colors.RESET}")
    print(f"  {Colors.BOLD}Entrada{Colors.RESET}: ${entry_price:.2f}")
    print(f"  {Colors.BOLD}Cantidad{Colors.RESET}: {quantity:.4f}")
    print(f"  {Colors.BOLD}SL{Colors.RESET}: ${sl_price:.2f} ({Colors.RED}-{abs((sl_price/entry_price - 1)*100):.2f}%{Colors.RESET})")
    print(f"  {Colors.BOLD}TP{Colors.RESET}: ${tp_price:.2f} ({Colors.GREEN}+{(tp_price/entry_price - 1)*100:.2f}%{Colors.RESET})")
    print(f"  {Colors.BOLD}P&L en TP{Colors.RESET}: {Colors.GREEN}+${pnl_at_tp:.2f}{Colors.RESET}")

def log_position_closed(symbol, side, entry_price, exit_price, quantity, pnl_usdt, pnl_percent, reason):
    """Log de posición cerrada"""
    side_text = "LONG" if side == "long" else "SHORT"
    pnl_color = Colors.GREEN if pnl_usdt >= 0 else Colors.RED
    reason_emoji = "🎯" if reason == "TP" else ("🛑" if reason == "SL" else "⏹")
    
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {pnl_color}[POSICIÓN CERRADA]{Colors.RESET}")
    print(f"  {Colors.BOLD}Par{Colors.RESET}: {symbol} ({side_text})")
    print(f"  {Colors.BOLD}Entrada{Colors.RESET}: ${entry_price:.2f} → {Colors.BOLD}Salida{Colors.RESET}: ${exit_price:.2f}")
    print(f"  {Colors.BOLD}P&L{Colors.RESET}: {pnl_color}{reason_emoji} ${pnl_usdt:+.2f} ({pnl_percent:+.2f}%){Colors.RESET}")
    print(f"  {Colors.BOLD}Razón{Colors.RESET}: {reason}")

def log_status(active_pairs, open_positions, balance, last_update):
    """Log del estado actual del bot"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}╔══════════════════════════════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}║{Colors.RESET}                    {Colors.BOLD}ESTADO DEL BOT{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}╠══════════════════════════════════════════════════════════════╣{Colors.RESET}")
    print(f"{Colors.BLUE}║{Colors.RESET}  Pares activos: {Colors.BOLD}{active_pairs}{Colors.RESET}")
    print(f"{Colors.BLUE}║{Colors.RESET}  Posiciones abiertas: {Colors.BOLD}{open_positions}{Colors.RESET}")
    print(f"{Colors.BLUE}║{Colors.RESET}  Balance: {Colors.BOLD}{Colors.GREEN}${balance:.2f}{Colors.RESET} USDT")
    print(f"{Colors.BLUE}║{Colors.RESET}  Última actualización: {Colors.DIM}{last_update}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}╚══════════════════════════════════════════════════════════════╝{Colors.RESET}\n")

def log_separator(title=""):
    """Separador visual"""
    if title:
        print(f"\n{Colors.CYAN}{'='*60}")
        print(f" {title}")
        print(f"{'='*60}{Colors.RESET}\n")
    else:
        print(f"\n{Colors.DIM}{'-'*60}{Colors.RESET}\n")

def log_error_api(endpoint, error_msg):
    """Log de error de API"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.RED}[API ERROR]{Colors.RESET} {endpoint}: {Colors.RED}{error_msg}{Colors.RESET}")

def log_trade_rejected(symbol, reason):
    """Log cuando se rechaza una orden"""
    print(f"{Colors.CYAN}[{timestamp()}]{Colors.RESET} {Colors.YELLOW}[ORDEN RECHAZADA]{Colors.RESET} {symbol}: {Colors.YELLOW}{reason}{Colors.RESET}")
