import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from concurrent.futures import ProcessPoolExecutor, as_completed
import itertools
import logging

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

#PARAMETERS SECTION
takeouts = []
for combo in itertools.product([0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 0], repeat=5):
# for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=5):
    if sum(combo) == 10.0:
        takeouts.append(tuple(x * 10 for x in combo))
target_adj_f = [1,2,3,4]
look_backs = [30,45,60,90,120,180,240,300, 360,420,480,540,600]
total_iterations = len(takeouts) * len(look_backs)* len(target_adj_f)
# best_net = 0
# ross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOOH_auto_adjusted(
#                 df=df.copy(), takeouts=(50, 50, 0, 0, 0), leverage=1, print_statements=True, delay=0, look_back=240, target_adjustment_factor=4)
# exit()
# with tqdm(total=len(takeouts), desc="Processing Combinations") as pbar:
#     for takeout in takeouts:
#         pbar.update(1)
#         gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOOH_auto_adjusted(
#                 df=df.copy(), takeouts=takeout, leverage=1, print_statements=False, delay=0, look_back=240, target_adjustment_factor=4)
#         if net > best_net:
#             best_net = net
#             print(
#                 f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")

def process_combination(takeout, look_back, taf):
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOOH_auto_adjusted(
        df=df.copy(), takeouts=takeout, leverage=1, print_statements=False, delay=0, look_back=look_back, target_adjustment_factor=taf)
    return {
        'takeouts': takeout,
        'look_back': look_back,
        'target_adjustment_factor': taf,
        'net': net,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'win_rate': win_rate,
        'statistics': statistics
    }

results = []
best_net = 0
best_row = []

with ProcessPoolExecutor(max_workers=16) as executor:
    futures = []
    for takeout in takeouts:
        for look_back in look_backs:
            for taf in target_adj_f:
                futures.append(executor.submit(process_combination, takeout, look_back, taf))

    with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            pbar.update(1)

# best_net = 0
# best_row = []
# results = []
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for takeout in takeouts:
#         for look_back in look_backs:
#             for taf in target_adj_f:
#                 gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOOH_auto_adjusted(df=df.copy(), takeouts=takeout, leverage=1, print_statements=False,delay=0, look_back=look_back, target_adjustment_factor=taf)
#                 results.append({
#                     'takeouts': takeout,
#                     'look_back': look_back,
#                     'target_adjustment_factor': taf,
#                     'net': net,
#                     'cases_counter': cases_counter,
#                     'avg_profit_per_trade': avg_profit_per_trade,
#                     'win_rate': win_rate,
#                     'statistics': statistics
#                 })
#                 pbar.update(1)
#                 if net > best_net:
#                     best_net = net
#                     best_row = results[-1]
#                     print(f"Best Net: {best_net}, Best Row: {best_row}")

print(f"++++++++NOOH AUTO-ADJSUSTED RESULTS++++++++")
results_df = pd.DataFrame(results)
results_df.to_csv('nooh_auto_adjusted.csv', index=False)
# results_df = pd.read_csv("C:/Users/james/Downloads/L1bYU.csv")
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results)
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Net and Average Profit Per Trade Profit:")
print(top_results)
print(f"+++++++++++++++++++++++++++++++++++++++++++++")
