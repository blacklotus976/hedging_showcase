from Futures_Statistics.secrets_config import SECRETS
import time
import itertools
import numpy as np

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import bybit_Client_hosted
from Futures_Statistics.Wrappers import memoize
from collections import defaultdict
from multiprocessing import Pool
from Futures_Statistics.Services.EVA01.predictive_approaches.GeometricBrownianMotion import \
    GeometricBrownianMotionCollection_NOTEXECUTABLE as gbm
from Futures_Statistics.Services.EVA01.predictive_approaches.MonteCarlo import MonteCarloCollection_NOTEXECUTABLE as mc

const_targets_for_Testing = [[2,5,7,9,11], [3,6,9,12,15], [2,5,7,10,15]]

@memoize
def evaluate_ENH(targets, price_paths, leverage, format):
    total_score, num_paths = 0, price_paths.shape[1]
    retrace_frequencies = [0] * 5  # To track the frequencies of retraces for each target level
    total_cases = defaultdict(int)  # Dictionary to track the total cases for each target

    for i in range(num_paths):
        temp_score = 0
        number_of_trades = 0

        path = price_paths[:, i]
        open_price = float(path[0])

        price_targets_long = uiui.decomposeTargets(open_price, leverage, targets, format, 'LONG')
        price_targets_short = uiui.decomposeTargets(open_price, leverage, targets, format, 'SHORT')

        left_over = False
        highest_target_hit = -10

        for price in path:
            if not left_over:
                open_price = price
                number_of_trades += 1

            for j in range(len(targets) - 1, -1, -1):
                if price >= price_targets_long[j] or price <= price_targets_short[j]:
                    highest_target_hit = j
                    pos = 'long' if price >= price_targets_long[j] else 'short'
                    break

            if highest_target_hit == -10:
                left_over = True
                continue

            left_over = False

            # Logic for scoring based on retrace to open price
            if highest_target_hit == 0:
                if (pos == 'long' and price < open_price) or (pos == 'short' and price > open_price):
                    temp_score += 10  # Best case: Hit target 1 and retraced to open
                    retrace_frequencies[0] += 1
                    total_cases[0] += 1
                    break
            elif highest_target_hit > 0:
                retraced = False
                for k in range(highest_target_hit - 1, -1, -1):
                    if price <= price_targets_short[k] or price >= price_targets_long[k]:
                        temp_score += 5 * (k + 1)
                        retrace_frequencies[k] += 1
                        total_cases[highest_target_hit] += 1
                        retraced = True
                        break
                if not retraced:
                    temp_score -= 10 * (highest_target_hit + 1)  # Penalty for hitting higher target and not retracing
                    total_cases[highest_target_hit] += 1

        # Penalize for the number of trades
        if number_of_trades > 1:
            temp_score *= 0.98 ** (number_of_trades - 1)

        total_score += temp_score

    average_score = total_score / num_paths if num_paths > 0 else 0
    return average_score, retrace_frequencies, total_cases


@memoize
def evaluate_SIBEN(targets, price_paths, leverage, format):
    total_score, num_paths = 0, price_paths.shape[1]
    for i in range(num_paths):
        temp_score = 0
        number_of_trades = 0

        path = price_paths[:, i]
        open_price = float(path[0])

        price_targets_long = uiui.decomposeTargets(open_price, leverage, targets, format, 'LONG')
        price_targets_short = uiui.decomposeTargets(open_price, leverage, targets, format, 'SHORT')

        left_over = False

        for price in path:
            if left_over == False:
                open_price = price
                number_of_trades += 1

            highest_target_hit = -10

            for j in range(len(targets) - 1, -1, -1):
                if price >= price_targets_long[j] or price <= price_targets_short[j]:
                    highest_target_hit = j
                    pos = 'long' if price >= price_targets_long[j] else 'short'
                    break

            if highest_target_hit == -10:
                left_over = True
                continue

            left_over = False

            # Logic for scoring based on which target was hit
            if highest_target_hit == 4:
                temp_score += 5 * (j + 1)  # Reward for the highest target
                continue

            elif (highest_target_hit == 3) and (
                    (price > price_targets_long[0] and pos == 'long') or (
                    price < price_targets_short[0] and pos == 'short')):
                temp_score += 5 * (j + 1)
                continue

            elif highest_target_hit == 2 and (
                    (price > price_targets_long[0] and pos == 'long') or (
                    price < price_targets_short[0] and pos == 'short')):
                temp_score += 5 * (j + 1)
                continue

            elif highest_target_hit == 1 and (
                    (price > price_targets_long[0] and pos == 'long') or (
                    price < price_targets_short[0] and pos == 'short')):
                temp_score += 5 * (j + 1)
                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and price < open_price) or (pos == 'short' and price > open_price)):
                temp_score += -10 * (j + 1)  # Larger penalty for stop loss
                continue

            else:
                left_over = True
                continue

        # Penalize for the number of trades
        if number_of_trades > 1:
            temp_score *= 0.98 ** (number_of_trades - 1)

        total_score += temp_score

    average_score = total_score / num_paths if num_paths > 0 else 0
    return average_score


@memoize
def generate_combinations_withDistance(minDistance, minProfit, maxLoss):
    numbers = [i for i in range(1, 30)]  # Define range of possible numbers
    valid_combinations = []
    for combo in itertools.combinations(numbers, 5):
        if ((combo[4] - combo[3] >= minDistance) and (combo[3] - combo[2] >= minDistance) and (
                combo[2] - combo[1] >= minDistance)):
            if combo[1] - combo[0] >= minProfit:
                valid_combinations.append(combo)
    return valid_combinations

@memoize
def generate_combinations_ENH(minDistance, minProfit):
    numbers = [i for i in range(1, 50)]  # Define range of possible numbers
    valid_combinations = []
    for combo in itertools.combinations(numbers, 5):
        if ((combo[4] - combo[3] >= minDistance) and (combo[3] - combo[2] >= minDistance) and (combo[2] - combo[1] >= minDistance) and (combo[1] - combo[0] >= minDistance) and (combo[0]>=minProfit)):
                valid_combinations.append(combo)
    return valid_combinations

def process_combination_SIBEN(targets, price_paths, leverage, format):
    score = evaluate_SIBEN(targets, price_paths, leverage, format)
    return (targets, score)
def process_combination_ENH(targets, price_paths, leverage, format):
    # Call the updated evaluate function
    average_score, retrace_frequencies, total_cases = evaluate_ENH(targets, price_paths, leverage, format)
    # Return the targets, average score, retrace frequencies, and total cases
    return (targets, average_score, retrace_frequencies, total_cases)

def find_targets_gbm(api, coin, adjusted_coin, minD, minP, leverage, timeframe, target_calculation='SIBEN', hours=1):
    if target_calculation == 'SIBEN':
        start_time = time.time()
        initial_price = api.get_future_price(coin)
        format = len(str(initial_price)) - 2
        print(f"format is {format} based on price {initial_price}")
        data_for_drift_rate = uiui.fetch_ohlcv(coin, timeframe, 1 * 24)
        drift_rate = uiui.calculate_drift(data_for_drift_rate)
        volatility = uiui.get_volatility(adjusted_coin)

        dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
        T = hours * 1 / 24  # Total time (1 hour) in years
        N = 1000 # Number of paths
        start = time.time()

        price_paths = gbm.simulate_gbm(S0=initial_price, mu=drift_rate, sigma=volatility, dt=dt, T=T, N=N)

        # # Plot GBM paths
        # plt.figure(figsize=(12, 6))
        # plt.plot(price_paths, alpha=0.5)
        # plt.title('Simulated GBM Paths')
        # plt.xlabel('Time Steps')
        # plt.ylabel('Price')
        # plt.show()

        target_combinations = generate_combinations_withDistance(minD, minP, None)
        print(f"{len(target_combinations)} possible combinations and {N} possible price paths...")
        #target_combinations = const_targets_for_Testing
        # Initialize a list to hold (targets, score) tuples
        combination_scores = []

        # with Pool(cpu_count()-2) as pool:
        with Pool(processes=4) as pool:
            combination_scores = pool.starmap(process_combination_SIBEN,
                                              [(target, price_paths, leverage, format) for target in target_combinations])

        # Sort combinations by score in descending order
        combination_scores.sort(key=lambda x: x[1], reverse=True)

        # Print top 50 combinations with their scores
        # print("Top 50 Combinations with their Scores:")
        # for idx, (targets, score) in enumerate(combination_scores[:50]):
        #     print(f"Rank {idx + 1}: Targets {targets} - Score {score}")

        # Extract the best targets
        best_targets, best_score = combination_scores[0] if combination_scores else (None, -float('inf'))
        print(f"process finished after : {time.time() - start_time} seconds")
        return best_targets
    elif target_calculation == 'ENH':
        start_time = time.time()
        initial_price = api.get_future_price(coin)
        format = len(str(initial_price)) - 2
        print(f"format is {format} based on price {initial_price}")
        data_for_drift_rate = uiui.fetch_ohlcv(coin, timeframe, 1 * 24)
        drift_rate = uiui.calculate_drift(data_for_drift_rate)
        volatility = uiui.get_volatility(adjusted_coin)

        dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
        T = hours * 1 / 24  # Total time (1 hour) in years
        N = 1000  # Number of paths
        start = time.time()

        price_paths = gbm.simulate_gbm(S0=initial_price, mu=drift_rate, sigma=volatility, dt=dt, T=T, N=N)

        # Plot GBM paths
        # plt.figure(figsize=(12, 6))
        # plt.plot(price_paths, alpha=0.5)
        # plt.title('Simulated GBM Paths')
        # plt.xlabel('Time Steps')
        # plt.ylabel('Price')
        # plt.show()

        target_combinations = generate_combinations_ENH(minD, minP)
        print(f"{len(target_combinations)} possible combinations and {N} possible price paths...")
        # target_combinations = const_targets_for_Testing
        # Initialize a list to hold (targets, score) tuples
        combination_scores = []

        # with Pool(cpu_count() - 2) as pool:
        with Pool(processes=4) as pool:
            combination_scores = pool.starmap(process_combination_ENH,
                                              [(target, price_paths, leverage, format) for target in
                                               target_combinations])

        # Sort combinations by score in descending order
        combination_scores.sort(key=lambda x: x[1], reverse=True)

        # Print top 50 combinations with their scores (optional)
        # for idx, (targets, score, retrace_frequencies, total_cases) in enumerate(combination_scores[:50]):
        #     print(f"Rank {idx + 1}: Targets {targets} - Score {score} - Retrace Frequencies: {retrace_frequencies}")

        # Extract the best targets and their associated data
        if combination_scores:
            best_targets, best_score, best_retrace_frequencies, best_total_cases = combination_scores[0]
        else:
            best_targets, best_score, best_retrace_frequencies, best_total_cases = None, -float('inf'), None, None

        print(f"Process finished after : {time.time() - start_time} seconds")
        return best_targets, best_score, best_retrace_frequencies, best_total_cases



def find_monte_carlo_targets(api, coin, adjusted_coin, minD, minP, leverage, timeframe, target_calculation='SIBEN', hours=1):
    past_data = uiui.fetch_ohlcv(symbol=adjusted_coin, timeframe='1m', hours=6)
    # Decompose candles to get close prices
    close_prices = [candle[4] for candle in past_data]
    # Calculate historical returns
    returns = np.diff(close_prices) / close_prices[:-1]

    if target_calculation=='SIBEN':
        start_time = time.time()
        initial_price = api.get_future_price(coin)
        format = len(str(initial_price)) - 2
        print(f"format is {format} based on price {initial_price}")

        # Fetch drift and volatility
        data_for_drift_rate = uiui.fetch_ohlcv(coin, timeframe, 1 * 24)
        drift_rate = uiui.calculate_drift(data_for_drift_rate)
        volatility = uiui.get_volatility(adjusted_coin)

        S0 = api.get_future_price(coin)
        dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
        T = hours * 1 / 24  # Total time (in years)
        N = 1000  # Number of simulations

        # Simulate price paths using Monte Carlo
        simulated_paths = mc.monte_carlo_simulation(S0, dt, T, N, returns)

        # Plot GBM paths
        # plt.figure(figsize=(12, 6))
        # plt.plot(simulated_paths, alpha=0.5)
        # plt.title('Simulated Monte Carlo Paths')
        # plt.xlabel('Time Steps')
        # plt.ylabel('Price')
        # plt.show()
        #
        # lower_percentile = 25
        # upper_percentile = 75
        # def calculate_bounds(paths, lower_percentile=5, upper_percentile=95):
        #     lower_bound = np.percentile(paths, lower_percentile, axis=0)
        #     upper_bound = np.percentile(paths, upper_percentile, axis=0)
        #     return lower_bound, upper_bound
        #
        # def plot_with_bounds(paths, lower_bound, upper_bound):
        #     plt.figure(figsize=(12, 6))
        #     plt.plot(paths.T, color='lightblue', alpha=0.2)
        #     plt.plot(lower_bound, color='red', label=f'{lower_percentile}th Percentile (Lower Bound)')
        #     plt.plot(upper_bound, color='green', label=f'{upper_percentile}th Percentile (Upper Bound)')
        #     plt.fill_between(range(paths.shape[1]), lower_bound, upper_bound, color='yellow', alpha=0.3,
        #                      label='Confidence Interval')
        #     plt.title('Monte Carlo Simulated Paths with Upper and Lower Bounds')
        #     plt.xlabel('Time Steps')
        #     plt.ylabel('Price')
        #     plt.legend()
        #     plt.show()
        #
        #
        #
        # lower_bound, upper_bound = calculate_bounds(simulated_paths, lower_percentile, upper_percentile)
        # plot_with_bounds(simulated_paths, lower_bound, upper_bound)

        target_combinations = generate_combinations_withDistance(minD, minP, None)
        print(f"{len(target_combinations)} possible combinations and {N} possible price paths...")

        # Initialize a list to hold (targets, score) tuples
        combination_scores = []

        # with Pool(cpu_count()) as pool:
        with Pool(processes=4) as pool:
            combination_scores = pool.starmap(process_combination_SIBEN,
                                              [(target, simulated_paths, leverage, format) for target in target_combinations])

        # Sort combinations by score in descending order
        combination_scores.sort(key=lambda x: x[1], reverse=True)

        # Extract the best targets
        best_targets, best_score = combination_scores[0] if combination_scores else (None, -float('inf'))
        print(f"process finished after : {time.time() - start_time} seconds")
        return best_targets
    elif target_calculation == 'ENH':
        start_time = time.time()
        initial_price = api.get_future_price(coin)
        format = len(str(initial_price)) - 2
        print(f"format is {format} based on price {initial_price}")

        # Fetch drift and volatility
        data_for_drift_rate = uiui.fetch_ohlcv(coin, timeframe, 1 * 24)
        drift_rate = uiui.calculate_drift(data_for_drift_rate)
        volatility = uiui.get_volatility(adjusted_coin)

        S0 = api.get_future_price(coin)
        dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
        T = hours * 1 / 24  # Total time (in years)
        N = 1000  # Number of simulations

        # Simulate price paths using Monte Carlo
        simulated_paths = mc.monte_carlo_simulation(S0, dt, T, N, returns)

        target_combinations = generate_combinations_ENH(minD, minP)
        print(f"{len(target_combinations)} possible combinations and {N} possible price paths...")

        # Initialize a list to hold (targets, score) tuples
        combination_scores = []

        # with Pool(cpu_count()) as pool:
        with Pool(processes=4) as pool:
            combination_scores = pool.starmap(process_combination_ENH,
                                              [(target, simulated_paths, leverage, format) for target in
                                               target_combinations])

        # Sort combinations by score in descending order
        combination_scores.sort(key=lambda x: x[1], reverse=True)

        # Print top 50 combinations with their scores (optional)
        # for idx, (targets, score, retrace_frequencies, total_cases) in enumerate(combination_scores[:50]):
        #     print(f"Rank {idx + 1}: Targets {targets} - Score {score} - Retrace Frequencies: {retrace_frequencies}")

        # Extract the best targets and their associated data
        if combination_scores:
            best_targets, best_score, best_retrace_frequencies, best_total_cases = combination_scores[0]
        else:
            best_targets, best_score, best_retrace_frequencies, best_total_cases = None, -float('inf'), None, None

        print(f"Process finished after : {time.time() - start_time} seconds")
        return best_targets, best_score, best_retrace_frequencies, best_total_cases



def caller(api, coin, coin1, minD, minP, leverage, timeframe, mode='gbm', target_calculation='SIBEN'):
    if mode == 'gbm':
        if target_calculation == 'SIBEN':
            return find_targets_gbm(api, coin, coin1, minD, minP, leverage, timeframe, target_calculation='SIBEN')
        elif target_calculation == 'ENH':
            return find_targets_gbm(api, coin, coin1, minD, minP, leverage, timeframe, target_calculation='ENH')
        else:
            raise ValueError(f"unsupported target calculation mode, given: {target_calculation} ")
    elif mode == 'monteCarlo':
        if target_calculation == 'SIBEN':
            return find_monte_carlo_targets(api, coin, coin1, minD, minP, leverage, timeframe, target_calculation='SIBEN')
        elif target_calculation == 'ENH':
            return find_monte_carlo_targets(api, coin, coin1, minD, minP, leverage, timeframe, target_calculation='ENH')
        else:
            raise ValueError(f"unsupported target calculation mode, given: {target_calculation} ")


def TEST_FULL_FUNCTIONS():
    bybit_api_spy = bybit_Client_hosted.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"],
                                             api_secret=SECRETS["BYBIT_SPY_API_SECRET"])

    COIN = 'BTCUSDT'
    COIN1 = 'BTC/USDT'

    # optimal_targets_gbm_SIBEN = caller(bybit_api_spy, COIN, COIN1, 3,5,25,'1m', 'gbm', 'SIBEN')
    # print(f"Optimal Targets: {optimal_targets_gbm_SIBEN}")
    # optimal_targets_gbm_ENH,best_score, best_retrace_frequencies, best_total_cases = caller(bybit_api_spy, COIN, COIN1, 3,5,25,'1m', 'gbm', 'ENH')
    # print(f" optimal targets: {optimal_targets_gbm_ENH}, score :{best_score}, freq:{best_retrace_frequencies}, total cases :{best_total_cases}")
    optimal_targets_monteCarlo_SIBEN = caller(bybit_api_spy, COIN, COIN1, 3,5,25,'1m', 'monteCarlo', 'SIBEN')
    print(f"Optimal Targets: {optimal_targets_monteCarlo_SIBEN}")
    # optimal_targets_monteCarlo_ENH, best_score, best_retrace_frequencies, best_total_cases = caller(bybit_api_spy, COIN, COIN1,
    #                                                                                          3, 5, 25, '1m', 'monteCarlo',
    #                                                                                          'ENH')
    # print(
    #     f" optimal targets: {optimal_targets_monteCarlo_ENH}, score :{best_score}, freq:{best_retrace_frequencies}, total cases :{best_total_cases}")



















