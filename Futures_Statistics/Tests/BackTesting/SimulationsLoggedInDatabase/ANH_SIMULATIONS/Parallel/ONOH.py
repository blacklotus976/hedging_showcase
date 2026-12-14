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
start_date = '2022-11-01T00:00:00Z'
db_start_date = '2022-12-01 00:00:00'
end_date = '2025-01-30T00:00:00Z'
db_end_date = '2025-01-01 00:00:00'
timeframe = '1m'

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
# exchange = ccxt.mexc()
util = utilities(exchange)


def run_backtest(df, target_combo, oh_target, oh_takeout, tvp):
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(
        df=df.copy(), targets=target_combo, takeouts=None, oh_level=oh_target, oh_takeouts=oh_takeout, tvp=tvp,
        leverage=1, print_statements=False)
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Targets": target_combo,
        "OH_Takeouts": oh_takeout,
        "OH_Targets": oh_target,
        "TVP": tvp,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
    }
    simulation_id = mdfc.insert_results_with_retry('enh_eea_5_onoh', gross=gross, net=net, trades=cases_counter,
                                                   avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                   average_duration=avg_trade_duration, retries=2,
                                                   unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('enh_eea_5_onoh', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "enh_eea_5_onoh",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'enh_eea_5_onoh', params, retries=2, unique_key=simulation_id)
    return {
        'targets': target_combo,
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
        # df, listed_results = util.fetch_ohlcv(COIN,'1m',start_date,end_date)
        df = mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
        # mdfc.insert_ohlcv_data(COIN,df)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    oh_takeouts = [[50, 50], [25, 75], [75, 25], [80, 20], [20, 80], [90, 10], [10, 90], [40, 60], [60, 40]]
    oh_levels = np.arange(2, 10, 0.5)
    oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)

    profits = np.arange(0.5, 5, 0.5)
    targets = uiui.generate_combinations(profits, 0.49)
    tvd = [2, 3, 4, 5]

    targets = uiui.generate_combinations(profits, 0.24)

    param_combinations = [(target_combo, oh_target, oh_takeout, tvp) for target_combo in targets for oh_target in oh_levels for oh_takeout in oh_takeouts for tvp in
                          tvd]
    print("starting parallel")

    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, target_combo, oh_target, oh_takeout, t)
        for target_combo, oh_target, oh_takeout, t in tqdm(param_combinations)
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
