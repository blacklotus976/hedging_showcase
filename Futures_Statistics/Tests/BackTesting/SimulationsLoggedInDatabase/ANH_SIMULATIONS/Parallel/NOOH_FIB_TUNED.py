import itertools
import ccxt
from matplotlib import pyplot as plt
import seaborn as sns
from itertools import product
from joblib import Parallel, delayed
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import pandas as pd
import numpy as np
import os
import time
import uuid

"""GENERAL DECLARATIONS"""
#TODO: SET ACCORDING TO THE COIN YOU WANT TO TEST SOS
ANH = ANH_backTest(fees=0.01)
COIN = 'APT/USDT'
start_date = '2023-01-01T00:00:00Z'
db_start_date = '2023-01-01 00:00:00'
end_date = '2025-01-30T00:00:00Z'
db_end_date = '2025-01-01 00:00:00'
timeframe = '1m'

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
#exchange = ccxt.mexc()
util = utilities(exchange)

def run_backtest(df, takeout, taf):
    profits, cases_counter, statistics = ANH.NOOH_auto_adjusted_FIB_TUNED(df=df.copy(), takeouts=takeout,
                                                                          leverage=1, print_statements=False,
                                                                          target_adjustment_factor=taf)
    avg_profit_per_trade = profits / cases_counter if cases_counter != 0 else 0
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Takeouts": takeout,
        "Target_Adjustment_Factor": taf,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
    }
    simulation_id = mdfc.insert_results_with_retry('nooh_fib', gross=profits, net=profits, trades=cases_counter, avg_profit_per_trade=avg_profit_per_trade, win_rate=None, average_duration=None, retries=2, unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('nooh_fib', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "nooh_fib",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'nooh_fib', params, retries=2, unique_key=simulation_id)
    return {
        'takeouts': takeout,
        'target_adjustment_factor': taf,
        'net': profits,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'statistics': statistics

    }


def main():
    print("started")
    try:
        # df, listed_results = util.fetch_ohlcv(COIN,'1m',start_date,end_date)
        df = mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
        #mdfc.insert_ohlcv_data(COIN,df)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    target_adj_f = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12.5, 15, 17.5, 20]
    takeouts = []
    for combo in itertools.product([0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 0], repeat=5):
        if sum(combo) == 10.0:
            takeouts.append(tuple(x * 10 for x in combo))


    print(f"total combinations: {len(takeouts) * len(target_adj_f)}")
    param_combinations = [(takeout, taf) for takeout in takeouts for taf in target_adj_f]
    print("starting parallel")

    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, taf)
        for takeout, taf in tqdm(param_combinations)
    )

    results_df = pd.DataFrame(results)

    # Top 20 based on net
    top_20_net = results_df.nlargest(20, 'net')
    print("Top 20 Simulations Based on Net Profit:")
    print(top_20_net)

    # Top 20 based on average profit per trade
    top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
    print("Top 20 Simulations Based on Average Profit Per Trade:")
    print(top_20_avg_pnl)

    # Top 20 based on inner profit
    top_20_inner = results_df.nlargest(20, 'inner')
    print("Top 20 Simulations Based on Inner Profit:")
    print(top_20_inner)

    # Top 20 based on outer profit
    top_20_outer = results_df.nlargest(20, 'outer')
    print("Top 20 Simulations Based on Outer Profit:")
    print(top_20_outer)

if __name__ == '__main__':
    main()
