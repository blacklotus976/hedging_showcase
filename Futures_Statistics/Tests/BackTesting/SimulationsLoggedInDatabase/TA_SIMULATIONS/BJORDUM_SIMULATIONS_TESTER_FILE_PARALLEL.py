from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import numpy as np
import ccxt
import pandas as pd
from tqdm import tqdm
import argparse
from joblib import Parallel, delayed
import os
import time
from Futures_Statistics.Wrappers import printf
from datetime import datetime
import uuid

import sys
# print(sys.argv)
"""GENERAL DECLARATIONS"""
COIN = 'BTC/USDT'
start_date = '2021-01-01T00:00:00Z'
end_date = '2024-10-31T00:00:00Z'
timeframe = '1m'


"""GENERAL NOTES:
    - This script is used to test the backtesting of the Bjordum strategy.
    - coins to be tested : ['BTC/USDT', 'ETH/USDT','SOL/USDT','XRP/USDT', 'DOGE/USDT','LTC/USDT']
        - Done: []
        - Remaining: ['BTC/USDT', 'ETH/USDT','SOL/USDT','XRP/USDT', 'DOGE/USDT','LTC/USDT']
        -Last updated: 2024-11-03
    - Run each time for ONE COIN at a time


    -MAYBE BREAK THE LOOPS' RANGES TO MORE FILES?????
    """


EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
util = utilities(exchange)

def run_backtest(df, profit, loss, volume_spike, short_window, long_window):
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])


    net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = ctc.backtest_bjordum(
        start_date='not_used', df=df.copy(), profit=profit, loss=loss, volume_spike=volume_spike, short_window=short_window, long_window=long_window, leverage=1)
    unique_key = str(uuid.uuid4())
    simulation_id = mdfc.insert_results_with_retry('bjordum', gross, net, trades, avg_profit_per_trade, win_rate, average_duration, retries=2, unique_key=unique_key)
    params = {
        "Loss": loss,  # or stoploss
        "Target": profit,  # or target
        "Start": start_date,
        "End": end_date,
        "Leverage": 1,
        "LongWindow": long_window,
        "ShortWindow": short_window,
        "VolumeSpike": volume_spike,
    }
    if not simulation_id:
        mdfc.cache_failed_insertion('bjordum', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "bjordum",
            'params': params,
            "uuid": unique_key
        })
    else:
        # If connection is successful during result insertion and fails on parameter insertion
        # then take the simulation_id as the unique_key
        mdfc.insert_parameters_with_retry(simulation_id, 'bjordum', params, retries=2, unique_key=simulation_id)


def main():
    try:
        #ohlcv_data, ohlcv_data_list = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
        df = mdfc.get_ohlcv_data('BTC/USDT',  '2021-01-01 00:00:00', '2021-02-10 00:00:00')
        #mdfc.insert???
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    profits = np.arange(0.25, 5.25, 0.5)
    losses = np.arange(0.25, 5.25, 0.5)

    print("starting parallel")
    starter = time.time()

    param_combinations = [
        (profit, loss, volume / 100 + 1, short_window, long_window)
        for profit in profits
        for loss in losses
        for volume in range(5, 50, 5)
        for short_window in range(0, 50, 10)
        for long_window in range(0, 200, 10)
    ]

    Parallel(n_jobs=4)(
        delayed(run_backtest)(df, profit, loss, volume_spike, short_window, long_window)
        for profit, loss, volume_spike, short_window, long_window in tqdm(param_combinations)
    )

    printf("completed after {time.time() - starter} seconds")

if __name__ == '__main__':
    main()