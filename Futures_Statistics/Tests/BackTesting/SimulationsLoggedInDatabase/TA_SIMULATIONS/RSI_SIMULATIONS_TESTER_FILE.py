from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import numpy as np
import ccxt
import pandas as pd
import time
from tqdm import tqdm

import sys
# print(sys.argv)
"""GENERAL DECLARATIONS"""
COIN = 'BTC/USDT'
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
def main():
    """GENERAL DECLARATIONS"""

    start_timer = time.time()
    try:
        # ohlcv_data, _ = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
        df=mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")


    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    profits = np.arange(0.25, 5, 0.25)
    losses = np.arange(0.25, 5, 0.25)

    overbought = [55,60,65,70,75, 80, 85, 90, 95]
    total_iterations = len(profits) * len(losses) * 19 * len(overbought)  # Total number of iterations
    with tqdm(total=total_iterations) as pbar:  # Initialize tqdm progress bar
        for _, profit in enumerate(profits):
            for _, loss in enumerate(losses):
                for rsi_period in range(1, 20):
                    for ob in overbought:
                        os = 100 - ob
                        net, gross, trades, profit, loss, avg_profit_per_trade, win_rate, long_wins, short_wins, leverage, average_duration= ctc.backtest_rsi_strategy(df=df.copy(), leverage=1, profit=profit, loss=loss, rsi_period=rsi_period, overbought=ob, oversold=os)
                        simulation_id = mdfc.insert_results('rsi', gross, net, trades, avg_profit_per_trade, win_rate,average_duration)
                        params = {
                            "Coin": COIN,
                            "Loss": loss, #or stoploss
                            "Target": profit, #or target
                            "Start": start_date,
                            "End": end_date,
                            "Leverage": 1,
                            "Rsi Period": rsi_period,
                            "Overbought": ob,
                            "Oversold": os,
                        }
                        mdfc.insert_parameters(simulation_id, 'rsi', params)
                        pbar.update(1)  # Update progress bar
                        # print(f"simulation successful, would have logges params : {params} and nett {net} and gross {gross} and trades {trades} and avg_profit_per_trade {avg_profit_per_trade} and win_rate {win_rate} and long_wins {long_wins} and short_wins {short_wins} and leverage {leverage} and average_duration {average_duration}")


if __name__ == '__main__':
    main()
