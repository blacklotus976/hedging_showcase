from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import numpy as np
import ccxt
import pandas as pd
import argparse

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


def main():

    try:
        ohlcv_data, ohlcv_data_list = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
        mdfc.insert_ohlcv_data(COIN, ohlcv_data_list)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    profits = np.arange(0.25, 5, 0.25)
    losses = np.arange(0.25, 5, 0.25)

    for i,profit in enumerate(profits):
            for j,loss in enumerate(losses):
                for volume in range(5, 50, 5):
                    volume_spike = volume / 100 + 1
                    for short_window in range(0, 50, 10):
                        for long_window in range(0, 200, 10):
                                net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = ctc.backtest_bjordum(start_date='not_used', df=df.copy(), profit=profit, loss=loss, volume_spike=volume_spike, short_window=short_window, long_window=long_window, leverage=1)
                                simulation_id = mdfc.insert_results('bjordum', gross, net, trades, avg_profit_per_trade, win_rate,average_duration)
                                params = {
                                    "Loss": loss, #or stoploss
                                    "Target": profit, #or target
                                    "Start": start_date,
                                    "End": end_date,
                                    "Leverage": 1,
                                    "LongWindow": long_window,
                                    "ShortWindow": short_window,
                                    "VolumeSpike": volume_spike,
                                }
                                mdfc.insert_parameters(simulation_id, 'bjordum', params)

if __name__ == '__main__':
    main()
