import ccxt
from matplotlib import pyplot as plt
import seaborn as sns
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

ANH = ANH_backTest(fees=0.0)
COIN = 'APT/USDT'
start_date = '2022-10-01T00:00:00Z'
db_start_date = '2022-12-01 00:00:00'
end_date = '2024-12-18T00:00:00Z'
db_end_date = '2024-12-18 00:00:00'
timeframe = '1m'

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
#exchange = ccxt.mexc()
util = utilities(exchange)

def run_backtest(df, target_combo, takeout_combo, t):
    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5__after_3rd_target_EEA_is_enabled_TOWARDS_1_ONLY(
        df=df.copy(), targets=target_combo, takeouts=takeout_combo, leverage=1, termination_dividor=t,
        print_statements=False)
    unique_key = str(uuid.uuid4())
    terminator_value_dividor = f"/{t}"
    params = {
        "Coin": COIN,
        "Targets": target_combo,
        "Takeouts": takeout_combo,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
        "TerminationValueDividor": terminator_value_dividor,
        # "Statistics": statistics,
    }
    simulation_id = mdfc.insert_results_with_retry('enh_static_5_EEA3_towards_1', gross=gross, net=net, trades=cases_counter, avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate, average_duration=avg_trade_duration, retries=2, unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('enh_static_5_EEA3_towards_1', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "enh_static_5_EEA3",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'enh_static_5_EEA3_towards_1', params, retries=2, unique_key=simulation_id)
    return {
        'targets': target_combo,
        'takeouts': takeout_combo,
        'gross': gross,
        'net': net,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'avg_trade_duration': avg_trade_duration,
        'win_rate': win_rate,
        # 'statistics': statistics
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


    profits = np.arange(0.25, 5.5, 0.25)
    from itertools import product

    def generate_combinations_takeouts():
        combinations = []
        for combo in product([1, 2, 3, 4, 5, 6,7,8,9, 0], repeat=5):
            if sum(combo) == 10.0:
                 combinations.append(tuple(x * 10 for x in combo))
        return combinations



    takeouts = generate_combinations_takeouts()
    targets = uiui.generate_combinations(profits, 0.24)
    tvd = [5,4] #2 is already added

    param_combinations = [(target_combo, takeout_combo, t) for target_combo in targets for takeout_combo in takeouts for t in tvd]

    print("starting parallel")
    starter = time.time()

    results = Parallel(n_jobs=4)(
        delayed(run_backtest)(df, target_combo, takeout_combo, t)
        for target_combo, takeout_combo, t in tqdm(param_combinations)
    )

    results_df = pd.DataFrame(results)
    top_20_net = results_df.nlargest(20, 'net')
    print("Top 20 Simulations Based on Net Profit:")
    print(top_20_net[['targets', 'takeouts', 'net']])
    top_20_avg_pnl = results_df.nlargest(20, 'avg_profit_per_trade')
    print("Top 20 Simulations Based on Average Profit Per Trade:")
    print(top_20_avg_pnl[['targets', 'takeouts', 'avg_profit_per_trade']])

if __name__ == '__main__':
    main()