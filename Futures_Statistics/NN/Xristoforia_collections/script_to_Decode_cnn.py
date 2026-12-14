import warnings
import numpy as np
import pandas as pd
from itertools import combinations

from tqdm import tqdm

pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Wrappers import  printc, show_framework_status
show_framework_status()
from ast import literal_eval
from Futures_Statistics.Services import UiUiTheAnalyser as uiui


file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_2DCNN_strict_too_Strict.csv'
cnn_df = pd.read_csv(file_path)
columns = cnn_df.columns
for column in columns:
    cnn_df = cnn_df[cnn_df[column] != column]
target_column = 'predictions'
cnn_df[target_column] = cnn_df[target_column].apply(lambda x: literal_eval(x))
target_probs = 'predictions_probs'
cnn_df[target_probs] = cnn_df[target_probs].apply(lambda x: literal_eval(x))
actual_column = 'actual_pnls'
cnn_df[actual_column] = cnn_df[actual_column].apply(lambda x: literal_eval(x))

def reconstruct_synthetic_prices(df, actual_column='actual_pnls'):
    synthetic_prices = []
    current_price = 1.0  # Start with a dummy base

    for row in df[actual_column]:
        # Row contains 5 future PnLs relative to current price
        # First element is 1h forward pnl
        if not isinstance(row, list) or len(row) == 0:
            synthetic_prices.append(current_price)
            continue

        # Assume first future step is our next price
        pct_change = row[0] / 100
        next_price = current_price * (1 + pct_change)
        synthetic_prices.append(current_price)
        current_price = next_price  # Update for next iteration

    df['synthetic_price'] = synthetic_prices
    return df

cnn_df = reconstruct_synthetic_prices(cnn_df, actual_column=actual_column)
print(f'{len(cnn_df)} rows in the dataframe')
print(f'synthetic prices: {cnn_df["synthetic_price"].head()}')


def queue_trade(cnn_df, target_column, target_probs, synthetic_column='synthetic_price', filter=0.9, target=None, stoploss=None):
    trades = []
    position = 'out'
    entry_row = None
    entry_type = None
    entry_price = None

    for idx, row in cnn_df.iterrows():
        actions = list(row[target_column])  # ['BUY', 'SELL', 'HOLD', ...]
        probs = list(row[target_probs])  # [0.9, 0.1, 0.6, ...]
        # print(actions)
        # print(probs)

        # Filter low-confidence predictions
        if filter is not None:
            for i in range(len(actions)):
                obj = probs[i]
                prob = obj[actions[i]]
                if float(prob) < filter:
                    actions[i] = 'HOLD'

        for horizon_idx, action in enumerate(actions):  # For each of the 5 predicted hours
            if position == 'out':
                if action == 'BUY':
                    position = 'long'
                    entry_row = idx
                    entry_type = 'BUY'
                    entry_price = row[synthetic_column]
                    break
                elif action == 'SELL':
                    position = 'short'
                    entry_row = idx
                    entry_type = 'SELL'
                    entry_price = row[synthetic_column]
                    break
            else:
                # We're already in a position and get an opposite signal
                if (position == 'long' and action == 'SELL') or (position == 'short' and action == 'BUY'):
                    exit_row = idx
                    exit_price = row[synthetic_column]

                    pnl = (exit_price - entry_price)/entry_price*100 if position == 'long' else (entry_price - exit_price)/entry_price*100
                    if target is not None:
                        if pnl>target: pnl=target
                    if stoploss is not None:
                        if pnl<-stoploss: pnl=-stoploss
                    trades.append({
                        'Entry Row': entry_row,
                        'Exit Row': exit_row,
                        'Side': position,
                        'Entry Price': entry_price,
                        'Exit Price': exit_price,
                        'PnL': pnl
                    })

                    # Reset state
                    position = 'out'
                    entry_row = None
                    entry_type = None
                    entry_price = None
                    break  # Prevent acting twice in the same row

    trades_df = pd.DataFrame(trades)
    return trades_df

trades_Df = queue_trade(cnn_df, target_column, target_probs, synthetic_column='synthetic_price', filter=0.7, stoploss=2)
def trade_stats(trades_df):
    if trades_df.empty:
        print("No trades executed.")
        return

    net_pnl = trades_df['PnL'].sum()
    avg_pnl = trades_df['PnL'].mean()
    win_rate = (trades_df['PnL'] > 0).mean() * 100
    max_pnl = trades_df['PnL'].max()
    min_pnl = trades_df['PnL'].min()
    total_trades = len(trades_df)

    print("📊 TRADE STATS")
    print(f"Net PnL: {net_pnl:.4f}")
    print(f"Total Trades: {total_trades}")
    print(f"Average PnL: {avg_pnl:.4f}")
    print(f"Win Rate: {win_rate:.2f}%")
    print(f"Max Profit: {max_pnl:.4f}")
    print(f"Max Loss: {min_pnl:.4f}")

trade_stats(trades_Df)







