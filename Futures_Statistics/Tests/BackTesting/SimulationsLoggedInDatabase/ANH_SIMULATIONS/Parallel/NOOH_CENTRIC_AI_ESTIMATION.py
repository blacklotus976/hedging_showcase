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
ANH = ANH_backTest(fees=0.01)
start_date = '2024-01-01T00:00:00Z'
db_start_date = '2023-01-01 00:00:00'
end_date = '2025-01-30T00:00:00Z'
db_end_date = '2025-01-01 00:00:00'
timeframe = '1m'

EXCHANGE = 'binance'
exchange_class = getattr(ccxt, EXCHANGE)
exchange = exchange_class({
    'enableRateLimit': True,
})
util = utilities(exchange)

takeouts = []
for combo in itertools.product([1, 2, 2.5, 3, 4, 5, 6, 0], repeat=4):
    if sum(combo) == 10.0:
        takeouts.append(tuple(x * 10 for x in combo))

total_price_change_coefficients = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
total_volatility_coefficients = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
total_volume_relative_coefficients = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
total_atr_coefficients = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
total_time_of_day_coefficients = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]


total_iterations = len(takeouts) * len(total_price_change_coefficients) * len(total_volatility_coefficients) * len(total_volume_relative_coefficients) * len(total_atr_coefficients) * len(total_time_of_day_coefficients)

def run_backtest(df, takeout, coefficients, COIN):
    gross, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_AI_ESTIMATION(
                df=df.copy(), takeouts=takeout, leverage=1, print_statements=False, coefficients=coefficients, how_many_targets=4)
    avg_profit_per_trade = gross / cases_counter if cases_counter != 0 else 0
    avg_trade_duration = 0
    net = gross
    win_rate = 0
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Takeouts": takeout,
        "Price_Change_Coefficient": coefficients['price_change'],
        "Volatility_Coefficient": coefficients['volatility'],
        "Volume_Relative_Coefficient": coefficients['volume_relative'],
        "ATR_Coefficient": coefficients['atr'],
        "Time_of_Day_Coefficient": coefficients['time_of_day'],
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
        "How_Many_Targets": 4
    }
    simulation_id = mdfc.insert_results_with_retry('nooh_centric_ai_estimation', gross=gross, net=net, trades=cases_counter,
                                                   avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                   average_duration=avg_trade_duration, retries=2, unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('nooh_centric_ai_estimation', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "nooh_centric_ai_estimation",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'nooh_centric_ai_estimation', params, retries=2, unique_key=simulation_id)
    return {
        'takeouts': takeout,
        'coefficients': coefficients,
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
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, {'price_change': p, 'volatility': v, 'volume_relative': vr, 'atr': a, 'time_of_day': t})
                          for takeout in takeouts
                          for p in total_price_change_coefficients
                          for v in total_volatility_coefficients
                          for vr in total_volume_relative_coefficients
                          for a in total_atr_coefficients
                          for t in total_time_of_day_coefficients]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, coefficients, coin)
        for takeout, coefficients in tqdm(param_combinations)
    )

    print("started second coin")
    coin='BTC/USDT'
    try:
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, {'price_change': p, 'volatility': v, 'volume_relative': vr, 'atr': a, 'time_of_day': t})
                          for takeout in takeouts
                          for p in total_price_change_coefficients
                          for v in total_volatility_coefficients
                          for vr in total_volume_relative_coefficients
                          for a in total_atr_coefficients
                          for t in total_time_of_day_coefficients]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, coefficients, coin)
        for takeout, coefficients in tqdm(param_combinations)
    )

    print("started third coin")
    coin='ETH/USDT'
    try:
        df = mdfc.get_ohlcv_data(coin, db_start_date, db_end_date)
    except Exception as e:
        exit(f"Unable to fetch data, error:\n{e}")
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, {'price_change': p, 'volatility': v, 'volume_relative': vr, 'atr': a, 'time_of_day': t})
                          for takeout in takeouts
                          for p in total_price_change_coefficients
                          for v in total_volatility_coefficients
                          for vr in total_volume_relative_coefficients
                          for a in total_atr_coefficients
                          for t in total_time_of_day_coefficients]
    print("starting parallel")
    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, coefficients, coin)
        for takeout, coefficients in tqdm(param_combinations)
    )

if __name__ == '__main__':
    main()