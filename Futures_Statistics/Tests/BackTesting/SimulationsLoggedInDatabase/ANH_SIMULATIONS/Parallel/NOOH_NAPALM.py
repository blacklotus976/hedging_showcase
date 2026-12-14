import itertools
import ccxt
from joblib import Parallel, delayed
from tqdm import tqdm
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
import uuid

"""GENERAL DECLARATIONS"""
# TODO: SET ACCORDING TO THE COIN YOU WANT TO TEST SOS
ANH = ANH_backTest(fees=0.01)
db_start_date = '2024-01-01 00:00:00'
db_end_date = '2025-01-01 00:00:00'
timeframe = '1m'

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
# exchange = ccxt.mexc()
util = utilities(exchange)

takeouts = []
for combo in itertools.product([0.5, 1, 1.5, 2, 2.5, 3.5, 4.5, 5.5, 6, 0], repeat=4):
    if sum(combo) == 10.0:
        takeouts.append(tuple(x * 10 for x in combo))

look_backs = [60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 11, 60 * 12]
central_Areas = [80, 60, 50, 40, 30, 20]
calms = [90, 80, 70, 60, 50, 45, 40, 35, 30, 25, 20, 15, 10]
total_iterations = len(takeouts) * len(look_backs) * len(central_Areas) * len(calms)

def run_backtest(df, takeout, look_back, central_zone,calm, COIN):
    gross, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_DYNAMIC_CALM_NAPALM(
                prices_df=df.copy(), takeouts=takeout, leverage=1, print_statements=False, look_back=look_back, central_area=central_zone, how_many_targets=4, calmess=calm)
    avg_profit_per_trade = gross / cases_counter if cases_counter != 0 else 0
    avg_trade_duration = 0
    net = gross
    win_rate = 0
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Takeouts": takeout,
        "Look_Back": look_back,
        "Central_Zone": central_zone,
        "Calm": calm,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
        "how many targets": 4
    }
    simulation_id = mdfc.insert_results_with_retry('nooh_napalm', gross=gross, net=net, trades=cases_counter,
                                                   avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                   average_duration=avg_trade_duration, retries=2, unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('nooh_napalm', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "nooh_napalm",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'nooh_napalm', params, retries=2, unique_key=simulation_id)
    return {
        'takeouts': takeout,
        'look_back': look_back,
        'central_zone': central_zone,
        'calm': calm,
        'net': net,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'win_rate': win_rate,
        'statistics': statistics
    }


def main():
    print("started")
    coin='APT/USDT'
    try:
        # df, listed_results = util.fetch_ohlcv(COIN,'1m',start_date,end_date)
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
        # mdfc.insert_ohlcv_data(COIN,df)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, look_back, central_area, calm) for takeout in takeouts for look_back in look_backs for central_area in central_Areas for calm in calms]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, look_back, central_area, calm, coin)
        for takeout, look_back, central_area, calm in tqdm(param_combinations)
    )

    print("started second coin")
    coin='BTC/USDT'
    try:
        # df, listed_results = util.fetch_ohlcv(COIN,'1m',start_date,end_date)
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
        # mdfc.insert_ohlcv_data(COIN,df)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, look_back, central_area, calm) for takeout in takeouts for look_back in look_backs
                          for central_area in central_Areas for calm in calms]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, look_back, central_area, calm,coin)
        for takeout, look_back, central_area, calm in tqdm(param_combinations)
    )

    print("started third coin")
    coin='ETH/USDT'
    try:
        # df, listed_results = util.fetch_ohlcv(COIN,'1m',start_date,end_date)
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
        # mdfc.insert_ohlcv_data(COIN,df)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, look_back, central_area, calm) for takeout in takeouts for look_back in look_backs
                          for central_area in central_Areas for calm in calms]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, look_back, central_area, calm,coin)
        for takeout, look_back, central_area, calm in tqdm(param_combinations)
    )



if __name__ == '__main__':
    main()
