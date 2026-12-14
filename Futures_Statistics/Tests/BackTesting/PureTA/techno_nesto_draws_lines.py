from datetime import datetime

import pandas as pd
import talib
import numpy as np
from scipy.signal import argrelextrema
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import tqdm


def calculate_indicators(df, fastk_period=14, slowk_period=3, slowd_period=3, zz_deviation=12):
    """
    Enriches df with Stochastic Oscillator, Moving Averages (MA), Bollinger Bands (BB),
    ZigZag, Support/Resistance levels.
    """
    # Stochastic Oscillator
    df['%K'], df['%D'] = talib.STOCH(df['high'], df['low'], df['close'],
                                     fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)

    # Moving Averages (MA)
    df['50_SMA'] = talib.SMA(df['close'], timeperiod=50)
    df['200_SMA'] = talib.SMA(df['close'], timeperiod=200)

    # Bollinger Bands (BB)
    df['upper_bb'], df['middle_bb'], df['lower_bb'] = talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2,
                                                                   matype=0)

    # Trendline Calculation: Linear regression over last 20 periods (for trend direction)
    df['trendline'] = df['close'].rolling(window=20).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0], raw=True)

    # Support and Resistance levels
    df['support'] = df['low'].rolling(window=20).min()
    df['resistance'] = df['high'].rolling(window=20).max()

    def zigzag(highs, lows, deviation):
        # Find local peaks and troughs based on the deviation parameter
        peaks = argrelextrema(highs.values, np.greater, order=deviation)[0]
        troughs = argrelextrema(lows.values, np.less, order=deviation)[0]
        return peaks, troughs

    peaks, troughs = zigzag(df['high'], df['low'], zz_deviation)

    # Create new columns to store ZigZag highs and lows
    df['ZigZag_High'] = np.nan
    df['ZigZag_Low'] = np.nan

    # Ensure proper indexing by using .iloc for alignment
    df.iloc[peaks, df.columns.get_loc('ZigZag_High')] = df.iloc[peaks]['high']
    df.iloc[troughs, df.columns.get_loc('ZigZag_Low')] = df.iloc[troughs]['low']

    # Forward fill ZigZag values to get a continuous trend line
    df['ZigZag_High'] = df['ZigZag_High'].fillna(method='ffill')
    df['ZigZag_Low'] = df['ZigZag_Low'].fillna(method='ffill')

    return df


def candlestick_pattern(df, i):
    """
    Detects candlestick patterns for potential exits (like Doji, Engulfing).
    Returns True if there's a pattern indicating a potential reversal.
    """
    # Engulfing: Bullish or Bearish Engulfing Pattern
    if talib.CDLENGULFING(df['open'], df['high'], df['low'], df['close']).iloc[i] != 0:
        return True

    # Doji Pattern
    if talib.CDLDOJI(df['open'], df['high'], df['low'], df['close']).iloc[i] != 0:
        return True

    return False


def backtest_stochastic(df, mode=None, strict_threshold=5, fastk_period=14, slowk_period=3, slowd_period=3,
                        zz_deviation=12):
    """
    Backtest strategy with Stochastic crossover entries and exits using MA, BB, Trendlines, Support/Resistance, and candlestick patterns.
    """
    df = calculate_indicators(df, fastk_period, slowk_period, slowd_period, zz_deviation)
    trades = []
    open_trade = None
    pbar = tqdm.tqdm(total=len(df))
    for i in range(1, len(df)):
        pbar.update(1)
        if open_trade:
            # Exit condition: candlestick reversal patterns, ZigZag, or support/resistance
            if (candlestick_pattern(df, i) or
                    (open_trade['direction'] == 'long' and df.iloc[i]['ZigZag_High'] < df.iloc[i - 1]['ZigZag_High']) or
                    (open_trade['direction'] == 'short' and df.iloc[i]['ZigZag_Low'] > df.iloc[i - 1]['ZigZag_Low']) or
                    (open_trade['direction'] == 'long' and df.iloc[i]['close'] < df.iloc[i]['support']) or
                    (open_trade['direction'] == 'short' and df.iloc[i]['close'] > df.iloc[i]['resistance'])):
                close_price = df.iloc[i]['close']
                pnl = (close_price - open_trade['entry_price']) / open_trade['entry_price'] * 100 if open_trade[
                                                                                                         'direction'] == 'long' else (
                                                                                                                                                 open_trade[
                                                                                                                                                     'entry_price'] - close_price) / \
                                                                                                                                     open_trade[
                                                                                                                                         'entry_price'] * 100

                open_trade['exit_price'] = close_price
                open_trade['exit_time'] = df.iloc[i]['timestamp']
                open_trade['total_duration'] = (datetime.strptime(open_trade['exit_time'],
                                                                  '%Y-%m-%d %H:%M:%S') - datetime.strptime(
                    open_trade['entry_time'], '%Y-%m-%d %H:%M:%S')).total_seconds() / 60

                open_trade['pnl'] = pnl
                trades.append(open_trade)
                open_trade = None

        else:
            # Entry condition: Stochastic crossovers and moving averages
            if df.iloc[i - 1]['%K'] > df.iloc[i - 1]['%D'] and df.iloc[i]['%K'] < df.iloc[i]['%D']:  # Downtrend signal
                if mode == 'strict' and df.iloc[i - 1]['%K'] - df.iloc[i]['%K'] < 5:
                    continue  # Skip weak signals
                if df.iloc[i]['close'] > df.iloc[i]['200_SMA']:  # Short only below 200 SMA
                    continue
                open_trade = {
                    'entry_index': i,
                    'entry_price': df.iloc[i]['close'],
                    'entry_time': df.iloc[i]['timestamp'],
                    'direction': 'short'
                }

            elif df.iloc[i - 1]['%K'] < df.iloc[i - 1]['%D'] and df.iloc[i]['%K'] > df.iloc[i]['%D']:  # Uptrend signal
                if mode == 'strict' and df.iloc[i]['%K'] - df.iloc[i - 1]['%K'] < strict_threshold:
                    continue  # Skip weak signals
                if df.iloc[i]['close'] < df.iloc[i]['200_SMA']:  # Long only above 200 SMA
                    continue
                open_trade = {
                    'entry_index': i,
                    'entry_price': df.iloc[i]['close'],
                    'entry_time': df.iloc[i]['timestamp'],
                    'direction': 'long'
                }

    return pd.DataFrame(trades)


# Example usage and backtesting
df = mdfc.get_ohlcv_data('ADA/USDT', '2024-01-01 00:00:00', '2025-02-27 00:00:00')
df = uiui.reverse_timestamp_conversion(df)
results = backtest_stochastic(df, mode='strict')

total_net = results['pnl'].sum()
total_trades = len(results)
avg_net = total_net / total_trades if total_trades > 0 else 0
win_rate = len(results[results["pnl"] > 0]) / len(results) if len(results) > 0 else 0
avg_trade_duration = results['total_duration'].mean()
max_trade_duration = results['total_duration'].max()
min_trade_duration = results['total_duration'].min()
max_profit = results['pnl'].max()
max_loss = results['pnl'].min()

#print all of the above
print(f'Total Net: {total_net}')
print(f'Total Trades: {total_trades}')
print(f'Average Net: {avg_net}')
print(f'Win Rate: {win_rate}')
print(f'Average Trade Duration: {avg_trade_duration}')
print(f'Max Trade Duration: {max_trade_duration}')
print(f'Min Trade Duration: {min_trade_duration}')
print(f'Max Profit: {max_profit}')
print(f'Max Loss: {max_loss}')

# Parameter grid for testing different combinations
all_fastk_values = [5, 7, 14, 21]
all_slowk_values = [3, 5, 7, 14]
all_slowd_values = [3, 5, 7, 14]
all_zz_deviation_values = [5, 7, 10, 12, 15, 20]
strict_thresholds = [1, 3, 5, 7, 10, 15, 20]
modes = [None, 'strict']

# Results storage
test_results = pd.DataFrame(
    columns=['fastk', 'slowk', 'slowd', 'zz_deviation', 'strict_threshold', 'mode', 'total_net', 'total_trades',
             'avg_net', 'win_rate', 'avg_trade_duration', 'max_trade_duration', 'min_trade_duration', 'max_profit',
             'max_loss'])

# Iterate over all parameter combinations
current_best = 0
total_iterations = len(all_fastk_values) * len(all_slowk_values) * len(all_slowd_values) * len(all_zz_deviation_values) * len(strict_thresholds) * len(modes)
pbar = tqdm.tqdm(total=total_iterations, desc='Backtesting')
for fastk in all_fastk_values:
    for slowk in all_slowk_values:
        for slowd in all_slowd_values:
            for zz_deviation in all_zz_deviation_values:
                for strict_threshold in strict_thresholds:
                    for mode in modes:
                        results = backtest_stochastic(df, mode=mode, strict_threshold=strict_threshold,
                                                      fastk_period=fastk, slowk_period=slowk, slowd_period=slowd,
                                                      zz_deviation=zz_deviation)

                        total_net = results['pnl'].sum()
                        total_trades = len(results)
                        avg_net = total_net / total_trades if total_trades > 0 else 0
                        win_rate = len(results[results["pnl"] > 0]) / len(results) if len(results) > 0 else 0
                        avg_trade_duration = results['total_duration'].mean()
                        max_trade_duration = results['total_duration'].max()
                        min_trade_duration = results['total_duration'].min()
                        max_profit = results['pnl'].max()
                        max_loss = results['pnl'].min()

                        # Add to results
                        new_obj = {
                            'fastk': fastk, 'slowk': slowk, 'slowd': slowd, 'zz_deviation': zz_deviation,
                            'strict_threshold': strict_threshold, 'mode': mode,
                            'total_net': total_net, 'total_trades': total_trades, 'avg_net': avg_net,
                            'win_rate': win_rate, 'avg_trade_duration': avg_trade_duration,
                            'max_trade_duration': max_trade_duration, 'min_trade_duration': min_trade_duration,
                            'max_profit': max_profit, 'max_loss': max_loss
                        }
                        pbar.update(1)
                        test_results = uiui.append(test_results, new_obj)
                        if total_net > current_best:
                            current_best = total_net
                            print(f"New best: {total_net}\n with params: {new_obj}")
                        test_results.to_csv('nesto_draws_lines_results.csv', index=False, mode='a')



# Sort results
test_results = test_results.sort_values(by=['total_net', 'win_rate'], ascending=False)
print(test_results)
pbar.close()

# Save results
test_results.to_csv('nesto_draws_lines_results.csv', index=False)
