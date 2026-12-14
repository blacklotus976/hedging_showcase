import numpy as np
import pandas as pd
import datetime as dt
import ccxt
from Futures_Statistics.Services import UiUiTheAnalyser
exchange_id = 'binance'
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})
from datetime import datetime, timedelta



# Example function to fetch OHLCV data (replace this with your actual data fetching mechanism)
def fetch_ohlcv(symbol, timeframe, hours=2, limit=1000):
    all_ohlcv = UiUiTheAnalyser.fetch_ohlcv(symbol,timeframe,hours, limit)
    df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df.sort_index(inplace=True)
    return df

# Function to calculate True Strength Index (TSI)
def tsi(df, r, s, m):
    diff = df['close'].diff(1)
    abs_diff = diff.abs()
    pc = diff / df['close'].shift(1)
    epc = abs_diff / df['close'].shift(1)
    tsi = 100 * (pd.Series(pc.ewm(span=r, min_periods=r-1).mean()) / pd.Series(epc.ewm(span=r, min_periods=r-1).mean())).shift(1)
    tsi_signal = pd.Series(tsi.ewm(span=s, min_periods=s-1).mean())
    tsi_histogram = tsi - tsi_signal
    tsi_direction = np.where(tsi_histogram > 0, 1, np.where(tsi_histogram < 0, -1, 0))
    tsi_direction_series = pd.Series(tsi_direction)
    tsi_swing = pd.Series(tsi_direction_series.ewm(span=m, min_periods=m-1).mean()).shift(1)
    return tsi, tsi_signal, tsi_histogram, tsi_swing


# Function to calculate Average True Range (ATR)
def atr(df, n):
    df['h-l'] = abs(df['high'] - df['low'])
    df['h-pc'] = abs(df['high'] - df['close'].shift(1))
    df['l-pc'] = abs(df['low'] - df['close'].shift(1))
    df['tr'] = df[['h-l', 'h-pc', 'l-pc']].max(axis=1)
    atr = df['tr'].ewm(span=n, min_periods=n).mean()
    return atr

# Function to calculate stop loss and target
def stop_target(df, atr, atr_mult, left, right):
    df['stop_loss'] = df['close'] - left * atr * atr_mult
    df['target'] = df['close'] + right * atr * atr_mult
    return df['stop_loss'], df['target']

# Function to generate signals
def generate_signals(df, settings):
    tsi_fast_period = settings['tsifast']
    tsi_slow_period = settings['tsislow']
    signal_period = settings['signal']
    swing_period = settings['swing']
    reflect_param = settings['reflect']
    lookback = settings['lookback']
    atr_period = settings['per']
    atr_mult = settings['atr']
    left = settings['left']
    right = settings['right']

    # Calculate True Strength Index (TSI)
    df['tsi'], df['tsi_signal'], _, df['tsi_swing'] = tsi(df, tsi_fast_period, tsi_slow_period, swing_period)

    # Calculate Average True Range (ATR)
    df['atr'] = atr(df, atr_period)

    # Calculate stop loss and target
    df['stop_loss'], df['target'] = stop_target(df, df['atr'], atr_mult, left, right)

    # Generate buy and sell signals based on conditions
    df['buy_signal'] = np.where(
        (df['tsi'] > df['tsi_signal']) &
        (df['tsi_swing'] > 0) &
        (df['tsi_swing'].shift(1) < 0) &
        (df['close'] > df['stop_loss']) &
        (df['close'] < df['target']),
        1, 0
    )

    df['sell_signal'] = np.where(
        (df['tsi'] < df['tsi_signal']) &
        (df['tsi_swing'] < 0) &
        (df['tsi_swing'].shift(1) > 0) &
        (df['close'] < df['stop_loss']) &
        (df['close'] > df['target']),
        1, 0
    )

    return df[['close', 'tsi', 'tsi_signal', 'tsi_swing', 'atr', 'stop_loss', 'target', 'buy_signal', 'sell_signal']]

# Example usage
if __name__ == "__main__":
    symbol = 'AEVO/USDT'  # Replace with your symbol

    # Fetch OHLCV data
    df = fetch_ohlcv(symbol, '30m',10)

    # Define settings
    settings = {
        'tsifast': 13,
        'tsislow': 25,
        'signal': 13,
        'swing': 13,
        'reflect': 8,
        'lookback': 5,
        'per': 25,
        'atr': 0.3,
        'mult': 2,
        'left': 10,
        'right': 8
    }

    # Generate signals
    signals = generate_signals(df, settings)
    print(signals)

