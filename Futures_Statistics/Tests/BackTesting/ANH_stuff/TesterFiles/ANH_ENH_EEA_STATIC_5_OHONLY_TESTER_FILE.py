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
start_date_ccxt = '2024-12-01T00:00:00Z'
end_date = '2024-12:31 00:00:00'
end_date_ccxt = '2024-12-31T00:00:00Z'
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
# print(len(df))
# print(df.head())
# print(df.tail())
#
# print(f'Fetched total {len(df)} candles')#
print("Best combinations for enh eea static 5 OH ONLY applied:")
gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(df=df.copy(), targets=(0.25, 1.0, 1.75, 2.5, 3.25), takeouts=None, leverage=1, oh_level= (4, 5), oh_takeouts=[25, 75], tvp=4, print_statements=False)
print(f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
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
oh_takeouts = [[50, 50], [25, 75], [75, 25]]
oh_levels = np.arange(2, 10, 0.5)
oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)


results = []
profits = np.arange(0.5, 5.5, 0.5)
targets = uiui.generate_combinations(profits, 0.49)


tvd = [3, 4, 5]
counter = 0
print(f"Total targets: {len(targets)}")
print(f"Total OH takeouts: {len(oh_takeouts)}")
print(f"Total OH levels: {len(oh_levels)}")
print(f"Total TVD: {len(tvd)}")

total_iterations = len(targets) * len(oh_takeouts) * len(oh_levels) * len(tvd)


best_net = 0
best_row = []

with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for target_combo in targets:
            for tvp in tvd:
                for oh_level_combo in oh_levels:
                    for oh_takeout_combo in oh_takeouts:
                        try:
                            gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(
                                df=df.copy(), targets=target_combo, takeouts=None, leverage=1, oh_level=oh_level_combo, oh_takeouts=oh_takeout_combo, tvp=tvp, print_statements=False)
                            results.append({
                                'targets': target_combo,
                                'oh_level': oh_level_combo,
                                'oh_takeouts': oh_takeout_combo,
                                'gross': gross,
                                'tvp': tvp,
                                'net': net,
                                'cases_counter': cases_counter,
                                'avg_profit_per_trade': avg_profit_per_trade,
                                'avg_trade_duration': avg_trade_duration,
                                'win_rate': win_rate,
                                'statistics': statistics
                            })
                            pbar.update(1)
                            if net>best_net:
                                best_net = net
                                best_row = [target_combo, oh_level_combo, oh_takeout_combo, gross, tvp, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics]
                                print(f"Best Net: {best_net} till now from row : {best_row}")

                        except Exception as e:
                            exit(e)


results_df = pd.DataFrame(results)

# Save the entire DataFrame to a CSV file
results_df.to_csv('simulation_results1.csv', index=False)

# Save the entire DataFrame to a text file
with open('simulation_results1.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

# Example usage
results_df = pd.read_csv('simulation_results1.csv')
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'tvp', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])

results_df = pd.read_csv('simulation_results1.csv')
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'tvp', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])
