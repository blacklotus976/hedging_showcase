import ccxt
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from math import floor
from termcolor import colored as cl
from datetime import datetime, timedelta

plt.style.use('fivethirtyeight')
plt.rcParams['figure.figsize'] = (20, 10)

exchange_id = 'binance'
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({
    'enableRateLimit': True,
})

def fetch_ohlcv(symbol, timeframe, hours=2, limit=1000):
    since = datetime.now() - timedelta(hours=hours)
    since_timestamp = int(since.timestamp() * 1000)
    all_ohlcv = []
    while True:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since_timestamp, limit=limit)
        if not ohlcv:
            break
        all_ohlcv.extend(ohlcv)
        since_timestamp = ohlcv[-1][0] + 1
        if ohlcv[0][0] <= since_timestamp:
            break
    return all_ohlcv

symbol = 'AEVO/USDT'
timeframe = '30m'
ohlcv = fetch_ohlcv(symbol, timeframe, hours=240)  # Fetch 48 hours of data
df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df.set_index('timestamp', inplace=True)


def sma(data, lookback):
    sma = data.rolling(lookback).mean()
    return sma

def get_bb(data, lookback):
    std = data.rolling(lookback).std()
    upper_bb = sma(data, lookback) + std * 2
    lower_bb = sma(data, lookback) - std * 2
    middle_bb = sma(data, lookback)
    return upper_bb, middle_bb, lower_bb

df['upper_bb'], df['middle_bb'], df['lower_bb'] = get_bb(df['close'], 20)


def get_kc(high, low, close, kc_lookback, multiplier, atr_lookback):
    tr1 = pd.DataFrame(high - low)
    tr2 = pd.DataFrame(abs(high - close.shift()))
    tr3 = pd.DataFrame(abs(low - close.shift()))
    frames = [tr1, tr2, tr3]
    tr = pd.concat(frames, axis=1, join='inner').max(axis=1)
    atr = tr.ewm(alpha=1 / atr_lookback).mean()

    kc_middle = close.ewm(span=kc_lookback).mean()
    kc_upper = kc_middle + multiplier * atr
    kc_lower = kc_middle - multiplier * atr

    return kc_middle, kc_upper, kc_lower


df['kc_middle'], df['kc_upper'], df['kc_lower'] = get_kc(df['high'], df['low'], df['close'], 20, 2, 10)

def get_rsi(close, lookback):
    ret = close.diff()
    up = ret.clip(lower=0)
    down = -ret.clip(upper=0)
    up_ewm = up.ewm(com=lookback - 1, adjust=False).mean()
    down_ewm = down.ewm(com=lookback - 1, adjust=False).mean()
    rs = up_ewm / down_ewm
    rsi = 100 - (100 / (1 + rs))
    return rsi

df['rsi_14'] = get_rsi(df['close'], 14)
df = df.dropna()

plot_data = df[df.index >= '2023-06-01']  # Adjust the date range as needed

plt.figure(figsize=(20, 10))
plt.plot(plot_data['close'], linewidth=2.5, label='Price')
plt.plot(plot_data['upper_bb'], label='UPPER BB 20', linewidth=2, color='violet')
plt.plot(plot_data['middle_bb'], label='MIDDLE BB 20', linewidth=1.5, color='grey')
plt.plot(plot_data['lower_bb'], label='LOWER BB 20', linewidth=2, color='violet')
plt.plot(plot_data['kc_upper'], linewidth=2, color='orange', label='KC UPPER 20')
plt.plot(plot_data['kc_lower'], linewidth=2, color='orange', label='KC LOWER 20')
plt.legend(fontsize=15)
plt.title(f'{symbol} Bollinger Bands and Keltner Channels')
plt.show()


def bb_kc_rsi_strategy(prices, upper_bb, lower_bb, kc_upper, kc_lower, rsi):
    buy_price = []
    sell_price = []
    bb_kc_rsi_signal = []
    signal = 0

    for i in range(len(prices)):
        if lower_bb[i] < kc_lower[i] and upper_bb[i] > kc_upper[i] and rsi[i] < 30:
            if signal != 1:
                buy_price.append(prices[i])
                sell_price.append(np.nan)
                signal = 1
                bb_kc_rsi_signal.append(signal)
                print(f"Buy Signal: Price={prices[i]}, Date={prices.index[i]}, RSI={rsi[i]}")
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                bb_kc_rsi_signal.append(0)

        elif lower_bb[i] < kc_lower[i] and upper_bb[i] > kc_upper[i] and rsi[i] > 70:
            if signal != -1:
                buy_price.append(np.nan)
                sell_price.append(prices[i])
                signal = -1
                bb_kc_rsi_signal.append(signal)
                print(f"Sell Signal: Price={prices[i]}, Date={prices.index[i]}, RSI={rsi[i]}")
            else:
                buy_price.append(np.nan)
                sell_price.append(np.nan)
                bb_kc_rsi_signal.append(0)
        else:
            buy_price.append(np.nan)
            sell_price.append(np.nan)
            bb_kc_rsi_signal.append(0)

    return buy_price, sell_price, bb_kc_rsi_signal


df['buy_price'], df['sell_price'], df['bb_kc_rsi_signal'] = bb_kc_rsi_strategy(df['close'], df['upper_bb'],
                                                                               df['lower_bb'],
                                                                               df['kc_upper'], df['kc_lower'],
                                                                               df['rsi_14'])


plt.figure(figsize=(20, 10))
plt.plot(df['close'], linewidth=2, label='Price')
plt.plot(df.index, df['buy_price'], marker='^', markersize=10, linewidth=0, color='green', label='BUY SIGNAL')
plt.plot(df.index, df['sell_price'], marker='v', markersize=10, linewidth=0, color='red', label='SELL SIGNAL')
plt.title(f'{symbol} Trading Signals')
plt.legend(fontsize=15)
plt.show()



position = []
for i in range(len(df['bb_kc_rsi_signal'])):
    if df['bb_kc_rsi_signal'].iloc[i] > 1:
        position.append(0)
    else:
        position.append(1)

for i in range(1, len(df['close'])):
    if df['bb_kc_rsi_signal'].iloc[i] == 1:
        position[i] = 1
    elif df['bb_kc_rsi_signal'].iloc[i] == -1:
        position[i] = 0
    else:
        position[i] = position[i-1]

df['position'] = position

rets = df['close'].pct_change().dropna()
strat_rets = df['position'][1:] * rets

plt.title('Daily Returns')
rets.plot(color='blue', alpha=0.3, linewidth=7)
strat_rets.plot(color='red', linewidth=1)
plt.show()