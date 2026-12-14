import itertools
from decimal import Decimal
import random
import time
from Futures_Statistics.Clients import binance_Client
from multiprocessing import Pool

from concurrent.futures import ThreadPoolExecutor
import multiprocessing
import concurrent.futures
binapi = binance_Client

def find_combinations(target_sum):
    # Generate all combinations of 4 numbers where their sum equals the target sum
    numbers = range(0, target_sum + 1)
    combinations = itertools.combinations_with_replacement(numbers, 4)

    results = []

    # Check each combination
    for combo in combinations:
        # If the sum of the combination equals the target sum, add it to the results
        if sum(combo) == target_sum:
            results.append(combo)

    return results

def find_combinations7(target_sum):
    # Generate all combinations of 4 numbers where their sum equals the target sum
    numbers = range(0, target_sum + 1)
    combinations = itertools.combinations_with_replacement(numbers, 7)

    results = []

    # Check each combination
    for combo in combinations:
        # If the sum of the combination equals the target sum, add it to the results
        if sum(combo) == target_sum:
            results.append(combo)

    return results


# Calculate the sum of products for a combination
def calculate_sum_products(combination):
    int1, int2, int3, int4 = combination
    return int1 * 5 + int2 * 10 + int3 * 15 + int4 * 20





def randomize_list_with_sum_constant(original_list, factor_range=0.1):
    # Generate random factors for each element
    random_factors = [1 + random.uniform(-factor_range, factor_range) for _ in original_list]

    # Multiply each element by its random factor
    modified_list = [original * factor for original, factor in zip(original_list, random_factors)]

    # Normalize the modified list to have the same sum as the original list
    normalized_list = [value / sum(modified_list) for value in modified_list]

    return normalized_list

def reverse_combs(weights):
    prev_total_profit=-100
    index_combo = [0,0,0,0]
    combinations = find_combinations(100)
    print("BELOW FOLLOWS THE COMBINATION CHANGING LOGS")
    for combo in combinations:
        #print("\nCombination Logs\n============================")
        if combo[0]*combo[1]*combo[2]*combo[3] != 0 and (combo[0]>=5 and combo[1]>=10 and combo[2]>=10 and combo[3]>=20):

            #print("COMBINATION DATA:\n==================================\n ")
            actual_money = [5*combo[0]/100, 5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 5 * (100 - combo[0] - combo[1]) / 100 - 5,
            5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 10 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 10,
            5 * combo[0] / 100 + 10 * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 20 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 20]
            sum_products = calculate_sum_products(combo)
            #print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            # print(
            #     f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")
            #
            #
            # #print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")

            total_profit = actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + \
                           actual_money[3] * weights[3] - 0.6
            string = str(total_profit)
            if string.find('e'):
                index = string.find('e')
                string = string[0:index]
                total_profit = float(string)
            if total_profit > prev_total_profit :
                prev_total_profit = total_profit
                index_combo = combo
            #print(
             #   f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given unsteady frequency.")
    print("best combo found was {} with simulated total profit: {}".format(index_combo,prev_total_profit))
    return index_combo

def reverse_combs7(weights, targets):
    prev_total_profit = -100
    index_combo = [0, 0, 0, 0, 0, 0, 0]
    combinations = find_combinations7(100)
    print(combinations)
    print("BELOW FOLLOWS THE COMBINATION CHANGING LOGS")
    for combo in combinations:
        # print("\nCombination Logs\n============================")
        if combo[0] * combo[1] * combo[2] * combo[3] * combo[4] * combo[5] * combo[6] != 0 and (
                combo[0] >= 5 and combo[1] >= 5 and combo[2] >= 5 and combo[3] >= 5 and combo[4]>=5 and combo[5]>=5 and combo[6]>=5):

            # print("COMBINATION DATA:\n==================================\n ")
            actual_money = [
                targets[0] * combo[0] / 100,
                targets[0]*combo[0]/100 + targets[1]*combo[1]/100 - targets[0],
                targets[0] * combo[0] / 100 + targets[1] * combo[1] / 100 + targets[2]*combo[2]/100 - targets[1],
                targets[0] * combo[0] / 100 + targets[1] * combo[1] / 100 + targets[2] * combo[2] / 100 + targets[3]*combo[3]/100 - targets[2],
                targets[0] * combo[0] / 100 + targets[1] * combo[1] / 100 + targets[2] * combo[2] / 100 + targets[3] * combo[3] / 100 +targets[4]*combo[4]/100 - targets[3],
                targets[0] * combo[0] / 100 + targets[1] * combo[1] / 100 + targets[2] * combo[2] / 100 + targets[3] * combo[3] / 100 + targets[4] * combo[4] / 100 + targets[5]*combo[5]/100 - targets[4],
                targets[0] * combo[0] / 100 + targets[1] * combo[1] / 100 + targets[2] * combo[2] / 100 + targets[3] * combo[3] / 100 + targets[4] * combo[4] / 100 + targets[5] * combo[5] / 100 +targets[6]*combo[6]/100 - targets[6],
            ]
            #actualmoney_n = previous targetn-1 * combon-1 /100 -
            # sum_products = calculate_sum_products(combo)
            # print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            # print(
            #     f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")
            #
            #
            # #print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")

            total_profit = actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + actual_money[3] * weights[3] + actual_money[4]*weights[4] + actual_money[5]*weights[5] + actual_money[6]*weights[6]- 0.4
            string = str(total_profit)
            if string.find('e'):
                index = string.find('e')
                string = string[0:index]
                total_profit = float(string)
            if total_profit > prev_total_profit:
                prev_total_profit = total_profit
                index_combo = combo
            print(f"Combo {combo}gives profit {total_profit}")
            # print(
            #   f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given unsteady frequency.")
    print("best combo found was {} with simulated total profit: {}".format(index_combo, prev_total_profit))
    return index_combo


def reverse_combs_experimental(weights,targets):
    prev_total_profit=-100
    index_combo = [0,0,0,0]
    combinations = find_combinations(100)
    #print("BELOW FOLLOWS THE COMBINATION CHANGING LOGS")
    for combo in combinations:
        #print("\nCombination Logs\n============================")
        if combo[0]*combo[1]*combo[2]*combo[3] != 0 and (combo[0]>=10 and combo[1]>=10 and combo[2]>=10 and combo[3]>=10):

            #print("COMBINATION DATA:\n==================================\n ")
            actual_money = [targets[0]*combo[0]/100, targets[0]*combo[0]/100 + targets[1] * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + targets[0] * (100 - combo[0] - combo[1]) / 100 - targets[0],
            targets[0]*combo[0]/100 + targets[1] * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + targets[2] * combo[2] / (100 - combo[0] - combo[1]) + targets[1] * (100 - combo[0] - combo[1] - combo[2]) / 100 - targets[1],
            targets[0] * combo[0] / 100 + targets[1] * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + targets[2] * combo[2] / (100 - combo[0] - combo[1]) + targets[3] * (100 - combo[0] - combo[1] - combo[2]) / 100 - targets[3]]
            sum_products = calculate_sum_products(combo)
            #print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            # print(
            #     f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")
            #
            #
            # #print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")

            total_profit = actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + \
                           actual_money[3] * weights[3] - 0.6
            string = str(total_profit)
            if string.find('e'):
                index = string.find('e')
                string = string[0:index]
                total_profit = float(string)
            if total_profit > prev_total_profit :
                prev_total_profit = total_profit
                index_combo = combo
            #print(
             #   f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given unsteady frequency.")
    #print("best combo found was {} with simulated total profit: {}".format(index_combo,prev_total_profit))
    return index_combo

def reverse_combs_logs(weights):
    prev_total_profit=-100
    index_combo = [0,0,0,0]
    combinations = find_combinations(100)
    counter = 0
    print("BELOW FOLLOWS THE COMBINATION CHANGING LOGS")
    print(len(combinations))
    for combo in combinations:

        if combo[0]*combo[1]*combo[2]*combo[3] != 0 and (combo[0]>=10 and combo[1]>=10 and combo[2]>=10 and combo[3]>=10):
            print("\nCombination Logs\n============================")
            print("reviosu best was {} with profit of {}".format(index_combo, prev_total_profit))

            print("COMBINATION DATA:\n==================================\n ")
            actual_money = [5*combo[0]/100, 5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 5 * (100 - combo[0] - combo[1]) / 100 - 5,
            5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 10 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 10,
            5 * combo[0] / 100 + 10 * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 20 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 20]
            sum_products = calculate_sum_products(combo)
            print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            print(
                 f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")


            print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")

            total_profit = actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + \
                           actual_money[3] * weights[3] - 0.6
            string = str(total_profit)
            if string.find('e'):
                index = string.find('e')
                string = string[0:index]
                total_profit = float(string)

            if  total_profit - prev_total_profit > 0:
                print("better found")
                prev_total_profit = total_profit
                index_combo = combo
            print(f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given this {weights} frequency.")

    print("best combo found was {} with simulated total profit: {}".format(index_combo, prev_total_profit))
    return index_combo


def steady_frequency_combinations(weights = [0.3, 0.2, 0.3, 0.2]):
    # Target sum
    target_sum = 100



    # Find combinations
    combinations = find_combinations(target_sum)
    #TODO s0s check returning/retracing always one lower

    # Print combinations and their sum of products
    combos_result = list()
    if len(combinations) == 0:
        print("error")
    print(f"frequencies: retrace to open: {weights[0]}, retrace to 1st tp: {weights[1]}, retrace to 2nd tp: {weights[2]}, worst case: {weights[3]}")
    for combo in combinations:
        if combo[0]*combo[1]*combo[2]*combo[3] != 0:
            print("COMBINATION DATA:\n==================================\n ")
            actual_money = [5*combo[0]/100, 5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 5 * (100 - combo[0] - combo[1]) / 100 - 5,
            5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 10 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 10,
            5 * combo[0] / 100 + 10 * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 20 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 20]
            sum_products = calculate_sum_products(combo)

            total_trades = 100
            total_profit = (actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + actual_money[3] * weights[3]) * 100 - 0.6*100
            print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            print(
                f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")



            print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")
            print(f" Here FREQUENCY OF CASE USED IS {weights[0]} // {weights[1]} // {weights[2]} // {weights[3]}")
            print(f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given steady frequency.")
            combos_result.append(sum_products)

def random_frequency_combinations(total_trades = 100):
    # Target sum
    target_sum = 100




    # Find combinations
    combinations = find_combinations(target_sum)
    #TODO s0s check returning/retracing always one lower

    # Print combinations and their sum of products
    combos_result = list()
    if len(combinations) == 0:
        print("error")

    for combo in combinations:
        if combo[0]*combo[1]*combo[2]*combo[3] != 0:

            print("COMBINATION DATA:\n==================================\n ")
            actual_money = [5*combo[0]/100, 5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 5 * (100 - combo[0] - combo[1]) / 100 - 5,
            5*combo[0]/100 + 10 * combo[1] / (100-combo[0]) * (100-combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 10 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 10,
            5 * combo[0] / 100 + 10 * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 20 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 20,
                            5 * combo[0] / 100 + 10 * combo[1] / (100 - combo[0]) * (100 - combo[0]) / 100 + 15 * combo[2] / (100 - combo[0] - combo[1]) + 20 * (100 - combo[0] - combo[1] - combo[2]) / 100 - 20]
            sum_products = calculate_sum_products(combo)
            print(f"Combination: {combo}, Sum of Products: {sum_products} ")
            print(
                f" this combination gives {actual_money[0]} if it returns to open, {actual_money[1]} if it retraces to tp1, {actual_money[2]} if it retraces to tp2, {actual_money[3]} in edge case")


            print(f"Combination removes {combo[0]} after tp1, {combo[1]} after tp2 {combo[2]} after tp3 and {combo[3]} in extreme case")
            w_combinations = find_combinations(10)

            for w_combo in w_combinations:
                print("using weight combination : {}".format(w_combo))
                weights = list()
                for mombo in w_combo:
                    weights.append(mombo)
                print(
                    f"frequencies: retrace to open: {weights[0]}, retrace to 1st tp: {weights[1]}, retrace to 2nd tp: {weights[2]}, worst case: {weights[3]}")
                total_profit = actual_money[0] * weights[0] + actual_money[1] * weights[1] + actual_money[2] * weights[2] + actual_money[3] * weights[3] - 0.6

                print(f"So in a total of 100 trades, we would have a total profit of ${total_profit}, given unsteady frequency.")
                combos_result.append(sum_products)


def calculate_target_and_takeouts_comb(prices, weights, lev):
    targets = [
        # first all with target 1 = 5
        [5, 10, 15, 20],
        [5, 15, 25, 35],
        [5, 12.5, 17.5, 25, 32.5],
        # first all with target 1 = 7.5
        [7.5, 15, 20, 25],
        [7.5, 12.5, 17.5, 25],
        [7.5, 17.5, 25, 35],
        [7.5, 15, 22.5, 30],
        [10,15,25,30],
        [10, 20, 30, 40],
        [10,15,20,25],
        [7.5, 20, 30, 40],
        [7.5, 20, 30, 50]

    ]


    start_time = time.time()
    initializers = list()
    for a in weights: initializers.append(a*10)
    print("using initializers: {}".format(initializers))
    prev_profit = -100
    index_takeout_combo = None
    index_target_combo = None
    print("using weights: {} and initializers :{}".format(weights, initializers))
    for target in targets :
        #print("follow logs for target combo = {}".format(target))
        for takeout_combo in itertools.combinations(range(1, 101), 4):  # takeouts
            if sum(takeout_combo) != 100:  # Check if the sum of takeouts is 100
                continue
            if not (takeout_combo[0] * takeout_combo[1] * takeout_combo[2] * takeout_combo[3] != 0 and (
                    takeout_combo[0] >= 10 and takeout_combo[1] >= 10 and takeout_combo[2] >= 10 and takeout_combo[
                3] >= 15)):
                continue
            profit = ENH__EEA_Backtesting__theoretical(prices, lev, list(takeout_combo), weights, initializers, target, lev*0.01)
            #print("combination of targets = {} and takeouts = {} gives : {}".format(target,takeout_combo, profit))
            if profit > prev_profit:
                prev_profit = profit
                index_takeout_combo = takeout_combo
                index_target_combo = target


    end_time = time.time()
    print(f"BEST COMBINATION COMBINATIONS FOUND WAS THE PAIR : TARGET={index_target_combo}, TAKEOUTS={index_takeout_combo}")
    elapsed_time = end_time - start_time
    print(f"Elapsed time: {elapsed_time} seconds")
    return index_takeout_combo,index_target_combo




def calculate_profit(args):
    prices, lev, takeout_combo, weights, initializers, target = args
    return ENH__EEA_Backtesting__theoretical(prices, lev, list(takeout_combo), weights, initializers, target,
                                             lev * 0.01)

def calculate_optimal_target_and_takeout_comb_parallel(prices, weights, lev):
    targets = [
        [5, 10, 15, 20],
        [5, 15, 25, 35],
        [5, 12.5, 17.5, 25, 32.5],
        [7.5, 15, 20, 25],
        [7.5, 12.5, 17.5, 25],
        [7.5, 17.5, 25, 35],
        [7.5, 15, 22.5, 30],
        [10, 15, 25, 30],
        [10, 20, 30, 40],
        [10, 15, 20, 25],
        [7.5, 20, 30, 40],
        [7.5, 20, 30, 50]
    ]
    initializers = [a * 10 for a in weights]
    best_profit = -100
    best_takeout_combo = None
    best_target_combo = None
    start_time = time.time()

    args = [(prices, lev, takeout_combo, weights, initializers, target) for target in targets for takeout_combo in
            itertools.combinations(range(1, 101), 4) if
            sum(takeout_combo) == 100 and all(t >= 10 for t in takeout_combo)]
    max_workers = int(0.8 * multiprocessing.cpu_count())
    with concurrent.futures.ThreadPoolExecutor(0.75*max_workers) as executor:
        print("Parallel execution started.")
        profits = list(executor.map(calculate_profit, args))

    max_profit_index = profits.index(max(profits))
    best_takeout_combo = args[max_profit_index][2]
    best_target_combo = args[max_profit_index][5]
    end_time = time.time()
    elapsed_time = end_time - start_time
    print(
        f"BEST COMBINATION COMBINATIONS FOUND WAS THE PAIR : TARGET={best_target_combo}, TAKEOUTS={best_takeout_combo}")
    print(f"Elapsed time: {elapsed_time} seconds")
    return best_takeout_combo, best_target_combo
# def calculate_profit(args):


def calculate_optimal_target_and_takeout_comb_parallel_static(prices, weights, lev):
    targets = [
        [5, 10, 15, 20],
        [5, 15, 25, 35],
        [5, 12.5, 17.5, 25, 32.5],
        [7.5, 15, 20, 25],
        [7.5, 12.5, 17.5, 25],
        [7.5, 17.5, 25, 35],
        [7.5, 15, 22.5, 30],
        [10, 15, 25, 30],
        [10, 20, 30, 40],
        [10, 15, 20, 25],
        [7.5, 20, 30, 40],
        [7.5, 20, 30, 50]
    ]
    takeouts = [(10, 11, 12, 67), (10, 11, 13, 66), (10, 11, 14, 65), (10, 11, 15, 64), (10, 11, 16, 63), (10, 11, 17, 62), (10, 11, 18, 61), (10, 11, 19, 60), (10, 11, 20, 59), (10, 11, 21, 58), (10, 11, 22, 57), (10, 11, 23, 56), (10, 11, 24, 55), (10, 11, 25, 54), (10, 11, 26, 53), (10, 11, 27, 52), (10, 11, 28, 51), (10, 11, 29, 50), (10, 11, 30, 49), (10, 11, 31, 48), (10, 11, 32, 47), (10, 11, 33, 46), (10, 11, 34, 45), (10, 11, 35, 44), (10, 11, 36, 43), (10, 11, 37, 42), (10, 11, 38, 41), (10, 11, 39, 40), (10, 12, 13, 65), (10, 12, 14, 64), (10, 12, 15, 63), (10, 12, 16, 62), (10, 12, 17, 61), (10, 12, 18, 60), (10, 12, 19, 59), (10, 12, 20, 58), (10, 12, 21, 57), (10, 12, 22, 56), (10, 12, 23, 55), (10, 12, 24, 54), (10, 12, 25, 53), (10, 12, 26, 52), (10, 12, 27, 51), (10, 12, 28, 50), (10, 12, 29, 49), (10, 12, 30, 48), (10, 12, 31, 47), (10, 12, 32, 46), (10, 12, 33, 45), (10, 12, 34, 44), (10, 12, 35, 43), (10, 12, 36, 42), (10, 12, 37, 41), (10, 12, 38, 40), (10, 13, 14, 63), (10, 13, 15, 62), (10, 13, 16, 61), (10, 13, 17, 60), (10, 13, 18, 59), (10, 13, 19, 58), (10, 13, 20, 57), (10, 13, 21, 56), (10, 13, 22, 55), (10, 13, 23, 54), (10, 13, 24, 53), (10, 13, 25, 52), (10, 13, 26, 51), (10, 13, 27, 50), (10, 13, 28, 49), (10, 13, 29, 48), (10, 13, 30, 47), (10, 13, 31, 46), (10, 13, 32, 45), (10, 13, 33, 44), (10, 13, 34, 43), (10, 13, 35, 42), (10, 13, 36, 41), (10, 13, 37, 40), (10, 13, 38, 39), (10, 14, 15, 61), (10, 14, 16, 60), (10, 14, 17, 59), (10, 14, 18, 58), (10, 14, 19, 57), (10, 14, 20, 56), (10, 14, 21, 55), (10, 14, 22, 54), (10, 14, 23, 53), (10, 14, 24, 52), (10, 14, 25, 51), (10, 14, 26, 50), (10, 14, 27, 49), (10, 14, 28, 48), (10, 14, 29, 47), (10, 14, 30, 46), (10, 14, 31, 45), (10, 14, 32, 44), (10, 14, 33, 43), (10, 14, 34, 42), (10, 14, 35, 41), (10, 14, 36, 40), (10, 14, 37, 39), (10, 15, 16, 59), (10, 15, 17, 58), (10, 15, 18, 57), (10, 15, 19, 56), (10, 15, 20, 55), (10, 15, 21, 54), (10, 15, 22, 53), (10, 15, 23, 52), (10, 15, 24, 51), (10, 15, 25, 50), (10, 15, 26, 49), (10, 15, 27, 48), (10, 15, 28, 47), (10, 15, 29, 46), (10, 15, 30, 45), (10, 15, 31, 44), (10, 15, 32, 43), (10, 15, 33, 42), (10, 15, 34, 41), (10, 15, 35, 40), (10, 15, 36, 39), (10, 15, 37, 38), (10, 16, 17, 57), (10, 16, 18, 56), (10, 16, 19, 55), (10, 16, 20, 54), (10, 16, 21, 53), (10, 16, 22, 52), (10, 16, 23, 51), (10, 16, 24, 50), (10, 16, 25, 49), (10, 16, 26, 48), (10, 16, 27, 47), (10, 16, 28, 46), (10, 16, 29, 45), (10, 16, 30, 44), (10, 16, 31, 43), (10, 16, 32, 42), (10, 16, 33, 41), (10, 16, 34, 40), (10, 16, 35, 39), (10, 16, 36, 38), (10, 17, 18, 55), (10, 17, 19, 54), (10, 17, 20, 53), (10, 17, 21, 52), (10, 17, 22, 51), (10, 17, 23, 50), (10, 17, 24, 49), (10, 17, 25, 48), (10, 17, 26, 47), (10, 17, 27, 46), (10, 17, 28, 45), (10, 17, 29, 44), (10, 17, 30, 43), (10, 17, 31, 42), (10, 17, 32, 41), (10, 17, 33, 40), (10, 17, 34, 39), (10, 17, 35, 38), (10, 17, 36, 37), (10, 18, 19, 53), (10, 18, 20, 52), (10, 18, 21, 51), (10, 18, 22, 50), (10, 18, 23, 49), (10, 18, 24, 48), (10, 18, 25, 47), (10, 18, 26, 46), (10, 18, 27, 45), (10, 18, 28, 44), (10, 18, 29, 43), (10, 18, 30, 42), (10, 18, 31, 41), (10, 18, 32, 40), (10, 18, 33, 39), (10, 18, 34, 38), (10, 18, 35, 37), (10, 19, 20, 51), (10, 19, 21, 50), (10, 19, 22, 49), (10, 19, 23, 48), (10, 19, 24, 47), (10, 19, 25, 46), (10, 19, 26, 45), (10, 19, 27, 44), (10, 19, 28, 43), (10, 19, 29, 42), (10, 19, 30, 41), (10, 19, 31, 40), (10, 19, 32, 39), (10, 19, 33, 38), (10, 19, 34, 37), (10, 19, 35, 36), (10, 20, 21, 49), (10, 20, 22, 48), (10, 20, 23, 47), (10, 20, 24, 46), (10, 20, 25, 45), (10, 20, 26, 44), (10, 20, 27, 43), (10, 20, 28, 42), (10, 20, 29, 41), (10, 20, 30, 40), (10, 20, 31, 39), (10, 20, 32, 38), (10, 20, 33, 37), (10, 20, 34, 36), (10, 21, 22, 47), (10, 21, 23, 46), (10, 21, 24, 45), (10, 21, 25, 44), (10, 21, 26, 43), (10, 21, 27, 42), (10, 21, 28, 41), (10, 21, 29, 40), (10, 21, 30, 39), (10, 21, 31, 38), (10, 21, 32, 37), (10, 21, 33, 36), (10, 21, 34, 35), (10, 22, 23, 45), (10, 22, 24, 44), (10, 22, 25, 43), (10, 22, 26, 42), (10, 22, 27, 41), (10, 22, 28, 40), (10, 22, 29, 39), (10, 22, 30, 38), (10, 22, 31, 37), (10, 22, 32, 36), (10, 22, 33, 35), (10, 23, 24, 43), (10, 23, 25, 42), (10, 23, 26, 41), (10, 23, 27, 40), (10, 23, 28, 39), (10, 23, 29, 38), (10, 23, 30, 37), (10, 23, 31, 36), (10, 23, 32, 35), (10, 23, 33, 34), (10, 24, 25, 41), (10, 24, 26, 40), (10, 24, 27, 39), (10, 24, 28, 38), (10, 24, 29, 37), (10, 24, 30, 36), (10, 24, 31, 35), (10, 24, 32, 34), (10, 25, 26, 39), (10, 25, 27, 38), (10, 25, 28, 37), (10, 25, 29, 36), (10, 25, 30, 35), (10, 25, 31, 34), (10, 25, 32, 33), (10, 26, 27, 37), (10, 26, 28, 36), (10, 26, 29, 35), (10, 26, 30, 34), (10, 26, 31, 33), (10, 27, 28, 35), (10, 27, 29, 34), (10, 27, 30, 33), (10, 27, 31, 32), (10, 28, 29, 33), (10, 28, 30, 32), (10, 29, 30, 31), (11, 12, 13, 64), (11, 12, 14, 63), (11, 12, 15, 62), (11, 12, 16, 61), (11, 12, 17, 60), (11, 12, 18, 59), (11, 12, 19, 58), (11, 12, 20, 57), (11, 12, 21, 56), (11, 12, 22, 55), (11, 12, 23, 54), (11, 12, 24, 53), (11, 12, 25, 52), (11, 12, 26, 51), (11, 12, 27, 50), (11, 12, 28, 49), (11, 12, 29, 48), (11, 12, 30, 47), (11, 12, 31, 46), (11, 12, 32, 45), (11, 12, 33, 44), (11, 12, 34, 43), (11, 12, 35, 42), (11, 12, 36, 41), (11, 12, 37, 40), (11, 12, 38, 39), (11, 13, 14, 62), (11, 13, 15, 61), (11, 13, 16, 60), (11, 13, 17, 59), (11, 13, 18, 58), (11, 13, 19, 57), (11, 13, 20, 56), (11, 13, 21, 55), (11, 13, 22, 54), (11, 13, 23, 53), (11, 13, 24, 52), (11, 13, 25, 51), (11, 13, 26, 50), (11, 13, 27, 49), (11, 13, 28, 48), (11, 13, 29, 47), (11, 13, 30, 46), (11, 13, 31, 45), (11, 13, 32, 44), (11, 13, 33, 43), (11, 13, 34, 42), (11, 13, 35, 41), (11, 13, 36, 40), (11, 13, 37, 39), (11, 14, 15, 60), (11, 14, 16, 59), (11, 14, 17, 58), (11, 14, 18, 57), (11, 14, 19, 56), (11, 14, 20, 55), (11, 14, 21, 54), (11, 14, 22, 53), (11, 14, 23, 52), (11, 14, 24, 51), (11, 14, 25, 50), (11, 14, 26, 49), (11, 14, 27, 48), (11, 14, 28, 47), (11, 14, 29, 46), (11, 14, 30, 45), (11, 14, 31, 44), (11, 14, 32, 43), (11, 14, 33, 42), (11, 14, 34, 41), (11, 14, 35, 40), (11, 14, 36, 39), (11, 14, 37, 38), (11, 15, 16, 58), (11, 15, 17, 57), (11, 15, 18, 56), (11, 15, 19, 55), (11, 15, 20, 54), (11, 15, 21, 53), (11, 15, 22, 52), (11, 15, 23, 51), (11, 15, 24, 50), (11, 15, 25, 49), (11, 15, 26, 48), (11, 15, 27, 47), (11, 15, 28, 46), (11, 15, 29, 45), (11, 15, 30, 44), (11, 15, 31, 43), (11, 15, 32, 42), (11, 15, 33, 41), (11, 15, 34, 40), (11, 15, 35, 39), (11, 15, 36, 38), (11, 16, 17, 56), (11, 16, 18, 55), (11, 16, 19, 54), (11, 16, 20, 53), (11, 16, 21, 52), (11, 16, 22, 51), (11, 16, 23, 50), (11, 16, 24, 49), (11, 16, 25, 48), (11, 16, 26, 47), (11, 16, 27, 46), (11, 16, 28, 45), (11, 16, 29, 44), (11, 16, 30, 43), (11, 16, 31, 42), (11, 16, 32, 41), (11, 16, 33, 40), (11, 16, 34, 39), (11, 16, 35, 38), (11, 16, 36, 37), (11, 17, 18, 54), (11, 17, 19, 53), (11, 17, 20, 52), (11, 17, 21, 51), (11, 17, 22, 50), (11, 17, 23, 49), (11, 17, 24, 48), (11, 17, 25, 47), (11, 17, 26, 46), (11, 17, 27, 45), (11, 17, 28, 44), (11, 17, 29, 43), (11, 17, 30, 42), (11, 17, 31, 41), (11, 17, 32, 40), (11, 17, 33, 39), (11, 17, 34, 38), (11, 17, 35, 37), (11, 18, 19, 52), (11, 18, 20, 51), (11, 18, 21, 50), (11, 18, 22, 49), (11, 18, 23, 48), (11, 18, 24, 47), (11, 18, 25, 46), (11, 18, 26, 45), (11, 18, 27, 44), (11, 18, 28, 43), (11, 18, 29, 42), (11, 18, 30, 41), (11, 18, 31, 40), (11, 18, 32, 39), (11, 18, 33, 38), (11, 18, 34, 37), (11, 18, 35, 36), (11, 19, 20, 50), (11, 19, 21, 49), (11, 19, 22, 48), (11, 19, 23, 47), (11, 19, 24, 46), (11, 19, 25, 45), (11, 19, 26, 44), (11, 19, 27, 43), (11, 19, 28, 42), (11, 19, 29, 41), (11, 19, 30, 40), (11, 19, 31, 39), (11, 19, 32, 38), (11, 19, 33, 37), (11, 19, 34, 36), (11, 20, 21, 48), (11, 20, 22, 47), (11, 20, 23, 46), (11, 20, 24, 45), (11, 20, 25, 44), (11, 20, 26, 43), (11, 20, 27, 42), (11, 20, 28, 41), (11, 20, 29, 40), (11, 20, 30, 39), (11, 20, 31, 38), (11, 20, 32, 37), (11, 20, 33, 36), (11, 20, 34, 35), (11, 21, 22, 46), (11, 21, 23, 45), (11, 21, 24, 44), (11, 21, 25, 43), (11, 21, 26, 42), (11, 21, 27, 41), (11, 21, 28, 40), (11, 21, 29, 39), (11, 21, 30, 38), (11, 21, 31, 37), (11, 21, 32, 36), (11, 21, 33, 35), (11, 22, 23, 44), (11, 22, 24, 43), (11, 22, 25, 42), (11, 22, 26, 41), (11, 22, 27, 40), (11, 22, 28, 39), (11, 22, 29, 38), (11, 22, 30, 37), (11, 22, 31, 36), (11, 22, 32, 35), (11, 22, 33, 34), (11, 23, 24, 42), (11, 23, 25, 41), (11, 23, 26, 40), (11, 23, 27, 39), (11, 23, 28, 38), (11, 23, 29, 37), (11, 23, 30, 36), (11, 23, 31, 35), (11, 23, 32, 34), (11, 24, 25, 40), (11, 24, 26, 39), (11, 24, 27, 38), (11, 24, 28, 37), (11, 24, 29, 36), (11, 24, 30, 35), (11, 24, 31, 34), (11, 24, 32, 33), (11, 25, 26, 38), (11, 25, 27, 37), (11, 25, 28, 36), (11, 25, 29, 35), (11, 25, 30, 34), (11, 25, 31, 33), (11, 26, 27, 36), (11, 26, 28, 35), (11, 26, 29, 34), (11, 26, 30, 33), (11, 26, 31, 32), (11, 27, 28, 34), (11, 27, 29, 33), (11, 27, 30, 32), (11, 28, 29, 32), (11, 28, 30, 31), (12, 13, 14, 61), (12, 13, 15, 60), (12, 13, 16, 59), (12, 13, 17, 58), (12, 13, 18, 57), (12, 13, 19, 56), (12, 13, 20, 55), (12, 13, 21, 54), (12, 13, 22, 53), (12, 13, 23, 52), (12, 13, 24, 51), (12, 13, 25, 50), (12, 13, 26, 49), (12, 13, 27, 48), (12, 13, 28, 47), (12, 13, 29, 46), (12, 13, 30, 45), (12, 13, 31, 44), (12, 13, 32, 43), (12, 13, 33, 42), (12, 13, 34, 41), (12, 13, 35, 40), (12, 13, 36, 39), (12, 13, 37, 38), (12, 14, 15, 59), (12, 14, 16, 58), (12, 14, 17, 57), (12, 14, 18, 56), (12, 14, 19, 55), (12, 14, 20, 54), (12, 14, 21, 53), (12, 14, 22, 52), (12, 14, 23, 51), (12, 14, 24, 50), (12, 14, 25, 49), (12, 14, 26, 48), (12, 14, 27, 47), (12, 14, 28, 46), (12, 14, 29, 45), (12, 14, 30, 44), (12, 14, 31, 43), (12, 14, 32, 42), (12, 14, 33, 41), (12, 14, 34, 40), (12, 14, 35, 39), (12, 14, 36, 38), (12, 15, 16, 57), (12, 15, 17, 56), (12, 15, 18, 55), (12, 15, 19, 54), (12, 15, 20, 53), (12, 15, 21, 52), (12, 15, 22, 51), (12, 15, 23, 50), (12, 15, 24, 49), (12, 15, 25, 48), (12, 15, 26, 47), (12, 15, 27, 46), (12, 15, 28, 45), (12, 15, 29, 44), (12, 15, 30, 43), (12, 15, 31, 42), (12, 15, 32, 41), (12, 15, 33, 40), (12, 15, 34, 39), (12, 15, 35, 38), (12, 15, 36, 37), (12, 16, 17, 55), (12, 16, 18, 54), (12, 16, 19, 53), (12, 16, 20, 52), (12, 16, 21, 51), (12, 16, 22, 50), (12, 16, 23, 49), (12, 16, 24, 48), (12, 16, 25, 47), (12, 16, 26, 46), (12, 16, 27, 45), (12, 16, 28, 44), (12, 16, 29, 43), (12, 16, 30, 42), (12, 16, 31, 41), (12, 16, 32, 40), (12, 16, 33, 39), (12, 16, 34, 38), (12, 16, 35, 37), (12, 17, 18, 53), (12, 17, 19, 52), (12, 17, 20, 51), (12, 17, 21, 50), (12, 17, 22, 49), (12, 17, 23, 48), (12, 17, 24, 47), (12, 17, 25, 46), (12, 17, 26, 45), (12, 17, 27, 44), (12, 17, 28, 43), (12, 17, 29, 42), (12, 17, 30, 41), (12, 17, 31, 40), (12, 17, 32, 39), (12, 17, 33, 38), (12, 17, 34, 37), (12, 17, 35, 36), (12, 18, 19, 51), (12, 18, 20, 50), (12, 18, 21, 49), (12, 18, 22, 48), (12, 18, 23, 47), (12, 18, 24, 46), (12, 18, 25, 45), (12, 18, 26, 44), (12, 18, 27, 43), (12, 18, 28, 42), (12, 18, 29, 41), (12, 18, 30, 40), (12, 18, 31, 39), (12, 18, 32, 38), (12, 18, 33, 37), (12, 18, 34, 36), (12, 19, 20, 49), (12, 19, 21, 48), (12, 19, 22, 47), (12, 19, 23, 46), (12, 19, 24, 45), (12, 19, 25, 44), (12, 19, 26, 43), (12, 19, 27, 42), (12, 19, 28, 41), (12, 19, 29, 40), (12, 19, 30, 39), (12, 19, 31, 38), (12, 19, 32, 37), (12, 19, 33, 36), (12, 19, 34, 35), (12, 20, 21, 47), (12, 20, 22, 46), (12, 20, 23, 45), (12, 20, 24, 44), (12, 20, 25, 43), (12, 20, 26, 42), (12, 20, 27, 41), (12, 20, 28, 40), (12, 20, 29, 39), (12, 20, 30, 38), (12, 20, 31, 37), (12, 20, 32, 36), (12, 20, 33, 35), (12, 21, 22, 45), (12, 21, 23, 44), (12, 21, 24, 43), (12, 21, 25, 42), (12, 21, 26, 41), (12, 21, 27, 40), (12, 21, 28, 39), (12, 21, 29, 38), (12, 21, 30, 37), (12, 21, 31, 36), (12, 21, 32, 35), (12, 21, 33, 34), (12, 22, 23, 43), (12, 22, 24, 42), (12, 22, 25, 41), (12, 22, 26, 40), (12, 22, 27, 39), (12, 22, 28, 38), (12, 22, 29, 37), (12, 22, 30, 36), (12, 22, 31, 35), (12, 22, 32, 34), (12, 23, 24, 41), (12, 23, 25, 40), (12, 23, 26, 39), (12, 23, 27, 38), (12, 23, 28, 37), (12, 23, 29, 36), (12, 23, 30, 35), (12, 23, 31, 34), (12, 23, 32, 33), (12, 24, 25, 39), (12, 24, 26, 38), (12, 24, 27, 37), (12, 24, 28, 36), (12, 24, 29, 35), (12, 24, 30, 34), (12, 24, 31, 33), (12, 25, 26, 37), (12, 25, 27, 36), (12, 25, 28, 35), (12, 25, 29, 34), (12, 25, 30, 33), (12, 25, 31, 32), (12, 26, 27, 35), (12, 26, 28, 34), (12, 26, 29, 33), (12, 26, 30, 32), (12, 27, 28, 33), (12, 27, 29, 32), (12, 27, 30, 31), (12, 28, 29, 31), (13, 14, 15, 58), (13, 14, 16, 57), (13, 14, 17, 56), (13, 14, 18, 55), (13, 14, 19, 54), (13, 14, 20, 53), (13, 14, 21, 52), (13, 14, 22, 51), (13, 14, 23, 50), (13, 14, 24, 49), (13, 14, 25, 48), (13, 14, 26, 47), (13, 14, 27, 46), (13, 14, 28, 45), (13, 14, 29, 44), (13, 14, 30, 43), (13, 14, 31, 42), (13, 14, 32, 41), (13, 14, 33, 40), (13, 14, 34, 39), (13, 14, 35, 38), (13, 14, 36, 37), (13, 15, 16, 56), (13, 15, 17, 55), (13, 15, 18, 54), (13, 15, 19, 53), (13, 15, 20, 52), (13, 15, 21, 51), (13, 15, 22, 50), (13, 15, 23, 49), (13, 15, 24, 48), (13, 15, 25, 47), (13, 15, 26, 46), (13, 15, 27, 45), (13, 15, 28, 44), (13, 15, 29, 43), (13, 15, 30, 42), (13, 15, 31, 41), (13, 15, 32, 40), (13, 15, 33, 39), (13, 15, 34, 38), (13, 15, 35, 37), (13, 16, 17, 54), (13, 16, 18, 53), (13, 16, 19, 52), (13, 16, 20, 51), (13, 16, 21, 50), (13, 16, 22, 49), (13, 16, 23, 48), (13, 16, 24, 47), (13, 16, 25, 46), (13, 16, 26, 45), (13, 16, 27, 44), (13, 16, 28, 43), (13, 16, 29, 42), (13, 16, 30, 41), (13, 16, 31, 40), (13, 16, 32, 39), (13, 16, 33, 38), (13, 16, 34, 37), (13, 16, 35, 36), (13, 17, 18, 52), (13, 17, 19, 51), (13, 17, 20, 50), (13, 17, 21, 49), (13, 17, 22, 48), (13, 17, 23, 47), (13, 17, 24, 46), (13, 17, 25, 45), (13, 17, 26, 44), (13, 17, 27, 43), (13, 17, 28, 42), (13, 17, 29, 41), (13, 17, 30, 40), (13, 17, 31, 39), (13, 17, 32, 38), (13, 17, 33, 37), (13, 17, 34, 36), (13, 18, 19, 50), (13, 18, 20, 49), (13, 18, 21, 48), (13, 18, 22, 47), (13, 18, 23, 46), (13, 18, 24, 45), (13, 18, 25, 44), (13, 18, 26, 43), (13, 18, 27, 42), (13, 18, 28, 41), (13, 18, 29, 40), (13, 18, 30, 39), (13, 18, 31, 38), (13, 18, 32, 37), (13, 18, 33, 36), (13, 18, 34, 35), (13, 19, 20, 48), (13, 19, 21, 47), (13, 19, 22, 46), (13, 19, 23, 45), (13, 19, 24, 44), (13, 19, 25, 43), (13, 19, 26, 42), (13, 19, 27, 41), (13, 19, 28, 40), (13, 19, 29, 39), (13, 19, 30, 38), (13, 19, 31, 37), (13, 19, 32, 36), (13, 19, 33, 35), (13, 20, 21, 46), (13, 20, 22, 45), (13, 20, 23, 44), (13, 20, 24, 43), (13, 20, 25, 42), (13, 20, 26, 41), (13, 20, 27, 40), (13, 20, 28, 39), (13, 20, 29, 38), (13, 20, 30, 37), (13, 20, 31, 36), (13, 20, 32, 35), (13, 20, 33, 34), (13, 21, 22, 44), (13, 21, 23, 43), (13, 21, 24, 42), (13, 21, 25, 41), (13, 21, 26, 40), (13, 21, 27, 39), (13, 21, 28, 38), (13, 21, 29, 37), (13, 21, 30, 36), (13, 21, 31, 35), (13, 21, 32, 34), (13, 22, 23, 42), (13, 22, 24, 41), (13, 22, 25, 40), (13, 22, 26, 39), (13, 22, 27, 38), (13, 22, 28, 37), (13, 22, 29, 36), (13, 22, 30, 35), (13, 22, 31, 34), (13, 22, 32, 33), (13, 23, 24, 40), (13, 23, 25, 39), (13, 23, 26, 38), (13, 23, 27, 37), (13, 23, 28, 36), (13, 23, 29, 35), (13, 23, 30, 34), (13, 23, 31, 33), (13, 24, 25, 38), (13, 24, 26, 37), (13, 24, 27, 36), (13, 24, 28, 35), (13, 24, 29, 34), (13, 24, 30, 33), (13, 24, 31, 32), (13, 25, 26, 36), (13, 25, 27, 35), (13, 25, 28, 34), (13, 25, 29, 33), (13, 25, 30, 32), (13, 26, 27, 34), (13, 26, 28, 33), (13, 26, 29, 32), (13, 26, 30, 31), (13, 27, 28, 32), (13, 27, 29, 31), (13, 28, 29, 30), (14, 15, 16, 55), (14, 15, 17, 54), (14, 15, 18, 53), (14, 15, 19, 52), (14, 15, 20, 51), (14, 15, 21, 50), (14, 15, 22, 49), (14, 15, 23, 48), (14, 15, 24, 47), (14, 15, 25, 46), (14, 15, 26, 45), (14, 15, 27, 44), (14, 15, 28, 43), (14, 15, 29, 42), (14, 15, 30, 41), (14, 15, 31, 40), (14, 15, 32, 39), (14, 15, 33, 38), (14, 15, 34, 37), (14, 15, 35, 36), (14, 16, 17, 53), (14, 16, 18, 52), (14, 16, 19, 51), (14, 16, 20, 50), (14, 16, 21, 49), (14, 16, 22, 48), (14, 16, 23, 47), (14, 16, 24, 46), (14, 16, 25, 45), (14, 16, 26, 44), (14, 16, 27, 43), (14, 16, 28, 42), (14, 16, 29, 41), (14, 16, 30, 40), (14, 16, 31, 39), (14, 16, 32, 38), (14, 16, 33, 37), (14, 16, 34, 36), (14, 17, 18, 51), (14, 17, 19, 50), (14, 17, 20, 49), (14, 17, 21, 48), (14, 17, 22, 47), (14, 17, 23, 46), (14, 17, 24, 45), (14, 17, 25, 44), (14, 17, 26, 43), (14, 17, 27, 42), (14, 17, 28, 41), (14, 17, 29, 40), (14, 17, 30, 39), (14, 17, 31, 38), (14, 17, 32, 37), (14, 17, 33, 36), (14, 17, 34, 35), (14, 18, 19, 49), (14, 18, 20, 48), (14, 18, 21, 47), (14, 18, 22, 46), (14, 18, 23, 45), (14, 18, 24, 44), (14, 18, 25, 43), (14, 18, 26, 42), (14, 18, 27, 41), (14, 18, 28, 40), (14, 18, 29, 39), (14, 18, 30, 38), (14, 18, 31, 37), (14, 18, 32, 36), (14, 18, 33, 35), (14, 19, 20, 47), (14, 19, 21, 46), (14, 19, 22, 45), (14, 19, 23, 44), (14, 19, 24, 43), (14, 19, 25, 42), (14, 19, 26, 41), (14, 19, 27, 40), (14, 19, 28, 39), (14, 19, 29, 38), (14, 19, 30, 37), (14, 19, 31, 36), (14, 19, 32, 35), (14, 19, 33, 34), (14, 20, 21, 45), (14, 20, 22, 44), (14, 20, 23, 43), (14, 20, 24, 42), (14, 20, 25, 41), (14, 20, 26, 40), (14, 20, 27, 39), (14, 20, 28, 38), (14, 20, 29, 37), (14, 20, 30, 36), (14, 20, 31, 35), (14, 20, 32, 34), (14, 21, 22, 43), (14, 21, 23, 42), (14, 21, 24, 41), (14, 21, 25, 40), (14, 21, 26, 39), (14, 21, 27, 38), (14, 21, 28, 37), (14, 21, 29, 36), (14, 21, 30, 35), (14, 21, 31, 34), (14, 21, 32, 33), (14, 22, 23, 41), (14, 22, 24, 40), (14, 22, 25, 39), (14, 22, 26, 38), (14, 22, 27, 37), (14, 22, 28, 36), (14, 22, 29, 35), (14, 22, 30, 34), (14, 22, 31, 33), (14, 23, 24, 39), (14, 23, 25, 38), (14, 23, 26, 37), (14, 23, 27, 36), (14, 23, 28, 35), (14, 23, 29, 34), (14, 23, 30, 33), (14, 23, 31, 32), (14, 24, 25, 37), (14, 24, 26, 36), (14, 24, 27, 35), (14, 24, 28, 34), (14, 24, 29, 33), (14, 24, 30, 32), (14, 25, 26, 35), (14, 25, 27, 34), (14, 25, 28, 33), (14, 25, 29, 32), (14, 25, 30, 31), (14, 26, 27, 33), (14, 26, 28, 32), (14, 26, 29, 31), (14, 27, 28, 31), (14, 27, 29, 30), (15, 16, 17, 52), (15, 16, 18, 51), (15, 16, 19, 50), (15, 16, 20, 49), (15, 16, 21, 48), (15, 16, 22, 47), (15, 16, 23, 46), (15, 16, 24, 45), (15, 16, 25, 44), (15, 16, 26, 43), (15, 16, 27, 42), (15, 16, 28, 41), (15, 16, 29, 40), (15, 16, 30, 39), (15, 16, 31, 38), (15, 16, 32, 37), (15, 16, 33, 36), (15, 16, 34, 35), (15, 17, 18, 50), (15, 17, 19, 49), (15, 17, 20, 48), (15, 17, 21, 47), (15, 17, 22, 46), (15, 17, 23, 45), (15, 17, 24, 44), (15, 17, 25, 43), (15, 17, 26, 42), (15, 17, 27, 41), (15, 17, 28, 40), (15, 17, 29, 39), (15, 17, 30, 38), (15, 17, 31, 37), (15, 17, 32, 36), (15, 17, 33, 35), (15, 18, 19, 48), (15, 18, 20, 47), (15, 18, 21, 46), (15, 18, 22, 45), (15, 18, 23, 44), (15, 18, 24, 43), (15, 18, 25, 42), (15, 18, 26, 41), (15, 18, 27, 40), (15, 18, 28, 39), (15, 18, 29, 38), (15, 18, 30, 37), (15, 18, 31, 36), (15, 18, 32, 35), (15, 18, 33, 34), (15, 19, 20, 46), (15, 19, 21, 45), (15, 19, 22, 44), (15, 19, 23, 43), (15, 19, 24, 42), (15, 19, 25, 41), (15, 19, 26, 40), (15, 19, 27, 39), (15, 19, 28, 38), (15, 19, 29, 37), (15, 19, 30, 36), (15, 19, 31, 35), (15, 19, 32, 34), (15, 20, 21, 44), (15, 20, 22, 43), (15, 20, 23, 42), (15, 20, 24, 41), (15, 20, 25, 40), (15, 20, 26, 39), (15, 20, 27, 38), (15, 20, 28, 37), (15, 20, 29, 36), (15, 20, 30, 35), (15, 20, 31, 34), (15, 20, 32, 33), (15, 21, 22, 42), (15, 21, 23, 41), (15, 21, 24, 40), (15, 21, 25, 39), (15, 21, 26, 38), (15, 21, 27, 37), (15, 21, 28, 36), (15, 21, 29, 35), (15, 21, 30, 34), (15, 21, 31, 33), (15, 22, 23, 40), (15, 22, 24, 39), (15, 22, 25, 38), (15, 22, 26, 37), (15, 22, 27, 36), (15, 22, 28, 35), (15, 22, 29, 34), (15, 22, 30, 33), (15, 22, 31, 32), (15, 23, 24, 38), (15, 23, 25, 37), (15, 23, 26, 36), (15, 23, 27, 35), (15, 23, 28, 34), (15, 23, 29, 33), (15, 23, 30, 32), (15, 24, 25, 36), (15, 24, 26, 35), (15, 24, 27, 34), (15, 24, 28, 33), (15, 24, 29, 32), (15, 24, 30, 31), (15, 25, 26, 34), (15, 25, 27, 33), (15, 25, 28, 32), (15, 25, 29, 31), (15, 26, 27, 32), (15, 26, 28, 31), (15, 26, 29, 30), (15, 27, 28, 30), (16, 17, 18, 49), (16, 17, 19, 48), (16, 17, 20, 47), (16, 17, 21, 46), (16, 17, 22, 45), (16, 17, 23, 44), (16, 17, 24, 43), (16, 17, 25, 42), (16, 17, 26, 41), (16, 17, 27, 40), (16, 17, 28, 39), (16, 17, 29, 38), (16, 17, 30, 37), (16, 17, 31, 36), (16, 17, 32, 35), (16, 17, 33, 34), (16, 18, 19, 47), (16, 18, 20, 46), (16, 18, 21, 45), (16, 18, 22, 44), (16, 18, 23, 43), (16, 18, 24, 42), (16, 18, 25, 41), (16, 18, 26, 40), (16, 18, 27, 39), (16, 18, 28, 38), (16, 18, 29, 37), (16, 18, 30, 36), (16, 18, 31, 35), (16, 18, 32, 34), (16, 19, 20, 45), (16, 19, 21, 44), (16, 19, 22, 43), (16, 19, 23, 42), (16, 19, 24, 41), (16, 19, 25, 40), (16, 19, 26, 39), (16, 19, 27, 38), (16, 19, 28, 37), (16, 19, 29, 36), (16, 19, 30, 35), (16, 19, 31, 34), (16, 19, 32, 33), (16, 20, 21, 43), (16, 20, 22, 42), (16, 20, 23, 41), (16, 20, 24, 40), (16, 20, 25, 39), (16, 20, 26, 38), (16, 20, 27, 37), (16, 20, 28, 36), (16, 20, 29, 35), (16, 20, 30, 34), (16, 20, 31, 33), (16, 21, 22, 41), (16, 21, 23, 40), (16, 21, 24, 39), (16, 21, 25, 38), (16, 21, 26, 37), (16, 21, 27, 36), (16, 21, 28, 35), (16, 21, 29, 34), (16, 21, 30, 33), (16, 21, 31, 32), (16, 22, 23, 39), (16, 22, 24, 38), (16, 22, 25, 37), (16, 22, 26, 36), (16, 22, 27, 35), (16, 22, 28, 34), (16, 22, 29, 33), (16, 22, 30, 32), (16, 23, 24, 37), (16, 23, 25, 36), (16, 23, 26, 35), (16, 23, 27, 34), (16, 23, 28, 33), (16, 23, 29, 32), (16, 23, 30, 31), (16, 24, 25, 35), (16, 24, 26, 34), (16, 24, 27, 33), (16, 24, 28, 32), (16, 24, 29, 31), (16, 25, 26, 33), (16, 25, 27, 32), (16, 25, 28, 31), (16, 25, 29, 30), (16, 26, 27, 31), (16, 26, 28, 30), (16, 27, 28, 29), (17, 18, 19, 46), (17, 18, 20, 45), (17, 18, 21, 44), (17, 18, 22, 43), (17, 18, 23, 42), (17, 18, 24, 41), (17, 18, 25, 40), (17, 18, 26, 39), (17, 18, 27, 38), (17, 18, 28, 37), (17, 18, 29, 36), (17, 18, 30, 35), (17, 18, 31, 34), (17, 18, 32, 33), (17, 19, 20, 44), (17, 19, 21, 43), (17, 19, 22, 42), (17, 19, 23, 41), (17, 19, 24, 40), (17, 19, 25, 39), (17, 19, 26, 38), (17, 19, 27, 37), (17, 19, 28, 36), (17, 19, 29, 35), (17, 19, 30, 34), (17, 19, 31, 33), (17, 20, 21, 42), (17, 20, 22, 41), (17, 20, 23, 40), (17, 20, 24, 39), (17, 20, 25, 38), (17, 20, 26, 37), (17, 20, 27, 36), (17, 20, 28, 35), (17, 20, 29, 34), (17, 20, 30, 33), (17, 20, 31, 32), (17, 21, 22, 40), (17, 21, 23, 39), (17, 21, 24, 38), (17, 21, 25, 37), (17, 21, 26, 36), (17, 21, 27, 35), (17, 21, 28, 34), (17, 21, 29, 33), (17, 21, 30, 32), (17, 22, 23, 38), (17, 22, 24, 37), (17, 22, 25, 36), (17, 22, 26, 35), (17, 22, 27, 34), (17, 22, 28, 33), (17, 22, 29, 32), (17, 22, 30, 31), (17, 23, 24, 36), (17, 23, 25, 35), (17, 23, 26, 34), (17, 23, 27, 33), (17, 23, 28, 32), (17, 23, 29, 31), (17, 24, 25, 34), (17, 24, 26, 33), (17, 24, 27, 32), (17, 24, 28, 31), (17, 24, 29, 30), (17, 25, 26, 32), (17, 25, 27, 31), (17, 25, 28, 30), (17, 26, 27, 30), (17, 26, 28, 29), (18, 19, 20, 43), (18, 19, 21, 42), (18, 19, 22, 41), (18, 19, 23, 40), (18, 19, 24, 39), (18, 19, 25, 38), (18, 19, 26, 37), (18, 19, 27, 36), (18, 19, 28, 35), (18, 19, 29, 34), (18, 19, 30, 33), (18, 19, 31, 32), (18, 20, 21, 41), (18, 20, 22, 40), (18, 20, 23, 39), (18, 20, 24, 38), (18, 20, 25, 37), (18, 20, 26, 36), (18, 20, 27, 35), (18, 20, 28, 34), (18, 20, 29, 33), (18, 20, 30, 32), (18, 21, 22, 39), (18, 21, 23, 38), (18, 21, 24, 37), (18, 21, 25, 36), (18, 21, 26, 35), (18, 21, 27, 34), (18, 21, 28, 33), (18, 21, 29, 32), (18, 21, 30, 31), (18, 22, 23, 37), (18, 22, 24, 36), (18, 22, 25, 35), (18, 22, 26, 34), (18, 22, 27, 33), (18, 22, 28, 32), (18, 22, 29, 31), (18, 23, 24, 35), (18, 23, 25, 34), (18, 23, 26, 33), (18, 23, 27, 32), (18, 23, 28, 31), (18, 23, 29, 30), (18, 24, 25, 33), (18, 24, 26, 32), (18, 24, 27, 31), (18, 24, 28, 30), (18, 25, 26, 31), (18, 25, 27, 30), (18, 25, 28, 29), (18, 26, 27, 29), (19, 20, 21, 40), (19, 20, 22, 39), (19, 20, 23, 38), (19, 20, 24, 37), (19, 20, 25, 36), (19, 20, 26, 35), (19, 20, 27, 34), (19, 20, 28, 33), (19, 20, 29, 32), (19, 20, 30, 31), (19, 21, 22, 38), (19, 21, 23, 37), (19, 21, 24, 36), (19, 21, 25, 35), (19, 21, 26, 34), (19, 21, 27, 33), (19, 21, 28, 32), (19, 21, 29, 31), (19, 22, 23, 36), (19, 22, 24, 35), (19, 22, 25, 34), (19, 22, 26, 33), (19, 22, 27, 32), (19, 22, 28, 31), (19, 22, 29, 30), (19, 23, 24, 34), (19, 23, 25, 33), (19, 23, 26, 32), (19, 23, 27, 31), (19, 23, 28, 30), (19, 24, 25, 32), (19, 24, 26, 31), (19, 24, 27, 30), (19, 24, 28, 29), (19, 25, 26, 30), (19, 25, 27, 29), (19, 26, 27, 28), (20, 21, 22, 37), (20, 21, 23, 36), (20, 21, 24, 35), (20, 21, 25, 34), (20, 21, 26, 33), (20, 21, 27, 32), (20, 21, 28, 31), (20, 21, 29, 30), (20, 22, 23, 35), (20, 22, 24, 34), (20, 22, 25, 33), (20, 22, 26, 32), (20, 22, 27, 31), (20, 22, 28, 30), (20, 23, 24, 33), (20, 23, 25, 32), (20, 23, 26, 31), (20, 23, 27, 30), (20, 23, 28, 29), (20, 24, 25, 31), (20, 24, 26, 30), (20, 24, 27, 29), (20, 25, 26, 29), (20, 25, 27, 28), (21, 22, 23, 34), (21, 22, 24, 33), (21, 22, 25, 32), (21, 22, 26, 31), (21, 22, 27, 30), (21, 22, 28, 29), (21, 23, 24, 32), (21, 23, 25, 31), (21, 23, 26, 30), (21, 23, 27, 29), (21, 24, 25, 30), (21, 24, 26, 29), (21, 24, 27, 28), (21, 25, 26, 28), (22, 23, 24, 31), (22, 23, 25, 30), (22, 23, 26, 29), (22, 23, 27, 28), (22, 24, 25, 29), (22, 24, 26, 28), (22, 25, 26, 27), (23, 24, 25, 28), (23, 24, 26, 27)]

    initializers = [a * 10 for a in weights]
    best_profit = -100
    best_takeout_combo = None
    best_target_combo = None
    start_time = time.time()

    args = [(prices, lev, takeout_combo, weights, initializers, target) for target in targets for takeout_combo in takeouts]
    max_workers = int(0.8 * multiprocessing.cpu_count())
    with concurrent.futures.ThreadPoolExecutor(0.75*max_workers) as executor:
        print("Parallel execution started.")
        profits = list(executor.map(calculate_profit, args))

    max_profit_index = profits.index(max(profits))
    best_takeout_combo = args[max_profit_index][2]
    best_target_combo = args[max_profit_index][5]
    end_time = time.time()
    elapsed_time = end_time - start_time
    print(
        f"BEST COMBINATION COMBINATIONS FOUND WAS THE PAIR : TARGET={best_target_combo}, TAKEOUTS={best_takeout_combo}")
    print(f"Elapsed time: {elapsed_time} seconds")
    return best_takeout_combo, best_target_combo
# def calculate_profit(args):


def calculate_target_and_takeouts_comb_no_logs(prices, weights, lev):
    targets = [
        # first all with target 1 = 5
        [5, 10, 15, 20],
        [5, 15, 25, 35],
        [5, 12.5, 17.5, 25, 32.5],
        # first all with target 1 = 7.5
        [7.5, 15, 20, 25],
        [7.5, 12.5, 17.5, 25],
        [7.5, 17.5, 25, 35],
        [7.5, 15, 22.5, 30],
        [10,15,25,30],
        [10, 20, 30, 40],
        [10,15,20,25],
        [7.5, 20, 30, 40],
        [7.5, 20, 30, 50]

    ]
    initializers = list()
    for a in weights: initializers.append(a*10)
    #print("using initializers: {}".format(initializers))
    prev_profit = -100
    index_takeout_combo = None
    index_target_combo = None
    #print("using weights: {} and initializers :{}".format(weights, initializers))
    for target in targets :
        #print("follow logs for target combo = {}".format(target))
        for takeout_combo in itertools.combinations(range(1, 101), 4):  # takeouts
            if sum(takeout_combo) != 100:  # Check if the sum of takeouts is 100
                continue
            if not (takeout_combo[0] * takeout_combo[1] * takeout_combo[2] * takeout_combo[3] != 0 and (
                    takeout_combo[0] >= 10 and takeout_combo[1] >= 10 and takeout_combo[2] >= 10 and takeout_combo[
                3] >= 10)):
                continue
            profit = ENH__EEA_Backtesting__theoretical(prices, lev, list(takeout_combo), weights, initializers, target, lev*0.01)
            #print("combination of targets = {} and takeouts = {} gives : {}".format(target,takeout_combo, profit))
            if profit > prev_profit:
                prev_profit = profit
                index_takeout_combo = takeout_combo
                index_target_combo = target

   # print(f"BEST COMBINATION COMBINATIONS FOUND WAS THE PAIR : TARGET={index_target_combo}, TAKEOUTS={index_takeout_combo}")
    return list(index_takeout_combo), list(index_target_combo)



def calculate_combs(symbol, weights, duration_hours = 2):
    start_time = time.time()
    prices = list()
    duration_seconds = duration_hours * 60 * 60

    while time.time() - start_time < duration_seconds:
        prices.append(float(binapi.get_future_price(symbol)))


    print("using {} prices".format(len(prices)))


    # Initialize variables to store the best combinations
    best_leverage = 0
    best_takeout_combo = None
    best_target_combo = None
    prev_profit = -100  # Set an initial value for comparison

    # Generate all possible combinations for leverage, takeouts, and targets
    for leverage in range(5, 41, 5):
        print("follow logs for leverage = {}".format(leverage))
        for takeout_combo in itertools.combinations(range(1, 101), 4):  # takeouts
            if sum(takeout_combo) != 100:  # Check if the sum of takeouts is 100
                continue
            if not (takeout_combo[0] * takeout_combo[1] * takeout_combo[2] * takeout_combo[3] != 0 and (
                    takeout_combo[0] >= 10 and takeout_combo[1] >= 10 and takeout_combo[2] >= 10 and takeout_combo[3] >= 10)):
                continue

            print("\tfollow logs for takeouts = {}".format(takeout_combo))

            for target_combo in itertools.product(range(5, 10), range(10, 18), range(15, 25), range(20, 41)):  # targets
                print("\t\tfollow logs for targets = {}".format(target_combo))
                profit = ENH__EEA_Backtesting__theoretical(prices= prices, leverage =leverage, takeouts=list(takeout_combo), starting_weights=weights, initializers=[25, 25, 25, 25],targets= list(target_combo), fees=leverage*0.01)  # Calculate profit using your function
                print(f"\t\t\tCategory gives {profit}")
                # Check if the profit is better than the previous best profit
                if profit > prev_profit:
                    print("\t\t\t\t best changed")
                    prev_profit = profit
                    best_leverage = leverage
                    best_takeout_combo = takeout_combo
                    best_target_combo = target_combo

    # Print the best combination found
    print("BEST COMBINATION FOUND WAS:\nlev: {} -- takeouts: {} -- targets: {}".format(best_leverage, best_takeout_combo, best_target_combo))
    return None


def ENH__EEA_Backtesting__theoretical(prices, leverage, takeouts, starting_weights,
                                                                 initializers, targets, fees):
        if takeouts[0] + takeouts[1] + takeouts[2] + takeouts[3] != 100:
            print("error in takeouts")
            exit()
        if abs(initializers[0] + initializers[1] + initializers[2] + initializers[3] -100) >=1:
            print("error in initializers")
            exit()
        # TODO : basic Initial ENH EEA, no extra attributes
        opened_hedge = False
        oh_opened_hedge = False
        oh_total_profit = 0
        trading_amount = 100
        oh_counter = 0
        ltp1 = False
        ltp2 = False
        ltp3 = False
        ltp4 = False
        stp1 = False
        stp2 = False
        stp3 = False
        stp4 = False

        extreme_cases_counter = initializers[3]

        returns_to_open_counter = initializers[0]
        returns_to_1_counter = initializers[1]
        returns_to_2_counter = initializers[2]

        cases_counter = 100

        total_total_profit = 0
        profits = 0

        start_time = time.time()



        list_for_lev_testing = list()

        # Run the loop
        try:
            for price in prices:

                if opened_hedge == False:
                    if cases_counter >= 10:
                        if cases_counter % 3 == 0 and cases_counter != 0:
                            starting_weights[0] = returns_to_open_counter / cases_counter * 10
                            starting_weights[1] = returns_to_1_counter / cases_counter * 10
                            starting_weights[2] = returns_to_2_counter / cases_counter * 10
                            starting_weights[3] = extreme_cases_counter / cases_counter * 10

                            max = - 100
                            index = leverage
                            #print("\ntakeouts changing logs:\n")
                            takeouts = reverse_combs_experimental(starting_weights, targets)


                    cases_counter += 1
                    open_price = float(price)
                    ltp1 = False
                    ltp2 = False
                    ltp3 = False
                    ltp4 = False
                    stp1 = False
                    stp2 = False
                    stp3 = False
                    stp4 = False
                    long_amount = trading_amount
                    short_amount = trading_amount
                    opened_hedge = True
                    hedge_profit = 0

                else:
                    # get live price
                    current_price = float(price)
                    list_for_lev_testing.append(current_price)
                    # calculate leveraged pnl
                    pnl = (current_price - open_price) / open_price * 100 * leverage
                    # optional : show pnl, for tests
                    # print("pnl is : {}".format(pnl))

                    if pnl > 0:

                        if stp1 == True:  # if returning from aan already winning short position, close
                            short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                            long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                            profits = profits + short_realizing + long_realizing  # log them
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            returns_to_open_counter += 1

                            opened_hedge = False  # we are about to close this trade
                            continue

                        if pnl <= targets[0]:#if pnl <= 7.5:
                            if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                                returns_to_1_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                oh_opened_hedge = True
                                continue

                        if pnl > targets[0] and pnl < targets[1]:#if pnl > 7.5 and pnl < 15:  # register first target and check if second was achieved (eea close)
                            if ltp3 == True:  # and pnl<=7.5:  # eea close

                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                                returns_to_2_counter += 1

                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                oh_opened_hedge = True
                                continue

                            if ltp1 == False:
                                ltp1 = True  # target hit
                                long_realizing = (pnl / 100) * long_amount * takeouts[
                                    0] / long_amount  # removing 30 from 100
                                long_amount = long_amount - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing
                                continue

                        if pnl > targets[1] and pnl < targets[2]:#if pnl > 15 and pnl < 20:

                            if ltp2 == False:  # we hit second long tp
                                if ltp1 == False:
                                    ltp1 = True
                                    ltp2 = True
                                    long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0]) / long_amount
                                    long_amount = long_amount - takeouts[1] - takeouts[
                                        0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing
                                    continue

                                else:
                                    ltp2 = True  # target hit
                                    long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                                    long_amount = long_amount - takeouts[
                                        1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing
                                    continue

                        if pnl > targets[2] and pnl < targets[3]:
                            if ltp3 == False:  # we hit third long tp
                                if ltp2 == False:
                                    if ltp1 == False:
                                        ltp3 = True  # target hit
                                        ltp2 = True
                                        ltp1 = True
                                        long_realizing = (pnl / 100) * long_amount * (
                                                    takeouts[2] + takeouts[1] + takeouts[0]) / long_amount
                                        long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[
                                            0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + long_realizing
                                        hedge_profit = hedge_profit + long_realizing

                                        continue
                                    else:
                                        ltp2 = True
                                        ltp3 = True
                                        long_realizing = (pnl / 100) * long_amount * (
                                                takeouts[2] + takeouts[1]) / long_amount
                                        long_amount = long_amount - takeouts[2] - takeouts[1]
                                        profits = profits + long_realizing
                                        hedge_profit = hedge_profit + long_realizing

                                        continue

                                else:

                                    ltp3 = True  # target hit
                                    long_realizing = (pnl / 100) * long_amount * takeouts[2] / long_amount
                                    long_amount = long_amount - takeouts[
                                        2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing

                                    continue

                        if pnl >= targets[3]:  # worst case, f it we roll failled miserably

                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            hedge_profit = hedge_profit + long_realizing + short_realizing
                            profits = profits + long_realizing + short_realizing

                            extreme_cases_counter += 1
                            opened_hedge = False
                            oh_opened_hedge = True
                            continue

                    if pnl < 0:

                        if ltp1 == True:  # position has wins from long and eea closes us
                            short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                            long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                            profits = profits + short_realizing + long_realizing  # log them
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them


                            returns_to_open_counter += 1

                            opened_hedge = False  # we are about to close this trade
                            continue

                        if pnl >= -targets[0]:
                            if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = - (pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing

                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                                returns_to_1_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                oh_opened_hedge = True
                                continue

                        if pnl < -targets[0] and pnl > -targets[1]:

                            if stp3 == True:  # and pnl>=-7.5:  # eea close
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing

                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them


                                returns_to_2_counter += 1

                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                oh_opened_hedge = True
                                continue

                            if stp1 == False:
                                stp1 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                                short_amount = short_amount - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue

                        if pnl < -targets[1] and pnl > -targets[2]:
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    short_realizing = -(pnl / 100) * short_amount * (
                                                takeouts[1] + takeouts[0]) / short_amount

                                    short_amount = short_amount - takeouts[1] - takeouts[
                                        0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                                else:
                                    stp2 = True
                                    short_realizing = -(pnl / 100) * short_amount * takeouts[1] / short_amount


                                    short_amount = short_amount - takeouts[
                                        1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                        if pnl < -targets[2] and pnl > -targets[3]:
                            if stp3 == False:  # we hit third long tp
                                if stp2 == False:
                                    if stp1 == False:
                                        stp1 = True
                                        stp2 = True
                                        stp3 = True  # target hit
                                        short_realizing = - (pnl / 100) * short_amount * (
                                                    takeouts[2] + takeouts[1] + takeouts[0]) / short_amount
                                        short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[
                                            0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + short_realizing
                                        hedge_profit = hedge_profit + short_realizing
                                        continue
                                    else:
                                        stp2 = True
                                        stp3 = True  # target hit
                                        short_realizing = - (pnl / 100) * short_amount * (
                                                takeouts[2] + takeouts[1]) / short_amount
                                        short_amount = short_amount - takeouts[2] - takeouts[
                                            1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + short_realizing
                                        hedge_profit = hedge_profit + short_realizing
                                        continue
                                else:

                                    stp3 = True  # target hit

                                    short_realizing = - (pnl / 100) * short_amount * takeouts[2] / short_amount

                                    short_amount = short_amount - takeouts[
                                        2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                        if pnl <= -targets[3]:

                            short_realizing = -(pnl / 100) * short_amount
                            long_realizing = (pnl / 100) * long_amount
                            hedge_profit = hedge_profit + long_realizing + short_realizing
                            profits = profits + long_realizing + short_realizing

                            extreme_cases_counter += 1
                            opened_hedge = False
                            oh_opened_hedge = True
                            continue
        except:
            print("end of prices, continuing with results:\n")

        extreme_cases_counter = extreme_cases_counter - initializers[3]

        returns_to_open_counter = returns_to_open_counter - initializers[0]
        returns_to_1_counter = returns_to_1_counter - initializers[1]
        returns_to_2_counter = returns_to_2_counter - initializers[2]

        cases_counter = returns_to_2_counter + returns_to_1_counter + returns_to_open_counter + extreme_cases_counter


        fee = fees * ( cases_counter )
        total = profits - fee

        return total




def calculate_targets_based_on_standard_takeouts_and_lev(prices, weights, lev):
    # Initialize variables to store the best combinations
    best_leverage = 0
    best_takeout_combo = None
    best_target_combo = None
    prev_profit = -100  # Set an initial value for comparison

    targets = [
        # first all with target 1 = 5
        [5, 10, 15, 20],
        [5, 15, 25, 35],
        [5, 12.5, 17.5, 25, 32.5],
        # first all with target 1 = 7.5
        [7.5, 15, 20, 25],
        [7.5, 12.5, 17.5, 25],
        [7.5, 17.5, 25, 35],
        [7.5, 15, 22.5, 30],
    ]
    # for target_combo in targets:


    for target_combo in itertools.product(range(5, 10), range(10, 18), range(15, 25), range(20, 41)):  # targets
        Trgets = list(target_combo)
        for t in range(len(list(target_combo))-1):
            distance = Trgets[t+1]-Trgets[t]
            if distance<5:
                continue
            else:

                takeouts = reverse_combs(weights)
                print("\t\tfollow logs for targets = {}".format(target_combo))
                profit = ENH__EEA_Backtesting__theoretical(prices, lev, takeouts, weights, [weights[0]*10, weights[1]*10, weights[2]*10, weights[3]*10], list(target_combo), fees= lev*0.01)
                print("Target Combination {} gives: {}".format(target_combo,profit))

                if profit > prev_profit:
                    print("\t\t\t\t best changed")
                    prev_profit = profit
                    best_target_combo = target_combo

    # Print the best combination found
    print("BEST COMBINATION FOUND WAS:\n targets: {}".format(best_target_combo))
    return None

def calculate_best_targets_takeouts_based_on_prices(prices, weights,lev):
    prev_profit = -100
    index_targetcombo = None
    index_takeoutcombo=None
    for takeout_combo in itertools.combinations(range(1, 101), 4):  # takeouts
        if sum(takeout_combo) != 100:  # Check if the sum of takeouts is 100
            continue
        if not (takeout_combo[0] * takeout_combo[1] * takeout_combo[2] * takeout_combo[3] != 0 and (
                takeout_combo[0] >= 10 and takeout_combo[1] >= 10 and takeout_combo[2] >= 10 and takeout_combo[
            3] >= 10)):
            continue

        for target_combo in itertools.product(range(5, 10), range(10, 18), range(15, 25), range(20, 41)):  # targets
            Trgets = list(target_combo)
            for t in range(len(list(target_combo)) - 1):
                distance = Trgets[t + 1] - Trgets[t]
                if distance < 5:
                    continue
                else:

                    profit = ENH__EEA_Backtesting__theoretical(prices,lev, list(takeout_combo), weights,[weights[0]*10, weights[1]*10, weights[2]*10, weights[3]*10],list(target_combo), lev*0.01)
                    if profit> prev_profit:
                        prev_profit=profit
                        index_takeoutcombo=takeout_combo
                        index_targetcombo=target_combo
    print("best found was : takeouts {} and targets {}".format(index_takeoutcombo,index_targetcombo))
#steady_frequency_combinations()
#random_frequency_combinations()

#reverse_combs_logs([4.5, 2.5, 1.25, 1.75])

#calculate_combs("AEVOUSDT",0.5)
#reverse_combs7([15,15,15,15,15,15,10],[5,10,20,25,30,40,50])