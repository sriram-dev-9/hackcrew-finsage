import re
from typing import List, Dict, Any

def parse_natural_language_portfolio_new(message: str) -> List[Dict[str, Any]]:
    """
    Simple, robust natural language parser for portfolio holdings.
    Uses strict validation to prevent false positives.
    """
    
    # Only accept these known valid stock symbols
    VALID_SYMBOLS = {
        'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX',
        'CRM', 'ORCL', 'ADBE', 'INTC', 'AMD', 'QCOM', 'AVGO', 'TXN', 'MU',
        'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'V', 'MA', 'AXP', 'COF',
        'COST', 'WMT', 'HD', 'LOW', 'TGT', 'SBUX', 'MCD', 'NKE', 'DIS',
        'JNJ', 'PFE', 'UNH', 'CVS', 'ABBV', 'LLY', 'MRK', 'BMY', 'GILD',
        'XOM', 'CVX', 'COP', 'SLB', 'EOG', 'PXD', 'KMI', 'OKE', 'WMB',
        'BA', 'CAT', 'GE', 'LMT', 'RTX', 'HON', 'UPS', 'FDX', 'DAL',
        'SPY', 'QQQ', 'IWM', 'VTI', 'VOO', 'VEA', 'VWO', 'BND', 'AGG'
    }
    
    # Company name mappings
    COMPANY_NAMES = {
        'apple': 'AAPL', 'microsoft': 'MSFT', 'google': 'GOOGL', 'alphabet': 'GOOGL',
        'amazon': 'AMZN', 'tesla': 'TSLA', 'meta': 'META', 'facebook': 'META',
        'nvidia': 'NVDA', 'netflix': 'NFLX'
    }
    
    holdings = []
    found_symbols = set()
    
    # Clean the message
    message = message.strip()
    
    # Pattern 1: Number followed by valid symbol - "10 AAPL"
    pattern1 = re.compile(r'\b(\d+(?:\.\d+)?)\s+([A-Z]{2,5})\b')
    for match in pattern1.finditer(message):
        qty_str, symbol = match.groups()
        if symbol in VALID_SYMBOLS and symbol not in found_symbols:
            try:
                qty = float(qty_str)
                if qty > 0:
                    holdings.append({"symbol": symbol, "quantity": qty, "average_price": 0.0})
                    found_symbols.add(symbol)
            except ValueError:
                continue
    
    # Pattern 2: Valid symbol followed by number - "AAPL 10"
    pattern2 = re.compile(r'\b([A-Z]{2,5})\s+(\d+(?:\.\d+)?)\b')
    for match in pattern2.finditer(message):
        symbol, qty_str = match.groups()
        if symbol in VALID_SYMBOLS and symbol not in found_symbols:
            try:
                qty = float(qty_str)
                if qty > 0:
                    holdings.append({"symbol": symbol, "quantity": qty, "average_price": 0.0})
                    found_symbols.add(symbol)
            except ValueError:
                continue
    
    # Pattern 3: Company names with numbers
    message_lower = message.lower()
    for company, symbol in COMPANY_NAMES.items():
        if company in message_lower and symbol not in found_symbols:
            # Look for numbers near the company name
            pattern = rf'(\d+(?:\.\d+)?)\s*(?:\w+\s+)*?{re.escape(company)}'
            match = re.search(pattern, message_lower)
            if match:
                try:
                    qty = float(match.group(1))
                    if qty > 0:
                        holdings.append({"symbol": symbol, "quantity": qty, "average_price": 0.0})
                        found_symbols.add(symbol)
                except ValueError:
                    continue
    
    return holdings

# Test the function
if __name__ == "__main__":
    test_cases = [
        "Analyze 10 AAPL and 5 TSLA",
        "I have 25 Apple stocks",
        "Check my 15 GOOGL shares"
    ]
    
    for test in test_cases:
        result = parse_natural_language_portfolio_new(test)
        print(f"Input: {test}")
        print(f"Output: {result}")
        print("---")