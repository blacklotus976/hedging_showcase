import numpy as np
import pandas as pd
import itertools
from Futures_Statistics.Clients import  MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)  # Show all rows
pd.set_option('display.max_columns', None)  # Show all columns
pd.set_option('display.width', None)  # Ensure that each row will be displayed fully
pd.set_option('display.colheader_justify', 'left')  # Left-align column headers
pd.set_option('display.precision', 7)  # Set precision for floating-point numbers
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest(fees=0.0)
from tqdm import tqdm


def calculate_profit_function(targets, takeouts, tvp, leverage=1, print_statements=False):
    #normal side that hits tvp
    tvp = targets[0]/tvp
    normal_profits = list()
    for i in range(len(targets)-1):
        normal_profits.append( (takeouts[i]/100 * targets[i]/100 - tvp/100) * leverage * 100)
    one_side_extremed_profits = list()
    full_side_profit = sum(takeouts[i]/100 * targets[i]/100 for i in range(len(targets)))
    for i in range(len(targets)-1):
        one_side_extremed_profits.append(((takeouts[i]/100 * targets[i]/100) + full_side_profit ) *leverage * 100)
    one_side_extremed_loss = (full_side_profit - targets[len(targets)-1]/100 )* leverage * 100
    if print_statements:
        print("Normal Profits: ", normal_profits,"%")
        print("One Side Extremed Profits: ", one_side_extremed_profits,"%")
        print("One Side Extremed Loss: ", one_side_extremed_loss,"%")
    return normal_profits, one_side_extremed_profits, one_side_extremed_loss
    #side that returns and gets from other side

def ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(targets, takeouts, tvp, leverage=1, print_statements=False):
    # Calculate the termination value point (TVP)
    targets = [target / 100 for target in targets]
    takeouts = [takeout / 100 for takeout in takeouts]

    tvp_value = targets[0] / tvp / 100


    first_tp_tvp = takeouts[0]*targets[0]  - tvp_value
    second_tp_tvp = takeouts[0]*targets[0] + takeouts[1]*targets[1] - tvp_value

    # Corrected calculation for one_side_eea_3_2
    one_side_eea_3_2 = (takeouts[0] * targets[0] + takeouts[1] * targets[1] + takeouts[2] * targets[2] +
                        (1 - takeouts[0] - takeouts[1] - takeouts[2]) * targets[1] - targets[1])

    one_side_eea_4_3 = (takeouts[0]*targets[0] + takeouts[1]*targets[1] + takeouts[2]*targets[2] + takeouts[3]*targets[3] + (1-takeouts[0] - takeouts[1] - takeouts[2] - takeouts[3])*targets[2] - targets[3])

    extreme_case_profit = (sum(takeouts[i] * targets[i] for i in range(len(targets))) - targets[4])

    first_tp_and_then_other_position_first_or_second = [
        takeouts[0]*targets[0]*2,
        (takeouts[0]* targets[0]* 2 + takeouts[1]* targets[1])
    ]
    first_tp_and_then_other_position_EEA = [
        first_tp_and_then_other_position_first_or_second[1] + takeouts[2]* targets[2]+
        (1-takeouts[2]-takeouts[1]-takeouts[0])*targets[1],
        first_tp_and_then_other_position_first_or_second[1] + takeouts[2]* targets[2]+
        takeouts[3]* targets[3]+ (1 - takeouts[2] - takeouts[1] - takeouts[0] - takeouts[3]) * targets[2]
    ]

    second_tp_and_then_other_position_first_or_second = [
        (takeouts[0]* targets[0] + takeouts[1] * targets[1]) +
        (takeouts[0] * targets[0]),
        (takeouts[0]* targets[0] + takeouts[1] * targets[1]) * 2
    ]
    second_tp_and_then_other_position_EEA = [
        second_tp_and_then_other_position_first_or_second[1] + takeouts[2] * targets[2] +
        (1 - takeouts[2] - takeouts[1] - takeouts[0]) * targets[1],
        second_tp_and_then_other_position_first_or_second[1] + takeouts[2] * targets[2] +
        takeouts[3] * targets[3] + (1 - takeouts[2] - takeouts[1] - takeouts[0] - takeouts[3]) * targets[2]
    ]

    first_or_second_tp_and_then_good_extreme = [
        sum(takeouts[i] * targets[i] for i in range(len(targets)))+
        takeouts[0] * targets[0],
        sum(takeouts[i] * targets[i] for i in range(len(targets))) + takeouts[0] * targets[0] + takeouts[1] * targets[1]
    ]

    first_tp_tvp = first_tp_tvp * 100 * leverage
    second_tp_tvp = second_tp_tvp * 100 * leverage
    one_side_eea_3_2 = one_side_eea_3_2 * 100 * leverage
    one_side_eea_4_3 = one_side_eea_4_3 * 100 * leverage
    first_tp_and_then_other_position_first_or_second = [x * 100 * leverage for x in first_tp_and_then_other_position_first_or_second]
    first_tp_and_then_other_position_EEA = [x * 100 * leverage for x in first_tp_and_then_other_position_EEA]
    first_or_second_tp_and_then_good_extreme = [x * 100 * leverage for x in first_or_second_tp_and_then_good_extreme]
    extreme_case_profit=extreme_case_profit * 100 * leverage
    if print_statements:
        print("First Target Profit and then TVP: ",first_tp_tvp , "%")
        print("Second Target Profit and then TVP: ",second_tp_tvp , "%")
        print("One Side EEA 3->2: ",one_side_eea_3_2 , "%")
        print("One Side EEA 4->3: ",one_side_eea_4_3, "%")

        print("First Target Profit and then Other Position First or Second: ", first_tp_and_then_other_position_first_or_second, "%")

        print("First Target Profit and then Other Position EEA: ", first_tp_and_then_other_position_EEA, "%")

        print("First or Second Target Profit and then Good Extreme: ", first_or_second_tp_and_then_good_extreme, "%")
        print("Extreme Case Profit: ",extreme_case_profit , "%")

    return first_tp_tvp, second_tp_tvp, one_side_eea_3_2, one_side_eea_4_3, first_tp_and_then_other_position_first_or_second, first_tp_and_then_other_position_EEA, second_tp_and_then_other_position_first_or_second, second_tp_and_then_other_position_EEA, first_or_second_tp_and_then_good_extreme, extreme_case_profit
#
TARGETS = (0.25, 0.5, 0.75, 4.75, 5.0)
TAKEOUTS = [10, 20, 30, 30, 10]
#
#
ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(targets=TARGETS, takeouts=TAKEOUTS, tvp=4, leverage=10, print_statements=True)
# {'returns to open after long': 26.31578947368421, 'returns to open after short': 49.473684210526315, 'good extreme': 7.368421052631578, 'extreme': 15.789473684210526}
def test_ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(leverage = 1):
    results = []
    db_start_date = '2024-12-01 00:00:00'
    db_end_date = '2024-12-18 00:00:00'
    df = mdfc.get_ohlcv_data('APT/USDT', db_start_date, db_end_date)

    profits = np.arange(0.5, 5.5, 0.5)
    takeouts_list = [[30, 20, 20, 20, 10], [20, 20, 20, 20, 20], [25, 25, 25, 15, 10], [30, 30, 20, 10, 10],
                [40, 20, 20, 10, 10], [10, 20, 20, 30, 20], [10, 20, 30, 30, 10]]
    from itertools import product

    def generate_combinations():
        combinations = []
        for combo in product([1,2,3,4,0], repeat=5):
            if sum(combo) == 10.0:
                if combo[0]+combo[1]+combo[2] >7 :
                    combinations.append(tuple(x * 10 for x in combo))
        return combinations
    TAKEOUTS = generate_combinations()
    print(len(TAKEOUTS))
    targets_list= uiui.generate_combinations(profits, 0.49)
    # targets_list = [[0.5, 1, 1.5, 4.75, 5.25]]
    tvd = [5, 4, 3, 2]  # 2 is already added
    param_combinations = [(targets, takeouts, tvp) for targets in targets_list for takeouts in TAKEOUTS for
                          tvp in tvd]
    for targets, takeouts, tvp in tqdm(param_combinations):
                gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5__after_3rd_target_EEA_is_enabled(
                    df=df.copy(), targets=targets, takeouts=takeouts, leverage=1, termination_dividor=tvp,
                    print_statements=False)
                result = ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(targets, takeouts, tvp, leverage)
                results.append({
                    'targets': targets,
                    'takeouts': takeouts,
                    'tvp': tvp,
                    'leverage': leverage,
                    'first_tp_tvp': result[0],
                    'second_tp_tvp': result[1],
                    'one_side_eea_3_2': result[2],
                    'one_side_eea_4_3': result[3],
                    'first_tp_and_then_other_position_first_or_second': result[4],
                    'first_tp_and_then_other_position_EEA': result[5],
                    'second_tp_and_then_other_position_first_or_second': result[6],
                    'second_tp_and_then_other_position_EEA': result[7],
                    'first_or_second_tp_and_then_good_extreme': result[8],
                    'extreme_case_profit': result[9],
                    'statistics': win_rate,
                    'net': net,
                })

    df = pd.DataFrame(results)
    df.to_csv('results.txt', index=False, sep='\t')

    return df





# test_ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(leverage=1)
# exit()
# Example usage
# file_path = 'results.txt'
# output_file_path = 'filtered_results.txt'
#
# # Load, filter, and save results
# filtered_df = load_and_filter_results(file_path, output_file_path)


# Generate Takeouts Combinations


# Function to generate takeouts that add up to 100 (scaled to percentages)
def generate_takeouts(num_targets, max_sum=1.0, step=0.01):
    steps = [i * step for i in range(1, int(max_sum / step) + 1)]
    return [
        combo for combo in itertools.product(steps, repeat=num_targets)
        if round(sum(combo), 2) == max_sum
    ]

# Check for Matches and Store Results
def has_valid_takeouts_and_store_results(targets, tvp, leverage, output_file):
        takeouts_combinations = generate_takeouts(len(targets))
        total_combinations = len(takeouts_combinations)

        with open(output_file, 'w') as file:
            with tqdm(total=total_combinations, desc="Processing Takeouts") as pbar:
                for takeouts in takeouts_combinations:
                    results = ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(
                        targets, takeouts, tvp, leverage, print_statements=False
                    )

            # Extract relevant results
            first_tp_tvp = results[0]
            second_tp_tvp = results[1]
            one_side_eea_3_2 = results[2]

            # Check conditions
            condition_satisfied = (
                0.1 <= first_tp_tvp <= 1.0 and one_side_eea_3_2 >= 0.1
            )

            # Write to file
            file.write(
                f"Takeouts: {takeouts}\n"
                f"Condition Satisfied: {'Yes' if condition_satisfied else 'No'}\n"
                f"First TP to TVP Profit: {first_tp_tvp:.2f}%\n"
                f"One Side EEA (3->2) Profit: {one_side_eea_3_2:.2f}%\n\n"
                f"One Side EEA (3->2) Profit: {one_side_eea_3_2:.2f}%\n"
                f"Extreme Case Profit: {extreme_case_profit:.2f}%\n\n"
            )

def EEA_3_2_condition(a,b,c, level = 0.1):
    return a*0.5 + b*1 + c*1.5 + (1-a-b-c)*1 - 1 >= level
def EEA_3_2_condition_print(a,b,c):
    return a*0.5 + b*1 + c*1.5 + (1-a-b-c)*1 - 1
def First_tvp_condition(a, level = 0.1):
    return a*0.5 + -0.5/4 >= level
def First_tvp_condition_print(a):
    return a*0.5 + -0.5/4
def SEcond_tvp_condition(a,b, level = 0.1):
    return a*0.5 + b*1  -0.5/4 >= level
def SEcond_tvp_condition_print(a,b):
    return a*0.5 + b*1  -0.5/4

def tester_func():
    possible_values = [i * 0.5 for i in range(21)]  # 0.5 * 20 = 10
    level_EEA_3_2 = 0.1
    level_First_tvp = 0
    level_Second_tvp = 0
    # Generate all combinations of three numbers
    combinations = list(itertools.product(possible_values, repeat=3))
    successfull_ = []
    # Filter combinations where the sum does not exceed 10
    valid_combinations = [combo for combo in combinations if sum(combo) <= 10]
    print(f"There are {len(valid_combinations)} valid combinations.")
    print(f"For levels EEA_3_2: {level_EEA_3_2}, First_tvp: {level_First_tvp}, Second_tvp: {level_Second_tvp}")
    for combo in valid_combinations:
        combo = [x * 10 / 100 for x in combo]
        if EEA_3_2_condition(combo[0], combo[1], combo[2], level=level_EEA_3_2) and First_tvp_condition(combo[0], level=level_First_tvp) and SEcond_tvp_condition(combo[0], combo[1], level=level_Second_tvp):
            print(combo, '-> EEA', EEA_3_2_condition_print(combo[0], combo[1], combo[2]), ' f tvp', First_tvp_condition_print(combo[0]), ' s tvp', SEcond_tvp_condition_print(combo[0], combo[1]))
            successfull_.append(combo)

    print(f"There are {len(successfull_)} successfull combinations.")
    print(successfull_)

    # Log the results for each successful combination
    results = []
    targets = [0.25, 0.5, 1, 4.5, 5.0]
    for combo in successfull_:

        left_over= 1 - sum(combo)
        takeouts = [combo[0], combo[1], combo[2], left_over/2, left_over/2]  # Example initial takeouts, replace with actual values if needed
        takeouts = [x * 100 for x in takeouts]

        result = ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(targets, takeouts, 4, 1)
        results.append({
            'targets': targets,
            'takeouts': takeouts,
            'tvp': 4,
            'leverage': 1,
            'first_tp_tvp': result[0],
            'second_tp_tvp': result[1],
            'one_side_eea_3_2': result[2],
            'one_side_eea_4_3': result[3],
            'first_tp_and_then_other_position_first_or_second': result[4],
            'first_tp_and_then_other_position_EEA': result[5],
            'second_tp_and_then_other_position_first_or_second': result[6],
            'second_tp_and_then_other_position_EEA': result[7],
            'first_or_second_tp_and_then_good_extreme': result[8],
            'extreme_case_profit': result[9],
        })

    df = pd.DataFrame(results)
    df.to_csv('results.txt', index=False, sep='\t')




def load_and_filter_results(file_path):
    # Load the DataFrame from the text file
    df = pd.read_csv(file_path, sep='\t')

    # Filter the DataFrame based on the conditions
    sorted_df = df.sort_values(by=['one_side_eea_3_2', 'second_tp_tvp', 'first_tp_tvp'], ascending=False)
    print(sorted_df.head())
    # max_combination_row = df.loc[df[['second_tp_tvp', 'one_side_eea_3_2']].sum(axis=1).idxmax()]
    # print(max_combination_row)
    # Save the sorted DataFrame to another text file
    # sorted_df.to_csv(output_file_path, index=False, sep='\t')

    return sorted_df
tester_func()
load_and_filter_results('results.txt')



