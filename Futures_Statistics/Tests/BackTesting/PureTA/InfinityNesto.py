import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc

# Load your downTicks data with 'close' column, daily frequency
# For example:
# df = pd.read_csv("nyse_down_ticks.csv", parse_dates=['timestamp'])
# Make sure df has columns: ['timestamp', 'close']
df = mdfc.get_ohlcv_data('ADA/USDT', '2024-01-01 00:00:00', '2025-04-01 00:00:00')  # replace this

# Parameters
roc_length = 5
volatility_lookback = 24
entry_std_multiplier = 1.6
exit_std_multiplier = 1.4

# === Indicators ===
df['roc'] = df['close'].pct_change(roc_length) * 100  # % change for ROC
df['stddev'] = df['roc'].rolling(volatility_lookback).std()

# Thresholds
df['entry_threshold'] = -df['stddev'] * entry_std_multiplier
df['exit_threshold'] = df['stddev'] * exit_std_multiplier

# === Strategy Logic ===
total_pnl=0
trades = 0
in_position = False

for i in tqdm(range(volatility_lookback + roc_length, len(df))):
    roc = df.loc[df.index[i], 'roc']
    entry_thresh = df.loc[df.index[i], 'entry_threshold']
    exit_thresh = df.loc[df.index[i], 'exit_threshold']

    if not in_position and roc < entry_thresh:
        entry_price = df['close'].iloc[i]
        in_position = True

    elif in_position and roc > exit_thresh:
        close_price = df['close'].iloc[i]
        pnl = (close_price - entry_price)/entry_price * 100
        trades+=1
        total_pnl+=pnl
        in_position = False


print(f'Total pnl : {total_pnl}, total trades : {trades}')
