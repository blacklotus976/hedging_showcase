import pandas as pd
from Futures_Statistics.Wrappers import printc, show_framework_status
from ast import literal_eval
show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

#Configuration --please check each time with one set of train hours due to translating issues
column_names=['train_hours', 'fuel_hours', 'predictive_horizons',  'predicted_pnls', 'predicted_prices', 'actual_pnls', 'actual_prices', 'trained_on', 'tested_on']
column_names=['train_hours', 'fuel_hours', 'predictive_horizons',  'predicted_pnls', 'predicted_pnls_RESTRAINED', 'actual_pnls', 'trained_on', 'tested_on','COMMENT']

# import_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_C_FOR_C_pc.csv'
import_filepath = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_GPT_using_MSE_loss_harder_all_normalized_FEATURES_ONLY.csv'
# results_df = pd.read_csv(import_filepath, header=None,  index_col=False,names=column_names)
results_df = pd.read_csv(import_filepath, header=0, names=column_names)
for column in column_names:
    results_df = results_df[results_df[column] != column]

# condition = results_df['train_hours'] == '2500'
# results_df = results_df[condition]
# Extract start and end dates from 'tested_on' column
results_df['tested_on_start'] = results_df['tested_on'].apply(lambda x: x.split(' -> ')[0])
results_df['tested_on_end'] = results_df['tested_on'].apply(lambda x: x.split(' -> ')[1])



# Apply the condition
# condition = (results_df['tested_on_start'] >= '[2025-01-01') & (results_df['tested_on_end'] <= '2025-03-01')
# results_df = results_df[condition]

printc(f'--------------Demo from imported csv--------------')
print(results_df.head())
print('\n')
print(results_df.tail())
printc(f'---------------------Demo END---------------------')

filter = None

#extra translating to make sure we can ue values
results_df['train_hours']=results_df['train_hours'].apply(lambda x: float(x))
results_df['fuel_hours']=results_df['fuel_hours'].apply(lambda x: literal_eval(x))
results_df['predictive_horizons']=results_df['predictive_horizons'].apply(lambda x: literal_eval(x))
results_df['predicted_pnls']=results_df['predicted_pnls'].apply(lambda x: literal_eval(x))
results_df['predicted_pnls_RESTRAINED']=results_df['predicted_pnls_RESTRAINED'].apply(lambda x: literal_eval(x))
# results_df['predicted_prices']=results_df['predicted_prices'].apply(lambda x: literal_eval(x))
results_df['actual_pnls']=results_df['actual_pnls'].apply(lambda x: literal_eval(x))
# results_df['actual_prices']=results_df['actual_prices'].apply(lambda x: literal_eval(x))
results_df['trained_on']=results_df['trained_on'].apply(lambda x: str(x))
results_df['tested_on']=results_df['tested_on'].apply(lambda x: str(x))


def models_alone(filter=None):
    results = []

    # First normal analysis (depth)
    for _, row in results_df.iterrows():
        actual_pnls = [float(x) for x in row['actual_pnls']]
        predicted_pnls = [float(x) for x in row['predicted_pnls']]

        for i in range(len(actual_pnls)):
            net_value = abs(actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else -abs(actual_pnls[i])

            if filter is None or (
                    isinstance(filter, list) and filter[0] <= predicted_pnls[i] <= filter[1]
            ) or (
                    isinstance(filter, (int, float)) and predicted_pnls[i] >= filter
            ):
                results.append({
                    'net': net_value,
                    'depth': i + 1
                })

    if not results:
        printc("No valid trades found based on the filter conditions.", "red")
        return

    # Convert results to DataFrame
    results_updated = pd.DataFrame(results)

    # Find max depth from the dataset
    actual_pnls_demo = [float(x) for x in results_df['actual_pnls'].iloc[round(len(results_df) / 2)]]
    max_depth = len(actual_pnls_demo)

    printc(f'Below follows a standard time trading analysis (no stop-loss or target system) for each model')
    printc('----------------------REPORT START----------------------', color='blue')

    for i in range(1, max_depth + 1):
        this_net = results_updated.loc[results_updated['depth'] == i, 'net'].tolist()
        # simulate_stoploss
        # this_net = [x if x >=-1 else -1 for x in this_net]
        if not this_net:
            printc(f"No data available for model with depth {i}.", color='yellow')
            continue

        total_net = sum(this_net)
        avg_net = total_net / len(this_net) if this_net else 0
        win_rate = (len([x for x in this_net if x > 0]) / len(this_net)) * 100 if len(this_net) > 0 else 0
        max_profit = max(this_net, default=0)
        min_profit = min(this_net, default=0)

        printc(
            f'MODEL [{i}] PRED HOURS:\n'
            f'\tNet: {total_net},\n'
            f'\tAvg Net: {avg_net},\n'
            f'\tTotal Cases: {len(this_net)},\n'
            f'\tMax Profit: {max_profit},\n'
            f'\tMin Profit/Max Drawdown: {min_profit},\n'
            f'\tWin Rate: {win_rate} %',
            color='blue'
        )

    printc('-----------------------REPORT END-----------------------', color='blue')
    print('\n' * 5)
# models_alone()


def models_combined_nesto_cooks(changing_threshold=None, at_least_profit_threshold=None):
    printc(f'Below follows a standard time trading analysis  (no stop-loss or target system) for each depth')
    printc('----------------------REPORT START----------------------', color='green')
    actual_pnls_demo = [float(x) for x in results_df['actual_pnls'].iloc[round(len(results_df )/ 2)]]
    max_depth = len(actual_pnls_demo)

    for i in range(1, max_depth):
        results = []
        for _, row in results_df.iterrows():
            actual_pnls = [float(x) for x in row['actual_pnls']]
            predicted_pnls = [float(x) for x in row['predicted_pnls']]


            if at_least_profit_threshold is None:
                if changing_threshold is None:
                    if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x+1]) for x in range(i-1)):
                        new_obj = {
                            'net': abs(actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(actual_pnls[i]),
                            'current_depth': i,
                        }
                        results.append(new_obj)
                else:
                    if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x+1]) + changing_threshold for x in range(i-1)):
                        new_obj = {
                            'net': abs(actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(actual_pnls[i]),
                            'current_depth': i,
                        }
                        results.append(new_obj)
            else:
                if changing_threshold is None:
                    if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) for x in range(i - 1)) and abs(predicted_pnls[0]) > at_least_profit_threshold:
                        new_obj = {
                            'net': abs(
                                actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(actual_pnls[i]),
                            'current_depth': i,
                        }
                        results.append(new_obj)
                else:
                    if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) + changing_threshold for x in
                           range(i - 1)) and abs(predicted_pnls[0]) > at_least_profit_threshold:
                        new_obj = {
                            'net': abs(
                                actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(actual_pnls[i]),
                            'current_depth': i,
                        }
                        results.append(new_obj)

        results_updated = pd.DataFrame(results)
        #simulate_stoploss
        # results_updated['net'] = results_updated['net'].apply(lambda x: -1 if x < -1 else x)
        total_net = sum(results_updated['net'].values.tolist())
        total_cases = len(results_updated['net'].values.tolist())
        avg_net = total_net / total_cases if total_cases !=0 else 0
        win_rate = len([x for x in results_updated['net'].values.tolist() if x>0]) / total_cases if total_cases !=0 else 0
        max_profit = max(results_updated['net'].values.tolist())
        min_profit = min(results_updated['net'].values.tolist())
        printc(f'Using depth : {i}, with at_least_profit_threshold: {at_least_profit_threshold} and changing_threshold: {changing_threshold}:\n\tNet: {total_net}\n\tAvg Net: {avg_net}\n\tTotal Trades: {total_cases}\n\tWin Rate : {win_rate}\n\tMax Profit: {max_profit}\n\tMin Profit/Max Drawdown: {min_profit}', color='green')

    printc('-----------------------REPORT END-----------------------', color='green')
    print('\n\n\n\n\n')
all_available_at_least_profit_thresholds = [None, 0.25, 0.5, 0.75, 1, 1.5]
all_available_changing_thresholds = [None, 0.1, 0.25, 0.5, 0.75, 1]
# for x in all_available_at_least_profit_thresholds:
#     for y in all_available_changing_thresholds:
#         models_combined_nesto_cooks(changing_threshold=y, at_least_profit_threshold=x)


'''
Condition for trade enter:
all pnls > threshold
AND
avg_pnls prediction > threshold
'''
def models_combined_custom_condition_georgios(threshold=None, smaller_threshold=None, stop_loss=None, target_profit=None, print_info=False):
    df_to_return = pd.DataFrame(columns=['depth', 'net', 'avg', 'cases', 'win rate', 'max', 'min', 'params'])
    if print_info:printc(f'Below follows a standard time trading analysis (with simulated stop-loss & target system) for each depth')
    if print_info:printc('----------------------REPORT START----------------------', color='cyan')

    actual_pnls_demo = [float(x) for x in results_df['actual_pnls'].iloc[round(len(results_df) / 2)]]
    max_depth = len(actual_pnls_demo)

    for i in range(1, max_depth):
        results = []
        for _, row in results_df.iterrows():
            actual_pnls = [float(x) for x in row['actual_pnls']]
            predicted_pnls = [float(x) for x in row['predicted_pnls']]

            # Ensure all predicted pnls are above the smaller threshold (consistent direction)
            smaller_condition = all([
                predicted_pnls[x] > smaller_threshold if predicted_pnls[0] > 0
                else predicted_pnls[x] < -smaller_threshold
                for x in range(i)
            ]) if smaller_threshold is not None else True

            # Compute the average of the predicted PNLs up to current depth
            avg_prediction = sum(predicted_pnls[:i]) / i

            # Check main trade condition
            if abs(avg_prediction) > (threshold or 0) and smaller_condition:

                direction = "LONG" if avg_prediction > 0 else "SHORT"
                net = abs(actual_pnls[i]) if ((actual_pnls[i]>0 and direction == 'LONG') or (actual_pnls[i]<0 and direction == 'SHORT')) else - abs(actual_pnls[i])
                # Stop-loss enforcement
                if stop_loss is not None:
                    if net < stop_loss: net = stop_loss

                # Target profit enforcement (we take the target if it's exceeded)
                if target_profit is not None:
                    if net > target_profit: net = target_profit



                new_obj = {
                    'net': net,
                    'current_depth': i,
                    'direction': direction,
                }
                results.append(new_obj)

        results_updated = pd.DataFrame(results)

        if results_updated.empty:
            if print_info:printc(f'No valid trades for depth {i}', color='red')
            continue

        # Calculate net values for all scenarios
        total_net = results_updated['net'].sum()


        # Calculate average net per trade for all scenarios
        total_cases = len(results_updated)
        avg_net= total_net / total_cases if total_cases != 0 else 0


        # Calculate win rate for all scenarios
        win_rate = len([x for x in results_updated['net'] if x > 0]) / total_cases if total_cases != 0 else 0

        max_profit = results_updated['net'].max()

        min_profit = results_updated['net'].min()

        new_obj = {
            'depth': i,
            'net': total_net,
            'avg': avg_net,
            'cases': total_cases,
            'win rate': win_rate,
            'max': max_profit,
            'min': min_profit,
            'params': {'threshold':threshold, 'smaller_threshold':smaller_threshold, 'sl':stop_loss, 'tp':target_profit}
        }
        df_to_return = uiui.append(df_to_return, new_obj)
        if print_info:printc(
            f'Using depth {i} | Threshold: {threshold} | Small Threshold: {smaller_threshold} | Stop-Loss: {stop_loss} | Target Profit: {target_profit}\n'
            f'\tNet : {total_net} | Total Cases: {total_cases} | Avg Net: {avg_net} | Win Rate: {win_rate:.2%} | Max: {max_profit} | Min: {min_profit}\n',
            color='cyan'
        )

    if print_info:printc('-----------------------REPORT END-----------------------', color='cyan')
    if print_info:print('\n\n\n\n\n')
    return  df_to_return

# Run function for different thresholds and stop-loss / target conditions
all_available_thresholds = [None, 0.5, 1, 1.5, 2, 2.5, 3]
all_available_small_thresholds = [None, 0.05, 0.1, 0.25, 0.5]
all_stop_losses = [None,-1, -1.5, -2]  # Different stop-loss settings
all_target_profits = [None, 0.5, 1, 1.5, 2, 3, 5]  # Different target profit settings
large_df = pd.DataFrame(columns=['depth', 'net', 'avg', 'cases', 'win rate', 'max', 'min', 'params'])
for x in all_available_thresholds:
    for y in all_available_small_thresholds:
        for stop in all_stop_losses:
            for target in all_target_profits:
                df = models_combined_custom_condition_georgios(
                    threshold=x, smaller_threshold=y, stop_loss=stop, target_profit=target
                )
                large_df = uiui.append(large_df, df)

print(large_df.sort_values(['net', 'win rate'], ascending=[False,  False]))


'''
Condition for trade enter:
pnls that agree in count > threshold
AND
pnls that agree> threshold
'''
def models_combined_custom_condition_spyros(count_thrshold=1, at_least_threshold=None, stop_loss=None, target_profit=None, print_info=False):
    def majority_check(numbers):
        positive_count = sum(1 for num in numbers if num > 0)
        negative_count = sum(1 for num in numbers if num < 0)
        if positive_count >= count_thrshold:
            return True, "LONG"
        elif negative_count >=count_thrshold:
            return True, "SHORT"
        else:
            return False, "none"

    df_to_return = pd.DataFrame(columns=['depth', 'net', 'avg', 'cases', 'win rate', 'max', 'min', 'params'])
    if print_info:printc(f'Below follows a standard time trading analysis (with simulated stop-loss & target system) for each depth')
    if print_info:printc('----------------------REPORT START----------------------', color='cyan')

    actual_pnls_demo = [float(x) for x in results_df['actual_pnls'].iloc[round(len(results_df) / 2)]]
    max_depth = len(actual_pnls_demo)

    for i in range(3, max_depth):
        results = []
        for _, row in results_df.iterrows():
            actual_pnls = [float(x) for x in row['actual_pnls']]
            predicted_pnls = [float(x) for x in row['predicted_pnls']]

            count_condition, direction = majority_check(predicted_pnls)
            if direction == 'SHORT':
                if at_least_threshold is None : smaller_condition = True
                else:
                    if len([x for x in predicted_pnls if x < -at_least_threshold]) >= count_thrshold:
                        smaller_condition = True
                    else:
                        smaller_condition = False
            if direction == 'LONG':
                if at_least_threshold is None: smaller_condition = True
                else:
                    if len([x for x in predicted_pnls if x > at_least_threshold]) >= count_thrshold:
                        smaller_condition = True
                    else:smaller_condition = False
            if direction == 'none':
                smaller_condition = False


            # Check main trade condition
            if smaller_condition and count_condition:
                net = abs(actual_pnls[i]) if ((actual_pnls[i]>0 and direction == 'LONG') or (actual_pnls[i]<0 and direction == 'SHORT')) else - abs(actual_pnls[i])
                # Stop-loss enforcement
                if stop_loss is not None:
                    if net < stop_loss: net = stop_loss

                # Target profit enforcement (we take the target if it's exceeded)
                if target_profit is not None:
                    if net > target_profit: net = target_profit



                new_obj = {
                    'net': net,
                    'current_depth': i,
                    'direction': direction,
                }
                results.append(new_obj)

        results_updated = pd.DataFrame(results)

        if results_updated.empty:
            if print_info:printc(f'No valid trades for depth {i}', color='red')
            continue

        # Calculate net values for all scenarios
        total_net = results_updated['net'].sum()


        # Calculate average net per trade for all scenarios
        total_cases = len(results_updated)
        avg_net= total_net / total_cases if total_cases != 0 else 0


        # Calculate win rate for all scenarios
        win_rate = len([x for x in results_updated['net'] if x > 0]) / total_cases if total_cases != 0 else 0

        max_profit = results_updated['net'].max()

        min_profit = results_updated['net'].min()

        new_obj = {
            'depth': i,
            'net': total_net,
            'avg': avg_net,
            'cases': total_cases,
            'win rate': win_rate,
            'max': max_profit,
            'min': min_profit,
            'params': {'count_threshold':count_thrshold, 'at_least_threshold':at_least_threshold, 'sl':stop_loss, 'tp':target_profit}
        }
        df_to_return = uiui.append(df_to_return, new_obj)
        if print_info:printc(
            f'Using depth {i} | count_threshold: {count_thrshold} | at_least_threshold: {at_least_threshold} | Stop-Loss: {stop_loss} | Target Profit: {target_profit}\n'
            f'\tNet : {total_net} | Total Cases: {total_cases} | Avg Net: {avg_net} | Win Rate: {win_rate:.2%} | Max: {max_profit} | Min: {min_profit}\n',
            color='cyan'
        )

    if print_info:printc('-----------------------REPORT END-----------------------', color='cyan')
    if print_info:print('\n\n\n\n\n')
    return  df_to_return

# Run function for different thresholds and stop-loss / target conditions
all_available_count_thresholds = [1, 2, 3, 4, 5]
all_available_small_thresholds = [None, 0.5, 1, 1.5, 2, 2.5, 3]
all_stop_losses = [None,-1, -1.5, -2]  # Different stop-loss settings
all_target_profits = [None, 0.5, 1, 1.5, 2, 3, 5]   # Different target profit settings
large_df1 = pd.DataFrame(columns=['depth', 'net', 'avg', 'cases', 'win rate', 'max', 'min', 'params'])
for x in all_available_count_thresholds:
    for y in all_available_small_thresholds:
        for stop in all_stop_losses:
            for target in all_target_profits:
                df = models_combined_custom_condition_spyros(
                    count_thrshold=x, at_least_threshold=y, stop_loss=stop, target_profit=target
                )
                large_df1 = uiui.append(large_df1, df)

print(large_df1.sort_values(['net', 'win rate'], ascending=[False,  False]))


ULTRA_LARGE_DF = pd.concat([large_df, large_df1])
#print win rate range, avg profit range and net range:
printc(f'Win rate range: {ULTRA_LARGE_DF["win rate"].min()} - {ULTRA_LARGE_DF["win rate"].max()}')
printc(f'Avg profit range: {ULTRA_LARGE_DF["avg"].min()} - {ULTRA_LARGE_DF["avg"].max()}')
#find me the row where all of net, avg, and win rate got simultaneoiusly their highest value as combination possible


# print(ULTRA_LARGE_DF.sort_values(['net', 'win rate'], ascending=[False,  False]))
# ULTRA_LARGE_DF.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA__macd_hist_stochk_atr_adx_mfi_RESULTS.csv', index=False)
# Normalize the columns
ULTRA_LARGE_DF['net_norm'] = (ULTRA_LARGE_DF['net'] - ULTRA_LARGE_DF['net'].min()) / (ULTRA_LARGE_DF['net'].max() - ULTRA_LARGE_DF['net'].min())
ULTRA_LARGE_DF['avg_norm'] = (ULTRA_LARGE_DF['avg'] - ULTRA_LARGE_DF['avg'].min()) / (ULTRA_LARGE_DF['avg'].max() - ULTRA_LARGE_DF['avg'].min())
ULTRA_LARGE_DF['win_rate_norm'] = (ULTRA_LARGE_DF['win rate'] - ULTRA_LARGE_DF['win rate'].min()) / (ULTRA_LARGE_DF['win rate'].max() - ULTRA_LARGE_DF['win rate'].min())

# Calculate the combined score
ULTRA_LARGE_DF['combined_score'] = ULTRA_LARGE_DF['net_norm'] + ULTRA_LARGE_DF['avg_norm'] + ULTRA_LARGE_DF['win_rate_norm']

# Find the row with the highest combined score
best_combination_row = ULTRA_LARGE_DF.loc[ULTRA_LARGE_DF['combined_score'].idxmax()]
print(best_combination_row)

