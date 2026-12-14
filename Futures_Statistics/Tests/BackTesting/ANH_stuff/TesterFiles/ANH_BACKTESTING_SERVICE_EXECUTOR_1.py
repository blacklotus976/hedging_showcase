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
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")

ANH = ANH_backTest(fees=0)

# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_dynamic5_NOOH(df=df.copy(), print_statements=True, use_frequency_as_takeouts=False, minutes_to_look_back=300)
# print(f"DYN5: NOOH: use_frequency_As_takeouts = True: Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
#


def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 0], repeat=5):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()


best_net = 0
best_combinations = []
with tqdm(total=len(takeouts), desc="Processing Combinations") as pbar:
    for takeout in takeouts:

        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics, inner, outer = ANH.ENH_EEA_static_5( df=df.copy(), targets=(1, 2.5, 4, 6, 7.5), takeouts=takeout, leverage=1, oh_level=(3.0, 3.5) , oh_takeouts=[75, 25], tvp=3,print_statements=False)
        # print(f"STATIC:Gross: {gross}, Net: {net}, Cases: {cases_counter}, Avg Profit per Trade: {avg_profit_per_trade}, Win Rate: {win_rate}, Avg Trade Duration: {avg_trade_duration}, Statistics: {statistics}")
        pbar.update(1)
        if net > best_net:
            best_net = net
            best_combinations = takeout
            print(f"Best Net: {best_net}, Best Combinations: {best_combinations}")

print(f"Best Net: {best_net}, Best Combinations: {best_combinations}")