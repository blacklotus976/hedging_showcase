import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
import itertools
import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
def process_combination(takeout, look_back, taf, i , num_bin):
    profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_entropy(df=df.copy(), how_many_targets=i, takeouts=takeout,
                                                                    leverage=1, print_statements=False,
                                                                    look_back=look_back, target_adjustment_factor=taf, num_bins=num_bin)

    return {
        'takeouts': takeout,
        'look_back': look_back,
        'target_adjustment_factor': taf,
        'num_bins': num_bin,
        'net': profits,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
        'statistics': statistics,
        'using target': i,
    }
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
COIN = 'ADA/USDT'
start_date = '2024-01-01 00:00:00'
start_date_ccxt = '2025-04-31T04:00:00Z'
end_date = '2025-01-21 00:00:00'
end_date_ccxt = '2024-12-31T16:00:00Z'
timeframe = '1m'
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(len(df))
except Exception as e:
    logging.error(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
    exit(1)

profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_entropy(df=df.copy(), how_many_targets=3, takeouts=(50,50,0),
                                                                    leverage=1, print_statements=False,
                                                                    look_back=180, num_bins=35)
print(f"Profits: {profits}, Cases Counter: {cases_counter}, Statistics: {statistics}")

TEST_TOTAL_TARGET_LENS = 3
target_adj_f = [1]
look_backs = [60*5,60*6,60*7,60*8,60*9,60*10, 60*11, 60*12, 72*12, 120*12, 240*12]
entropied = [5,10,15,20,25,30,40,50,75,100]
best_net = 0
best_row = []
results = []
#PARAMETERS SECTION

takeouts = [[45, 45, 10], [50, 35, 15], [40, 40, 20], [35, 35, 30], [30, 40, 30], [30, 30, 40], [25, 35, 40],
            [20, 30, 50], [20, 25, 55], [15, 30, 55], [10, 45, 45], [75, 25, 0], [0, 50, 50]]
pbar = tqdm(total=len(takeouts) * len(look_backs) * len(target_adj_f) * len(entropied), desc="Processing Combinations")
for takeout in takeouts:
    for entropy in entropied:
        for look_back in look_backs:
            for taf in target_adj_f:
                profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_entropy(df=df.copy(), how_many_targets=TEST_TOTAL_TARGET_LENS, takeouts=takeout,
                                                                    leverage=1, print_statements=False,
                                                                    look_back=look_back, target_adjustment_factor=taf, num_bins=entropy)
                results.append({
                    'takeouts': takeout,
                    'look_back': look_back,
                    'target_adjustment_factor': taf,
                    'num_bins': entropy,
                    'net': profits,
                    'cases_counter': cases_counter,
                    'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
                    'statistics': statistics,
                    'using target' : TEST_TOTAL_TARGET_LENS ,
                })
                pbar.update(1)
                if profits > best_net:
                    best_net = profits
                    best_row = results[-1]
                    print(f"Best Net: {best_net}, Best Row: {best_row}")

    # with tqdm(total=total_iterations, desc=f"Processing Combinations for targets range : {i}") as pbar:
    #     for takeout in takeouts:
    #         for look_back in look_backs:
    #             for taf in target_adj_f:
    #                 for ent in entropied:
    #                     profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_entropy(df=df.copy(), how_many_targets=i, takeouts=takeout, leverage=1, print_statements=False, look_back=look_back, target_adjustment_factor=taf, num_bins=ent)
    #                     results.append({
    #                         'takeouts': takeout,
    #                         'look_back': look_back,
    #                         'target_adjustment_factor': taf,
    #                         'num_bins': ent,
    #                         'net': profits,
    #                         'cases_counter': cases_counter,
    #                         'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
    #                         'statistics': statistics,
    #                         'using target' : i ,
    #                     })
    #                     pbar.update(1)
    #                     if profits > best_net:
    #                         best_net = profits
    #                         best_row = results[-1]
    #                         print(f"Best Net: {best_net}, Best Row: {best_row}")

print(f"++++++++NOOH AUTO-ADJSUSTED RESULTS++++++++")
results_df = pd.DataFrame(results)
results_df.to_csv('nooh_sus_entropy.csv', index=False)
results_df = pd.read_csv('nooh_sus_entropy.csv')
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
