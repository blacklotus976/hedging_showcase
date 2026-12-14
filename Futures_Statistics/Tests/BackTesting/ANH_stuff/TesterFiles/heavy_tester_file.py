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

util = utilities(ccxt.mexc())
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
end_date = '2024-12-31 00:00:00'
TARGETS = (1.0, 2.75, 3.0, 4.25, 5.0)
TAKEOUTS = [10, 20, 30, 30, 10]
TVP = 4
ANH = ANH_backTest(fees=0)

try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")

oh_takeouts = [[50, 50], [25, 75], [75, 25]]
oh_levels = np.arange(2.5, 10, 2.5)
oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.99, n=2)
profits = np.arange(0.25, 5.5, 0.75)
targets = uiui.generate_combinations(profits, 0.49)

def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 0], repeat=5):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()
tvd = [3, 4]
total_iterations = len(targets) * len(oh_levels) * len(oh_takeouts) * len(takeouts) * len(tvd)
best_net = 0
best_row = []
results = []
with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for target_combo in targets:
        for tvp in tvd:
            for oh_level_combo in oh_levels:
                for oh_takeout_combo in oh_takeouts:
                    for takeout in takeouts:
                        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics, inner_profit, oh_total_profit = ANH.ENH_EEA_static_5(
                            df=df.copy(), targets=target_combo, takeouts=takeout, leverage=1, tvp=tvp,
                            oh_level=oh_level_combo, oh_takeouts=oh_takeout_combo, print_statements=False)
                        results.append({
                            'targets': target_combo,
                            'oh_level': oh_level_combo,
                            'oh_takeouts': oh_takeout_combo,
                            'takeouts': takeout,
                            'tvp': tvp,
                            'gross': gross,
                            'net': net,
                            'cases_counter': cases_counter,
                            'avg_profit_per_trade': avg_profit_per_trade,
                            'avg_trade_duration': avg_trade_duration,
                            'win_rate': win_rate,
                            'statistics': statistics,
                            'inner_profit': inner_profit,
                            'oh_profit': oh_total_profit,
                        })
                        if net > best_net:
                            best_net = net
                            best_row = results[-1]
                            print(f"New Best Net: {best_net}, by combinations {best_row}")
                        pbar.update(1)

results_df = pd.DataFrame(results)
results_df.to_csv('simulation_results.csv', index=False)

with open('simulation_results.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

results_df = pd.read_csv('simulation_results.csv')
sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'takeouts', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])

results_df = pd.read_csv('simulation_results.csv')
sorted_df = results_df.sort_values(by=['net', 'avg_profit_per_trade'], ascending=[False, False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
print(top_results[['targets', 'takeouts', 'oh_level', 'oh_takeouts', 'avg_profit_per_trade', 'net']])
