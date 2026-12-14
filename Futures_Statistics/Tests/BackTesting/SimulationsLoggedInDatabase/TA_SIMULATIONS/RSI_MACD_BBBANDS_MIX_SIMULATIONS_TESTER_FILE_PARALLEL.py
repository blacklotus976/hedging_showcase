import ccxt
import pandas as pd
import numpy as np
from joblib import Parallel, delayed
from tqdm import tqdm
import os
import time
import uuid

from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc

"""GENERAL DECLARATIONS"""

COIN = 'BTC/USDT'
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


def run_backtest(df, profit, loss, rsi_overbought, macd_signal_period, macd_long_period, macd_short_period, bb_window,
                 num_std):
    """
    Function to run a single backtest simulation and cache results appropriately.
    """
    unique_key = str(uuid.uuid4())
    try:
        # Run backtest
        net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = ctc.backtest_nesto_went_crazy_strategy(
            df=df.copy(),
            leverage=1,
            rsi_overbought=rsi_overbought,
            macd_signal_period=macd_signal_period,
            macd_long_period=macd_long_period,
            macd_short_period=macd_short_period,
            bb_window=bb_window,
            num_std=num_std,
            profit=profit,
            loss=loss,
        )

        # Prepare parameters
        params = {
            "Coin": COIN,
            "Loss": loss,
            "Target": profit,
            "Start": start_date,
            "End": end_date,
            "Leverage": 1,
            "RSI Overbought": rsi_overbought,
            "RSI Oversold": 100 - rsi_overbought,
            "MACD Signal Period": macd_signal_period,
            "MACD Long Period": macd_long_period,
            "MACD Short Period": macd_short_period,
            "BB Window": bb_window,
            "Num STD": num_std,
        }

        # Insert results and parameters into DB
        simulation_id = mdfc.insert_results_with_retry('rsi_macd_bbbands', gross=gross, net=net, trades=trades,
                                                       avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                       average_duration=average_duration, retries=2,
                                                       unique_key=unique_key)
        if not simulation_id:
            # Cache failed insertion
            mdfc.cache_failed_insertion('rsi_macd_bbbands', "parameters", data={
                'simulation_id': simulation_id,
                'type_id': "rsi_macd_bbbands",
                'params': params,
                "uuid": unique_key
            })
        else:
            # Insert parameters
            mdfc.insert_parameters_with_retry(simulation_id, 'rsi_macd_bbbands', params, retries=2,
                                              unique_key=simulation_id)

    except Exception as e:
        print(f"Error during backtest run: {e}")
        # Cache the exception for debugging
        mdfc.cache_failed_insertion('rsi_macd_bbbands', "error", data={
            'params': {
                'profit': profit,
                'loss': loss,
                'rsi_overbought': rsi_overbought,
                'macd_signal_period': macd_signal_period,
                'macd_long_period': macd_long_period,
                'macd_short_period': macd_short_period,
                'bb_window': bb_window,
                'num_std': num_std,
            },
            'error': str(e),
            "uuid": unique_key
        })


def main():
    print("Starting backtesting process...")
    try:
        # Fetch data from the database
        df = mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    # Define parameters for backtesting
    profits = np.arange(0.25, 5.5, 0.5)
    losses = np.arange(0.25, 5.5, 0.5)
    param_combinations = [
        (profit, loss, rsi_overbought, macd_signal_period, macd_long_period, macd_short_period, bb_window, num_std)
        for profit in profits
        for loss in losses
        for rsi_overbought in range(60, 100, 10)
        for macd_signal_period in range(8, 13, 2)
        for macd_long_period in range(20, 30, 3)
        for macd_short_period in range(5, 15, 3)
        for bb_window in range(15, 25, 2)
        for num_std in range(2, 4)
    ]

    print(f"Total parameter combinations to test: {len(param_combinations)}")
    print("Starting parallel execution...")
    starter = time.time()

    # Parallel execution of backtests
    Parallel(n_jobs=n_jobs)(
        delayed(run_backtest)(df, profit, loss, rsi_overbought, macd_signal_period, macd_long_period, macd_short_period,
                              bb_window, num_std)
        for profit, loss, rsi_overbought, macd_signal_period, macd_long_period, macd_short_period, bb_window, num_std in
        tqdm(param_combinations)
    )

    print(f"Backtesting completed in {time.time() - starter} seconds.")


if __name__ == '__main__':
    main()
