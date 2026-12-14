# IMPORTING PACKAGES

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from math import floor
import ccxt
from datetime import datetime, timedelta

plt.rcParams['figure.figsize'] = (20, 10)
plt.style.use('fivethirtyeight')

# CONFIGURE EXCHANGE
exchange_id = 'binance'
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({'enableRateLimit': True})


# EXTRACTING CRYPTO DATA

def get_historical_data(symbol, timeframe='1m', start_date='2024-05-30'):
    since = datetime.strptime(start_date, '%Y-%m-%d')
    since_timestamp = int(since.timestamp() * 1000)
    all_ohlcv = []
    while since_timestamp < exchange.milliseconds():
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since_timestamp, limit=1000)
        if not ohlcv:
            break
        since_timestamp = ohlcv[-1][0] + 1
        all_ohlcv.extend(ohlcv)
        if len(ohlcv) < 1000:
            break
    df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df


# BOLLINGER BANDS CALCULATION

def sma(data, lookback):
    sma = data.rolling(lookback).mean()
    return sma


def get_bb(data, lookback):
    std = data.rolling(lookback).std()
    upper_bb = sma(data, lookback) + std * 2
    lower_bb = sma(data, lookback) - std * 2
    middle_bb = sma(data, lookback)
    return upper_bb, lower_bb, middle_bb


# STOCHASTIC OSCILLATOR CALCULATION

def get_stoch_osc(high, low, close, k_lookback, d_lookback):
    lowest_low = low.rolling(k_lookback).min()
    highest_high = high.rolling(k_lookback).max()
    k_line = ((close - lowest_low) / (highest_high - lowest_low)) * 100
    d_line = k_line.rolling(d_lookback).mean()
    return k_line, d_line


# TRADING STRATEGY

def bb_stoch_strategy(prices, k, d, upper_bb, lower_bb):
    buy_price = []
    sell_price = []
    bb_stoch_signal = []
    signal = 0

    for i in range(len(prices)):
        if k[i - 1] > 30 and d[i - 1] > 30 and k[i] < 30 and d[i] < 30 and prices[i] < lower_bb[i]:
            if signal != 1:
                buy_price.append(prices[i])
                sell_price.append(np.nan)
                signal = 1
                bb_stoch_signal.append(signal)
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                bb_stoch_signal.append(0)
        elif k[i - 1] < 70 and d[i - 1] < 70 and k[i] > 70 and d[i] > 70 and prices[i] > upper_bb[i]:
            if signal != -1:
                buy_price.append(np.nan)
                sell_price.append(prices[i])
                signal = -1
                bb_stoch_signal.append(signal)
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                bb_stoch_signal.append(0)
        else:
            buy_price.append(np.nan)
            sell_price.append(np.nan)
            bb_stoch_signal.append(0)

    # Uncomment if you want to force a sell at the last data point
    # sell_price[-1] = prices[-1]
    # bb_stoch_signal[-1] = -1
    return buy_price, sell_price, bb_stoch_signal


def plot_signals(symbol, start_date='2010-01-01'):
    df = get_historical_data(symbol, '1d', start_date)

    # Calculate indicators
    df['upper_bb'], df['middle_bb'], df['lower_bb'] = get_bb(df['close'], 20)
    df['%k'], df['%d'] = get_stoch_osc(df['high'], df['low'], df['close'], 14, 3)
    df = df.dropna()

    # Generate signals
    buy_price, sell_price, bb_stoch_signal = bb_stoch_strategy(df['close'], df['%k'], df['%d'], df['upper_bb'],
                                                               df['lower_bb'])

    # Plotting the data
    plot_data = df[df.index >= '2020-01-01']

    plt.plot(plot_data['close'], linewidth=2.5)
    plt.plot(plot_data['upper_bb'], label='UPPER BB 20', linestyle='--', linewidth=1, color='black')
    plt.plot(plot_data['middle_bb'], label='MIDDLE BB 20', linestyle='--', linewidth=1.2, color='grey')
    plt.plot(plot_data['lower_bb'], label='LOWER BB 20', linestyle='--', linewidth=1, color='black')
    plt.title(f'{symbol} BB 20')
    plt.legend(loc='upper left')
    plt.show()

    ax1 = plt.subplot2grid((14, 1), (0, 0), rowspan=7, colspan=1)
    ax2 = plt.subplot2grid((15, 1), (9, 0), rowspan=6, colspan=1)
    ax1.plot(plot_data['close'], linewidth=2.5)
    ax1.set_title(f'{symbol} PRICES')
    ax2.plot(plot_data['%k'], color='deepskyblue', linewidth=1.5, label='%K')
    ax2.plot(plot_data['%d'], color='orange', linewidth=1.5, label='%D')
    ax2.axhline(70, color='black', linewidth=1, linestyle='--')
    ax2.axhline(30, color='black', linewidth=1, linestyle='--')
    ax2.set_title(f'{symbol} STOCH 14,3')
    ax2.legend(loc='right')
    plt.show()

    ax1 = plt.subplot2grid((14, 1), (0, 0), rowspan=7, colspan=1)
    ax2 = plt.subplot2grid((15, 1), (9, 0), rowspan=6, colspan=1)
    ax1.plot(df['close'], linewidth=2.5)
    ax1.plot(df['upper_bb'], label='UPPER BB 20', linestyle='--', linewidth=1, color='black')
    ax1.plot(df['middle_bb'], label='MIDDLE BB 20', linestyle='--', linewidth=1.2, color='grey')
    ax1.plot(df['lower_bb'], label='LOWER BB 20', linestyle='--', linewidth=1, color='black')
    ax1.plot(df.index, buy_price, marker='^', markersize=10, color='green', label='BUY SIGNAL')
    ax1.plot(df.index, sell_price, marker='v', markersize=10, color='red', label='SELL SIGNAL')
    ax1.set_title(f'{symbol} BB 20')
    ax1.legend(loc='right')
    ax2.plot(df['%k'], color='deepskyblue', linewidth=1.5, label='%K')
    ax2.plot(df['%d'], color='orange', linewidth=1.5, label='%D')
    ax2.axhline(70, color='black', linewidth=1, linestyle='--')
    ax2.axhline(30, color='black', linewidth=1, linestyle='--')
    ax2.set_title(f'{symbol} STOCH 14,3')
    ax2.legend()
    plt.show()

    # Print current signals
    if bb_stoch_signal[-1] == 1:
        print(f"Current Signal for {symbol}: BUY")
    elif bb_stoch_signal[-1] == -1:
        print(f"Current Signal for {symbol}: SELL")
    else:
        print(f"Current Signal for {symbol}: HOLD")


# Example usage
plot_signals('AEVO/USDT', '2021-05-30')
