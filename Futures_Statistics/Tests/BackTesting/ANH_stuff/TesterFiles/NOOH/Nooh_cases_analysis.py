import os
from datetime import datetime, timedelta
import itertools
import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
import matplotlib.pyplot as plt
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt


# PANDAS CONFIGURATION FOR SHOWING DATA
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
ANH = ANH_backTest(fees=0)
CONST_TARGETS = [5,10,15,20]

def return_cases_roi(takeouts, switch_after):

    if switch_after is None:
        case1 = takeouts[0] * CONST_TARGETS[0] / 100
        case2 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(2)) - CONST_TARGETS[0] + (sum(takeouts)-sum(takeouts[:2]))*CONST_TARGETS[0]/100
        case3 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(3)) - CONST_TARGETS[1] + (sum(takeouts)-sum(takeouts[:3]))*CONST_TARGETS[1]/100
        case4 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(4)) - CONST_TARGETS[3]
        return case1, case2, case3, case4
    else:
        if switch_after==1:
            case1 = takeouts[0] * CONST_TARGETS[0] / 100 - CONST_TARGETS[0]
            case2 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(1)) - CONST_TARGETS[0]
            case3= sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(2)) - CONST_TARGETS[0]
            case4 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(3)) - CONST_TARGETS[0]
        elif switch_after==2:
            case1 = takeouts[0] * CONST_TARGETS[0] / 100
            case2 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(2)) - CONST_TARGETS[1]
            case3 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(3)) - CONST_TARGETS[1]
            case4 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(4)) - CONST_TARGETS[1]
        elif switch_after==3:
            case1 = takeouts[0] * CONST_TARGETS[0] / 100
            case2 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(2)) - CONST_TARGETS[2]
            case3 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(3)) - CONST_TARGETS[2]
            case4 = sum(takeouts[i]*CONST_TARGETS[i]/100 for i in range(4)) - CONST_TARGETS[2]
        return case1, case2, case3, case4

def caller(weights=None):
    takeouts = [[25,25,25,25], [30,30,30,10], [20,30,25,25], [20,20,30,30], [15,25,25,35], [10,30,30,30], [10,20,30,40], [50,20,20,10], [40,30,20,10], [30,30,20,20], [20,40,20,20], [25,25,25,25], [30,30,30,10], [20,30,25,25], [20,20,30,30], [15,25,25,35], [10,30,30,30], [10,20,30,40], [50,20,20,10], [40,30,20,10], [30,30,20,20], [20,40,20,20]]
    switch_Afters = [None, 1,2,3]
    df = pd.DataFrame(columns=['takeout', 'switch_after', 'case1', 'case2', 'case3', 'case4'])
    pbar = tqdm(total=len(takeouts)*len(switch_Afters), desc="Processing combinations", unit="combination")
    for takeout in takeouts:
        for switch_after in switch_Afters:
            c1,c2,c3,c4 = return_cases_roi(takeout, switch_after)
            df = uiui.append(df, {
                'takeout': takeout,
                'switch_after': switch_after,
                'case1': c1,
                'case2': c2,
                'case3': c3,
                'case4': c4
            })
            pbar.update(1)

    pbar.close()
    # df.to_csv('cases_roi.csv', index=False)
    # print(df)
    if weights is not None:
        best_combination, best_sum = find_optimal_combinations(df, max_rows=2, weights=weights)
        if len(best_combination) == 1:
            return [[df['takeout'].iloc[best_combination].item(), df['switch_after'].iloc[best_combination].item()]]
        else:
            results = []
            for x in best_combination:
                results.append([df['takeout'].iloc[x], df['switch_after'].iloc[x]])
            return results

    return None


def find_optimal_combinations(df, max_rows=3, weights=[40, 20, 10, 30]):
    # Initialize variables to track the best combination and its weighted sum
    best_combination = None
    best_sum = float('-inf')

    # Calculate the total number of combinations for tqdm
    total_combinations = sum(len(list(itertools.combinations(df.index, r))) for r in range(1, max_rows + 1))

    # Initialize tqdm progress bar
    with tqdm(total=total_combinations, desc="Processing combinations", unit="combination") as pbar:
        # Iterate over combinations of 1 to max_rows
        for r in range(1, max_rows + 1):
            for combination in itertools.combinations(df.index, r):
                # Convert combination to a list for proper indexing
                combination = list(combination)
                # Calculate the weighted sum of the selected rows across all cases
                current_sum = sum(
                    (df.loc[combination, case] * weight).sum()
                    for case, weight in zip(['case1', 'case2', 'case3', 'case4'], weights)
                )

                # Update the best combination if the current weighted sum is higher
                if current_sum > best_sum:
                    best_sum = current_sum
                    best_combination = combination

                # Update the progress bar
                pbar.update(1)

    # Return the best combination and its weighted sum
    return best_combination, best_sum


# print("Best Combination (row indices):", best_combination)
# print("Best Sum:", best_sum)

