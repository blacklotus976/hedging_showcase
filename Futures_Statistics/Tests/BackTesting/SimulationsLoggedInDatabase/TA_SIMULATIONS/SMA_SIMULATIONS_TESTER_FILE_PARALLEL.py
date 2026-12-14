from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import numpy as np
import ccxt
import pandas as pd
from tqdm import tqdm
from joblib import Parallel, delayed
import os
import time

import sys
# print(sys.argv)
"""GENERAL DECLARATIONS"""
COIN = 'ETH/USDT'
#NOTE: start_date and end_date are not used directly when getting mdfc data but are logged in the simulation parameters. So if you are using db data pls make sure to use the same dates
start_date = '2021-01-01T00:00:00Z'
db_start_date = '2021-01-01 00:00:00'
end_date = '2024-10-31T00:00:00Z'
db_end_date = '2024-10-31 00:00:00'
timeframe = '1m'



EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
util = utilities(exchange)

num_cores = os.cpu_count()
print("Number of cores: ", num_cores, " gonna use all -2")
n_jobs = num_cores - 2

def run_backtest(df, coin, profit, loss, short_window, long_window):
    net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = ctc.backtest_sma(
        start_date='not_used', end_date=None, coin1=coin, leverage=1, profit=profit,
        loss=loss, short_window=short_window, long_window=long_window, df=df)
    simulation_id = mdfc.insert_results('sma', gross, net, trades, avg_profit_per_trade, win_rate, average_duration)
    params = {
        "Coin": COIN,
        "Loss": loss,  # or stoploss
        "Target": profit,  # or target
        "Start": start_date,
        "End": end_date,
        "Leverage": 1,
        "LongWindow": long_window,
        "ShortWindow": short_window,
    }
    mdfc.insert_parameters(simulation_id, 'sma', params)

def main():
    try:
        print("Fetching data")
        df = mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
        print("fetcehd, loading ti ddb...)")
        # ohlcv_data, _ = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
        # mdfc.insert_ohlcv_data(COIN, ohlcv_data)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    profits = np.arange(0.25, 5, 0.25)
    losses = np.arange(0.25, 5, 0.25)

    param_combinations = [
        (COIN, profit, loss, short_window, long_window)
        for profit in profits
        for loss in losses
        for short_window in range(0, 50, 10)
        for long_window in range(0, 200, 10)

    ]

    print("starting parallel")
    starter = time.time()

    Parallel(n_jobs=n_jobs)(
        delayed(run_backtest)(df, coin, profit, loss, short_window, long_window, leverage)
        for coin, profit, loss, short_window, long_window, leverage in tqdm(param_combinations)
    )



if __name__ == '__main__':
    main()