import ccxt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import time

from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities

def detect_trap_signals(df, lookback=14, trap_threshold=0.005):
    """
    Detect trapped buyers/sellers and add trading signals to the DataFrame.
    """
    df['high_rolling'] = df['high'].rolling(lookback).max()
    df['low_rolling'] = df['low'].rolling(lookback).min()

    # Trapped sellers: False breakdown
    df['trap_sellers'] = (df['low'] < df['low_rolling']) & (df['close'] > df['low_rolling'] * (1 + trap_threshold))
    df['trap_buyers'] = (df['high'] > df['high_rolling']) & (df['close'] < df['high_rolling'] * (1 - trap_threshold))

    # Define signals for long and short positions
    df['long_signal'] = df['trap_sellers'].shift(1)  # Buy signal
    df['short_signal'] = df['trap_buyers'].shift(1)  # Sell signal

    return df

def backtest_pattern(df=None, start_date=None, end_date=None, target=2, loss=2, coin1='BTC/USDT', timeframe='1m', leverage=20, rollback=14, trap_threshold=0.005):
    total_pnl = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []

    stop_loss_cases = 0
    target_hit_cases = 0
    total_trades = 0
    trade_durations = []
    if df is  None:
        if start_date is None:
            raise ValueError('start_date cannot be None')
        # Initialize exchange and utility objects
        EXCHANGE = 'binance'
        exchange_class = getattr(ccxt, EXCHANGE)
        exchange = exchange_class({
            'enableRateLimit': True,
        })

        util = utilities(exchange)

        # Handle end_date if not provided
        if end_date is None:
            end_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S')
            date_obj = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S')
            end_date = date_obj.strftime('%Y-%m-%dT%H:%M') + ':00Z'

        # Fetch OHLCV data for the full range
        starter = time.time()
        print(f"Trying to request data from {start_date} till {end_date} on timeframe {timeframe}...")
        try:
            ohlcv_data, _ = util.fetch_ohlcv(coin1, timeframe, start_date, end_date)
        except Exception as e:
            exit(f"Unable to fetch data, error:\n{e}")
        print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")

        # Convert OHLCV data into a DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect trapped buyers/sellers and add signals
        df = detect_trap_signals(df=df, lookback=14, trap_threshold=0.005)

        # Count the long and short signals
        long_signals_count = df['long_signal'].sum()
        short_signals_count = df['short_signal'].sum()

        print(f"Long signals detected: {long_signals_count}")
        print(f"Short signals detected: {short_signals_count}")

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        dir = 'none'

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            if not trade_active:
                # Check if any long or short signals are detected
                if df['long_signal'].iloc[i]:
                    print(f"Long signal detected on {df.index[i]}")
                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - loss / 100)
                    target_price = entry_price * (1 + target / 100)
                    trade_active = True
                    trade_open_time = df.index[i]
                    dir = 'long'
                    total_trades += 1

                elif df['short_signal'].iloc[i]:
                    print(f"Short signal detected on {df.index[i]}")
                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + loss / 100)  # Stop-loss for short
                    target_price = entry_price * (1 - target / 100)  # Target for short
                    trade_active = True
                    trade_open_time = df.index[i]
                    dir = 'short'
                    total_trades += 1

            if trade_active:
                # If a trade is active, simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]
                if dir == 'long':
                    if current_price < stop_loss:
                        trade_pnl = ((current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Stop-loss hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        stop_loss_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                    if current_price >= target_price:
                        trade_pnl = ((current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Target hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        target_hit_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                if dir == 'short':
                    if current_price > stop_loss:
                        trade_pnl = (-(current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Stop-loss hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        stop_loss_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                    if current_price <= target_price:
                        trade_pnl = (-(current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Target hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        target_hit_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

        # Statistics
        print("\n--- Backtest Summary ---")
        print(f"Total Trades: {total_trades}")
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        print(f"Win Rate: {win_rate:.2f}%")
        avg_trade_duration = sum(trade_durations) / total_trades if total_trades > 0 else 0
        print(f"Average Trade Duration: {avg_trade_duration:.2f} seconds")

        # Return PnL for additional analysis if needed
        return total_pnl
    else:
        print("running on pre selected data")
        df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Detect trapped buyers/sellers and add signals
        df = detect_trap_signals(df=df, lookback=14, trap_threshold=0.005)

        # Count the long and short signals
        long_signals_count = df['long_signal'].sum()
        short_signals_count = df['short_signal'].sum()

        print(f"Long signals detected: {long_signals_count}")
        print(f"Short signals detected: {short_signals_count}")

        # Variables to track trade status
        trade_active = False
        entry_price = None
        stop_loss = None
        target_price = None
        trade_open_time = None
        dir = 'none'

        # Iterate over the DataFrame (full dataset)
        for i in range(len(df)):
            if not trade_active:
                # Check if any long or short signals are detected
                if df['long_signal'].iloc[i]:
                    print(f"Long signal detected on {df.index[i]}")
                    # Enter a new long trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 - loss / 100)
                    target_price = entry_price * (1 + target / 100)
                    trade_active = True
                    trade_open_time = df.index[i]
                    dir = 'long'
                    total_trades += 1

                elif df['short_signal'].iloc[i]:
                    print(f"Short signal detected on {df.index[i]}")
                    # Enter a new short trade
                    entry_price = df['close'].iloc[i]
                    stop_loss = entry_price * (1 + loss / 100)  # Stop-loss for short
                    target_price = entry_price * (1 - target / 100)  # Target for short
                    trade_active = True
                    trade_open_time = df.index[i]
                    dir = 'short'
                    total_trades += 1

            if trade_active:
                # If a trade is active, simulate the trade by tracking PnL
                current_price = df['close'].iloc[i]
                if dir == 'long':
                    if current_price < stop_loss:
                        trade_pnl = ((current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Stop-loss hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        stop_loss_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                    if current_price >= target_price:
                        trade_pnl = ((current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Target hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        target_hit_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                if dir == 'short':
                    if current_price > stop_loss:
                        trade_pnl = (-(current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Stop-loss hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        stop_loss_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

                    if current_price <= target_price:
                        trade_pnl = (-(current_price - entry_price) / entry_price) * leverage * 100
                        print(f"Target hit on {df.index[i]} with PnL: {trade_pnl}%")
                        dir = 'none'
                        target_hit_cases += 1
                        trade_active = False  # Close the trade
                        pnl_per_trade.append(trade_pnl)
                        cumulative_pnl.append(total_pnl)
                        trade_durations.append((df.index[i] - trade_open_time).total_seconds())
                        hours_since_start.append((df.index[i] - trade_open_time).total_seconds() / 3600)
                        continue  # Move to next row

        # Statistics
        print("\n--- Backtest Summary ---")
        print(f"Total Trades: {total_trades}")
        win_rate = (target_hit_cases / total_trades) * 100 if total_trades > 0 else 0
        print(f"Win Rate: {win_rate:.2f}%")
        avg_trade_duration = sum(trade_durations) / total_trades if total_trades > 0 else 0
        print(f"Average Trade Duration: {avg_trade_duration:.2f} seconds")

        # Return PnL for additional analysis if needed
        return total_pnl



# Example usage
# Initialize exchange and utility objects
EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
start_date = '2024-01-01T00:00:00Z'
end_date = '2024-09-30T00:00:00Z'
coin = 'SOL/USDT'
util = utilities(exchange)
starter = time.time()
print(f"Trying to request data from {start_date} till {end_date} ...")
try:
    ohlcv_data, _ = util.fetch_ohlcv(coin, '1m', start_date, end_date)
except Exception as e:
    exit(f"Unable to fetch data, error:\n{e}")
print(f"Data fetched after {time.time() - starter} seconds and starting backtesting")
results = []  # Store results here
for rollback in range(15):
    for threshold in [0.001, 0.002, 0.003, 0.004, 0.005]:
        for target in [0.1, 0.5, 0.75, 1, 2]:
            for loss in [0.1, 0.5, 0.75, 1, 2]:
                z=backtest_pattern(df=ohlcv_data.copy(), target=target, loss=loss, rollback=rollback, trap_threshold=threshold)
                # Store the results for this specific combination
                results.append({
                    'rollback': rollback,
                    'trap_threshold': threshold,
                    'target': target,
                    'loss': loss,
                    'total_pnl': z,
                })

                # Convert results to a DataFrame for easier viewing
results_df = pd.DataFrame(results)

            # Sort by highest total PnL
results_df = results_df.sort_values(by='total_pnl', ascending=False)

            # Print top 10 best results
print("Top 10 Results by Total PnL:")
print(results_df.head(10))