import pandas as pd
import talib
import numpy as np
import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Wrappers import show_framework_status, printc

# Show system status
show_framework_status()

# Pandas settings for better debugging
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.precision', 7)

# Function to calculate indicators
def calculate_indicators(df, fast_ma=9, slow_ma=21, fastk_period=14, slowk_period=3, slowd_period=3):
    """
    Adds Stochastic Oscillator and Moving Averages to the dataframe.
    """
    df['%K'], df['%D'] = talib.STOCH(df['high'], df['low'], df['close'],
                                     fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)
    df['Fast_MA'] = talib.SMA(df['close'], timeperiod=fast_ma)
    df['Slow_MA'] = talib.SMA(df['close'], timeperiod=slow_ma)
    return df


# Backtesting function
def backtest(df, fast_ma_period, slow_ma_period, fastk_period, slowk_period, slowd_period):
    trades = []
    trade_open = False
    open_trade = None

    df = calculate_indicators(df, fast_ma=fast_ma_period, slow_ma=slow_ma_period,
                              fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)



    for i in range(len(df)):
        if i < max(slow_ma_period, fastk_period):  # Ensure enough data for indicators
            continue

        # Entry conditions
        if not trade_open:
            if df['%K'].iloc[i - 1] > df['%D'].iloc[i - 1] and df['%K'].iloc[i] < df['%D'].iloc[i]:  # Short entry
                open_trade = {
                    'entry_price': df['close'].iloc[i],
                    'entry_time': df['timestamp'].iloc[i],
                    'direction': 'SHORT'
                }
                trade_open = True
            elif df['%K'].iloc[i - 1] < df['%D'].iloc[i - 1] and df['%K'].iloc[i] > df['%D'].iloc[i]:  # Long entry
                open_trade = {
                    'entry_price': df['close'].iloc[i],
                    'entry_time': df['timestamp'].iloc[i],
                    'direction': 'LONG'
                }
                trade_open = True

        # Exit conditions (MA crossovers)
        if trade_open:
            if (open_trade['direction'] == 'LONG' and df['Fast_MA'].iloc[i] < df['Slow_MA'].iloc[i]) or \
               (open_trade['direction'] == 'SHORT' and df['Fast_MA'].iloc[i] > df['Slow_MA'].iloc[i]):
                close_price = df['close'].iloc[i]
                pnl = ((close_price - open_trade['entry_price']) / open_trade['entry_price']) * 100 \
                    if open_trade['direction'] == 'LONG' else \
                    ((open_trade['entry_price'] - close_price) / open_trade['entry_price']) * 100

                open_trade['exit_price'] = close_price
                open_trade['exit_time'] = df['timestamp'].iloc[i]
                open_trade['pnl'] = pnl
                open_trade['total_duration'] = i - df[df['timestamp'] == open_trade['entry_time']].index[0]

                trades.append(open_trade)
                trade_open = False
                open_trade = None

    return pd.DataFrame(trades)


# Load data
df = mdfc.get_ohlcv_data('ADA/USDT', '2025-01-01 00:00:00', '2025-02-27 00:00:00')
df = uiui.reverse_timestamp_conversion(df)

# Parameter grids
all_fast_ma_values = [5, 10, 20, 50]
all_slow_ma_values = [20, 50, 100, 200]
all_fastk_values = [5, 7, 14, 21]
all_slowk_values = [3, 5, 7, 14]
all_slowd_values = [3, 5, 7, 14]

# Create progress bar
pbar = tqdm.tqdm(total=len(all_fast_ma_values) * len(all_slow_ma_values) * len(all_fastk_values) * len(all_slowk_values) * len(all_slowd_values), desc='Backtesting')

# Dataframe to store results
test_results = pd.DataFrame(columns=['fast_ma', 'slow_ma', 'fastk', 'slowk', 'slowd', 'total_net', 'total_trades', 'avg_net', 'win_rate'])

# Best performance tracker
current_best = 0

# Grid search over all parameters
for fast_ma in all_fast_ma_values:
    for slow_ma in all_slow_ma_values:
        if fast_ma >= slow_ma:
            continue  # Ensure fast MA is always smaller than slow MA

        for fastk in all_fastk_values:
            for slowk in all_slowk_values:
                for slowd in all_slowd_values:
                    results = backtest(df, fast_ma, slow_ma, fastk, slowk, slowd)

                    if results.empty:
                        continue

                    total_net = results['pnl'].sum()
                    total_trades = len(results)
                    avg_net = total_net / total_trades if total_trades > 0 else 0
                    win_rate = len(results[results['pnl'] > 0]) / len(results) if len(results) > 0 else 0

                    new_obj = {
                        'fast_ma': fast_ma, 'slow_ma': slow_ma, 'fastk': fastk, 'slowk': slowk, 'slowd': slowd,
                        'total_net': total_net, 'total_trades': total_trades,
                        'avg_net': avg_net, 'win_rate': win_rate
                    }

                    test_results = uiui.append(test_results, new_obj)

                    if total_net > current_best:
                        current_best = total_net
                        printc(f"New best: {new_obj}\n\t with params: {new_obj}", 'green')

                    pbar.update(1)

# Sort and print results
test_results = test_results.sort_values(by=['total_net', 'win_rate'], ascending=False)
printc(f'{test_results}', 'blue')

# Save results
pbar.close()
test_results.to_csv('optimized_ma_stochastic_results.csv', index=False)
