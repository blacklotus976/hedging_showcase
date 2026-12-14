import ccxt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

# Configure the exchange
exchange_id = 'binance'
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({'enableRateLimit': True})


# Fetch OHLCV data
def fetch_ohlcv(symbol, timeframe, hours=20, limit=1000):
    since = datetime.now() - timedelta(hours=hours)
    since_timestamp = int(since.timestamp() * 1000)
    all_ohlcv = []
    while True:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since_timestamp, limit=limit)
        if not ohlcv:
            break
        all_ohlcv.extend(ohlcv)
        since_timestamp = ohlcv[-1][0] + 1
        if len(all_ohlcv) >= limit:
            break
    return all_ohlcv


# Calculate SMA
def sma(data, lookback):
    return data.rolling(lookback).mean()


# Calculate Bollinger Bands
def get_bb(data, lookback):
    std = data.rolling(lookback).std()
    upper_bb = sma(data, lookback) + std * 2
    lower_bb = sma(data, lookback) - std * 2
    middle_bb = sma(data, lookback)
    return upper_bb, middle_bb, lower_bb


# Calculate Keltner Channels
def get_kc(high, low, close, kc_lookback, multiplier, atr_lookback):
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / atr_lookback).mean()
    kc_middle = close.ewm(span=kc_lookback).mean()
    kc_upper = kc_middle + multiplier * atr
    kc_lower = kc_middle - multiplier * atr
    return kc_middle, kc_upper, kc_lower


# Calculate RSI
def get_rsi(close, lookback):
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=lookback).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=lookback).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


# Trading Strategy
def bb_kc_rsi_strategy(prices, upper_bb, lower_bb, kc_upper, kc_lower, rsi):
    if lower_bb.iloc[-1] < kc_lower.iloc[-1] and upper_bb.iloc[-1] > kc_upper.iloc[-1] and rsi.iloc[-1] < 30:
        print(f"Buy Signal: Price={prices.iloc[-1]}, Date={prices.index[-1]}, RSI={rsi.iloc[-1]}")
        return 'buy', prices.iloc[-1]
    elif lower_bb.iloc[-1] < kc_lower.iloc[-1] and upper_bb.iloc[-1] > kc_upper.iloc[-1] and rsi.iloc[-1] > 70:
        print(f"Sell Signal: Price={prices.iloc[-1]}, Date={prices.index[-1]}, RSI={rsi.iloc[-1]}")
        return 'sell', prices.iloc[-1]
    else:
        return None, None


# Main function to fetch data, calculate indicators and generate signals
def main():
    symbol = 'AEVO/USDT'
    timeframe = '30m'

    # Fetch historical data
    ohlcv = fetch_ohlcv(symbol, timeframe)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    # Calculate indicators
    df['sma_20'] = sma(df['close'], 20)
    df['upper_bb'], df['middle_bb'], df['lower_bb'] = get_bb(df['close'], 20)
    df['kc_middle'], df['kc_upper'], df['kc_lower'] = get_kc(df['high'], df['low'], df['close'], 20, 2, 10)
    df['rsi_14'] = get_rsi(df['close'], 14)

    # Generate trading signals
    signal, price = bb_kc_rsi_strategy(df['close'], df['upper_bb'], df['lower_bb'], df['kc_upper'], df['kc_lower'],
                                       df['rsi_14'])
    if signal:
        print(f"{signal.capitalize()} at price {price}")


if __name__ == "__main__":
    main()
