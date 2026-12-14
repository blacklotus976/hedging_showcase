import itertools
import random
import numpy as np
import time
from Futures_Statistics.Services import UiUiTheAnalyser as uiui


# Function to generate valid target combinations
def generate_combinations_withDistance(minDistance, minProfit, maxLoss):
    numbers = [i for i in range(1, 50)]  # Define the range of possible numbers (greater than 1 and less than 50)

    valid_combinations = []

    # Generate all combinations of 5 numbers from the list
    for combo in itertools.combinations(numbers, 5):
        # Check if the combination is in ascending order with the required distance
        if ((combo[4] - combo[3] >= minDistance) and (combo[3] - combo[2] >= minDistance) and (
                combo[2] - combo[1] >= minDistance)):
            if combo[1] - combo[0] >= minProfit:
                valid_combinations.append(combo)

    return valid_combinations


# Fitness function to evaluate targets
def fitness_function(targets, historical_data, leverage):
    total_score = 0
    freq = [0,0,0,0,0]
    for candle in historical_data:
        timestamp, o, h, l, c, v = candle
        open_price = (o + c) / 2
        highest_target_hit = -10

        for j in range(len(targets) - 1, -1, -1):
            target_price = (targets[j] / 100 / leverage) * open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                pos = 'long' if h >= target_price else 'short'
                break

        if highest_target_hit == -10:
            total_score -= 100  # Penalty for missing all targets

            continue

        if highest_target_hit == 4:
            total_score += 20
            freq[4] += 1
        elif highest_target_hit == 3:
            total_score += 9
            freq[3] += 1
        elif highest_target_hit == 2:
            total_score += 7
            freq[2] += 1
        elif highest_target_hit == 1:
            total_score += 5
            freq[1] += 1
        elif highest_target_hit == 0:
            total_score -= 20  # Penalty for hitting the lowest target
            freq[0] += 1

    return total_score


# Mutation function for genetic algorithm
def mutate(targets, min_distance=5):
    mutated = targets.copy()
    index = random.randint(0, len(mutated) - 1)
    change = random.uniform(-1, 1)
    mutated[index] = max(1, min(50, mutated[index] + change))  # Ensure targets are within valid range

    # Ensure targets are sorted and meet the minimum distance constraint
    mutated = sorted(mutated)
    for i in range(len(mutated) - 1):
        if mutated[i + 1] - mutated[i] < min_distance:
            mutated[i + 1] = mutated[i] + min_distance

    return mutated


# Crossover function for genetic algorithm
def crossover(parent1, parent2, min_distance=5):
    crossover_point = random.randint(1, len(parent1) - 1)
    child = parent1[:crossover_point] + parent2[crossover_point:]

    # Ensure targets are sorted and meet the minimum distance constraint
    child = sorted(child)
    for i in range(len(child) - 1):
        if child[i + 1] - child[i] < min_distance:
            child[i + 1] = child[i] + min_distance

    return child


# Genetic algorithm optimization
def genetic_algorithm_optimization(historical_data, leverage, population_size=50, generations=100, mutation_rate=0.01,
                                   min_distance=5):
    def create_individual():
        individual = sorted(np.random.randint(1, 50, 5))  # Ensure initial population is sorted
        return individual

    population = [create_individual() for _ in range(population_size)]

    for _ in range(generations):
        population = sorted(population, key=lambda targets: -fitness_function(targets, historical_data, leverage))
        next_generation = population[:population_size // 2]

        while len(next_generation) < population_size:
            if random.random() < mutation_rate:
                parent = random.choice(next_generation)
                next_generation.append(mutate(parent, min_distance))
            else:
                parent1, parent2 = random.sample(next_generation, 2)
                child = crossover(parent1, parent2, min_distance)
                if all(abs(child[i + 1] - child[i]) >= min_distance for i in range(len(child) - 1)):
                    next_generation.append(child)

        population = next_generation

    best_targets = max(population, key=lambda targets: fitness_function(targets, historical_data, leverage))

    # Ensure the final best targets meet the distance constraints
    if all(abs(best_targets[i + 1] - best_targets[i]) >= min_distance for i in range(len(best_targets) - 1)):
        return best_targets
    else:
        # Fallback if constraints are not met
        return sorted(np.random.randint(1, 50, 5))


# Placeholder function for simulating trading with the best targets



# Main function to run the strategy
def trading_strategy(symbol, timeframe, leverage, hours_to_check, population_size=50, generations=100,
                     mutation_rate=0.01, min_distance=5, min_profit=3, max_loss=50):
    start = time.time()

    # Fetch historical candle data
    candles_data = uiui.fetch_ohlcv(symbol, timeframe, hours_to_check)

    # Generate valid target combinations
    targets_list = generate_combinations_withDistance(min_distance, min_profit, max_loss)
    print(f"Number of valid target combinations: {len(targets_list)}")

    # Optimize targets using genetic algorithm
    best_targets = genetic_algorithm_optimization(candles_data, leverage, population_size, generations, mutation_rate,
                                                  min_distance)

    best_targets = [int(target) for target in best_targets]



    duration = time.time() - start
    print(f"Best Targets: {best_targets}")


    return best_targets


#Example run
#if __name__ == "__main__":
    # best_targets = trading_strategy('BTC/USDT', '1m', 10, 1, population_size=50, generations=100,
    #                                          mutation_rate=0.01, min_distance=5, min_profit=3, max_loss=50)
