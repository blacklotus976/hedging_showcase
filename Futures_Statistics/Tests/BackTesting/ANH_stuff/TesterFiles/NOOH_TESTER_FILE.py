import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
import itertools
from datetime import datetime, timedelta
import logging
import os

util = utilities(ccxt.mexc())

# PANDAS CONFIGURATION FOR SHOWING DATA
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

ANH = ANH_backTest(fees=0)
# GENERAL DECLARATIONS
COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
start_date_ccxt = '2024-12-31T04:00:00Z'
end_date = '2025-01-01 00:00:00'
end_date_ccxt = '2024-12-31T16:00:00Z'
timeframe = '1m'

try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    logging.error(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
    exit(1)

# df['volume_pct_change'] = df['volume'].pct_change() * 100
# print(df['volume_pct_change'].head())
# print(df['volume_pct_change'].max())
# print(df['volume_pct_change'].min())

delays = [0, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300]
profits = np.arange(0.25, 5.5, 0.75)
targets = uiui.generate_combinations(profits, 0.49)
takeouts = []
for combo in itertools.product([1, 2, 3, 4], repeat=5):
    if sum(combo) == 10.0:
        takeouts.append(tuple(x * 10 for x in combo))
total_iterations = len(targets) * len(takeouts) * len(delays)
best_net = 0
best_row = []
results = []
with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for target_combo in targets:
        for takeout in takeouts:
            for delay in delays:
                    # list_to_parse = [above]
                    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOOH_delayed(df=df.copy(), targets=target_combo, takeouts=takeout, leverage=1, print_statements=False, delay=delay)
                    results.append({
                        'targets': target_combo,
                        'takeouts': takeout,
                        'delay': delay,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'win_rate': win_rate,
                        'statistics': statistics
                    })
                    pbar.update(1)
                    if net > best_net:
                        best_net = net
                        best_row = results[-1]
                        print(f"Best Net: {best_net}, Best Row: {best_row}")

print(f"++++++++NOOH delayed SMALL TEST DEC 24++++++++")
results_df = pd.DataFrame(results)
# Save the entire DataFrame to a CSV file
results_df.to_csv('nooh_delayed_temp.csv', index=False)
# Save the entire DataFrame to a text file
with open('nooh_delayed_temp.txt', 'w') as f:
    f.write(results_df.to_string(index=False))
# Example usage
results_df = pd.read_csv('nooh_delayed_temp.csv')
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results)
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
results_df = pd.read_csv('nooh_delayed_temp.csv')
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results)
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
