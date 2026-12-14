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



ANH = ANH_backTest(fees=0)

try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")

results = []
profits = np.arange(0.25, 5, 0.75)
targets = uiui.generate_combinations(profits, 0.49)
def generate_combinations_takeouts4():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=4):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations
takeouts4 = generate_combinations_takeouts4()
tvd = [2,3,4]
best_net = 0
best_row = []
oh_levels = np.arange(1, 3.25, 0.75)
oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)
counter = 0
total_iterations = len(targets) * len(takeouts4) * len(oh_levels) * len(tvd)
#

with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for target_combo in targets:
        for takeout in takeouts4:
            for ohl in oh_levels:
                    for tvp in tvd:
                        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBEN5(df=df.copy(), targets=target_combo, takeouts4=takeout, leverage=1, oh_level=ohl, tvp=tvp,
                                     print_statements=False)
                        results.append({
                            'targets': target_combo,
                            'takeouts4': takeout,
                            'oh_level': ohl,
                            'tvp': tvp,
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
                            best_row = results[-1]
                            print(f"Best Net: {best_net}, Best Row: {best_row}")

results_df = pd.DataFrame(results)

# Save the entire DataFrame to a CSV file
results_df.to_csv('siben_REsults.csv', index=False)

# Save the entire DataFrame to a text file
with open('siben_REsults.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

# Print top 20 simulations based on net profit
top_20_net = results_df.nlargest(20, 'net')
print("Top 20 Simulations Based on Net Profit:")
print(top_20_net[['targets', 'takeouts', 'net']])

# Print top 20 simulations based on average profit per trade
top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
print("Top 20 Simulations Based on Average Profit Per Trade:")
print(top_20_avg_pnl[['targets', 'takeouts', 'avg_profit_per_trade', 'net']])

#best_targets =
#best_takeouts4 =
#best_tvp =
#best_oh_level =

# def generate_combinations_takeouts5():
#     combinations = []
#     for combo in itertools.product([1, 2, 3, 4, 0], repeat=5):
#         if sum(combo) == 10.0:
#             combinations.append(tuple(x * 10 for x in combo))
#     return combinations
# takeouts5 = generate_combinations_takeouts5()
# total_iterations = len(takeouts5)
#
#
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for takeout5 in takeouts5:
#         gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.NOAS__NOOH_and_Siben(df=df.copy(), targets=target_combo, takeouts4=takeout, takeouts=takeout5, leverage=1, oh_level=ohl, tvp=tvp,
#                      print_statements=False)
#         pbar.update(1)
#         if net > best_net:
#             best_net = net
#             best_row = takeouts5
#             print(f"NOAS UPDATE BEST TILL NOW: {best_net}, WITH TAKEOUTS FOR INNER: {best_row}")