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
COIN = 'APT/USDT'
start_date = '2023-01-01T00:00:00Z'
db_start_date = '2023-01-01 00:00:00'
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


def run_backtest(df, takeout, madness, central_zone):
    gross, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_DYNAMIC(
                prices_df=df.copy(), takeouts=takeout, leverage=1, print_statements=False, madness_threshold=madness, central_area=central_zone)
    avg_profit_per_trade = gross / cases_counter if cases_counter != 0 else 0
    avg_trade_duration = 0
    net = gross
    win_rate = 0
    unique_key = str(uuid.uuid4())
    params = {
        "Coin": COIN,
        "Takeouts": takeout,
        "madness": madness,
        "Central_Zone": central_zone,
        "Start": db_start_date,
        "End": db_end_date,
        "Leverage": 1,
    }
    simulation_id = mdfc.insert_results_with_retry('nooh_centric_dynamic', gross=gross, net=net, trades=cases_counter,
                                                   avg_profit_per_trade=avg_profit_per_trade, win_rate=win_rate,
                                                   average_duration=avg_trade_duration, retries=2, unique_key=unique_key)
    if not simulation_id:
        mdfc.cache_failed_insertion('nooh_centric_dynamic', "parameters", data={
            'simulation_id': simulation_id,
            'type_id': "nooh_centric_dynamic",
            'params': params,
            "uuid": unique_key
        })
    else:
        mdfc.insert_parameters_with_retry(simulation_id, 'nooh_centric_dynamic', params, retries=2, unique_key=simulation_id)
    return {
        'takeouts': takeout,
        'madness': madness,
        'central_zone': central_zone,
        'net': net,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': avg_profit_per_trade,
        'win_rate': win_rate,
        'statistics': statistics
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

    takeouts = []
    for combo in itertools.product([0.5, 1, 1.5, 2, 2.5, 3.5, 4.5, 5.5, 6, 0], repeat=4):
        if sum(combo) == 10.0:
            takeouts.append(tuple(x * 10 for x in combo))
    madnesses = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80]
    central_areas = [80, 75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 35, 20, 15, 10, 5]


    total_iterations = len(takeouts) * len(madnesses)* len(central_areas)

    print(f"total combinations: {total_iterations}")
    param_combinations = [(takeout, madness, central_area) for takeout in takeouts for madness in madnesses for central_area in central_areas]
    print("starting parallel")

    results = Parallel(n_jobs=16)(
        delayed(run_backtest)(df, takeout, madness, central_area)
        for takeout, madness, central_area in tqdm(param_combinations)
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
