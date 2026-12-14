import time
import ccxt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from ta import volatility as volta
from ta import volatility as volta, momentum as mom
from ta.trend import IchimokuIndicator
from ta.trend import EMAIndicator
from ta.trend import MACD as taMACD
from ta.momentum import StochasticOscillator
from ta.volatility import BollingerBands
from ta.utils import dropna
import ta
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import bybit_Client


#TODO: REVEIW AND MOVE TO PureTA folder
# Initialize the exchange and utility functions
exchange = ccxt.bybit()
util = utilities(exchange)
def clean_dataframe(df):
    df[['high', 'low', 'close']] = df[['high', 'low', 'close']].astype(float)
    df = df.dropna(subset=['high', 'low', 'close'])  # Drop rows with NaNs in these columns
    return df



# Function to fetch futures data from Bybit using CCXT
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
        if df['close'].iloc[i - 1] <= df['upper_band'].iloc[i - 1]:
            df.loc[df.index[i], 'supertrend'] = df['lower_band'].iloc[i]
        else:
            df.loc[df.index[i], 'supertrend'] = df['upper_band'].iloc[i]

        if df['close'].iloc[i] > df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = 1  # Bullish
        elif df['close'].iloc[i] < df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = -1  # Bearish

    return df


# Strategy Functions
def strategy_macd_rsi(df, atr_period=10, multiplier=3):
    df['macd'] = df['close'].ewm(span=12).mean() - df['close'].ewm(span=26).mean()
    df['macd_signal'] = df['macd'].ewm(span=9).mean()
    df['macd_hist'] = df['macd'] - df['macd_signal']
    df['rsi'] = df['close'].rolling(window=14).apply(lambda x: 100 - (100 / (1 + (x[-1] / x.max()))))
    df['Trade_Signal'] = 0  # 1 for Long, -1 for Short

    for i in range(1, len(df)):
        if df['macd'].iloc[i] > df['macd_signal'].iloc[i] and df['rsi'].iloc[i] < 30:
            df.loc[df.index[i], 'Trade_Signal'] = 1  # Long Signal
        elif df['macd'].iloc[i] < df['macd_signal'].iloc[i] and df['rsi'].iloc[i] > 70:
            df.loc[df.index[i], 'Trade_Signal'] = -1  # Short Signal

    return df


def strategy_bb_supertrend(df, atr_period=10, multiplier=3):
    # Bollinger Bands
    bb_indicator = volta.BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()

    # Supertrend
    df = calculate_supertrend(df, atr_period=atr_period, multiplier=multiplier)

    # Trading Signals
    df['Trade_Signal'] = 0  # 1 for Long, -1 for Short
    for i in range(1, len(df)):
        if df['close'].iloc[i] < df['bb_lower_band'].iloc[i] and df['supertrend_direction'].iloc[i] == 1:
            df.loc[df.index[i], 'Trade_Signal'] = 1  # Long Signal
        elif df['close'].iloc[i] > df['bb_upper_band'].iloc[i] and df['supertrend_direction'].iloc[i] == -1:
            df.loc[df.index[i], 'Trade_Signal'] = -1  # Short Signal

    return df


def strategy_rsi_bb(df, atr_period=10, multiplier=3):
    # Bollinger Bands
    bb_indicator = volta.BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()

    # RSI
    df['rsi'] = df['close'].rolling(window=14).apply(lambda x: 100 - (100 / (1 + (x[-1] / x.max()))))

    # Trading Signals
    df['Trade_Signal'] = 0  # 1 for Long, -1 for Short
    for i in range(1, len(df)):
        if df['close'].iloc[i] < df['bb_lower_band'].iloc[i] and df['rsi'].iloc[i] < 30:
            df.loc[df.index[i], 'Trade_Signal'] = 1  # Long Signal
        elif df['close'].iloc[i] > df['bb_upper_band'].iloc[i] and df['rsi'].iloc[i] > 70:
            df.loc[df.index[i], 'Trade_Signal'] = -1  # Short Signal

    return df


def strategy_ichimoku_ma(df):
    # Clean DataFrame
    df = clean_dataframe(df)

    # Initialize IchimokuIndicator with default parameters
    ichimoku = IchimokuIndicator(
        df['high'],
        df['low'],
        window1=9,  # default value
        window2=26,  # default value
        window3=52,  # default value
        visual=False,  # default value
        fillna=True  # to fill NaN values
    )
    df['ichimoku_a'] = ichimoku.ichimoku_a()
    df['ichimoku_b'] = ichimoku.ichimoku_b()
    df['ichimoku_base'] = ichimoku.ichimoku_base_line()
    df['ichimoku_conversion'] = ichimoku.ichimoku_conversion_line()

    # Initialize EMAIndicator
    ema50 = EMAIndicator(df['close'], window=50)
    ema200 = EMAIndicator(df['close'], window=200)
    df['ema50'] = ema50.ema_indicator()
    df['ema200'] = ema200.ema_indicator()
    df['Trade_Signal'] = 0

    # Generate trade signals
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['ichimoku_a'].iloc[i] and df['close'].iloc[i] > df['ichimoku_b'].iloc[i]:
            if df['ema50'].iloc[i] > df['ema200'].iloc[i]:
                df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] < df['ichimoku_a'].iloc[i] and df['close'].iloc[i] < df['ichimoku_b'].iloc[i]:
            if df['ema50'].iloc[i] < df['ema200'].iloc[i]:
                df.loc[df.index[i], 'Trade_Signal'] = -1

    return df
def strategy_bb_rsi(df):
    bb_indicator = BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()
    df['rsi'] = mom.RSIIndicator(df['close']).rsi()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['close'].iloc[i] < df['bb_lower_band'].iloc[i] and df['rsi'].iloc[i] < 30:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] > df['bb_upper_band'].iloc[i] and df['rsi'].iloc[i] > 70:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_atr_bb(df, atr_period=10, multiplier=3):
    # Bollinger Bands
    bb_indicator = volta.BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()

    # ATR
    df['atr'] = volta.average_true_range(df['high'], df['low'], df['close'], window=atr_period)

    # Trading Signals
    df['Trade_Signal'] = 0  # 1 for Long, -1 for Short
    for i in range(1, len(df)):
        if df['close'].iloc[i] < df['bb_lower_band'].iloc[i] and df['atr'].iloc[i] > \
                df['atr'].rolling(window=20).mean().iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1  # Long Signal
        elif df['close'].iloc[i] > df['bb_upper_band'].iloc[i] and df['atr'].iloc[i] < \
                df['atr'].rolling(window=20).mean().iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1  # Short Signal

    return df

def strategy_fibonacci_ma(df):
    # Calculate Fibonacci levels
    max_price = df['high'].max()
    min_price = df['low'].min()
    df['fibonacci_23.6'] = min_price + 0.236 * (max_price - min_price)
    df['fibonacci_38.2'] = min_price + 0.382 * (max_price - min_price)
    df['fibonacci_50'] = min_price + 0.5 * (max_price - min_price)
    df['fibonacci_61.8'] = min_price + 0.618 * (max_price - min_price)

    # Moving Averages
    ema50 = EMAIndicator(df['close'], window=50)
    ema200 = EMAIndicator(df['close'], window=200)
    df['ema50'] = ema50.ema_indicator()
    df['ema200'] = ema200.ema_indicator()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['close'].iloc[i] <= df['fibonacci_50'].iloc[i] and df['close'].iloc[i] > df['ema50'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] >= df['fibonacci_50'].iloc[i] and df['close'].iloc[i] < df['ema50'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_stochastic_macd(df):
    stoch = StochasticOscillator(df['high'], df['low'], df['close'])
    df['stochastic'] = stoch.stoch()
    df['stochastic_signal'] = stoch.stoch_signal()

    macd_indicator = taMACD(df['close'])
    df['macd'] = macd_indicator.macd()
    df['macd_signal'] = macd_indicator.macd_signal()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['stochastic'].iloc[i] < 20 and df['macd'].iloc[i] > df['macd_signal'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['stochastic'].iloc[i] > 80 and df['macd'].iloc[i] < df['macd_signal'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_rsi_fibonacci(df):
    # Calculate Fibonacci levels
    max_price = df['high'].max()
    min_price = df['low'].min()
    df['fibonacci_23.6'] = min_price + 0.236 * (max_price - min_price)
    df['fibonacci_38.2'] = min_price + 0.382 * (max_price - min_price)
    df['fibonacci_50'] = min_price + 0.5 * (max_price - min_price)
    df['fibonacci_61.8'] = min_price + 0.618 * (max_price - min_price)

    df['rsi'] = mom.RSIIndicator(df['close']).rsi()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['close'].iloc[i] <= df['fibonacci_50'].iloc[i] and df['rsi'].iloc[i] < 30:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] >= df['fibonacci_50'].iloc[i] and df['rsi'].iloc[i] > 70:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df

def strategy_volume_patterns(df):
    # Example: Check for increasing volume patterns
    df['volume_change'] = df['volume'].pct_change()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['volume_change'].iloc[i] > 0.1:  # Assuming a 10% increase in volume
            if df['close'].iloc[i] > df['close'].iloc[i-1]:
                df.loc[df.index[i], 'Trade_Signal'] = 1
            elif df['close'].iloc[i] < df['close'].iloc[i-1]:
                df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_ichimoku_rsi(df):
    # Clean the DataFrame
    df = clean_dataframe(df)

    # Initialize IchimokuIndicator with default parameters
    ichimoku = IchimokuIndicator(
        high=df['high'],
        low=df['low'],
        window1=9,  # default value
        window2=26,  # default value
        window3=52,  # default value
        visual=False,  # default value
        fillna=True  # to fill NaN values
    )

    # Add Ichimoku indicators to DataFrame
    df['ichimoku_a'] = ichimoku.ichimoku_a()
    df['ichimoku_b'] = ichimoku.ichimoku_b()
    df['ichimoku_base'] = ichimoku.ichimoku_base_line()
    df['ichimoku_conversion'] = ichimoku.ichimoku_conversion_line()

    # Initialize RSIIndicator
    rsi = mom.RSIIndicator(df['close'], window=14)  # default window size is 14
    df['rsi'] = rsi.rsi()

    # Initialize Trade_Signal column
    df['Trade_Signal'] = 0

    # Generate trade signals
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['ichimoku_a'].iloc[i] and df['close'].iloc[i] > df['ichimoku_b'].iloc[i]:
            if df['rsi'].iloc[i] < 70:
                df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] < df['ichimoku_a'].iloc[i] and df['close'].iloc[i] < df['ichimoku_b'].iloc[i]:
            if df['rsi'].iloc[i] > 30:
                df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_macd_bb(df):
    macd_indicator = taMACD(df['close'])
    df['macd'] = macd_indicator.macd()
    df['macd_signal'] = macd_indicator.macd_signal()

    bb_indicator = BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['macd'].iloc[i] > df['macd_signal'].iloc[i] and df['close'].iloc[i] > df['bb_lower_band'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['macd'].iloc[i] < df['macd_signal'].iloc[i] and df['close'].iloc[i] < df['bb_upper_band'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df



def strategy_volume_atr(df):
    df['atr'] = volta.average_true_range(df['high'], df['low'], df['close'], window=14)
    df['volume_change'] = df['volume'].pct_change()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['volume_change'].iloc[i] > 0.1 and df['atr'].iloc[i] > 0.01:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['volume_change'].iloc[i] < -0.1 and df['atr'].iloc[i] > 0.01:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df

def strategy_supertrend_volume(df):
    df = calculate_supertrend(df)
    df['volume_change'] = df['volume'].pct_change()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['supertrend_direction'].iloc[i] == 1 and df['volume_change'].iloc[i] > 0.1:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['supertrend_direction'].iloc[i] == -1 and df['volume_change'].iloc[i] < -0.1:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_fibonacci_macd(df):
    max_price = df['high'].max()
    min_price = df['low'].min()
    df['fibonacci_23.6'] = min_price + 0.236 * (max_price - min_price)
    df['fibonacci_38.2'] = min_price + 0.382 * (max_price - min_price)
    df['fibonacci_50'] = min_price + 0.5 * (max_price - min_price)
    df['fibonacci_61.8'] = min_price + 0.618 * (max_price - min_price)

    macd_indicator = taMACD(df['close'])
    df['macd'] = macd_indicator.macd()
    df['macd_signal'] = macd_indicator.macd_signal()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['close'].iloc[i] <= df['fibonacci_50'].iloc[i] and df['macd'].iloc[i] > df['macd_signal'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['close'].iloc[i] >= df['fibonacci_50'].iloc[i] and df['macd'].iloc[i] < df['macd_signal'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df


def strategy_stochastic_ma(df):
    stoch = StochasticOscillator(df['high'], df['low'], df['close'])
    df['stochastic'] = stoch.stoch()
    df['stochastic_signal'] = stoch.stoch_signal()

    ema50 = EMAIndicator(df['close'], window=50)
    ema200 = EMAIndicator(df['close'], window=200)
    df['ema50'] = ema50.ema_indicator()
    df['ema200'] = ema200.ema_indicator()
    df['Trade_Signal'] = 0

    for i in range(1, len(df)):
        if df['stochastic'].iloc[i] < 20 and df['ema50'].iloc[i] > df['ema200'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = 1
        elif df['stochastic'].iloc[i] > 80 and df['ema50'].iloc[i] < df['ema200'].iloc[i]:
            df.loc[df.index[i], 'Trade_Signal'] = -1

    return df
def backtest(df, initial_bet=100, leverage=1, mode="normal"):
    # Convert start_date to a pandas Timestamp with timezone awareness


    # Ensure index is in datetime format and timezone-naive
    df.index = pd.to_datetime(df.index).tz_localize(None)  # Ensure timezone-naive



    # Initialize variables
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
            # Fixed position size based on initial_bet
            position_size = initial_bet

            # Enter long position
            if df['Trade_Signal'].iloc[i] == 1:
                position = position_size / current_price
                entry_price = current_price
                entry_stop_loss = df['Stop_Loss_Price'].iloc[i] if 'Stop_Loss_Price' in df.columns else None
                entry_target_price = df['Target_Price'].iloc[i] if 'Target_Price' in df.columns else None
                trade_entries.append(current_time)
                long_trades += 1
                print(f"ENTERING [LONG] TRADE AT [DATETIME] {current_time} AT [PRICE] {entry_price} WITH TARGET {entry_target_price} AND STOP-LOSS {entry_stop_loss}")

            # Enter short position
            elif df['Trade_Signal'].iloc[i] == -1:
                position = - (position_size / current_price)
                entry_price = current_price
                entry_stop_loss = df['Stop_Loss_Price'].iloc[i] if 'Stop_Loss_Price' in df.columns else None
                entry_target_price = df['Target_Price'].iloc[i] if 'Target_Price' in df.columns else None
                trade_entries.append(current_time)
                short_trades += 1
                print(f"ENTERING [SHORT] TRADE AT [DATETIME] {current_time} AT [PRICE] {entry_price} WITH TARGET {entry_target_price} AND STOP-LOSS {entry_stop_loss}")

        # Manage open positions (exit logic)
        if position != 0:
            # Check for Long Position Exit
            if position > 0:
                if (entry_stop_loss is not None and current_price <= entry_stop_loss) or \
                        (entry_target_price is not None and current_price >= entry_target_price):
                    exit_price = current_price
                    pnl = ((exit_price - entry_price) / entry_price) * 100 * leverage  # PnL calculation for long
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    if pnl > 0:
                        long_wins += 1
                    else:
                        long_losses += 1
                    position = 0  # Reset position after exit
                    print(f"EXITING [LONG] TRADE AT [DATETIME] {current_time} WITH [PNL] {pnl}. NEW TOTAL BALANCE {total_pnls}")


            # Check for Short Position Exit
            elif position < 0:
                if (entry_stop_loss is not None and current_price >= entry_stop_loss) or \
                        (entry_target_price is not None and current_price <= entry_target_price):
                    exit_price = current_price
                    pnl = ((entry_price - exit_price) / entry_price) * 100 * leverage  # PnL calculation for short
                    trade_pnls.append(pnl)
                    trade_exits.append(current_time)
                    total_pnls += pnl
                    if pnl > 0:
                        short_wins += 1
                    else:
                        short_losses += 1
                    position = 0  # Reset position after exit
                    print(f"EXITING [SHORT] TRADE AT [DATETIME] {current_time} WITH [PNL] {pnl}. NEW TOTAL BALANCE {total_pnls}")

        # Calculate equity (though not used for balance calculation anymore)
        equity = (position * current_price if position != 0 else 0)
        equity_curve.append(equity)

    # Add the equity curve to the DataFrame
    if len(equity_curve) > len(df):
        equity_curve = equity_curve[:len(df)]
    elif len(equity_curve) < len(df):
        equity_curve += [equity_curve[-1]] * (len(df) - len(equity_curve))
    df['Equity_Curve'] = equity_curve

    # Print summary
    print("\n\n")
    print(f"Backtest Summary: Total PnLs = {total_pnls:.2f}%")
    print(f"Long Trades: {long_trades}, Wins: {long_wins}, Losses: {long_losses}")
    print(f"Short Trades: {short_trades}, Wins: {short_wins}, Losses: {short_losses}")
    print("\n\n")

    return df, trade_pnls, trade_entries, trade_exits


if __name__ == "__main__":
    print("started")
    start_time_data = time.time()
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-08-25T00:00:00Z'
    # Fetch the futures data
    data, _ = util.fetch_ohlcv(symbol='BTC/USDT', timeframe='1m', start_date=start_date, end_date=end_date)
    data.set_index('timestamp', inplace=True)
    print(f"data fetched successfully after {time.time()-start_time_data} seconds")


    #data_copy_for_strategy_macd_rsi, data_copy_for_strategy_bb_supertrend, data_copy_for_strategy_rsi_bb, data_copy_for_strategy_ichimoku_ma, data_copy_for_strategy_bb_rsi, data_copy_for_strategy_atr_bb, data_copy_for_strategy_fibonacci_ma, data_copy_for_strategy_stochastic_macd, data_copy_for_strategy_rsi_fibonacci, data_copy_for_strategy_volume_patterns, data_copy_for_strategy_ichimoku_rsi, data_copy_for_strategy_macd_bb, data_copy_for_strategy_volume_atr, data_copy_for_strategy_supertrend_volume, data_copy_for_strategy_fibonacci_macd, data_copy_for_strategy_stochastic_ma = data.copy()
    # Assuming 'data' is your original DataFrame
    data_copy_for_strategy_macd_rsi = data.copy()
    data_copy_for_strategy_macd_rsi = strategy_macd_rsi(data_copy_for_strategy_macd_rsi)



    data_copy_for_strategy_bb_supertrend = data.copy()
    data_copy_for_strategy_bb_supertrend = strategy_bb_supertrend(data_copy_for_strategy_bb_supertrend)
    #print(data_copy_for_strategy_bb_supertrend[['bb_middle_band', 'bb_upper_band', 'bb_lower_band', 'Trade_Signal']].tail(50))

    # # Sort by RSI in descending order (highest RSI first)
    # sorted_by_highest_rsi = data_copy_for_strategy_bb_supertrend.sort_values(by='bb_middle_band', ascending=False)
    # print("Data sorted by highest RSI:")
    # print(sorted_by_highest_rsi[['bb_middle_band', 'bb_upper_band', 'bb_lower_band', 'Trade_Signal']])
    #
    # # Sort by RSI in ascending order (lowest RSI first)
    # sorted_by_lowest_rsi = data_copy_for_strategy_bb_supertrend.sort_values(by='bb_middle_band', ascending=True)
    # print("\nData sorted by lowest RSI:")
    # print(sorted_by_lowest_rsi[['bb_middle_band', 'bb_upper_band', 'bb_lower_band', 'Trade_Signal']])

    data_copy_for_strategy_rsi_bb = data.copy()
    data_copy_for_strategy_rsi_bb = strategy_rsi_bb(data_copy_for_strategy_rsi_bb)

    data_copy_for_strategy_ichimoku_ma = data.copy()
    data_copy_for_strategy_ichimoku_ma = strategy_ichimoku_ma(data_copy_for_strategy_ichimoku_ma)

    data_copy_for_strategy_bb_rsi = data.copy()
    data_copy_for_strategy_bb_rsi = strategy_bb_rsi(data_copy_for_strategy_bb_rsi)

    data_copy_for_strategy_atr_bb = data.copy()
    data_copy_for_strategy_atr_bb = strategy_atr_bb(data_copy_for_strategy_atr_bb)

    data_copy_for_strategy_fibonacci_ma = data.copy()
    data_copy_for_strategy_fibonacci_ma = strategy_fibonacci_ma(data_copy_for_strategy_fibonacci_ma)

    data_copy_for_strategy_stochastic_macd = data.copy()
    data_copy_for_strategy_stochastic_macd= strategy_stochastic_macd(data_copy_for_strategy_stochastic_macd)

    data_copy_for_strategy_rsi_fibonacci = data.copy()
    data_copy_for_strategy_rsi_fibonacci = strategy_rsi_fibonacci(data_copy_for_strategy_rsi_fibonacci)

    data_copy_for_strategy_volume_patterns = data.copy()
    data_copy_for_strategy_volume_patterns = strategy_volume_patterns(data_copy_for_strategy_volume_patterns)

    data_copy_for_strategy_ichimoku_rsi = data.copy()
    data_copy_for_strategy_ichimoku_rsi = strategy_ichimoku_rsi(data_copy_for_strategy_ichimoku_rsi)

    data_copy_for_strategy_macd_bb = data.copy()
    data_copy_for_strategy_macd_bb = strategy_macd_bb(data_copy_for_strategy_macd_bb)

    data_copy_for_strategy_volume_atr = data.copy()
    data_copy_for_strategy_volume_atr = strategy_volume_atr(data_copy_for_strategy_volume_atr)

    data_copy_for_strategy_supertrend_volume = data.copy()
    data_copy_for_strategy_supertrend_volume = strategy_supertrend_volume(data_copy_for_strategy_supertrend_volume)

    data_copy_for_strategy_fibonacci_macd = data.copy()
    data_copy_for_strategy_fibonacci_macd = strategy_fibonacci_macd(data_copy_for_strategy_fibonacci_macd)

    data_copy_for_strategy_stochastic_ma = data.copy()
    data_copy_for_strategy_stochastic_ma = strategy_stochastic_ma(data_copy_for_strategy_stochastic_ma)

    #...
    leverage = 10
    initial_balance = 100
    print("Backtesting strategy_macd_rsi")
    data_copy_for_strategy_macd_rsi_result, _, _, _ = backtest(
        data_copy_for_strategy_macd_rsi,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_bb_supertrend")
    data_copy_for_strategy_bb_supertrend_result, _, _, _ = backtest(
        data_copy_for_strategy_bb_supertrend,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_rsi_bb")
    data_copy_for_strategy_rsi_bb_result, _, _, _ = backtest(
        data_copy_for_strategy_rsi_bb,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_ichimoku_ma")
    data_copy_for_strategy_ichimoku_ma_result, _, _, _ = backtest(
        data_copy_for_strategy_ichimoku_ma,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_bb_rsi")
    data_copy_for_strategy_bb_rsi_result, _, _, _ = backtest(
        data_copy_for_strategy_bb_rsi,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_atr_bb")
    data_copy_for_strategy_atr_bb_result, _, _, _ = backtest(
        data_copy_for_strategy_atr_bb,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_fibonacci_ma")
    data_copy_for_strategy_fibonacci_ma_result, _, _, _ = backtest(
        data_copy_for_strategy_fibonacci_ma,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_stochastic_macd")
    data_copy_for_strategy_stochastic_macd_result, _, _, _ = backtest(
        data_copy_for_strategy_stochastic_macd,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_rsi_fibonacci")
    data_copy_for_strategy_rsi_fibonacci_result, _, _, _ = backtest(
        data_copy_for_strategy_rsi_fibonacci,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_volume_patterns")
    data_copy_for_strategy_volume_patterns_result, _, _, _ = backtest(
        data_copy_for_strategy_volume_patterns,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_ichimoku_rsi")
    data_copy_for_strategy_ichimoku_rsi_result, _, _, _ = backtest(
        data_copy_for_strategy_ichimoku_rsi,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_macd_bb")
    data_copy_for_strategy_macd_bb_result, _, _, _ = backtest(
        data_copy_for_strategy_macd_bb,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_volume_atr")
    data_copy_for_strategy_volume_atr_result, _, _, _ = backtest(
        data_copy_for_strategy_volume_atr,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_supertrend_volume")
    data_copy_for_strategy_supertrend_volume_result, _, _, _ = backtest(
        data_copy_for_strategy_supertrend_volume,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_fibonacci_macd")
    data_copy_for_strategy_fibonacci_macd_result, _, _, _ = backtest(
        data_copy_for_strategy_fibonacci_macd,
        initial_bet=initial_balance,
        leverage=leverage
    )

    print("Backtesting strategy_stochastic_ma")
    data_copy_for_strategy_stochastic_ma_result, _, _, _ = backtest(
        data_copy_for_strategy_stochastic_ma,
        initial_bet=initial_balance,
        leverage=leverage
    )


