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
# TODO: SET ACCORDING TO THE COIN YOU WANT TO TEST SOS
ANH = ANH_backTest(fees=0.01)
COIN = 'APT/USDT'
db_start_date = '2023-12-01 00:00:00'
db_end_date = '2025-01-01 00:00:00'
timeframe = '1m'
def run_backtest(df, target_combo, oh_target, takeout3, tvp):
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBEN4(
        df=df.copy(), targets=target_combo, takeouts3=takeout3, oh_level=oh_target, tvp=tvp,
        leverage=1, print_statements=False)
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Targets": target_combo,
        "Takeouts3": takeout3,
        "OH_Targets": oh_target,
        "TVP": tvp,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
    }
    simulation_id = mdfc.insert_results_with_retry('siben4', gross=gross, net=net, trades=cases_counter,
                                                   avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                   average_duration=avg_trade_duration, retries=2,
                                                   unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('siben4', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "siben4",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'siben4', params, retries=2, unique_key=simulation_id)
    return {
        'gross': gross,
        'net': net,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'avg_trade_duration': avg_trade_duration,
        'win_rate': win_rate,
        'statistics': 'unsupported',
    }

def main():
    print("started")
    try:
        df = mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    profits = np.arange(0.25, 10, 0.75)
    targets = uiui.generate_combinations_GENERAL(profits, 0.49, n=4)
    def generate_combinations_takeouts3():
        combinations = []
        for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=3):
            if sum(combo) == 10.0:
                combinations.append(tuple(x * 10 for x in combo))
        return combinations
    takeouts3 = generate_combinations_takeouts3()
    tvd = [2, 3, 4]
    oh_levels = np.arange(1, 4, 0.75)
    oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)

    param_combinations = [(target_combo, oh_target, takeout3, tvp) for target_combo in targets for oh_target in oh_levels for takeout3 in takeouts3 for tvp in tvd]
    print("starting parallel")

    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, target_combo, oh_target, takeout3, t)
        for target_combo, oh_target, takeout3, t in tqdm(param_combinations)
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

    temp_df = df[(df['net']>df['net'].unique().mean()) & (df['avg_profit_per_trade']>0.25)]
    top_10_avg_pnl = temp_df.nlargest(10, 'avg_profit_per_trade')
    print("Top 10 Simulations Based on Average Profit Per Trade on best rows:")
    print(top_10_avg_pnl)

    top_10_net = temp_df.nlargest(10, 'net')
    print("Top 10 Simulations Based on Net on best rows:")
    print(top_10_net)

if __name__ == '__main__':
    main()
