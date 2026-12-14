import itertools
from Futures_Statistics.Services import UiUiTheAnalyser
from Futures_Statistics.Services import itachiTheCombsCalculator
MAX_TARGETS = 4

def calculate_P(X, Y, n):
    if n< len(X):
        term1 = sum(X[k] * Y[k] for k in range(n + 1))
        term2 = X[n]
        term3 = sum(Y[k] for k in range(n,MAX_TARGETS)) * X[n]
        term3 = 100 - term3
        total = term1 - term2 + term3
        return total/100

def generate_combinations_sum_to_100(num_elements):
    # Generate all combinations with replacement of num_elements numbers that sum to 100
    combinations = itertools.combinations_with_replacement(range(101), num_elements)
    valid_combs = list()
    for combo in combinations:
        if sum(combo) == 100:
            success = True
            for x in combo:
                if x <5:
                   success = False
            if success:
                valid_combs.append(combo)
    return valid_combs


def generate_combinations():
    # Define the range of possible numbers (greater than 2.5 and less than 50)
    numbers = [i for i in range(0,100)]  # start from 3 since we need integers greater than 2.5

    valid_combinations = []

    # Generate all combinations of 5 numbers from the list
    for combo in itertools.combinations(numbers, 4):
        # Check if the combination is in ascending order with the required distance
        if (all(combo[i] < combo[i + 1] and combo[i + 1] - combo[i] >= 1 for i in range(3))) :#and combo[4] - combo[3] >= 7.5:
            valid_combinations.append(combo)

    return valid_combinations



def test():
    fee = 0.01 * 20 * 2 * 2  # =0.01*80 = 0.8
    desired_profit = 2
    targets = [
        [10, 20, 30, 40, 50],  # Example target values 1
        [5, 15, 25, 35, 45],  # Example target values 2
        [8, 18, 28, 38, 48]  # Example target values 3
    ]
    targets = [10, 20, 30, 40, 50]
    #takeouts = [[30,20,20,20,10], [20,20,20,20,20], [10,10,10,10,60]]
    takeouts = generate_combinations_sum_to_100(4)
    for n in range(4):

        print(f" target n gives {calculate_P(targets,takeouts,n)}")
        print(f"comparing each {calculate_P(targets,takeouts,n)} with the wanted fees+desired  {fee+desired_profit} ")



print("started")
targets = generate_combinations()
print("found all target combs")
takeouts = [[20,20,20,20,20]]

fee = 0.01*20*2*2   # =0.01*80 = 0.8
desired_profit = 1.5
result = list()
print("starting...")
for target in targets:
    for takeout in takeouts:
            #check combination
            profits_per_case = list()
            print(f"checking combination : {target} - {takeout}")
            for i in range(MAX_TARGETS):
                profits_per_case.append(calculate_P(target,takeout,i))

            success = True
            for x in profits_per_case:
                if x< fee + desired_profit:
                    success = False

            if success:
                print(f"combination tar:{target} and tak:{takeout} was deemed successful")
                result.append([target, takeout, profits_per_case])

print(result)
print("\n\ntrue format\n\n")
for i in range(len(result)):
        print(f"fCombinations:  targets: {result[i][0]} --takeout: {result[i][1]} --profit per case: {result[i][2]}")