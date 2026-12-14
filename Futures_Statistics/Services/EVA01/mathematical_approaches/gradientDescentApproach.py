import numpy as np
import time
import itertools
from Futures_Statistics.Services import UiUiTheAnalyser as uiui


# Function to generate valid target combinations
def generate_combinations_withDistance(minDistance, minProfit, maxLoss):
    numbers = [i for i in range(1, 50)]  # Define the range of possible numbers
    valid_combinations = []

    for combo in itertools.combinations(numbers, 5):
        if ((combo[4] - combo[3] >= minDistance) and
                (combo[3] - combo[2] >= minDistance) and
                (combo[2] - combo[1] >= minDistance) and
                (combo[1] - combo[0] >= minProfit)):
            valid_combinations.append(combo)

    return valid_combinations


# Fitness function to evaluate targets

def fitness_function(targets, historical_data, leverage):

        total_score = 0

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
            elif highest_target_hit == 3:
                total_score += 9
            elif highest_target_hit == 2:
                total_score += 7
            elif highest_target_hit == 1:
                total_score += 5
            elif highest_target_hit == 0:
                total_score -= 20  # Penalty for hitting the lowest target

        return total_score



# Compute the gradient of the fitness function (Numerical approximation)
def compute_gradient(targets, historical_data, leverage, epsilon=1e-5):
    gradients = np.zeros_like(targets, dtype=float)
    for i in range(len(targets)):
        original_target = targets[i]

        # Increment
        targets[i] = original_target + epsilon
        f_plus = fitness_function(targets, historical_data, leverage)

        # Decrement
        targets[i] = original_target - epsilon
        f_minus = fitness_function(targets, historical_data, leverage)

        # Gradient
        gradients[i] = (f_plus - f_minus) / (2 * epsilon)

        # Reset target
        targets[i] = original_target

    return gradients


# Gradient descent optimization
def gradient_descent_optimization(historical_data, leverage, initial_targets, learning_rate=0.01, epochs=100):
    targets = np.array(initial_targets, dtype=float)

    for _ in range(epochs):
        gradients = compute_gradient(targets, historical_data, leverage)
        targets += learning_rate * gradients
        targets = np.clip(targets, 1, 50)  # Ensure targets are within valid range

    return list(np.round(targets).astype(int))


# Main function to run the strategy
def trading_strategy(symbol, timeframe, leverage, hours_to_check, min_distance=5, min_profit=1, max_loss=50):
    start = time.time()

    # Fetch historical candle data
    candles_data = uiui.fetch_ohlcv(symbol, timeframe, hours_to_check)

    # Generate valid target combinations
    targets_list = generate_combinations_withDistance(min_distance, min_profit, max_loss)
    print(f"Number of valid target combinations: {len(targets_list)}")

    # Use the first valid target set as initial guess
    initial_targets = targets_list[0]  # You may want to select this intelligently

    # Optimize targets using gradient descent
    best_targets = gradient_descent_optimization(candles_data, leverage, initial_targets)

    # Simulate trading with the best targets

    best_targets = [int(target) for target in best_targets]
    duration = time.time() - start
    print(f"Best Targets: {best_targets}")


    return best_targets





# # Example run
# if __name__ == "__main__":
#     best_targets = trading_strategy('BTC/USDT', '1m', 200, 10, min_distance=5, min_profit=3, max_loss=50)
