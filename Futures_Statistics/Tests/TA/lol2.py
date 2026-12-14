import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import ccxt
from math import floor
from datetime import datetime, timedelta

plt.style.use('fivethirtyeight')
plt.rcParams['figure.figsize'] = (20, 10)


# EXTRACTING CRYPTO DATA
def get_historical_data(symbol, start_date):
    exchange = ccxt.binance()
    since = exchange.parse8601(start_date)
    ohlcv = exchange.fetch_ohlcv(symbol, '1d', since=since)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df


symbol = 'AEVO/USDT'
start_date = '2024-05-30T00:00:00Z'
data = get_historical_data(symbol, start_date)
data.tail()


# WILLIAMS %R CALCULATION
def get_wr(high, low, close, lookback):
    highh = high.rolling(lookback).max()
    lowl = low.rolling(lookback).min()
    wr = -100 * ((highh - close) / (highh - lowl))
    return wr


data['wr_14'] = get_wr(data['high'], data['low'], data['close'], 14)
data.tail()


# MACD CALCULATION
def get_macd(price, slow, fast, smooth):
    exp1 = price.ewm(span=fast, adjust=False).mean()
    exp2 = price.ewm(span=slow, adjust=False).mean()
    macd = pd.DataFrame(exp1 - exp2).rename(columns={'close': 'macd'})
    signal = pd.DataFrame(macd.ewm(span=smooth, adjust=False).mean()).rename(columns={'macd': 'signal'})
    hist = pd.DataFrame(macd['macd'] - signal['signal']).rename(columns={0: 'hist'})
    return macd, signal, hist


data['macd'], data['macd_signal'], data['macd_hist'] = get_macd(data['close'], 26, 12, 9)
data = data.dropna()
data.tail()


# TRADING STRATEGY IMPLEMENTATION
def implement_wr_macd_strategy(prices, wr, macd, macd_signal):
    buy_price = []
    sell_price = []
    wr_macd_signal = []
    signal = 0

    for i in range(len(wr)):
        if wr[i - 1] > -50 and wr[i] < -50 and macd[i] > macd_signal[i]:
            if signal != 1:
                buy_price.append(prices[i])
                sell_price.append(np.nan)
                signal = 1
                wr_macd_signal.append(signal)
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                wr_macd_signal.append(0)

        elif wr[i - 1] < -50 and wr[i] > -50 and macd[i] < macd_signal[i]:
            if signal != -1:
                buy_price.append(np.nan)
                sell_price.append(prices[i])
                signal = -1
                wr_macd_signal.append(signal)
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                wr_macd_signal.append(0)

        else:
            buy_price.append(np.nan)
            sell_price.append(np.nan)
            wr_macd_signal.append(0)

    return buy_price, sell_price, wr_macd_signal


buy_price, sell_price, wr_macd_signal = implement_wr_macd_strategy(data['close'], data['wr_14'], data['macd'],
                                                                   data['macd_signal'])


# PRINT CURRENT SIGNAL
def print_current_signal(wr_macd_signal):
    if wr_macd_signal[-1] == 1:
        print("Buy Signal")
    elif wr_macd_signal[-1] == -1:
        print("Sell Signal")
    else:
        print("Hold")


print_current_signal(wr_macd_signal)


# PLOTTING THE DATA
def plot_data(data, buy_price, sell_price):
    plot_data = data[data.index >= '2020-01-01']

    ax1 = plt.subplot2grid((11, 1), (0, 0), rowspan=5, colspan=1)
    ax2 = plt.subplot2grid((11, 1), (6, 0), rowspan=5, colspan=1)
    ax1.plot(plot_data['close'], linewidth=2)
    ax1.set_title(f'{symbol} CLOSING PRICE')
    ax2.plot(plot_data['wr_14'], color='orange', linewidth=2)
    ax2.axhline(-20, linewidth=1.5, linestyle='--', color='grey')
    ax2.axhline(-80, linewidth=1.5, linestyle='--', color='grey')
    ax2.set_title(f'{symbol} WILLIAMS %R 14')
    plt.show()

    ax1 = plt.subplot2grid((11, 1), (0, 0), rowspan=5, colspan=1)
    ax2 = plt.subplot2grid((11, 1), (6, 0), rowspan=5, colspan=1)

    ax1.plot(plot_data['close'])
    ax1.set_title(f'{symbol} STOCK PRICES')
    ax2.plot(plot_data['macd'], color='grey', linewidth=1.5, label='MACD')
    ax2.plot(plot_data['macd_signal'], color='skyblue', linewidth=1.5, label='SIGNAL')
    ax2.set_title(f'{symbol} MACD 26,12,9')

    for i in range(len(plot_data)):
        if str(plot_data['macd_hist'][i])[0] == '-':
            ax2.bar(plot_data.index[i], plot_data['macd_hist'][i], color='#ef5350')
        else:
            ax2.bar(plot_data.index[i], plot_data['macd_hist'][i], color='#26a69a')

    plt.legend(loc='lower right')

    ax1.plot(data.index, buy_price, marker='^', markersize=10, color='green', label='BUY SIGNAL')
    ax1.plot(data.index, sell_price, marker='v', markersize=10, color='red', label='SELL SIGNAL')
    ax1.legend()
    plt.show()


plot_data(data, buy_price, sell_price)