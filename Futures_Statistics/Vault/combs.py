import itertools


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


# Calculate the sum of products for a combination
def calculate_sum_products(combination):
    int1, int2, int3, int4 = combination
    return int1 * 5 + int2 * 10 + int3 * 15 + int4 * 20


# Target sum
target_sum = 100

# Find combinations
combinations = find_combinations(target_sum)

# Print combinations and their sum of products
combos_result = list()
for combo in combinations:
    sum_products = calculate_sum_products(combo)
    if sum_products >= 1500 and combo[0]>10 and combo[1]>=15 and combo[2] >= 20:
        print(f"Combination: {combo}, Sum of Products: {sum_products}")
    combos_result.append(sum_products)
