from Futures_Statistics.secrets_config import SECRETS
import time

import ccxt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from ta import volatility as volta
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import bybit_Client


exchange = ccxt.bybit()
util = utilities(exchange)

# Function to fetch futures data from Binance using CCXT
def fetch_futures_data(symbol='BTC/USDT', timeframe='1h', since=None):
    exchange = ccxt.bybit()
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, params={'type': 'future'})
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df

# Function to calculate Supertrend
def calculate_supertrend(df, atr_period=10, multiplier=3):
    df['atr'] = volta.average_true_range(df['high'], df['low'], df['close'], window=atr_period)
    df['upper_band'] = (df['high'] + df['low']) / 2 + (multiplier * df['atr'])
    df['lower_band'] = (df['high'] + df['low']) / 2 - (multiplier * df['atr'])
    df['supertrend'] = np.nan
    df['supertrend_direction'] = 0

    for i in range(atr_period, len(df)):
        if df['close'].iloc[i-1] <= df['upper_band'].iloc[i-1]:
            df.loc[df.index[i], 'supertrend'] = df['lower_band'].iloc[i]
        else:
            df.loc[df.index[i], 'supertrend'] = df['upper_band'].iloc[i]

        if df['close'].iloc[i] > df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = 1  # Bullish
        elif df['close'].iloc[i] < df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = -1  # Bearish

    return df

def add_indicators(df):
    # Bollinger Bands
    bb_indicator = volta.BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()

    # Supertrend
    df = calculate_supertrend(df, atr_period=10, multiplier=3.0)

    return df

def trading_strategy(df, target=0.03, stop_loss=0.01):
    df['Position'] = 0  # No position at the start
    df['Entry_Price'] = np.nan
    df['Target_Price'] = np.nan
    df['Stop_Loss_Price'] = np.nan
    df['Trade_Signal'] = 0  # 1 for Long, -1 for Short, 0 for No Trade

    for i in range(1, len(df)):
        # Check for Long Entry Signal
        if df['close'].iloc[i] < df['bb_lower_band'].iloc[i] and df['supertrend_direction'].iloc[i] == 1:
            df.loc[df.index[i], 'Trade_Signal'] = 1  # Long Signal
            df.loc[df.index[i], 'Entry_Price'] = df['close'].iloc[i]
            df.loc[df.index[i], 'Target_Price'] = df['close'].iloc[i] * (1 + target)
            df.loc[df.index[i], 'Stop_Loss_Price'] = df['close'].iloc[i] * (1 - stop_loss)

        # Check for Short Entry Signal
        elif df['close'].iloc[i] > df['bb_upper_band'].iloc[i] and df['supertrend_direction'].iloc[i] == -1:
            df.loc[df.index[i], 'Trade_Signal'] = -1  # Short Signal
            df.loc[df.index[i], 'Entry_Price'] = df['close'].iloc[i]
            df.loc[df.index[i], 'Target_Price'] = df['close'].iloc[i] * (1 - target)
            df.loc[df.index[i], 'Stop_Loss_Price'] = df['close'].iloc[i] * (1 + stop_loss)

    return df

def backtest(df, initial_balance=100, leverage=1, start_date='2022-01-01T00:00:00Z', mode="compounding"):
    # Convert start_date to a pandas Timestamp with timezone awareness
    start_date = pd.Timestamp(start_date).tz_localize(None)  # Ensure timezone-naive

    # Ensure index is in datetime format and timezone-naive
    df.index = pd.to_datetime(df.index).tz_localize(None)  # Ensure timezone-naive

    # Filter data based on start_date
    df = df[df.index >= start_date]

    # Initialize variables
    balance = initial_balance
    position = 0
    trade_pnls = []
    equity_curve = []
    trade_entries = []
    trade_exits = []
    entry_stop_loss = None
    entry_target_price = None
    entry_price = None  # Track entry price for PnL calculation

    # Track trading statistics
    long_trades = 0
    short_trades = 0
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0
    total_pnls = 0

    # Iterate over each row in DataFrame
    for i in range(1, len(df)):
        current_time = df.index[i]
        current_price = df['close'].iloc[i]

        # Check for trade entry signals if no position is open
        if position == 0:
            # Determine position size based on mode
            position_size = balance * leverage if mode == "compounding" else initial_balance * leverage

            # Enter long position
            if df['Trade_Signal'].iloc[i] == 1:
                position = balance / current_price
                entry_price = current_price
                entry_stop_loss = df['Stop_Loss_Price'].iloc[i]
                entry_target_price = df['Target_Price'].iloc[i]
                trade_entries.append(current_time)
                #print(f"Enter Long: Date = {current_time}, Price = {current_price:.2f}")
                long_trades += 1

            # Enter short position
            elif df['Trade_Signal'].iloc[i] == -1:
                position = - (balance / current_price)
                entry_price = current_price
                entry_stop_loss = df['Stop_Loss_Price'].iloc[i]
                entry_target_price = df['Target_Price'].iloc[i]
                trade_entries.append(current_time)
                #print(f"Enter Short: Date = {current_time}, Price = {current_price:.2f}")
                short_trades += 1

        # Manage open positions (exit logic)
        if position != 0:
            # Check for Long Position Exit
            if position > 0:
                if current_price >= entry_target_price or current_price <= entry_stop_loss:
                    exit_price = current_price
                    pnl = (exit_price - entry_price) * position * leverage  # Absolute PnL
                    balance += pnl
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    #print(f"Exit Long: Date = {current_time}, Price = {exit_price:.2f}, PnL = {pnl:.2f}, Total Balance = {balance:.2f}")
                    if pnl > 0:
                        long_wins += 1
                    else:
                        long_losses += 1
                    position = 0  # Reset position after exit

            # Check for Short Position Exit
            elif position < 0:
                if current_price <= entry_target_price or current_price >= entry_stop_loss:
                    exit_price = current_price
                    pnl = (entry_price - exit_price) * abs(position) * leverage  # Absolute PnL
                    balance += pnl
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    #print(f"Exit Short: Date = {current_time}, Price = {exit_price:.2f}, PnL = {pnl:.2f}, Total Balance = {balance:.2f}")
                    if pnl > 0:
                        short_wins += 1
                    else:
                        short_losses += 1
                    position = 0  # Reset position after exit

        # Calculate equity
        equity = balance + (position * current_price if position != 0 else 0)
        equity_curve.append(equity)

    # Add the equity curve to the DataFrame
    # Ensure the equity curve length matches the DataFrame length
    if len(equity_curve) > len(df):
        equity_curve = equity_curve[:len(df)]
    elif len(equity_curve) < len(df):
        equity_curve += [equity_curve[-1]] * (len(df) - len(equity_curve))
    df['Equity_Curve'] = equity_curve

    # Print summary
    print(f"Backtest Summary: Final Balance = {balance:.2f}, Total PnLs = {total_pnls:.2f}")
    print(f"Long Trades: {long_trades}, Wins: {long_wins}, Losses: {long_losses}")
    print(f"Short Trades: {short_trades}, Wins: {short_wins}, Losses: {short_losses}")

    return df, trade_pnls, trade_entries, trade_exits

def backtest_reversed_conditions(df, initial_balance=100, leverage=1, start_date='2022-01-01T00:00:00Z', mode="compounding"):
    # Convert start_date to a pandas Timestamp with timezone awareness
    start_date = pd.Timestamp(start_date).tz_localize(None)  # Convert to timezone-naive

    # Ensure index is in datetime format and timezone-naive
    df.index = pd.to_datetime(df.index).tz_localize(None)  # Ensure timezone-naive

    # Filter data based on start_date
    df = df[df.index >= start_date]

    # Initialize variables
    balance = initial_balance
    position = 0
    trade_pnls = []
    equity_curve = []
    trade_entries = []
    trade_exits = []
    entry_stop_loss = None
    entry_target_price = None
    entry_price = None  # Track entry price for PnL calculation

    # Track trading statistics
    long_trades = 0
    short_trades = 0
    long_wins = 0
    short_wins = 0
    long_losses = 0
    short_losses = 0
    total_pnls = 0

    # Iterate over each row in DataFrame
    for i in range(1, len(df)):
        current_time = df.index[i]
        current_price = df['close'].iloc[i]

        # Check for trade entry signals if no position is open
        if position == 0:
            # Determine position size based on mode
            position_size = balance * leverage if mode == "compounding" else initial_balance * leverage

            # Enter short position (reversed long entry)
            if df['Trade_Signal'].iloc[i] == 1:
                position = - (balance / current_price)
                entry_price = current_price
                entry_stop_loss = df['Target_Price'].iloc[i]  # Use target as stop loss
                entry_target_price = df['Stop_Loss_Price'].iloc[i]  # Use stop loss as target
                trade_entries.append(current_time)
                #print(f"Enter Short (Reversed Long): Date = {current_time}, Price = {current_price:.2f}")
                short_trades += 1

            # Enter long position (reversed short entry)
            elif df['Trade_Signal'].iloc[i] == -1:
                position = balance / current_price
                entry_price = current_price
                entry_stop_loss = df['Target_Price'].iloc[i]  # Use target as stop loss
                entry_target_price = df['Stop_Loss_Price'].iloc[i]  # Use stop loss as target
                trade_entries.append(current_time)
                #print(f"Enter Long (Reversed Short): Date = {current_time}, Price = {current_price:.2f}")
                long_trades += 1

        # Manage open positions (exit logic)
        if position != 0:
            # Check for Short Position Exit (Reversed Long Exit)
            if position < 0:
                if current_price <= entry_target_price or current_price >= entry_stop_loss:
                    exit_price = entry_target_price if current_price <= entry_target_price else entry_stop_loss
                    pnl = (entry_price - exit_price) * abs(position) * leverage  # Absolute PnL
                    balance += pnl
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    #print(f"Exit Short: Date = {current_time}, Price = {exit_price:.2f}, PnL = {pnl:.2f}, Total Balance = {balance:.2f}")
                    short_wins += 1 if pnl > 0 else 0
                    short_losses += 1 if pnl <= 0 else 0
                    position = 0  # Reset position after exit

            # Check for Long Position Exit (Reversed Short Exit)
            elif position > 0:
                if current_price >= entry_target_price or current_price <= entry_stop_loss:
                    exit_price = entry_target_price if current_price >= entry_target_price else entry_stop_loss
                    pnl = (exit_price - entry_price) * position * leverage  # Absolute PnL
                    balance += pnl
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    #print(f"Exit Long: Date = {current_time}, Price = {exit_price:.2f}, PnL = {pnl:.2f}, Total Balance = {balance:.2f}")
                    long_wins += 1 if pnl > 0 else 0
                    long_losses += 1 if pnl <= 0 else 0
                    position = 0  # Reset position after exit

        # Calculate equity
        equity = balance + (position * current_price if position != 0 else 0)
        equity_curve.append(equity)

    # Add the equity curve to the DataFrame
    # Ensure the equity curve length matches the DataFrame length
    if len(equity_curve) > len(df):
        equity_curve = equity_curve[:len(df)]
    elif len(equity_curve) < len(df):
        equity_curve += [equity_curve[-1]] * (len(df) - len(equity_curve))
    df['Equity_Curve'] = equity_curve

    # Print summary
    print(f"Backtest Summary: Final Balance = {balance:.2f}, Total PnLs = {total_pnls:.2f}")
    print(f"Long Trades: {long_trades}, Wins: {long_wins}, Losses: {long_losses}")
    print(f"Short Trades: {short_trades}, Wins: {short_wins}, Losses: {short_losses}")

    return df, trade_pnls, trade_entries, trade_exits


def live_simulator(api, symbol, adjusted_symbol, hours=5, target=0.03, stop_loss=0.01, initial_balance=100, leverage=10,
                   mode="normal"):
    # Initialize variables
    balance = initial_balance
    position = 0
    entry_price = None
    target_price = None
    stop_loss_price = None
    trade_pnls = []
    equity_curve = []

    # Convert hours to seconds for the simulation loop
    end_time = time.time() + (hours * 3600)

    print(f"Starting live simulation for {symbol}")
    print(f"Initial Balance: {balance}")

    while time.time() < end_time:
        if position == 0:
            # Fetch real-time data and apply trading strategy
            df = fetch_futures_data(symbol=adjusted_symbol, timeframe='1m')
            df = add_indicators(df)
            df = trading_strategy(df, target, stop_loss)
            latest_data = df.iloc[-1]
            current_price = float(api.get_future_price(symbol))

            # Enter long position
            if latest_data['Position'] == 1:
                entry_price = current_price
                target_price = entry_price * (1 + target)
                stop_loss_price = entry_price * (1 - stop_loss)
                position = balance / entry_price
                balance -= position * entry_price
                print(f"Enter Long: Price = {entry_price}, Position = {position}")
                print(
                    f"we have a trade long trade of entry: {entry_price} with target price: {target_price} and stop-loss price: {stop_loss_price}")

            # Enter short position
            elif latest_data['Position'] == -1:
                entry_price = current_price
                target_price = entry_price * (1 - target)
                stop_loss_price = entry_price * (1 + stop_loss)
                position = - (balance / entry_price)
                balance -= abs(position) * entry_price
                print(f"Enter Short: Price = {entry_price}, Position = {abs(position)}")
                print(f"we have a trade short trade of entry: {entry_price} with target price: {target_price} and stop-loss price: {stop_loss_price}")
        # Check exit conditions if there is an active position
        if position != 0:

            while position != 0 and time.time() < end_time:
                # Fetch the current price
                current_price = float(api.get_future_price(symbol))

                if position > 0:  # Long position
                    if current_price >= target_price:
                        pnl = ((current_price - entry_price) / entry_price) * 100 * leverage
                        balance += position * current_price
                        trade_pnls.append(pnl)
                        print(f"Exit Long: Price = {current_price}, PnL = {pnl}%, Total Balance = {balance}")
                        position = 0
                    elif current_price <= stop_loss_price:
                        pnl = ((current_price - entry_price) / entry_price) * 100 * leverage
                        balance += position * current_price
                        trade_pnls.append(pnl)
                        print(
                            f"Exit Long (Stop-Loss): Price = {current_price}, PnL = {pnl}%, Total Balance = {balance}")
                        position = 0

                elif position < 0:  # Short position
                    if current_price <= target_price:
                        pnl = ((entry_price - current_price) / entry_price) * 100 * leverage
                        balance += abs(position) * current_price
                        trade_pnls.append(pnl)
                        print(f"Exit Short: Price = {current_price}, PnL = {pnl}%, Total Balance = {balance}")
                        position = 0
                    elif current_price >= stop_loss_price:
                        pnl = ((entry_price - current_price) / entry_price) * 100 * leverage
                        balance += abs(position) * current_price
                        trade_pnls.append(pnl)
                        print(
                            f"Exit Short (Stop-Loss): Price = {current_price}, PnL = {pnl}%, Total Balance = {balance}")
                        position = 0

                # Update equity curve
                equity = balance + (position * current_price if position != 0 else 0)
                equity_curve.append(equity)

                # Wait for a short period before the next price check
                time.sleep(10)

        # Update equity curve if no position is active
        if position == 0:
            equity = balance
            equity_curve.append(equity)
            # Wait for a short period before fetching new data
            time.sleep(10)

    # Calculate cumulative PnL
    cumulative_pnls = pd.Series(trade_pnls).cumsum()

    # Plot equity curve and cumulative PnL
    plt.figure(figsize=(12, 6))
    plt.plot(equity_curve, label='Equity Curve')
    plt.title('Equity Curve During Live Simulation')
    plt.xlabel('Time (seconds)')
    plt.ylabel('Equity')
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 6))
    plt.plot(cumulative_pnls, label='Cumulative PnL', color='red')
    plt.title('Cumulative PnL During Live Simulation')
    plt.xlabel('Time (seconds)')
    plt.ylabel('Cumulative PnL')
    plt.legend()
    plt.show()

    print("Live simulation finished.")
    print(f"Final Balance: {balance}")



if __name__ == "__main__":
    bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"],
                                                api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
    #live_simulator(bybit_api_nestor, 'BTCUSDT', 'BTC/USDT', hours=5, target=0.03, stop_loss=0.01, initial_balance=100, leverage=10, mode="normal")


    print("started")
    start_date = '2023-01-10T00:00:00Z'
    end_date = '2024-08-25T00:00:00Z'
    # Fetch the futures data
    data, _ = util.fetch_ohlcv(symbol='BTC/USDT', timeframe='1m', start_date=start_date, end_date=end_date)
    data.set_index('timestamp', inplace=True)

    # Add indicators
    data = add_indicators(data)

    # Apply trading strategy with target and stop-loss
    data = trading_strategy(data, target=0.03, stop_loss=0.01)

    # Backtest with leverage and start date
    leverage = 10
    data_copy = data.copy()
    data = backtest(data, initial_balance=100, leverage=leverage, start_date=start_date, mode='normal')
    data_copy = backtest_reversed_conditions(data_copy, initial_balance=100, leverage=leverage, start_date=start_date, mode='normal')

    # Plot the equity curve
    plt.figure(figsize=(12, 6))
    plt.plot(data['Equity'], label='Equity Curve')
    plt.title('Equity Curve with Bollinger Bands and Supertrend Strategy on Futures')
    plt.xlabel('Date')
    plt.ylabel('Equity')
    plt.legend()
    plt.show()

    # Plot PnL
    plt.figure(figsize=(12, 6))
    plt.plot(data['Cumulative PnL'], label='Cumulative PnL')
    plt.title('Cumulative PnL with Bollinger Bands and Supertrend Strategy on Futures')
    plt.xlabel('Date')
    plt.ylabel('Cumulative PnL')
    plt.legend()
    plt.show()
