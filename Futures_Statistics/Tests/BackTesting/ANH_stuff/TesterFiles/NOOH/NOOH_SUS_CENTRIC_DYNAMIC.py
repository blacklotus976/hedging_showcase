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
def process_combination(takeout, i , central_area, madness):
    profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_DYNAMIC(df=df.copy(), how_many_targets=i, takeouts=takeout,
                                                                    leverage=1, print_statements=False,
                                                                    central_area=central_area, madness_threshold=madness)

    return {
        'takeouts': takeout,
        'madness': madness,
        'central area': central_area,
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
start_date_ccxt = '2025-01-31T04:00:00Z'
end_date = '2025-01-01 00:00:00'
end_date_ccxt = '2024-12-31T16:00:00Z'
timeframe = '1m'
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(len(df))
except Exception as e:
    logging.error(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
    exit(1)

profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_DYNAMIC(prices_df=df.copy(), how_many_targets=3, takeouts=(60,40,0),
                                                                    leverage=1, print_statements=True,
                                                                    madness_threshold=25, central_area=40)
print(f"Profits: {profits}, Cases Counter: {cases_counter}, Statistics: {statistics}")
# exit()




print(df.head())
print(len(df))
TEST_TOTAL_TARGET_LENS = 4



madnesses = [10,20,30,40,50,60,70,80]
central_Areas = [80,60,50,40,30,20,10]

best_net = 0
best_row = []
results = []
#PARAMETERS SECTION
for i in range(3, TEST_TOTAL_TARGET_LENS+1):
    takeouts = []
    for combo in itertools.product([1,2,3, 3.5, 4, 5, 6, 0], repeat=i):
        if sum(combo) == 10.0:
            takeouts.append(tuple(x * 10 for x in combo))
    total_iterations = len(takeouts) * len(madnesses)* len(central_Areas)

    # with ProcessPoolExecutor(max_workers=16) as executor:
    #     futures = []
    #     for takeout in takeouts:
    #         for look_back in look_backs:
    #             for central_Area in central_Areas:
    #                     futures.append(executor.submit(process_combination, takeout, look_back, i, central_Area))
    #
    #     with tqdm(total=total_iterations, desc=f"Processing Combinations for targets of len : {i}") as pbar:
    #         for future in as_completed(futures):
    #             result = future.result()
    #             results.append(result)
    #             pbar.update(1)


    with tqdm(total=total_iterations, desc=f"Processing Combinations for targets range : {i}") as pbar:
        for takeout in takeouts:
            for madness in madnesses:
                for centra_Area in central_Areas:

                        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_DYNAMIC(prices_df=df.copy(), how_many_targets=i, takeouts=takeout, leverage=1, print_statements=False, madness_threshold=madness, central_area=centra_Area)
                        results.append({
                            'takeouts': takeout,
                            'madness': madness,
                            'central area': centra_Area,

                            'net': profits,
                            'cases_counter': cases_counter,
                            'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
                            'statistics': statistics,
                            'using targets' : i,
                        })
                        pbar.update(1)
                        if profits > best_net:
                            best_net = profits
                            best_row = results[-1]
                            print(f"Best Net: {best_net}, Best Row: {best_row}")

print(f"++++++++NOOH AUTO-ADJSUSTED RESULTS++++++++")
results_df = pd.DataFrame(results)
results_df.to_csv('nooh_sus_central_dyn_dec24.csv', index=False)
results_df = pd.read_csv('nooh_sus_central_dyn_dec24.csv')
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
