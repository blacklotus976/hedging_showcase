import os



import ccxt
from matplotlib import pyplot as plt
import seaborn as sns

from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import pandas as pd
import numpy as np



"""GENERAL DECLARATIONS"""

ANH = ANH_backTest(fees=0.01)
COIN = 'BTC/USDT'
#NOTE: start_date and end_date are not used directly when getting mdfc data but are logged in the simulation parameters. So if you are using db data pls make sure to use the same dates
start_date = '2021-01-01T00:00:00Z'
db_start_date = '2024-01-01 00:00:00'
end_date = '2024-10-31T00:00:00Z'
# db_end_date = '2024-10-31 00:00:00'
db_end_date = '2024-01-07 00:00:00'
timeframe = '1m'

"""GENERAL NOTES:
    - This script is used to test the backtesting of the ANH ENH STATIC 5 HEDGE ALGORITHM.
    - coins to be tested : ['BTC/USDT', 'ETH/USDT','SOL/USDT','XRP/USDT', 'DOGE/USDT','LTC/USDT']
        - Done: []
        - Remaining: ['BTC/USDT', 'ETH/USDT','SOL/USDT','XRP/USDT', 'DOGE/USDT','LTC/USDT']
        -Last updated: 2024-11-07
    - Run each time for ONE COIN at a time
    """

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
util = utilities(exchange)

def main():
    print("started")
    """GENERAL DECLARATIONS"""
    try:
        # ohlcv_data, _ = util.fetch_ohlcv(COIN, timeframe, start_date, end_date)
        df=mdfc.get_ohlcv_data(COIN, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")

    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    profits = np.arange(0.25, 5.5, 0.25)
    takeouts = [[30,20,20,20,10], [20,20,20,20,20], [25,25,25,15,10], [ 30,30,20,10,10]]
    targets = uiui.generate_combinations(profits, 0.24)

    results = []

    for target_combo in targets:
        for takeout_combo in takeouts:
            gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5(df=df.copy(), targets=target_combo, takeouts=takeout_combo, leverage=1, print_statements=False)
            results.append({
                'targets': target_combo,
                'takeouts': takeout_combo,
                'gross': gross,
                'net': net,
                'cases_counter': cases_counter,
                'avg_profit_per_trade': avg_profit_per_trade,
                'avg_trade_duration': avg_trade_duration,
                'win_rate': win_rate,
                'statistics': statistics
            })
            params = {
                "Coin": COIN,
                "Targets": target_combo,
                "Takeouts": takeout_combo,
                "Start": db_start_date,
                "End": db_end_date,
                "Leverage": 1,
            }
            simulation_id = mdfc.insert_results('enh_static_5', gross=gross, net=net, trades=cases_counter, avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate, average_duration=avg_trade_duration)
            mdfc.insert_parameters(simulation_id, 'enh_static_5', params)


    results_df = pd.DataFrame(results)
    top_20_net = results_df.nlargest(20, 'net')
    print("Top 20 Simulations Based on Net Profit:")
    print(top_20_net[['targets', 'takeouts', 'net']])
    top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
    print("Top 20 Simulations Based on Average Profit Per Trade:")
    print(top_20_avg_pnl[['targets', 'takeouts', 'avg_profit_per_trade']])

if __name__ == '__main__':
    main()

