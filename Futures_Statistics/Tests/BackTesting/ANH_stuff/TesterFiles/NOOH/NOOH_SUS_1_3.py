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
def process_combination(takeout, look_back, taf, threshold, i ):
    profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_1_1(df=df.copy(), how_many_targets=i, takeouts=takeout,
                                                                    leverage=1, print_statements=False,
                                                                    look_back=look_back, target_adjustment_factor=taf, threshold=threshold)

    return {
        'takeouts': takeout,
        'look_back': look_back,
        'target_adjustment_factor': taf,
        'threshold': threshold,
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
COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
start_date_ccxt = '2024-12-01T00:00:00Z'
end_date = '2025-01-01 00:00:00'
end_date_ccxt = '2025-01-01T00:00:00Z'
timeframe = '1m'
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    logging.error(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
    exit()

# pd_data,_ = util.fetch_ohlcv(symbol=COIN,timeframe='1m',start_date=start_date_ccxt, end_date=end_date_ccxt)
# df = pd.DataFrame(pd_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])


# profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_1_1(df=df.copy(), how_many_targets=4, takeouts=(40, 30, 20, 10),
#                                                                     leverage=1, print_statements=False,
#                                                                     look_back=120)

profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_1_3(df=df.copy(), how_many_targets=3, takeouts=(50, 50, 0),
                                                                    leverage=1, print_statements=True, threshold=1, min_crossing=25,)
print(f"Profits: {profits}, Cases Counter: {cases_counter}, Statistics: {statistics}")
# exit()
TEST_TOTAL_TARGET_LENS = 4
fallback_strategies = ['increment', 'double']
use_symmetry = [True, False]
threshold = [0.1, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5]
min_crossings = [5,10,15,20,25,30,50,75,100]

best_net = 0
best_row = []
results = []
#PARAMETERS SECTION
for i in range(3, TEST_TOTAL_TARGET_LENS+1):
    takeouts = []
    for combo in itertools.product([0.5, 1, 1.5,  2, 2.5, 3, 4, 5, 0], repeat=i):
        if sum(combo) == 10.0:
            takeouts.append(tuple(x * 10 for x in combo))


    total_iterations = len(takeouts) * len(threshold) * len(use_symmetry) * len(fallback_strategies)* len(min_crossings)


    # with ProcessPoolExecutor(max_workers=16) as executor:
    #     futures = []
    #     for takeout in takeouts:
    #         for look_back in look_backs:
    #             for taf in target_adj_f:
    #                 for t in threshold:
    #                     futures.append(executor.submit(process_combination, takeout, look_back, taf, t, i))
    #
    #     with tqdm(total=total_iterations, desc=f"Processing Combinations for {i} targets") as pbar:
    #         for future in as_completed(futures):
    #             result = future.result()
    #             results.append(result)
    #             pbar.update(1)


    with tqdm(total=total_iterations, desc=f"Processing Combinations for targets range : {i}") as pbar:
        for takeout in takeouts:
            for t in threshold:
                for sym in use_symmetry:
                    for fb in fallback_strategies:
                        for min_crossing in min_crossings:
                            profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_SUS_1_3(df=df.copy(), how_many_targets=i, takeouts=takeout, leverage=1, print_statements=False, threshold=t, targets_append_strategy=fb, use_symmetrical_targets=sym, min_crossing=min_crossing)
                            results.append({
                                'takeouts': takeout,
                                'threshold': t,
                                'symmetrical_targets': sym,
                                'fallback_strategy': fb,
                                'min_crossing': min_crossing,
                                'net': profits,
                                'cases_counter': cases_counter,
                                'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
                                'statistics': statistics,
                                'using target' : i ,
                            })
                            pbar.update(1)
                            if profits > best_net:
                                best_net = profits
                                best_row = results[-1]
                                print(f"Best Net: {best_net}, Best Row: {best_row}")

print(f"++++++++NOOH AUTO-ADJSUSTED RESULTS++++++++")
results_df = pd.DataFrame(results)
results_df.to_csv('nooh_sus_1_3.csv', index=False)
results_df = pd.read_csv('nooh_sus_1_3.csv')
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
