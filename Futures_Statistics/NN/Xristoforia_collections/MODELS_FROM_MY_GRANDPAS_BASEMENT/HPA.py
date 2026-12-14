import ast
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import *
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import SupportiveFunctions
ANH = ANH_backTest()
TAKEOUTS = [75,25,0] # [50,25,25]
COMMON_WAVES = [0.5, 0.75, 1, 1.5, 2, 2.5, 3, 5]

def replace_none_with_array(value):
    if value is None:
        return np.array([None, None])
    return value

def round_down_to_allowed(x, allowed_values=COMMON_WAVES):
    # Sort allowed values ascending (just in case)
    allowed_values = sorted(allowed_values)
    # Filter values less than or equal to x
    candidates = [v for v in allowed_values if v <= x]
    if not candidates:
        # If no allowed value <= x, return smallest allowed value or None
        return 0  # or None if you prefer
    return max(candidates)

def calculate_cases(targets, actual, debug_statements=False):
    def printtt(mssg, debug_statements=debug_statements):
        if debug_statements:
            print(f'\t\t{mssg}')


    if targets[0] > actual:
        printtt(f'Nothing happened, target {targets[0]} is greater than actual {actual}.')
        return 'irrelevant'

    if actual >= targets[-1]:
        printtt(f'Auto extreme case, actual bigger than the last target: {actual} > {targets[-1]}.')
        return 'extreme'

    if actual >= targets[0] and actual < targets[-1]:
        printtt(f'Not extreme case')
        for i in range(1, len(targets)):
            if actual <=targets[i]:
                printtt(f'Actual {actual} is between targets {targets[i-1]} and {targets[i]}.')
                case = i - 1
                return f'returns to open' if case==0 else f'retraces to {case}'
            else:
                printtt(f'Actual {actual} is not between targets {targets[i-1]} and {targets[i]}.')


    printtt(f'Actual {actual} is not between any targets (targets: {targets}). No case found.')
    raise

def calculate_NOOH_EXPRESS_3_CASES(targets, actual, takeouts=TAKEOUTS, debug_statements=False):

    case = calculate_cases(targets, actual, debug_statements=debug_statements)
    targets_used = [x for x in range(len(targets))]
    if case == 'irrelevant':
        return case, 0
    if case == 'extreme':
        if len(targets) == 2:
            return case, targets[0] * takeouts[0] / 100 + targets[1] * takeouts[1] / 100 - targets[1]
        return case, targets[0] * takeouts[0] / 100 + targets[1] * takeouts[1] / 100 + targets[2] * takeouts[2] / 100 - targets[2]
    if case == 'returns to open':
        return case, targets[0] * takeouts[0] / 100
    if 'retraces' in case:  # e.g. 'retraces to 1'
        case_num = int(case.split('retraces to ')[-1])
        remaining_cases = targets_used[1:-1]  # Flatten the list
        if debug_statements:
            print(f'Case {case} [{case_num}] found, remaining cases: {remaining_cases}')
        if case_num in remaining_cases:
            if case_num == 1:  # Returns to first
                return case, targets[0] * takeouts[0] / 100 + targets[1] * takeouts[1] / 100 + targets[0] * (
                            sum(takeouts) - takeouts[0] - takeouts[1]) / 100 - targets[0]
            elif case_num == 2:  # Returns to second
                return case, targets[0] * takeouts[0] / 100 + targets[1] * takeouts[1] / 100 + targets[2] * takeouts[
                    2] / 100 + targets[1] * (sum(takeouts) - takeouts[0] - takeouts[1] - takeouts[2]) / 100 - targets[1]
        else:
            print(f'nothing was found')
    raise ValueError(f'Unknown case: {case}. Expected "irrelevant", "extreme", "returns to open" or "retraces to X".')
class HedgePredictionsAnalysis:

    def __init__(self, csv:pd.DataFrame, predictions_column='predictions', actuals_columns='actuals', using_targets=3,bin_interpretation='argmax', custom_threshold=0.9, coin_col='coin'):
        self.df = csv.copy()
        self.columns = self.df.columns
        self.coin_col = coin_col
        rows_to_drop = self.df.apply(lambda row: all(row[column] == column for column in self.columns), axis=1)
        # Drop the identified rows
        self.df = self.df[~rows_to_drop].reset_index(drop=True)
        self.predictions_column = predictions_column
        self.actuals_columns = actuals_columns
        self.df[self.predictions_column] = self.df[self.predictions_column].apply(replace_none_with_array)
        print(f'Example:\n{self.df[[self.predictions_column, self.actuals_columns]].head(10)}')
        self.using_targets = using_targets

        self.predictions_type = self.recognise_classified_predictions()
        self.analysed_predictions_column = f'{self.predictions_column}_analysed'
        self.analysed_actuals_column = f'{self.actuals_columns}_analysed'
        print(f'type is : {self.predictions_type}')
        self.custom_threshold = custom_threshold
        if self.predictions_type != 'ok':
            if self.predictions_type == 'classified':
                self.df[self.analysed_predictions_column] = self.df[self.predictions_column].apply(self.extract_prediction_list_from_dicts)
                self.df[self.analysed_actuals_column] = self.df[self.actuals_columns].apply(self.extract_actual_list_from_dicts)
            elif self.predictions_type == 'bin_classified':

                self.df[self.analysed_predictions_column] = self.df[self.predictions_column].apply(
                    lambda row: self.extract_bin_classified_predictions(row, bin_interpretation=bin_interpretation)  # or 'max'
                )
                self.df[self.analysed_actuals_column] = self.df[self.actuals_columns].apply(
                    self.extract_actual_list_from_dicts)
        else:
            self.df[self.analysed_predictions_column] = self.df[self.predictions_column]
            self.df[self.analysed_actuals_column] = self.df[self.actuals_columns]

        printc(f'HedgePredictionsAnalysis initialized with predictions type: {self.predictions_type}', 'green')
        printc(f'HPA initialized with {len(self.df)} rows.preview:\n{self.df.head(10)}', 'green')

    def extract_prediction_list_from_dicts(self, row):
        if isinstance(row, str):  # If the row is a string, evaluate it
            try:
                row = eval(row, {"array": np.array, "nan": np.nan})
            except Exception as e:
                raise ValueError(f"Error evaluating row: {e}\n{row}\n{type(row)}")
        if row is None:  # Handle None values
            return [np.array([None, None])]

        extracted_predictions = []
        for item in row:
            if 'prediction' in item:
                prediction = item['prediction']
                if prediction is None:  # Handle NoneType predictions
                    extracted_predictions.append(np.array([None, None]))
                elif isinstance(prediction, dict):
                    extracted_predictions.append(list(prediction.values()))
                elif isinstance(prediction, np.ndarray):
                    extracted_predictions.append(prediction.tolist())
                else:
                    raise ValueError(f"Unsupported prediction type: {type(prediction)}")
            else:
                extracted_predictions.append(np.array([None, None]))

        return extracted_predictions

    def extract_actual_list_from_dicts(self, row):
        if isinstance(row, str):  # If the row is a string, evaluate it
            try:
                row = eval(row, {"array": np.array, "np": np})  # Include np in the evaluation context
            except Exception as e:
                raise ValueError(f"Error evaluating actuals column: {e}\n{row}\n{type(row)}")
        if row is None:  # Handle None values
            return [np.array([None, None])]
        return [list(item['actual']) if 'actual' in item else np.array([None, None]) for item in row]

    def extract_bin_classified_predictions(self, row, bin_interpretation='argmax'):
        if isinstance(row, str):  # If the row is a string, evaluate it
            try:
                row = eval(row, {"array": np.array, "nan": np.nan})  # Include np.nan in the evaluation context
            except Exception as e:
                raise ValueError(f"Error evaluating predictions column: {e}\n{row}\n{type(row)}")
        if row is None:  # Handle None values
            return np.array([None] * 12)

        predictions = []
        for item in row:
            if 'prediction' in item and item['prediction'] is not None:
                prediction_dict = item['prediction']
                # Check if all values in the prediction are nan
                if all(np.isnan(value) for value in prediction_dict.values()):
                    predictions.append(np.nan)  # Set the value for the timeframe to nan
                else:
                    if bin_interpretation == 'argmax':
                        # Weighted sum: bin * probability
                        value = sum(bin * prob for bin, prob in prediction_dict.items())
                    elif bin_interpretation == 'max':
                        # Bin with the highest probability
                        value = max(prediction_dict, key=prediction_dict.get)
                    elif bin_interpretation == 'custom_threshold':
                        # Custom mode: exclude bin 0.0 if its probability is less than 0.9
                        if prediction_dict.get(0.0, 0) < self.custom_threshold:
                            value = max((bin for bin in prediction_dict if bin != 0.0), key=prediction_dict.get)
                        else:
                            value = 0.0
                    elif bin_interpretation == 'custom_argmax':
                        # Custom argmax mode: exclude bin 0.0 if its probability is below the threshold
                        if prediction_dict.get(0.0, 0) < self.custom_threshold:
                            filtered_probs = {bin: prob for bin, prob in prediction_dict.items() if bin != 0.0}
                            total_prob = sum(filtered_probs.values())
                            rebased_probs = {bin: prob / total_prob for bin, prob in filtered_probs.items()}
                            value = max(rebased_probs, key=rebased_probs.get)  # Apply argmax to rebased probabilities
                        else:
                            value = 0.0
                    elif bin_interpretation == 'custom_max':
                        # Custom max mode: exclude bin 0.0 and rebase probabilities
                        filtered_probs = {bin: prob for bin, prob in prediction_dict.items() if bin != 0.0}
                        total_prob = sum(filtered_probs.values())
                        rebased_probs = {bin: prob / total_prob for bin, prob in filtered_probs.items()}
                        value = max(rebased_probs, key=rebased_probs.get)  # Select bin with highest rebased probability
                    else:
                        raise ValueError(f"Unknown bin_interpretation: {bin_interpretation}")
                    predictions.append(value)
            else:
                predictions.append(None)  # Handle missing or None predictions

        # Ensure 12 values
        return np.array(predictions[:12] + [None] * (12 - len(predictions)))

    def recognise_what_dict(self, these_predictions: dict):
        # Check if the dictionary contains 'timeframe' and 'prediction' keys
        if 'timeframe' in these_predictions and 'prediction' in these_predictions:
            prediction_values = these_predictions['prediction']
            # Handle numeric values for 'bin_classified'
            if isinstance(prediction_values, dict) and all(
                    isinstance(value, (int, float)) for value in prediction_values.values()):
                return 'bin_classified'
            # Handle numpy.ndarray for 'classified'
            elif isinstance(prediction_values, np.ndarray):
                return 'classified'
            else:
                raise ValueError(f"Unknown prediction format in 'prediction': {prediction_values}")
        else:
            raise ValueError(f"Unknown dictionary format: {these_predictions}")

    def recognise_classified_predictions(self):
        # Select middle sample
        sample = int(len(self.df) / 2)
        these_predictions = self.df[self.predictions_column].iloc[sample]
        print(f'example chosen: {these_predictions}')

        if isinstance(these_predictions, list) or isinstance(these_predictions, tuple) or isinstance(these_predictions, np.ndarray):
            if isinstance(these_predictions[0], list) or isinstance(these_predictions[0], np.ndarray) or isinstance(these_predictions[0], tuple):
                return 'ok'
        if isinstance(these_predictions, str):
            # Evaluate column
            try:
                these_predictions = eval(these_predictions, {"array": np.array, "nan": np.nan})
            except Exception as e:
                raise ValueError(
                    f"Error evaluating predictions column: {e}\n{these_predictions}\n{type(these_predictions)}")

        if isinstance(these_predictions, list) or isinstance(these_predictions, tuple) or isinstance(these_predictions,
                                                                                                     np.ndarray):
            if isinstance(these_predictions[0], dict):
                return self.recognise_what_dict(these_predictions[0])
            elif isinstance(these_predictions[0], np.ndarray) or isinstance(these_predictions[0], list) or isinstance(these_predictions[0], tuple):
                return 'classified'
            else:
                raise ValueError(f"Unknown prediction format: {these_predictions[0]}")
        else:
            raise ValueError(f"Unknown prediction format: {these_predictions}")

    def analyse_timeframes_distinct_abstract(self):
        all_data_collected = {}
        timeframes = self.df['predictive_horizons'].unique()
        if isinstance(timeframes, list) or isinstance(timeframes, np.ndarray) or isinstance(timeframes, tuple):
            if len(timeframes) > 1:
                raise ValueError("Timeframes should be distinct, but multiple timeframes found.")
            timeframes = timeframes[0]
        else:
            timeframes = timeframes
        timeframes = eval(timeframes)
        print(f'timeframes: {timeframes}')
        timeframes = [int(x) for x in timeframes]  # Ensure timeframes are integers
        for timeframe in timeframes:
            all_cases = 0
            nan_or_zero_pred_cases = 0
            cases = {}
            cases_net_estimation = {}
            all_cases_descriptions = ['irrelevant', 'extreme', 'returns to open'] + [f'retraces to {i+1}' for i in range(self.using_targets-2)]
            for case in all_cases_descriptions:
                cases[case] = 0
                cases_net_estimation[case] = 0
                # print(f'DICTS FOR CASE : {case} : INITIALIZED')


            printc(f'About timeframe : {timeframe}', 'green')
            # Correct way to iterate over rows and extract 3rd value from each prediction in the list
            all_predictions = []
            all_actuals = []
            pbar = tqdm(total=len(self.df), desc=f'Collecting and analysing predictions and actuals for timeframe {timeframe}')
            for _, row in self.df.iterrows():
                # print(f'about row: {_}')
                pbar.update(1)
                all_cases +=1
                predictions_list = row[self.analysed_predictions_column]
                # print(predictions_list)
                # print(timeframe)
                these_predictions = predictions_list['prediction'][timeframe-1] if isinstance(predictions_list, dict) else predictions_list[timeframe-1]
                # print(these_predictions)
                if isinstance(these_predictions, list) or isinstance(these_predictions, tuple) or isinstance(these_predictions, np.ndarray):
                    these_predictions = these_predictions[0]
                if these_predictions is not None:
                    these_predictions = round_down_to_allowed(these_predictions)
                else:
                    nan_or_zero_pred_cases+=1
                    # print(f'\tskipped for None')
                    continue
                if these_predictions == 0:
                    nan_or_zero_pred_cases+=1
                    # print(f'\tskipped for zero')
                    continue
                all_predictions.append(these_predictions)
                # print(f'\tappended')

                actuals_list = row[self.analysed_actuals_column]
                these_actuals = actuals_list['actual'][timeframe - 1] if isinstance(actuals_list, dict) else actuals_list[timeframe - 1]
                if isinstance(these_actuals, list) or isinstance(these_actuals, tuple) or isinstance(these_actuals, np.ndarray):
                    these_actuals = these_actuals[0]
                all_actuals.append(these_actuals)

                case, expected_net = calculate_NOOH_EXPRESS_3_CASES(targets=[these_predictions*i for i in range(1, self.using_targets+1)], actual=these_actuals, takeouts=TAKEOUTS)
                cases[case] += 1
                cases_net_estimation[case] += expected_net

            printc(f'\nAnalysis [DONE] for timeframe {timeframe}: ', 'green')
            printc(f' Out of all possible : {all_cases} cases, {nan_or_zero_pred_cases} cases were skipped due to NaN or zero predictions.', 'yellow')
            all_cases = sum(cases.values())
            for case in all_cases_descriptions:
                if case != 'irrelevant':
                    printc(f'\tCase {case}: {cases[case]} cases, which is {cases[case]/(all_cases-cases['irrelevant'])*100}% of all cases, net estimation: {cases_net_estimation[case]}', 'green')
                else:
                    printc(f'\tIrrelevant cases : {cases[case]} cases, net estimation can\'t be calculated.', 'green')
            printc(f'Total net: {sum(cases_net_estimation.values())}', 'green')
            all_data_collected[timeframe] = {'all_predictions': all_predictions, 'all_actuals': all_actuals, 'cases': cases, 'cases_net_estimation': cases_net_estimation}

        return all_data_collected

    def analyse_timeframes_distinct_exact(self):

        this_range = self.df['tested_on'].iloc[0]
        test_start = this_range.split(' to ')[0]
        this_range = self.df['tested_on'].iloc[-1]
        test_end = this_range.split(' to ')[-1]
        coin = self.df[self.coin_col].iloc[0]

        data_df = mdfc.get_ohlcv_data(coin=coin, start_date=test_start, end_date=test_end, get_from_foldr=True)


        all_data_collected = {}
        timeframes = self.df['predictive_horizons'].unique()
        if isinstance(timeframes, list) or isinstance(timeframes, np.ndarray) or isinstance(timeframes, tuple):
            if len(timeframes) > 1:
                raise ValueError("Timeframes should be distinct, but multiple timeframes found.")
            timeframes = timeframes[0]
        else:
            timeframes = timeframes
        timeframes = eval(timeframes)
        print(f'timeframes: {timeframes}')
        timeframes = [int(x) for x in timeframes]  # Ensure timeframes are integers
        for timeframe in timeframes:
            all_cases = 0
            nan_or_zero_pred_cases = 0
            all_cases  = []
            all_pnls = []

            printc(f'About timeframe : {timeframe}', 'green')
            # Correct way to iterate over rows and extract 3rd value from each prediction in the list
            all_predictions = []
            all_actuals = []
            pbar = tqdm(total=len(self.df),
                        desc=f'Collecting and analysing predictions and actuals for timeframe {timeframe}')
            for _, row in self.df.iterrows():
                # print(f'about row: {_}')
                pbar.update(1)
                predictions_list = row[self.analysed_predictions_column]
                # print(predictions_list)
                # print(timeframe)
                these_predictions = predictions_list['prediction'][timeframe - 1] if isinstance(predictions_list,
                                                                                                dict) else \
                predictions_list[timeframe - 1]
                # print(these_predictions)
                if isinstance(these_predictions, list) or isinstance(these_predictions, tuple) or isinstance(
                        these_predictions, np.ndarray):
                    these_predictions = these_predictions[0]
                if these_predictions is not None:
                    these_predictions = round_down_to_allowed(these_predictions)
                else:
                    nan_or_zero_pred_cases += 1
                    # print(f'\tskipped for None')
                    continue
                if these_predictions == 0:
                    nan_or_zero_pred_cases += 1
                    # print(f'\tskipped for zero')
                    continue
                all_predictions.append(these_predictions)
                # print(f'\tappended')

                actuals_list = row[self.analysed_actuals_column]
                these_actuals = actuals_list['actual'][timeframe - 1] if isinstance(actuals_list, dict) else \
                actuals_list[timeframe - 1]
                if isinstance(these_actuals, list) or isinstance(these_actuals, tuple) or isinstance(these_actuals,
                                                                                                     np.ndarray):
                    these_actuals = these_actuals[0]
                all_actuals.append(these_actuals)


                this_data_df = data_df[((data_df['timestamp'] >= row['tested_on'].split(' to ')[0]) &(data_df['timestamp']<=uiui.add_time(timestamp=row['tested_on'].split(' to ')[0], n=timeframe, mode='hour')))] # <= row['tested_on'].split(' to ')[-1]))]
                pnl, _, case = ANH.NOOH_express(df=this_data_df, targets= [these_predictions * i for i in range(1, self.using_targets + 1)], takeouts=TAKEOUTS)
                all_cases.append(case)
                all_pnls.append(pnl)

            printc(f'\nAnalysis [DONE] for timeframe {timeframe}: ', 'green')
            printc(
                f' Out of all possible : {all_cases} cases, {nan_or_zero_pred_cases} cases were skipped due to NaN or zero predictions.',
                'yellow')
            uniq_cases = list(set(all_cases))  # Get unique cases
            cases_count = {case: all_cases.count(case) for case in uniq_cases}  # Count occurrences of each case
            cases_net_estimation = {case: sum(pnl for case_, pnl in zip(all_cases, all_pnls) if case_ == case) for case in
                                    uniq_cases}  # Calculate net estimation
            for case in uniq_cases:
                total_cases = sum(cases_count.values())
                percentage = (cases_count[case] / total_cases * 100) if total_cases > 0 else 0
                printc(
                    f'\tCase {case}: {cases_count[case]} cases, which is {percentage:.2f}% of all cases, net estimation: {cases_net_estimation[case]}',
                    'green'
                )

            printc(f'Total net: {sum(cases_net_estimation.values())}', 'green')


            all_data_collected[timeframe] = {
                'all_predictions': all_predictions,
                'all_actuals': all_actuals,
                'cases': cases_count,
                'cases_net_estimation': cases_net_estimation
            }

        return all_data_collected

    def analyse_exact(self):
        this_range = self.df['tested_on'].iloc[0]
        test_start = this_range.split(' to ')[0]
        this_range = self.df['tested_on'].iloc[-1]
        test_end = this_range.split(' to ')[-1]
        coin = self.df[self.coin_col].iloc[0]
        data_df = mdfc.get_ohlcv_data(coin=coin, start_date=test_start, end_date=test_end, get_from_foldr=True)
        timeframes = self.df['predictive_horizons'].unique()
        if isinstance(timeframes, list) or isinstance(timeframes, np.ndarray) or isinstance(timeframes, tuple):
            if len(timeframes) > 1:
                raise ValueError("Timeframes should be distinct, but multiple timeframes found.")
            timeframes = timeframes[0]
        else:
            timeframes = timeframes
        timeframes = eval(timeframes)
        print(f'timeframes: {timeframes}')
        timeframes = [int(x) for x in timeframes]  # Ensure timeframes are integers
        nan_or_zero_pred_cases = 0
        all_cases = []
        all_pnls = []
        all_start_days = []
        case_targets = {case: [] for case in
                        ['out of range', 'extreme', 'returns to open'] + [f'retraces to {i + 1}' for i in
                                                                        range(self.using_targets - 2)]}

        pbar = tqdm(total=len(self.df), desc=f'Collecting and analysing predictions')
        for _, row in self.df.iterrows():
            pbar.update(1)
            predictions_list = row[self.analysed_predictions_column]
            # print(len(row[self.predictions_column]))
            # print(row[self.predictions_column])
            predictions_1 = []
            for timeframe in timeframes:
                #CHANGE
                # these_predictions = predictions_list['prediction'][timeframe - 1] if isinstance(predictions_list,
                #                                                                                 dict) else predictions_list[timeframe - 1]
                try:
                    #ADDED _CHANGE
                    these_predictions = row[self.predictions_column][timeframe-1]
                    # print(these_predictions)
                    if isinstance(these_predictions, list) or isinstance(these_predictions, tuple) or isinstance(

                            these_predictions, np.ndarray):
                        these_predictions = these_predictions[0]
                    if these_predictions is not None:
                        these_predictions = these_predictions

                    else:
                        nan_or_zero_pred_cases += 1
                        continue
                    if these_predictions == 0 or np.isnan(these_predictions):
                        nan_or_zero_pred_cases += 1
                        continue
                    predictions_1.append(these_predictions)
                except:
                    pass



            this_data_df = data_df[((data_df['timestamp'] >= row['tested_on'].split(' to ')[0]) & (
                        data_df['timestamp'] <= row['tested_on'].split(' to ')[-1]))]
            if predictions_1 is None or len(predictions_1) ==0:
                continue
            selected_targets = max(predictions_1)
            if self.predictions_type == 'classified':
                if selected_targets < 1:
                    continue
            elif self.predictions_type == 'bin_classified':
                if selected_targets < 1:
                    continue

            pnl, _, case = ANH.NOOH_express(df=this_data_df,
                                            targets=[selected_targets * i for i in range(1, self.using_targets + 1)],
                                            takeouts=TAKEOUTS)
            all_cases.append(case)
            all_pnls.append(pnl)
            all_start_days.append(row['test_start'])
            case_targets[case].append(selected_targets)
            # print(
            #     f'targets : {[selected_targets * i for i in range(1, self.using_targets + 1)]}, case: {case}, pnl: {pnl}')
        printc(f'\nAnalysis [DONE] [MIXED TIMEFRAMES]: ', 'green')
        printc(
            f' Out of all possible : {all_cases} cases, {nan_or_zero_pred_cases} cases were skipped due to NaN or zero predictions.',
            'yellow')
        uniq_cases = list(set(all_cases))  # Get unique cases
        cases_count = {case: all_cases.count(case) for case in uniq_cases}  # Count occurrences of each case
        cases_net_estimation = {case: sum(pnl for case_, pnl in zip(all_cases, all_pnls) if case_ == case) for case in
                                uniq_cases}  # Calculate net estimation

        for case in uniq_cases:
            total_cases = sum(cases_count.values())
            percentage = (cases_count[case] / total_cases * 100) if total_cases > 0 else 0
            unique_targets = list(set(case_targets[case]))
            printc(
                f'\tCase {case}: {cases_count[case]} cases, which is {percentage:.2f}% of all cases, net estimation: {cases_net_estimation[case]}',
                'green'
            )
            printc(f'\t\tUnique targets for case {case}: {unique_targets}', 'blue')
            for target in unique_targets:
                target_count = case_targets[case].count(target)
                target_percentage = (target_count / cases_count[case] * 100) if cases_count[case] > 0 else 0
                printc(f'\t\t\tTarget {target}: {target_count} cases, {target_percentage:.2f}% of case {case}', 'blue')
        print(f'total net: {sum(cases_net_estimation.values())}, total cases: {len(all_cases)}')
        all_cases_without_out_of_range = [case for case in all_cases if case != 'out of range']
        won_cases = sum(1 for case in all_cases_without_out_of_range if case != 'extreme')
        lost_cases = sum(1 for case in all_cases_without_out_of_range if case == 'extreme')
        print(f'Total winrate: {won_cases / len(all_cases_without_out_of_range) * 100:.2f}% ({won_cases} won, {lost_cases} lost)')
        # Original plot: Total Net Over Trades
        total_net = np.cumsum([0] + all_pnls)
        plt.figure(figsize=(12, 6))
        plt.plot(total_net, label='Total Net', marker='o')
        plt.title('Total Net Over Trades')
        plt.xlabel('Trade Number')
        plt.ylabel('Value')
        plt.legend()
        plt.grid()
        plt.show()

        # Ensure all_start_days is in datetime format
        all_start_days = pd.to_datetime(all_start_days)

        # Create a DataFrame
        data = pd.DataFrame({'start_days': all_start_days, 'pnls': all_pnls})

        # Aggregate by day
        data['day'] = data['start_days'].dt.date
        daily_pnls = data.groupby('day')['pnls'].sum()
        cumulative_daily_pnls = np.cumsum(daily_pnls)
        compounding_daily_pnls = np.cumprod(1 + daily_pnls / 100)  # Assuming PnL is percentage-based

        # Plot cumulative and compounding daily PnLs
        plt.figure(figsize=(12, 6))
        plt.plot(cumulative_daily_pnls, label='Cumulative Daily PnLs', marker='x')
        plt.title('Daily Cumulative PnLs')
        plt.xlabel('Day')
        plt.ylabel('PnL')
        plt.xticks(rotation=45)
        plt.legend()
        plt.grid()
        plt.show()

        # Aggregate by week
        data['week'] = data['start_days'].dt.to_period('W').apply(lambda r: r.start_time)
        weekly_pnls = data.groupby('week')['pnls'].sum()
        cumulative_weekly_pnls = np.cumsum(weekly_pnls)
        compounding_weekly_pnls = np.cumprod(1 + weekly_pnls / 100)

        # Plot cumulative and compounding weekly PnLs
        plt.figure(figsize=(12, 6))
        plt.plot(cumulative_weekly_pnls, label='Cumulative Weekly PnLs', marker='x')
        plt.title('Weekly Cumulative PnLs')
        plt.xlabel('Week')
        plt.ylabel('PnL')
        plt.xticks(rotation=45)
        plt.legend()
        plt.grid()
        plt.show()

        # Aggregate by month
        data['month'] = data['start_days'].dt.to_period('M').apply(lambda r: r.start_time)
        monthly_pnls = data.groupby('month')['pnls'].sum()
        cumulative_monthly_pnls = np.cumsum(monthly_pnls)
        compounding_monthly_pnls = np.cumprod(1 + monthly_pnls / 100)

        # Plot cumulative and compounding monthly PnLs
        plt.figure(figsize=(12, 6))
        plt.plot(cumulative_monthly_pnls, label='Cumulative Monthly PnLs', marker='x')
        plt.title('Monthly Cumulative PnLs')
        plt.xlabel('Month')
        plt.ylabel('PnL')
        plt.xticks(rotation=45)
        plt.legend()
        plt.grid()
        plt.show()







        # 'predictions': [{'timeframe': 1, 'prediction': array([0.75, 1.])},
        #                 {'timeframe': 2, 'prediction': array([2., 1.])},
        #                 {'timeframe': 3, 'prediction': array([1., 1.])},
        #                 {'timeframe': 4, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 5, 'prediction': array([0.75, 1.])},
        #                 {'timeframe': 6, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 7, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 8, 'prediction': array([2., 1.])},
        #                 {'timeframe': 9, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 10, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 11, 'prediction': array([2., 1.])},
        #                 {'timeframe': 12, 'prediction': array([1.5, 1.])}]

        # 'actuals': [{'timeframe': 1, 'actual': [0.0, 0.0]}, {'timeframe': 2, 'actual': [0.0, 0.0]},
        #             {'timeframe': 3, 'actual': [0.0, 0.0]}, {'timeframe': 4, 'actual': [1.5, 1.0]},
        #             {'timeframe': 5, 'actual': [0.0, 0.0]}, {'timeframe': 6, 'actual': [0.0, 0.0]},
        #             {'timeframe': 7, 'actual': [0.0, 0.0]}, {'timeframe': 8, 'actual': [0.0, 0.0]},
        #             {'timeframe': 9, 'actual': [0.0, 0.0]}, {'timeframe': 10, 'actual': [0.0, 0.0]},
        #             {'timeframe': 11, 'actual': [1.5, 1.0]}, {'timeframe': 12, 'actual': [0.0, 0.0]}]

    def analyse_zeroes(self):
        zeroes = {}
        non_zeroes = {}
        timeframes = self.df['predictive_horizons'].unique()
        if isinstance(timeframes, list) or isinstance(timeframes, np.ndarray) or isinstance(timeframes, tuple):
            if len(timeframes) > 1:
                raise ValueError("Timeframes should be distinct, but multiple timeframes found.")
            timeframes = timeframes[0]
        else:
            timeframes = timeframes
        timeframes = eval(timeframes)
        print(f'timeframes: {timeframes}')
        timeframes = [int(x) for x in timeframes]  # Ensure timeframes are integers
        for timeframe in timeframes:
            zeroes[timeframe]=0
            non_zeroes[timeframe] = 0
        for timeframe in timeframes:
            pbar = tqdm(total=len(self.df), desc=f'Collecting and analysing predictions')
            for _, row in self.df.iterrows():
                pbar.update(1)
                actuals_list = row[self.analysed_actuals_column]
                these_actuals = actuals_list['actual'][timeframe - 1] if isinstance(actuals_list, dict) else \
                actuals_list[timeframe - 1]
                if isinstance(these_actuals, list) or isinstance(these_actuals, tuple) or isinstance(these_actuals,
                                                                                                     np.ndarray):
                    these_actuals = these_actuals[0]
                if these_actuals ==0:
                    # print(row)
                    zeroes[timeframe]+=1
                    print(f'zero found, for timeframe {timeframe}, total zeroes: {zeroes[timeframe]}')
                else:
                    non_zeroes[timeframe] += 1



        print(zeroes)
        print(non_zeroes)








        # 'predictions': [{'timeframe': 1, 'prediction': array([0.75, 1.])},
        #                 {'timeframe': 2, 'prediction': array([2., 1.])},
        #                 {'timeframe': 3, 'prediction': array([1., 1.])},
        #                 {'timeframe': 4, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 5, 'prediction': array([0.75, 1.])},
        #                 {'timeframe': 6, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 7, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 8, 'prediction': array([2., 1.])},
        #                 {'timeframe': 9, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 10, 'prediction': array([1.5, 1.])},
        #                 {'timeframe': 11, 'prediction': array([2., 1.])},
        #                 {'timeframe': 12, 'prediction': array([1.5, 1.])}]

        # 'actuals': [{'timeframe': 1, 'actual': [0.0, 0.0]}, {'timeframe': 2, 'actual': [0.0, 0.0]},
        #             {'timeframe': 3, 'actual': [0.0, 0.0]}, {'timeframe': 4, 'actual': [1.5, 1.0]},
        #             {'timeframe': 5, 'actual': [0.0, 0.0]}, {'timeframe': 6, 'actual': [0.0, 0.0]},
        #             {'timeframe': 7, 'actual': [0.0, 0.0]}, {'timeframe': 8, 'actual': [0.0, 0.0]},
        #             {'timeframe': 9, 'actual': [0.0, 0.0]}, {'timeframe': 10, 'actual': [0.0, 0.0]},
        #             {'timeframe': 11, 'actual': [1.5, 1.0]}, {'timeframe': 12, 'actual': [0.0, 0.0]}]


# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/TSMIXER_HEDGE_NEW_DATA_ADA_350_60_REAL_TH2880_new1.csv'
# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/BIATLSTM_HEDGE_NEW_DATA_ADA_350_nexthour_CLASS_TH2880.csv'
# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/TSMIXER_HEDGE_NEW_DATA_ADA_350_60_REAL_TH2880_new1_weighted_loss.csv'
# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/TSMIXER_HEDGE_NEW_DATA_ADA_350_60_REAL_TH2880_new1_weighted_loss.csv'
# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/TSMIXER_HEDGE_NEW_DATA_ADA_350_60_REAL_TH2880_custom_lossSMOTE.csv'
# csv_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/EXPORT_YFIi_7500epLIMITED.csv'
csv_path = "C:/Users/james/Downloads/EXPORT_ALL_DAF3.csv"
df = pd.read_csv(csv_path)
target_col = 'all_predictions'
df[target_col] = df[target_col].apply(lambda x: safe_literal_eval(x))
df[target_col] = df[target_col].apply(lambda outer_list: [
    SupportiveFunctions.compute_wave_pattern_features_abstract_pct_normed_vals(values=inner_list) for i, inner_list in enumerate(outer_list)
])
print(df[target_col].head(1))
# exit()
#remove duplicate headers:
df = df.loc[:, ~df.columns.duplicated()]
# df = df[df['test_start'] >= '2024-12-30 00:00:00']
all_coins = df['for_coin'].unique()
print(f'all coins: {all_coins}')
for coin in all_coins:
    this_df = df[df['for_coin'] == coin]
    print(f'all coins in this df: {this_df["for_coin"].unique()}')
    print(f'for coin: {coin}, total rows: {len(this_df)}')
    analysis_obj = HedgePredictionsAnalysis(csv=this_df, predictions_column=target_col, actuals_columns='actuals', using_targets=3, bin_interpretation='custom_threshold', custom_threshold=0.95, coin_col='for_coin')
    # analysis_obj.analyse_timeframes_distinct_abstract_not_classified()
    # analysis_obj.analyse_timeframes_distinct_exact_not_classified()
    analysis_obj.analyse_exact()
# analysis_obj.analyse_zeroes()

# def NOOH_express(self, df, takeouts, targets, start_index=0, debug_statements=False):
#     def printtt(mssg):
#         if debug_statements:
#             print(f'\t\t{mssg}')
#     opened_hedge = False
#     trading_amount = 100
#     prices = df['close'].values if isinstance(df, pd.DataFrame) else df
#
#     # Initialize variables to avoid undefined behavior
#     current_price = prices[start_index] if start_index < len(prices) else None
#     open_price = None
#     long_amount = 0
#     short_amount = 0
#     hedge_profit = 0
#
#     for i in range(start_index, len(df)):
#         current_price = prices[i]
#         if not opened_hedge:
#             open_price = current_price
#             long_price_targets = [open_price + target * open_price / 100 for target in targets]
#             short_price_targets = [open_price - target * open_price / 100 for target in targets]
#             long_amount = trading_amount
#             short_amount = trading_amount
#             opened_hedge = True
#             hedge_profit = 0
#             short_targets_achieved = [False] * len(short_price_targets)
#             long_targets_achieved = [False] * len(long_price_targets)
#             printtt(f'opened at {open_price}, targets: {long_price_targets} (long), {short_price_targets} (short)')
#         else:
#             # Handle hedge logic (unchanged)
#             if current_price > open_price:
#                 if any(short_targets_achieved):
#                     opened_hedge = False
#                     long_realizing = (current_price - open_price) / open_price * long_amount
#                     short_realizing = (open_price - current_price) / open_price * short_amount
#                     hedge_profit += long_realizing + short_realizing
#                     printtt(f'closed at {current_price}, all profit: {hedge_profit}, returned to open')
#                     return hedge_profit, i, 'returns to open'
#
#                 for j in range(len(long_price_targets)):
#                     if current_price >= long_price_targets[j] and not long_targets_achieved[j]:
#                         if j == len(long_price_targets) - 1:
#                             long_realizing = (current_price - open_price) / open_price * long_amount
#                             short_realizing = (open_price - current_price) / open_price * short_amount
#                             hedge_profit += long_realizing + short_realizing
#                             opened_hedge = False
#                             printtt(f'closed at {current_price}, all profit: {hedge_profit}, extreme case')
#                             return hedge_profit, i, 'extreme'
#
#                         else:
#                             long_targets_achieved[j] = True
#                             long_realizing = (current_price - open_price) / open_price * takeouts[j]
#                             long_amount -= takeouts[j]
#                             hedge_profit += long_realizing
#                             printtt(f'hit [LONG] target [{j+1}] at {current_price}, realized: {long_realizing}, all profit till now: {hedge_profit}, remaining_long_amount: {long_amount}')
#                             continue
#
#                 for j in range(len(long_price_targets) - 1):
#                     if current_price < long_price_targets[j] and long_targets_achieved[j + 1]:
#                         opened_hedge = False
#                         long_realizing = (current_price - open_price) / open_price * long_amount
#                         short_realizing = (open_price - current_price) / open_price * short_amount
#                         hedge_profit += long_realizing + short_realizing
#                         printtt(f'retraced to {j+1} [LONG] at {current_price}, all profit: {hedge_profit}, long_realized: {long_realizing}, short_realized: {short_realizing}')
#                         return hedge_profit, i, f'retraces to {j+1}'
#
#             if current_price < open_price:
#                 if any(long_targets_achieved):
#                     opened_hedge = False
#                     long_realizing = (current_price - open_price) / open_price * long_amount
#                     short_realizing = (open_price - current_price) / open_price * short_amount
#                     hedge_profit += long_realizing + short_realizing
#                     printtt(f'closed at {current_price}, all profit: {hedge_profit}, returned to open')
#                     return hedge_profit, i, 'returns to open'
#
#                 for j in range(len(short_price_targets)):
#                     if current_price <= short_price_targets[j] and not short_targets_achieved[j]:
#                         if j == len(short_price_targets) - 1:
#                             long_realizing = (current_price - open_price) / open_price * long_amount
#                             short_realizing = (open_price - current_price) / open_price * short_amount
#                             hedge_profit += long_realizing + short_realizing
#                             opened_hedge = False
#                             printtt(f'closed at {current_price}, all profit: {hedge_profit}, extreme case')
#                             return hedge_profit, i, 'extreme'
#
#                         else:
#                             short_targets_achieved[j] = True
#                             short_realizing = (open_price - current_price) / open_price * takeouts[j]
#                             short_amount -= takeouts[j]
#                             hedge_profit += short_realizing
#                             printtt(f'hit [SHORT] target [{j+1}] at {current_price}, realized: {short_realizing}, all profit till now: {hedge_profit}, remaining_short_amount: {short_amount}')
#                             continue
#
#                 for j in range(len(short_price_targets) - 1):
#                     if current_price > short_price_targets[j] and short_targets_achieved[j + 1]:
#                         opened_hedge = False
#                         long_realizing = (current_price - open_price) / open_price * long_amount
#                         short_realizing = (open_price - current_price) / open_price * short_amount
#                         hedge_profit += long_realizing + short_realizing
#                         printtt(f'retraced to {j+1} [SHORT] at {current_price}, all profit: {hedge_profit}, long_realized: {long_realizing}, short_realized: {short_realizing}')
#                         return hedge_profit, i, f'retraces to {j+1}'
#
#     # Final PnL calculation for "out of range" case
#     if opened_hedge and open_price is not None:
#         final_pnl_long = (current_price - open_price) / open_price * long_amount
#         final_pnl_short = (open_price - current_price) / open_price * short_amount
#         final_pnl = final_pnl_long + final_pnl_short
#         return final_pnl + hedge_profit, len(df), 'out of range'
#     else:
#         return hedge_profit, len(df), 'out of range'


