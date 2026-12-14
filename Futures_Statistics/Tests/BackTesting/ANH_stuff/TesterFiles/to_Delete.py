import itertools

import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from datetime import datetime, timedelta
import logging

import os

# Set up logging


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
start_date_ccxt = '2025-01-01T04:31:00Z'
end_date = '2024-12:31 00:00:00'
end_date_ccxt = '2025-01-01T20:00:00Z'
timeframe = '1m'

try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    logging.error(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
    exit(1)

# try:
#     print("Fetching data")
#     ohlcv_data, _ = util.fetch_ohlcv(COIN, timeframe, start_date_ccxt, end_date_ccxt)
#     df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#     df['timestamp'] = df['timestamp'].apply(lambda x: int(x.timestamp() * 1000))
# except Exception as e:
#     exit(f"Unable to fetch data, error:\n{e}")
#
# print(f'Fetched total {len(df)} candles')#
# print("Best combinations for enh eea static 5 OH ONLY applied:")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(df=df.copy(), targets=(0.25, 1.0, 1.75, 2.5, 3.25), takeouts=None, leverage=1, oh_level= (4, 5), oh_takeouts=[25, 75], tvp=4, print_statements=False)
# print(f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
#
#
#
# print("Best combinations for enh eea static 5 applied to OH ONLY:")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(df=df.copy(), targets=(1.0, 1.5, 2.0, 2.5, 3.0), takeouts=None, leverage=1, oh_level=[5, 10], oh_takeouts=[75, 25], tvp=4, print_statements=False)
# print(f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
#
# print("RANDOM COMBINATIONS I PICKED FROM MY ASS for enh eea static 5 applied to OH ONLY:")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(df=df.copy(), targets=(1.0, 1.5, 2.0, 2.5, 3.0), takeouts=None, leverage=1, oh_level=[5, 7.5], oh_takeouts=[75, 25], tvp=4, print_statements=False)
# print(f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")



#
# oh_takeouts = [[50, 50], [25, 75], [75, 25]]
# oh_levels = np.arange(2, 10, 0.5)
# oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)
#
#
# results = []
profits = np.arange(0.5, 10, 0.5)
targets = uiui.generate_combinations(profits, 0.49)
def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=5):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()

def profit_per_case(targets, takeouts):
    return_to_open = targets[0]*takeouts[0] /100
    returns_to_first = targets[0]*takeouts[0]/100 + targets[1]*takeouts[1]/100 +targets[0]*(100-takeouts[0]-takeouts[1])/100 - targets[0]
    returns_to_second = targets[0]*takeouts[0]/100 + targets[1]*takeouts[1]/100 + targets[2]*takeouts[2]/100 + targets[1]*(100-takeouts[0]-takeouts[1]-takeouts[2])/100 - targets[1]
    returns_to_third = targets[0]*takeouts[0]/100 + targets[1]*takeouts[1]/100 + targets[2]*takeouts[2]/100 + targets[3]*takeouts[3]/100 + targets[2]*(100-takeouts[0]-takeouts[1]-takeouts[2]-takeouts[3])/100 - targets[2]
    extreme = targets[0]*takeouts[0]/100 + targets[1]*takeouts[1]/100 + targets[2]*takeouts[2]/100 + targets[3]*takeouts[3]/100 + targets[4]*takeouts[4]/100 -targets[4]
    return return_to_open, returns_to_first, returns_to_second, returns_to_third, extreme

winning_combinations = []

with tqdm(total=len(targets) * len(takeouts), desc="Processing Combinations") as pbar:
    for target in targets:
        for takeout in takeouts:
            return_to_open, returns_to_first, returns_to_second, returns_to_third, extreme = profit_per_case(target, takeout)
            winning_cases = sum(1 for case in [return_to_open, returns_to_first, returns_to_second, returns_to_third, extreme] if case > 0)
            if winning_cases >= 3:
                winning_combinations.append((target, takeout))
            pbar.update(1)

results = []
best_net = 0
best_combinations = []
with tqdm(total=len(winning_combinations), desc="Processing Combinations") as pbar:
    for combo in winning_combinations:
        target_COMBO = combo[0]
        takeouts_combo = combo[1]
        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(
            df=df.copy(), targets=target_COMBO, leverage=1, takeouts=takeouts_combo, print_statements=False)
        results.append({
            'gross': gross,
            'net': net,
            'cases_counter': cases_counter,
            'avg_profit_per_trade': avg_profit_per_trade,
            'avg_trade_duration': avg_trade_duration,
            'win_rate': win_rate,
            'statistics': statistics
        })
        pbar.update(1)
        if net > best_net:
            best_net = net
            best_combinations = results[-1]
            print(f"Best Net: {best_net}, Best Combinations: {best_combinations}")


results_df = pd.DataFrame(results)

# Save the entire DataFrame to a CSV file
results_df.to_csv('simulation_results.csv', index=False)

# Save the entire DataFrame to a text file
with open('simulation_results.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

# Example usage
results_df = pd.read_csv('simulation_results.csv')
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'tvp', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])

results_df = pd.read_csv('simulation_results.csv')
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'tvp', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])
