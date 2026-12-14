import itertools
from Futures_Statistics.Services import UiUiTheAnalyser
from Futures_Statistics.Services import itachiTheCombsCalculator as itachi
from joblib import Parallel, delayed
import time




def evaluate_combination_parallel(targets, candles_data,  leverage , timeframe):
    # Replace this with your actual evaluation function (evaluate_strategy2)
    score, avg, freq, total_cases, empty, prices, contra_prices = itachi.evaluate_strategy2(targets, candles_data, leverage, timeframe)
    return (targets, score, avg, freq, total_cases, empty, prices, contra_prices)

# Function to calculate retrace with parallelization
def calc5_retrace2_parallel(symbol, timeframe, leverage, hours_to_check):
    start = time.time()


    # Fetch historical candle data
    candles_data = UiUiTheAnalyser.fetch_ohlcv(symbol, timeframe, hours_to_check)
    print("Using {} candles, check if that corresponds to requested {} hours expressed in timeframe: {}".format(len(candles_data), hours_to_check, timeframe))


    targets_list = itachi.generate_combinations()

    results = Parallel(n_jobs=5)(
        delayed(evaluate_combination_parallel)(targets, candles_data, leverage, timeframe)
        for targets in targets_list
    )
    max_index = results.index(max(results))
    print(targets_list[max_index])