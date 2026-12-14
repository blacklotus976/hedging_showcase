from Futures_Statistics.secrets_config import SECRETS
import time
import numpy as np
import pandas as pd
from Futures_Statistics.Clients import bybit_Client

# Constants
COIN='BTC'
LEVERAGE = 20
FEE_RATE = 0.0001  # 0.01% per order
DURATION_HOURS = 5
DURATION_SECONDS = DURATION_HOURS * 60 * 60
EXPIRATION_DATE = '20AUG24'
MIN_VOLUME = 100000  # Minimum volume for liquidity
MAX_IMPLIED_VOLATILITY = 0.60  # Example threshold for low volatility
VOLATILITY_THRESHOLD = 0.20  # Example threshold for volatility used in the Iron Butterfly strategy

# Initialize Bybit client
bybit_api_spy = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"])



def check_conditions(option_symbols, adjusted_symbol):
    """Check if options meet the conditions for the Iron Butterfly strategy."""
    valid_options = []

    for symbol in option_symbols:
        # Check implied volatility
        iv = bybit_api_spy.get_volatility_options('BTC')
        print(f"current volatility :{iv}")
        if iv is None or iv > MAX_IMPLIED_VOLATILITY:
            print(f"Skipping {symbol} due to high implied volatility.")
            continue

        # Check volume and open interest
        usd_volume, coin_volume = bybit_api_spy.get_volume('BTCUSDT', category='spot')  # assuming spot for this example
        if usd_volume < MIN_VOLUME:
            print(f"Skipping {symbol} due to low volume.")
            continue

        # Add symbol if it meets all conditions
        valid_options.append(symbol)

    return valid_options

def simulate_trade(entry_prices, target_prices, stop_loss_prices, symbol):
    """Simulate the Iron Butterfly trade."""
    print(f"Started simulating trade for {symbol}")
    trade_initiated = True

    # Flags to track position status
    long_call_closed = long_put_closed = short_call_closed = short_put_closed = False

    exit_prices = {
        'long_call': None,
        'long_put': None,
        'short_call': None,
        'short_put': None
    }

    while trade_initiated:
        try:
            # Fetch the order book for the given option symbol
            orderbook = bybit_api_spy.orderbook(symbol, 'option', 100)
            best_bid, best_ask = get_best_bid_ask(orderbook)
        except Exception as e:
            print(f"Exception occurred while fetching order book: {e}")
            time.sleep(10)
            continue

        if best_bid is None or best_ask is None:
            print("Unable to fetch order book data, checking again.")
            time.sleep(10)
            continue

        current_price = find_center_price(best_bid, best_ask)

        if current_price is None:
            print("Unable to find a significant center price, checking again.")
            time.sleep(10)
            continue

        # Check and update exit prices if conditions are met
        if not short_call_closed and (
                current_price >= target_prices['call'] or current_price <= stop_loss_prices['call']):
            print(f"Short Call exit condition met at {current_price}, exiting.")
            exit_prices['short_call'] = current_price
            short_call_closed = True

        if not short_put_closed and (current_price <= target_prices['put'] or current_price >= stop_loss_prices['put']):
            print(f"Short Put exit condition met at {current_price}, exiting.")
            exit_prices['short_put'] = current_price
            short_put_closed = True

        if not long_call_closed and (
                current_price <= target_prices['call'] or current_price >= stop_loss_prices['call']):
            print(f"Long Call exit condition met at {current_price}, exiting.")
            exit_prices['long_call'] = current_price
            long_call_closed = True

        if not long_put_closed and (current_price >= target_prices['put'] or current_price <= stop_loss_prices['put']):
            print(f"Long Put exit condition met at {current_price}, exiting.")
            exit_prices['long_put'] = current_price
            long_put_closed = True

        if long_call_closed and long_put_closed and short_call_closed and short_put_closed:
            trade_initiated = False

        time.sleep(5)

    if None in exit_prices.values():
        return "Trade exited prematurely, not all positions were closed."

    # Calculate PnL
    pnl_long_call = (entry_prices['call'] - exit_prices['long_call']) * LEVERAGE - (
                2 * FEE_RATE * entry_prices['call'] * LEVERAGE) if exit_prices['long_call'] is not None else 0
    pnl_long_put = (entry_prices['put'] - exit_prices['long_put']) * LEVERAGE - (
                2 * FEE_RATE * entry_prices['put'] * LEVERAGE) if exit_prices['long_put'] is not None else 0

    pnl_short_call = (exit_prices['short_call'] - entry_prices['call']) * LEVERAGE - (
                2 * FEE_RATE * exit_prices['short_call'] * LEVERAGE) if exit_prices['short_call'] is not None else 0
    pnl_short_put = (exit_prices['short_put'] - entry_prices['put']) * LEVERAGE - (
                2 * FEE_RATE * exit_prices['short_put'] * LEVERAGE) if exit_prices['short_put'] is not None else 0

    total_pnl = pnl_long_call + pnl_long_put + pnl_short_call + pnl_short_put

    return f"Trade exited for {symbol}. Total PnL: {total_pnl:.2f} (including leverage and fees)"

def get_best_bid_ask(orderbook):
    best_bid = orderbook['bids'][0]['price'] if orderbook['bids'] else None
    best_ask = orderbook['asks'][0]['price'] if orderbook['asks'] else None
    return best_bid, best_ask

def find_center_price(best_bid, best_ask):
    if best_ask is not None and best_bid is not None and (best_ask - best_bid > 0.01):
        return (best_bid + best_ask) / 2
    return None

def process_option(option):
    """Process a single option for the Iron Butterfly strategy."""
    symbol = option
    orderbook = bybit_api_spy.orderbook(symbol, 'option', 100)
    best_bid, best_ask = get_best_bid_ask(orderbook)
    center_price = find_center_price(best_bid, best_ask)

    if center_price:
        print(f"Center Price for {symbol}: {center_price}")

        # Adjusted strike prices for Iron Butterfly
        atm_strike = round(center_price, 2)
        target_call = round(center_price * 1.01, 2)
        target_put = round(center_price * 0.99, 2)
        stop_loss_call = round(center_price * 1.03, 2)
        stop_loss_put = round(center_price * 0.97, 2)

        entry_prices = {
            'call': atm_strike,
            'put': atm_strike
        }
        target_prices = {
            'call': target_call,
            'put': target_put
        }
        stop_loss_prices = {
            'call': stop_loss_call,
            'put': stop_loss_put
        }

        print(f"Entries: {entry_prices} with targets {target_prices} and stop losses: {stop_loss_prices}")
        result = simulate_trade(entry_prices, target_prices, stop_loss_prices, symbol)
        return result

    return "No significant center price found."

def main():
    # Fetch all available options
    try:
        btc_options = bybit_api_spy.get_options_with_date(desired_date=EXPIRATION_DATE)
        print(f"len of available options: {len(btc_options)} and options {btc_options}")



        # Filter options based on conditions
        valid_options = check_conditions(btc_options, 'BTC/USDT')
        print(f"Valid options: {valid_options}")

        for option in valid_options:
            result = process_option(option)
            print(result)

    except Exception as e:
        print(f"Error in main function: {e}")

if __name__ == "__main__":
    main()
