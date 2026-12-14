import itertools

import numpy as np
from tqdm import tqdm

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import  ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from datetime import datetime, timedelta
util = utilities(ccxt.mexc())
'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)


"""GENERAL DECLARATIONS"""
COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
start_date_ccxt = '2024-12-25T02:00:00Z'
end_date = '2024-12-31 00:00:00'
end_date_ccxt = '2024-12-25T09:15:00Z'
timeframe = '1m'

TARGETS =  (1.0, 2.75, 3.0, 4.25, 5.0)
TAKEOUTS =  [10, 20, 30, 30, 10]

ANH = ANH_backTest(fees=0)

try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
#
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBA5(
#                 df=df.copy(), targets=(0.25, 1.75, 2.5, 4.0, 4.75), takeouts4= (0, 20, 40, 40), leverage=1, print_statements=False)
# print(f"STATIC:Gross: {gross}, Net: {net}, Cases: {cases_counter}, Avg Profit per Trade: {avg_profit_per_trade}, Win Rate: {win_rate}, Avg Trade Duration: {avg_trade_duration}, Statistics: {statistics}")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBA5_DYN(minutes_to_look_back=100, switch_targets_after=3, use_frequency_as_takeouts=False, df=df.copy(), leverage=1, print_statements=False)
# print(f"DYN:Gross: {gross}, Net: {net}, Cases: {cases_counter}, Avg Profit per Trade: {avg_profit_per_trade}, Win Rate: {win_rate}, Avg Trade Duration: {avg_trade_duration}, Statistics: {statistics}")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBA5_DYN(minutes_to_look_back=100, switch_targets_after=3, use_frequency_as_takeouts=False, df=df.copy(), leverage=1, print_statements=False)
# print(f"DYN FREQ:Gross: {gross}, Net: {net}, Cases: {cases_counter}, Avg Profit per Trade: {avg_profit_per_trade}, Win Rate: {win_rate}, Avg Trade Duration: {avg_trade_duration}, Statistics: {statistics}")
results = []
profits = np.arange(0.5, 7.5, 0.5)
targets = uiui.generate_combinations(profits, 0.49)
def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4], repeat=4):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()

best_net = 0
best_row = []

counter = 0
total_iterations =  len(targets) * len(takeouts)
#
with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for target_combo in targets:
        for takeout in takeouts:
            gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBA5(
                df=df.copy(), targets=target_combo, takeouts4=takeout, leverage=1, print_statements=False)
            results.append({
                'targets': target_combo,
                'takeouts': takeout,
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
                best_row = [target_combo, takeout, gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics]
                print(f"Best Net: {best_net}, Best Row: {best_row}")

results_df = pd.DataFrame(results)

# Save the entire DataFrame to a CSV file
results_df.to_csv('simulation_results.csv', index=False)

# Save the entire DataFrame to a text file
with open('simulation_results.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

# Print top 20 simulations based on net profit
top_20_net = results_df.nlargest(20, 'net')
print("Top 20 Simulations Based on Net Profit:")
print(top_20_net[['targets', 'takeouts', 'net']])

# Print top 20 simulations based on average profit per trade
top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
print("Top 20 Simulations Based on Average Profit Per Trade:")
print(top_20_avg_pnl[['targets', 'takeouts', 'avg_profit_per_trade', 'net']])


# def sort_and_get_top_results(results_df, top_n=20):
#     # Sort the DataFrame by 'avg_profit_per_trade' and then by 'net'
#
#
#     return top_results
#
#
# # Example usageargets                   takeouts             oh_level oh_takeouts  gross        net          cases_counter  avg_profit_per_trade  avg_trade_duration  win_rate statistics
# results_df = pd.read_csv('simulation_results.csv')
# sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
# print(top_results[['targets', 'takeouts', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])
#
#
#
# results_df = pd.read_csv('simulation_results.csv')
# sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
# print(top_results[['targets', 'takeouts', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])