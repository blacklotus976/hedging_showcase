import warnings
import numpy as np
import pandas as pd
from itertools import combinations

from tqdm import tqdm

pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.Wrappers import  printc, show_framework_status
show_framework_status()
from ast import literal_eval
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

class PSC():
    def __init__(self, df: pd.DataFrame, predictions_len=5):
        self.df = df
        self.predictions_len = predictions_len
        self.predictions_column = None
        for x in self.df.columns.names:
            if 'predictions' == x:
                self.predictions_column = x
                break
        self.actual_columns= None
        for x in self.df.columns.names:
            if 'actual' == x:
                self.actual_columns = x
                break

    '''SUGGESTED TO USE'''
    def manual_set_target_columns(self, prediction_columns_name: str, actual_columns_name: str)->bool:
        if prediction_columns_name not in self.df.columns:
            printc(f'Prediction column : {prediction_columns_name} not found in df\'s available columns : {self.df.columns}', 'red')
            warnings.warn(f'Prediction column : {prediction_columns_name} not found in df\'s available columns : {self.df.columns}')
            return False
        else:
            self.predictions_column = prediction_columns_name
            for column in self.df.columns:
                self.df = self.df[self.df[column] != column]
            self.df[self.predictions_column] = self.df[self.predictions_column].apply(lambda x: literal_eval(x))
        if actual_columns_name not in self.df.columns:
            printc(f'Actual column : {actual_columns_name} not found in df\'s available columns : {self.df.columns}', 'red')
            warnings.warn(f'Actual column : {actual_columns_name} not found in df\'s available columns : {self.df.columns}')
            return False
        else:
            self.actual_columns = actual_columns_name
            for column in self.df.columns:
                self.df = self.df[self.df[column] != column]
            self.df[self.actual_columns] = self.df[self.actual_columns].apply(lambda x: literal_eval(x))

        self.predictions_len = len(self.df[self.predictions_column].iloc[0])
        if len(self.df[self.predictions_column].iloc[0]) != len(self.df[self.actual_columns].iloc[0]):
            printc(f'Prediction column : {self.predictions_column} and actual column : {self.actual_columns} do not have the same length', 'red')
            warnings.warn(f'Prediction column : {self.predictions_column} and actual column : {self.actual_columns} do not have the same length')
            return False
        else:
            printc(f'Successfully set columns :{self.predictions_column} and {self.actual_columns}', 'green')
            self.df = self.df[self.df[self.predictions_column] != self.df[self.actual_columns]]
        return True

    def manual_configure_cnn(self, predictions_column: str, predictions_probabilities_columns: str, actual_column: str):
        if predictions_column not in self.df.columns:
            printc(f'Prediction column : {predictions_column} not found in df\'s available columns : {self.df.columns}', 'red')
            warnings.warn(f'Prediction column : {predictions_column} not found in df\'s available columns : {self.df.columns}')
            return False
        else:
            self.predictions_column = predictions_column
            for column in self.df.columns:
                self.df = self.df[self.df[column] != column]
            self.df[self.predictions_column] = self.df[self.predictions_column].apply(lambda x: literal_eval(x))

        if predictions_probabilities_columns not in self.df.columns:
            printc(f'Prediction probabilities column : {predictions_probabilities_columns} not found in df\'s available columns : {self.df.columns}', 'red')
            warnings.warn(f'Prediction probabilities column : {predictions_probabilities_columns} not found in df\'s available columns : {self.df.columns}')
            return False
        else:
            self.predictions_probabilities_column = predictions_probabilities_columns
            for column in self.df.columns:
                self.df = self.df[self.df[column] != column]
            self.df[self.predictions_probabilities_column] = self.df[self.predictions_probabilities_column].apply(lambda x: literal_eval(x))


        if actual_column not in self.df.columns:
            printc(f'Actual column : {actual_column} not found in df\'s available columns : {self.df.columns}', 'red')
            warnings.warn(f'Actual column : {actual_column} not found in df\'s available columns : {self.df.columns}')
            return False
        else:
            self.actual_columns = actual_column
            for column in self.df.columns:
                self.df = self.df[self.df[column] != column]
            self.df[self.actual_columns] = self.df[self.actual_columns].apply(lambda x: literal_eval(x))
        self.predictions_len = len(self.df[self.predictions_column].iloc[0])



        if len(self.df[self.predictions_column].iloc[0]) != len(self.df[self.actual_columns].iloc[0]) and len(self.df[self.predictions_probabilities_column].iloc[0]) != len(self.df[self.actual_columns].iloc[0]):
            printc(f'Prediction column : {self.predictions_column} and actual column : {self.actual_columns} do not have the same length', 'red')
            warnings.warn(f'Prediction column : {self.predictions_column} and actual column : {self.actual_columns} do not have the same length')
            return False
        else:
            printc(f'Successfully set columns :{self.predictions_column} and {self.actual_columns}', 'green')
            self.df = self.df[self.df[self.predictions_column] != self.df[self.actual_columns]]
        return True

class StandardModelAnalysis(PSC):
    def _hi(self):
        return NotImplemented

    def separate_model_analysis(self, show_report=True, filter=None):
        if filter is not None:
            printc(
                f'At:StandardModelAnalysis.pseudo_combined_models_analysis: filter is set to {filter}. Warning: This function is slow and is not meant ot use multiple times for different filters. Please use one of the Strategies for such analysis!',
                color='red')

        stats = {}
        if show_report: printc(f'In total we get a match of predictions for {len(self.df[self.predictions_column].iloc[0])} timesteps ahead, and an actual match of {len(self.df[self.actual_columns].iloc[0])}', color='yellow')
        for i in range(self.predictions_len):
            total_pnls=[]
            printc(f'Currently thinking about the {i+1}th prediction', color='yellow')
            for _, row in self.df.iterrows():
                predicted = row[self.predictions_column][i]
                if filter is not None:
                    if abs(predicted) < filter:
                        continue
                actual = row[self.actual_columns][i]
                if predicted*actual > 0:
                    total_pnls.append(abs(actual))
                else:
                    total_pnls.append(-abs(actual))
            stats[i] = {'total_pnls': total_pnls,
                        'net': np.sum(total_pnls) if len(total_pnls) > 0 else 0,
                        'cases': len(total_pnls),
                        'avg': np.sum(total_pnls)/len(total_pnls) if len(total_pnls) > 0 else 0,
                        'win_rate': len([x for x in total_pnls if x > 0])/len(total_pnls) if len(total_pnls) > 0 else 0,
                        'max': np.max(total_pnls) if len(total_pnls) > 0 else 0,
                        'min': np.min(total_pnls) if len(total_pnls) > 0 else 0,
                        }
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            for i in range(self.predictions_len):
                printc(f'Using prediction of {i+1} timestep ahead:\n\tNet: {stats[i]["net"]}\n\tAvg Net: {stats[i]["avg"]}\n\tTotal Trades: {stats[i]["cases"]}\n\tWin Rate : {stats[i]["win_rate"]}\n\tMax Profit: {stats[i]["max"]}\n\tMin Profit/Max Drawdown: {stats[i]["min"]}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
        return stats

    def pseudo_combined_models_analysis(self, show_report=True, filter=None):
        if filter is not None:
            printc(f'At:StandardModelAnalysis.pseudo_combined_models_analysis: filter is set to {filter}. Warning: This function is slow and is not meant ot use multiple times for different filters. Please use one of the Strategies for such analysis!', color='red')
        stats = {}
        if show_report:
            printc(
                f'In total we get a match of predictions for {self.predictions_len} timesteps ahead, and an actual match of {len(self.df[self.actual_columns].iloc[0])}',
                color='yellow')

        for num_models in range(2, self.predictions_len + 1):
            if show_report:
                printc(f'Analyzing combinations of {num_models} models', color='yellow')
            for model_combination in combinations(range(self.predictions_len), num_models):
                total_pnls = []
                for _, row in self.df.iterrows():
                    avg_prediction = np.mean([row[self.predictions_column][i] for i in model_combination])
                    if filter is not None:
                        if abs(avg_prediction) < filter:
                            continue
                    actual_pnl = row[self.actual_columns][model_combination[-1]]
                    if avg_prediction * actual_pnl > 0:
                        total_pnls.append(abs(actual_pnl))
                    else:
                        total_pnls.append(-abs(actual_pnl))
                stats[model_combination] = {
                    'total_pnls': total_pnls,
                    'net': np.sum(total_pnls) if len(total_pnls) > 0 else 0,
                    'cases': len(total_pnls),
                    'avg': np.sum(total_pnls) / len(total_pnls) if len(total_pnls) > 0 else 0,
                    'win_rate': len([x for x in total_pnls if x > 0]) / len(total_pnls) if len(total_pnls) > 0 else 0,
                    'max': np.max(total_pnls) if len(total_pnls) > 0 else 0,
                    'min': np.min(total_pnls) if len(total_pnls) > 0 else 0,
                }

        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            for model_combination, stat in stats.items():
                printc(
                    f'Using combination of models {model_combination}:\n\tNet: {stat["net"]}\n\tAvg Net: {stat["avg"]}\n\tTotal Trades: {stat["cases"]}\n\tWin Rate : {stat["win_rate"]}\n\tMax Profit: {stat["max"]}\n\tMin Profit/Max Drawdown: {stat["min"]}',
                    color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')

        return stats

class utilities():


    def sign_flips(self, values:list)-> int:
        return np.sum(np.sign(values[:-1]) != np.sign(values[1:]))


    def avg_value(self, values:list)-> float:
        return np.mean(values)
    def classify(self, values: list, sign_threshold=1, U_RANGE=[-0.75,0.75], S_RANGE=[-2.5,-0.75], L_RANGE=[0.75,2.5], use_sign_flips=True)->str:
        """
        Classifies the values based on the given ranges.
        """
        if self.sign_flips(values) > sign_threshold and use_sign_flips:
            return 'U'
        if self.avg_value(values) > U_RANGE[0] and self.avg_value(values) < U_RANGE[1]:
            return 'U'
        elif self.avg_value(values) > S_RANGE[0] and self.avg_value(values) < S_RANGE[1]:
            return 'S'
        elif self.avg_value(values) > L_RANGE[0] and self.avg_value(values) < L_RANGE[1]:
            return 'L'
        elif self.avg_value(values) > L_RANGE[1]:
            return 'SL'
        elif self.avg_value(values) < S_RANGE[0]:
            return 'SS'
        else:
            warnings.warn(f'Value {self.avg_value(values)} not in any range')
            return 'U'

    def return_signal_count(self, values: list):
        short_values = values.count('SELL')
        long_values = values.count('BUY')
        if short_values > long_values:
            return short_values, 'SELL'
        elif long_values > short_values:
            return long_values, 'BUY'
        else:
            return 0, 'HOLD'

    def filter_cnn(self, df, signal_column, probs_column, filter=0.5):
        for idx, row in df.iterrows():
            actions = list(row[signal_column])  # ['BUY', 'SELL', 'HOLD', ...]
            probs = list(row[probs_column])  # [0.9, 0.1, 0.6, ...]
            # Filter low-confidence predictions
            if filter is not None:
                for i in range(len(actions)):
                    obj = probs[i]
                    prob = obj[actions[i]]
                    if float(prob) < filter:
                        actions[i] = 'HOLD'
            row[signal_column] = actions
        return df

    def reconstruct_synthetic_prices(self, df, actual_column='actual_pnls'):
        synthetic_prices = []
        current_price = 1.0  # Start with a dummy base

        for row in df[actual_column]:
            # Row contains 5 future PnLs relative to current price
            # First element is 1h forward pnl
            if not isinstance(row, list) or len(row) == 0:
                synthetic_prices.append(current_price)
                continue

            # Assume first future step is our next price
            pct_change = row[0] / 100
            next_price = current_price * (1 + pct_change)
            synthetic_prices.append(current_price)
            current_price = next_price  # Update for next iteration

        df['synthetic_price'] = synthetic_prices
        return df

    def return_propabiltiies(self, values: list):
        long_props = 0
        short_props = 0
        hold_props =0
        total_len = len(values)
        if total_len == 0 : return 0,0,0
        for value in values:
            long_props += value['BUY']
            short_props += value['SELL']
            hold_props += value['HOLD']
        return long_props/total_len, short_props/total_len, hold_props/total_len

    def find_consequtives(self, values: list, dir: int) -> int:
        """
        Finds the maximum number of consecutive wins or losses in a list of PnLs.

        Args:
            values (list): A list of PnL values (positive for wins, negative for losses).
            dir (int): Direction to check for (1 for wins, -1 for losses).

        Returns:
            int: The maximum number of consecutive wins or losses.
        """
        currently_max_found = 0
        current_streak = 0

        for value in values:
            if (dir == 1 and value > 0) or (dir == -1 and value < 0):
                current_streak += 1
                currently_max_found = max(currently_max_found, current_streak)
            else:
                current_streak = 0

        return currently_max_found




class NESTORAS(PSC):
    def show_nestos_analysis(self):
        printc(f'Below follows a standard time trading analysis  (no stop-loss or target system) for each depth')
    def nesto_cooks(self, at_least_profit_threshold=None, changing_threshold=None, debug_statements=True):
        printc(f'Below follows a standard time trading analysis  (no stop-loss or target system) for each depth')
        printc('----------------------REPORT START----------------------', color='green')
        max_depth = self.predictions_len-1
        results = []
        for i in range(1, max_depth):

            for _, row in self.df.iterrows():
                actual_pnls = [float(x) for x in row[self.actual_columns]]
                predicted_pnls = [float(x) for x in row[self.predictions_column]]
                if at_least_profit_threshold is None:
                    if changing_threshold is None:
                        if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) for x in range(i - 1)):
                            new_obj = {
                                'net': abs(actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(
                                    actual_pnls[i]),
                                'current_depth': i+1,
                            }
                            results.append(new_obj)
                    else:
                        if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) + changing_threshold for x in
                               range(i - 1)):
                            new_obj = {
                                'net': abs(actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(
                                    actual_pnls[i]),
                                'current_depth': i+1,
                            }
                            results.append(new_obj)
                else:
                    if changing_threshold is None:
                        if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) for x in range(i - 1)) and abs(
                                predicted_pnls[0]) > at_least_profit_threshold:
                            new_obj = {
                                'net': abs(
                                    actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(
                                    actual_pnls[i]),
                                'current_depth': i+1,
                            }
                            results.append(new_obj)
                    else:
                        if all(abs(predicted_pnls[x]) < abs(predicted_pnls[x + 1]) + changing_threshold for x in
                               range(i - 1)) and abs(predicted_pnls[0]) > at_least_profit_threshold:
                            new_obj = {
                                'net': abs(
                                    actual_pnls[i]) if actual_pnls[i] * predicted_pnls[i] > 0 else - abs(
                                    actual_pnls[i]),
                                'current_depth': i+1,
                            }
                            results.append(new_obj)

            results_updated = pd.DataFrame(results)
            # group by current_depth
            #for each current depth say the total net, avg net, total trades, winrate, and do a plot of the cumulative pnl
            all_different_depth_groups = results_updated['current_depth'].unique().tolist()
            for depth in all_different_depth_groups:
                total_net = results_updated[results_updated['current_depth'] == depth]['net'].values[0]
                total_cases = len(results_updated[results_updated['current_depth'] == depth]['net'].values.tolist())
                avg_net = total_net / total_cases if total_cases != 0 else 0
                win_rate = len(
                    [x for x in results_updated[results_updated['current_depth'] == depth]['net'].values.tolist() if x > 0]) / total_cases if total_cases != 0 else 0
                max_profit = max(results_updated[results_updated['current_depth'] == depth]['net'].values.tolist())
                min_profit = min(results_updated[results_updated['current_depth'] == depth]['net'].values.tolist())
                if debug_statements:
                    printc(
                        f'Using depth : {depth}, with at_least_profit_threshold: {at_least_profit_threshold} and changing_threshold: {changing_threshold}:\n\tNet: {total_net}\n\tAvg Net: {avg_net}\n\tTotal Trades: {total_cases}\n\tWin Rate : {win_rate}\n\tMax Profit: {max_profit}\n\tMin Profit/Max Drawdown: {min_profit}',
                        color='blue')
                    #do a cumulative pnl plot for the group using matplotlib
                    results_updated[results_updated['current_depth'] == depth]['net'].cumsum().plot()
        printc('-----------------------REPORT END-----------------------', color='green')
        print('\n\n\n\n\n')
        return results_updated
    def apply_nesto_cooks(self, all_available_at_least_profit_thresholds = [None, 0.25, 0.5, 0.75, 1, 1.5], all_available_changing_thresholds = [None, 0.1, 0.25, 0.5, 0.75, 1]):
        big_results = pd.DataFrame()
        is_first=True
        printc(f'Below follows a standard time trading analysis  (no stop-loss or target system) for each depth')
        printc('----------------------REPORT START----------------------', color='green')
        for changing_threshold in all_available_changing_thresholds:
            for at_least_profit_threshold in all_available_at_least_profit_thresholds:
                results = self.nesto_cooks(at_least_profit_threshold=at_least_profit_threshold, changing_threshold=changing_threshold, debug_statements=False)
                results['changing_threshold'] = changing_threshold
                results['at_least_profit_threshold'] = at_least_profit_threshold
                if is_first:
                    big_results = results
                    is_first = False
                else:
                    big_results = uiui.append(big_results, results)

        #group by changing threshold, at least profit threshold, and current depth
        grouped_results = big_results.groupby(['current_depth', 'changing_threshold', 'at_least_profit_threshold']).agg(
            total_net=('net', 'sum'),
            avg_net=('net', 'mean'),
            total_trades=('net', 'count'),
            win_rate=('net', lambda x: (x > 0).mean()),
            max_profit=('net', 'max'),
            min_profit=('net', 'min')
        ).reset_index()
        printc(f'Continuing to show top results based on NET', color='green')
        printc(f'{grouped_results.sort_values(by="total_net", ascending=False).head(10)}', color='blue')
        printc(f'Continuing to show top results based on AVG NET', color='green')
        printc(f'{grouped_results.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
        printc(f'Continuing to show top results based on WIN RATE', color='green')
        printc(f'{grouped_results.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
        printc(f'Continuing to show top results based on Custom Score [net, avg, winrate] = [0.35, 0.35, 0.3]', color='green')
        grouped_results['custom_score'] = 0.35 * grouped_results['total_net'] + 0.35 * grouped_results['avg_net'] + 0.3 * grouped_results['win_rate']
        printc(f'{grouped_results.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
        printc('-----------------------REPORT END-----------------------', color='green')
        print('\n\n\n\n\n')
        return grouped_results
    def hi(self):return NotImplemented

    def core(self, at_least_profit_threshold=None, all_above_threshold=None, target=None, stoploss=None)->list:
        results = []

        for _, row in self.df.iterrows():
            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predicted_pnls = [float(x) for x in row[self.predictions_column]]

            if all_above_threshold is not None:
                if not all(p > all_above_threshold for p in predicted_pnls):
                    continue

            if at_least_profit_threshold is not None:
                if not all(abs(predicted_pnls[i]) < abs(predicted_pnls[i + 1]) for i in range(len(predicted_pnls) - 1)):
                    continue

            if all(x > 0 for x in predicted_pnls) or all(x < 0 for x in predicted_pnls):
                net_pnl = abs(actual_pnls[-1]) if actual_pnls[-1] * predicted_pnls[-1] > 0 else -abs(actual_pnls[-1])
                if target is not None:
                    if net_pnl > target:
                        net_pnl = target
                if stoploss is not None:
                    if net_pnl < -stoploss:
                        net_pnl = -stoploss
                results.append(net_pnl)

        return results

    def pureBloodNesto(self,show_report=True):
        current_best=0
        all_possible_at_least_profit_thresholds = [None, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5]
        all_possible_changing_thresholds = [None, 0.1, 0.25, 0.5, 0.75, 1]
        all_possible_targets = [None, 0.5,1,2,3,4,5]
        all_possible_stoplosses = [None, 0.5,1,2,3,4,5]
        large_df = pd.DataFrame(columns=['at_least_profit_threshold', 'changing_threshold', 'target', 'stoploss', 'net', 'avg_net', 'total_trades', 'win_rate', 'max_profit', 'min_profit'])
        pbar = tqdm(total=len(all_possible_at_least_profit_thresholds) * len(all_possible_changing_thresholds) * len(all_possible_targets) * len(all_possible_stoplosses), desc='Backtesting')
        for at_least_profit_threshold in all_possible_at_least_profit_thresholds:
            for changing_threshold in all_possible_changing_thresholds:
                for target in all_possible_targets:
                    for stoploss in all_possible_stoplosses:
                        results = self.core(at_least_profit_threshold=at_least_profit_threshold, all_above_threshold=None, target=target, stoploss=stoploss)
                        new_obj = {
                            'at_least_profit_threshold': at_least_profit_threshold,
                            'changing_threshold': changing_threshold,
                            'target': target,
                            'stoploss': stoploss,
                            'net': np.sum(results) if len(results) > 0 else 0,
                            'avg_net': np.mean(results) if len(results) > 0 else 0,
                            'total_trades': len(results),
                            'win_rate': len([x for x in results if x > 0]) / len(results) if len(results) > 0 else 0,
                            'max_profit': np.max(results) if len(results) > 0 else 0,
                            'min_profit': np.min(results) if len(results) > 0 else 0,
                        }
                        large_df = uiui.append(large_df, new_obj)
                        pbar.update(1)
                        if new_obj['net'] > current_best:
                            current_best = new_obj['net']
                            if show_report: printc(f'\tNew best: {new_obj['net']}\n\t with params: {new_obj}', 'green')
        pbar.close()
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            printc(f'{large_df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on Custom Score [net, avg, winrate] = [0.35, 0.35, 0.3]', color='green')
            large_df['custom_score'] = 0.2 * large_df['net'] + 0.3 * large_df['avg_net'] + 0.5 * large_df['win_rate']
            printc(f'{large_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
        return large_df
class GEORGIOS(PSC):

    service = utilities()
    def hi(self): return NotImplemented

    def core(self, depth=1,threshold=None, smaller_threshold=None, stop_loss=None, target_profit=None):
        results = []
        if depth > self.predictions_len:
            printc(f'At:GEORGIOS.core: depth is greater than the number of predictions', 'red')
            return results
        for _, row in self.df.iterrows():
            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predicted_pnls = [float(x) for x in row[self.predictions_column]]
            smaller_condition = all([
                predicted_pnls[x] > smaller_threshold if predicted_pnls[0] > 0
                else predicted_pnls[x] < -smaller_threshold
                for x in range(depth)
            ]) if smaller_threshold is not None else True
            avg_prediction = sum(predicted_pnls[:depth]) / depth
            condition = abs(avg_prediction) > (threshold) if threshold is not None else abs(avg_prediction) > 0
            if condition and smaller_condition:
                direction = "LONG" if avg_prediction > 0 else "SHORT"
                net = abs(actual_pnls[depth]) if ((actual_pnls[depth] > 0 and direction == 'LONG') or (
                            actual_pnls[depth] < 0 and direction == 'SHORT')) else -abs(actual_pnls[depth])
                # Stop-loss enforcement
                if stop_loss is not None:
                    if net < -stop_loss: net = -stop_loss

                # Target profit enforcement (we take the target if it's exceeded)
                if target_profit is not None:
                    if net > target_profit: net = target_profit

                results.append(net)

        return results

    def core_cnn(self, probs_filter=0.5, depth=1, threshold=None, smaller_threshold=None, stop_loss=None, target_profit=None, debug_statements=False):
        results = []
        if depth > self.predictions_len:
            printc(f'At:GEORGIOS.core: depth is greater than the number of predictions', 'red')
            return results
        if probs_filter is not None:
            filtered_df = self.service.filter_cnn(self.df.copy(), self.predictions_column, self.predictions_probabilities_column, probs_filter)
        else:
            filtered_df = self.df.copy()
        if debug_statements: printc(f'At:GEORGIOS.core_cnn: depth is {depth}, threshold is {threshold}, smaller_threshold is {smaller_threshold}, stop_loss is {stop_loss}, target_profit is {target_profit}', 'yellow')
        for _, row in filtered_df.iterrows():
            if debug_statements: printc(f'At:GEORGIOS.core_cnn: row is {_}st/nd/rd/th', 'yellow')
            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predictions = [str(x) for x in row[self.predictions_column]]
            probabilities = row[self.predictions_probabilities_column]
            # probabilities = [str(x) for x in row[self.predictions_probabilities_column]]
            strength, direction = self.service.return_signal_count(predictions)
            if debug_statements: printc(f'\tAt:GEORGIOS.core_cnn: strength is {strength}, direction is {direction}', 'yellow')
            if direction == 'HOLD': continue

            filtered_probabilities = [float(probabilities[i][direction]) for i in range(len(probabilities)) if predictions[i]==direction]

            smaller_condition = all([
                filtered_probabilities[x] > smaller_threshold
                for x in range(len(filtered_probabilities))
            ]) if smaller_threshold is not None else True

            condition = strength > threshold if threshold is not None else True
            if debug_statements: printc(f'\tAt:GEORGIOS.core_cnn: condition is {condition}, smaller_condition is {smaller_condition}', 'yellow')
            if condition and smaller_condition:
                net = abs(actual_pnls[depth]) if ((actual_pnls[depth] > 0 and direction == 'BUY') or (
                        actual_pnls[depth] < 0 and direction == 'SELL')) else -abs(actual_pnls[depth])
                if debug_statements: printc(f'\tAt:GEORGIOS.core_cnn: net is {net}', 'yellow')
                # Stop-loss enforcement
                if stop_loss is not None:
                    if net < -stop_loss: net = -stop_loss
                # Target profit enforcement (we take the target if it's exceeded)
                if target_profit is not None:
                    if net > target_profit: net = target_profit
                results.append(net)
        if debug_statements: printc(f'\tAt:GEORGIOS.core_cnn: all trades are {results}', 'yellow')
        return results
    def core_analysis(self, core_result):
        # core_result is a result of the self.core function. Plot the cumulative PnL, the PnL density, and the average profit through the trades.
        import matplotlib.pyplot as plt
        import seaborn as sns
        sns.set(style="whitegrid")

        cumulative_pnl = np.cumsum(core_result)
        avg_profit = np.cumsum(core_result) / np.arange(1, len(core_result) + 1)

        plt.figure(figsize=(18, 6))

        # Cumulative PnL graph
        plt.subplot(1, 3, 1)
        plt.plot(cumulative_pnl, label='Cumulative PnL')
        plt.title('Cumulative PnL')
        plt.xlabel('Trade Number')
        plt.ylabel('Cumulative PnL')
        plt.legend()

        # PnL density graph
        plt.subplot(1, 3, 2)
        sns.kdeplot(core_result, shade=True, color='blue')
        plt.title('PnL Density')
        plt.xlabel('PnL')
        plt.ylabel('Density')

        # Average profit graph
        plt.subplot(1, 3, 3)
        plt.plot(avg_profit, label='Average Profit', color='green')
        plt.title('Average Profit Through Trades')
        plt.xlabel('Trade Number')
        plt.ylabel('Average Profit')
        plt.legend()

        plt.tight_layout()
        plt.show()

    def core_cnn_analysis(self, core_result):
        return NotImplemented

    def jojo(self, show_report=True):
        current_best = 0
        all_possible_thresholds = [None, 0.25, 0.5, 0.75, 1, 1.5]
        all_possible_smaller_thresholds = [None, 0.1, 0.25, 0.5, 0.75, 1]
        all_possible_targets = [None, 0.5, 1, 2, 3, 4, 5]
        all_possible_stoplosses = [None, 0.5, 1, 2, 3, 4, 5]
        all_depths = [1, 2, 3, 4]
        large_df = pd.DataFrame(columns=['threshold', 'smaller_threshold', 'target', 'stoploss', 'net', 'avg_net', 'total_trades', 'win_rate', 'max_profit', 'min_profit'])
        pbar = tqdm(total=len(all_depths)*len(all_possible_thresholds) * len(all_possible_smaller_thresholds) * len(all_possible_targets) * len(all_possible_stoplosses), desc='Backtesting')
        for threshold in all_possible_thresholds:
            for smaller_threshold in all_possible_smaller_thresholds:
                for target in all_possible_targets:
                    for stop_loss in all_possible_stoplosses:
                        for depth in all_depths:
                            results = self.core(depth=depth,threshold=threshold, smaller_threshold=smaller_threshold,
                                                stop_loss=stop_loss, target_profit=target)
                            new_obj = {
                                'depth': depth,
                                'threshold': threshold,
                                'smaller_threshold': smaller_threshold,
                                'target': target,
                                'stoploss': stop_loss,
                                'net': np.sum(results) if len(results) > 0 else 0,
                                'avg_net': np.mean(results) if len(results) > 0 else 0,
                                'total_trades': len(results),
                                'win_rate': len([x for x in results if x > 0]) / len(results) if len(results) > 0 else 0,
                                'max_profit': np.max(results) if len(results) > 0 else 0,
                                'min_profit': np.min(results) if len(results) > 0 else 0,
                            }
                            large_df = uiui.append(large_df, new_obj)
                            pbar.update(1)
                            if new_obj['net'] > current_best:
                                current_best = new_obj['net']
                                if show_report: printc(f'\tNew best: {new_obj['net']}\n\t with params: {new_obj}', 'green')
        pbar.close()
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            printc(f'{large_df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on Custom Score [net, avg, winrate] = [0.35, 0.35, 0.3]', color='green')
            large_df['custom_score'] = 0.2 * large_df['net'] + 0.3 * large_df['avg_net'] + 0.5 * large_df['win_rate']
            printc(f'{large_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
        return large_df

    def jojo_cnn(self, show_report=True):
        current_best = 0
        all_possible_thresholds = [None, 1,2,3,4,5]
        all_possible_smaller_thresholds = [None, 0.3,0.5,0.6,0.7,0.75,0.8,0.85,0.9,0.95,0.99]
        all_possible_targets = [None, 0.5, 1, 2, 3, 4, 5]
        all_possible_stoplosses = [None, 0.5, 1, 2, 3, 4, 5]
        all_depths = [1, 2, 3, 4]
        all_probs_filter = [None]#, 0.5, 0.6, 0.7, 0.8, 0.9]
        large_df = pd.DataFrame(
            columns=['probs_filter', 'threshold', 'smaller_threshold', 'target', 'stoploss', 'net', 'avg_net', 'total_trades',
                     'win_rate', 'max_profit', 'min_profit'])
        pbar = tqdm(total=len(all_probs_filter)*len(all_depths) * len(all_possible_thresholds) * len(all_possible_smaller_thresholds) * len(
            all_possible_targets) * len(all_possible_stoplosses), desc='Backtesting')
        for threshold in all_possible_thresholds:
            for smaller_threshold in all_possible_smaller_thresholds:
                for target in all_possible_targets:
                    for stop_loss in all_possible_stoplosses:
                        for depth in all_depths:
                            for probs_filter in all_probs_filter:


                                results = self.core_cnn(probs_filter=probs_filter,depth=depth, threshold=threshold, smaller_threshold=smaller_threshold,
                                                    stop_loss=stop_loss, target_profit=target, debug_statements=False)

                                new_obj = {
                                    'probs_filter': probs_filter,
                                    'depth': depth,
                                    'threshold': threshold,
                                    'smaller_threshold': smaller_threshold,
                                    'target': target,
                                    'stoploss': stop_loss,
                                    'net': np.sum(results) if len(results) > 0 else 0,
                                    'avg_net': np.mean(results) if len(results) > 0 else 0,
                                    'total_trades': len(results),
                                    'win_rate': len([x for x in results if x > 0]) / len(results) if len(
                                        results) > 0 else 0,
                                    'max_profit': np.max(results) if len(results) > 0 else 0,
                                    'min_profit': np.min(results) if len(results) > 0 else 0,
                                }
                                large_df = uiui.append(large_df, new_obj)
                                pbar.update(1)
                                if new_obj['net'] > current_best:
                                    current_best = new_obj['net']
                                    if show_report: printc(f'\tNew best: {new_obj['net']}\n\t with params: {new_obj}',
                                                           'green')
        pbar.close()
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            extra_df_for_win_Rate = large_df[large_df['total_trades'] > 25]
            printc(f'{extra_df_for_win_Rate.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            # printc(f'{large_df.sort_values(by="win_rate", ascending=False)}', color='blue') #.head(10)}', color='blue')
            printc(f'Continuing to show top results based on Custom Score [net, avg, winrate] = [0.35, 0.35, 0.3]',
                   color='green')
            large_df['custom_score'] = 0.2 * large_df['net'] + 0.3 * large_df['avg_net'] + 0.5 * large_df['win_rate']
            printc(f'{large_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
            printc(f'Last note: \n\tWinRate unique values: {large_df["win_rate"].unique()}', color='green')
        return large_df


class SPYRIDWN(PSC):
    def hi(self): return NotImplemented

    def core(self, depth_to_use=3,count_threshold=1, at_least_threshold=None, stop_loss=None, target_profit=None):
        def majority_check(numbers):
            positive_count = sum(1 for num in numbers if num > 0)
            negative_count = sum(1 for num in numbers if num < 0)
            if positive_count >= count_threshold:
                return True, "LONG"
            elif negative_count >= count_threshold:
                return True, "SHORT"
            else:
                return False, "none"

        results = []
        if depth_to_use > self.predictions_len or depth_to_use < 2:
            printc(f'At:SPYRIDWN.core: depth is greater than the number of predictions', 'red')
            return results


        for _, row in self.df.iterrows():
            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predicted_pnls = [float(x) for x in row[self.predictions_column]]

            count_condition, direction = majority_check(predicted_pnls)
            if direction == 'SHORT':
                if at_least_threshold is None:
                    smaller_condition = True
                else:
                    smaller_condition = len([x for x in predicted_pnls if x < -at_least_threshold]) >= count_threshold
            elif direction == 'LONG':
                if at_least_threshold is None:
                    smaller_condition = True
                else:
                    smaller_condition = len([x for x in predicted_pnls if x > at_least_threshold]) >= count_threshold
            else:
                smaller_condition = False

            if smaller_condition and count_condition:
                net = abs(actual_pnls[depth_to_use]) if ((actual_pnls[depth_to_use] > 0 and direction == 'LONG') or (actual_pnls[depth_to_use] < 0 and direction == 'SHORT')) else -abs(actual_pnls[depth_to_use])
                if stop_loss is not None and net < stop_loss:
                    net = -stop_loss
                if target_profit is not None and net > target_profit:
                    net = target_profit

                results.append(net)

        return results

    def core_analysis(self, core_result):
        import matplotlib.pyplot as plt
        import seaborn as sns
        sns.set(style="whitegrid")

        cumulative_pnl = np.cumsum(core_result)
        avg_profit = np.cumsum(core_result) / np.arange(1, len(core_result) + 1)

        plt.figure(figsize=(18, 6))

        plt.subplot(1, 3, 1)
        plt.plot(cumulative_pnl, label='Cumulative PnL')
        plt.title('Cumulative PnL')
        plt.xlabel('Trade Number')
        plt.ylabel('Cumulative PnL')
        plt.legend()

        plt.subplot(1, 3, 2)
        sns.kdeplot(core_result, shade=True, color='blue')
        plt.title('PnL Density')
        plt.xlabel('PnL')
        plt.ylabel('Density')

        plt.subplot(1, 3, 3)
        plt.plot(avg_profit, label='Average Profit', color='green')
        plt.title('Average Profit Through Trades')
        plt.xlabel('Trade Number')
        plt.ylabel('Average Profit')
        plt.legend()

        plt.tight_layout()
        plt.show()

    def spyros(self, show_report=True):
        current_best = 0
        all_available_count_thresholds = [1, 2, 3, 4, 5]
        all_available_small_thresholds = [None, 0.5, 1, 1.5, 2, 2.5, 3]
        all_stop_losses = [None, 1, 1.5, 2, 2.5]
        all_target_profits = [None, 0.5, 1, 1.5, 2, 3, 5]
        all_depths = [2, 3, 4]
        large_df = pd.DataFrame(columns=['depth', 'net', 'avg', 'cases', 'win rate', 'max', 'min', 'params'])
        pbar = tqdm(total=len(all_depths)*len(all_available_count_thresholds) * len(all_available_small_thresholds) * len(all_stop_losses) * len(all_target_profits), desc='Backtesting')

        for count_threshold in all_available_count_thresholds:
            for at_least_threshold in all_available_small_thresholds:
                for stop_loss in all_stop_losses:
                    for target_profit in all_target_profits:
                        for depth in all_depths:
                            results = self.core(count_threshold=count_threshold, depth_to_use=depth, at_least_threshold=at_least_threshold, stop_loss=stop_loss, target_profit=target_profit)
                            new_obj = {
                                'net': np.sum(results) if len(results) > 0 else 0,
                                'avg': np.mean(results) if len(results) > 0 else 0,
                                'cases': len(results),
                                'win rate': len([x for x in results if x > 0]) / len(results) if len(results) > 0 else 0,
                                'max': np.max(results) if len(results) > 0 else 0,
                                'min': np.min(results) if len(results) > 0 else 0,
                                'params': {'depth':depth,'count_threshold': count_threshold, 'at_least_threshold': at_least_threshold, 'sl': stop_loss, 'tp': target_profit}
                            }
                            large_df = uiui.append(large_df, new_obj)
                            pbar.update(1)
                            if new_obj['net'] > current_best:
                                current_best = new_obj['net']
                                if show_report:
                                    printc(f'\tNew best: {new_obj["net"]}\n\t with params: {new_obj}', 'green')
        pbar.close()
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            printc(f'{large_df.sort_values(by="win rate", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on Custom Score [net, avg, win rate] = [0.35, 0.35, 0.3]', color='green')
            large_df['custom_score'] = 0.35 * large_df['net'] + 0.35 * large_df['avg'] + 0.3 * large_df['win rate']
            printc(f'{large_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
        return large_df

class AGGELOS(PSC):
    def hi(self): return NotImplemented

    def core(self, depth=1, threshold=None, smaller_threshold=None, stop_loss=None, target_profit=None,
             depth_to_use=3, count_threshold=1, at_least_threshold=None):

        def majority_check(numbers):
            positive_count = sum(1 for num in numbers if num > 0)
            negative_count = sum(1 for num in numbers if num < 0)
            if positive_count >= count_threshold:
                return True, "LONG"
            elif negative_count >= count_threshold:
                return True, "SHORT"
            else:
                return False, "none"

        results = []
        if depth > self.predictions_len or depth_to_use > self.predictions_len or depth_to_use < 2:
            printc(f'At:AGGELOS.core: depth is greater than the number of predictions', 'red')
            return results

        for _, row in self.df.iterrows():
            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predicted_pnls = [float(x) for x in row[self.predictions_column]]

            # GEORGIOS conditions
            smaller_condition_georgios = all([
                predicted_pnls[x] > smaller_threshold if predicted_pnls[0] > 0
                else predicted_pnls[x] < -smaller_threshold
                for x in range(depth)
            ]) if smaller_threshold is not None else True
            avg_prediction = sum(predicted_pnls[:depth]) / depth
            condition_georgios = abs(avg_prediction) > (threshold) if threshold is not None else abs(avg_prediction) > 0

            # SPYRIDWN conditions
            count_condition, direction = majority_check(predicted_pnls)
            if direction == 'SHORT':
                smaller_condition_spyridwn = len([x for x in predicted_pnls if x < -at_least_threshold]) >= count_threshold if at_least_threshold is not None else True
            elif direction == 'LONG':
                smaller_condition_spyridwn = len([x for x in predicted_pnls if x > at_least_threshold]) >= count_threshold if at_least_threshold is not None else True
            else:
                smaller_condition_spyridwn = False

            if condition_georgios and smaller_condition_georgios and count_condition and smaller_condition_spyridwn:
                net = abs(actual_pnls[depth_to_use]) if ((actual_pnls[depth_to_use] > 0 and direction == 'LONG') or (actual_pnls[depth_to_use] < 0 and direction == 'SHORT')) else -abs(actual_pnls[depth_to_use])
                if stop_loss is not None and net < -stop_loss:
                    net = -stop_loss
                if target_profit is not None and net > target_profit:
                    net = target_profit

                results.append(net)

        return results

    def aggelos(self, show_report=True):
        current_best = 0
        all_possible_thresholds = [None, 0.25, 0.5, 0.75, 1, 1.5]
        all_possible_smaller_thresholds = [None, 0.1, 0.25, 0.5, 0.75, 1]
        all_possible_targets = [None, 0.5, 1, 2, 3, 4, 5]
        all_possible_stoplosses = [None, 0.5, 1, 2, 3, 4, 5]
        all_depths = [1, 2, 3, 4]
        all_available_count_thresholds = [1, 2, 3, 4, 5]
        all_available_small_thresholds = [None, 0.5, 1, 1.5, 2, 2.5, 3]
        large_df = pd.DataFrame(
            columns=['depth', 'threshold', 'smaller_threshold', 'target', 'stoploss', 'net', 'avg_net', 'total_trades',
                     'win_rate', 'max_profit', 'min_profit', 'params'])
        pbar = tqdm(total=len(all_depths) * len(all_possible_thresholds) * len(all_possible_smaller_thresholds) * len(
            all_possible_targets) * len(all_possible_stoplosses) * len(all_available_count_thresholds) * len(
            all_available_small_thresholds), desc='Backtesting')

        for threshold in all_possible_thresholds:
            for smaller_threshold in all_possible_smaller_thresholds:
                for target in all_possible_targets:
                    for stop_loss in all_possible_stoplosses:
                        for depth in all_depths:
                            for count_threshold in all_available_count_thresholds:
                                for at_least_threshold in all_available_small_thresholds:
                                    results = self.core(depth=depth, threshold=threshold,
                                                        smaller_threshold=smaller_threshold,
                                                        stop_loss=stop_loss, target_profit=target, depth_to_use=depth,
                                                        count_threshold=count_threshold,
                                                        at_least_threshold=at_least_threshold)
                                    new_obj = {
                                        'depth': depth,
                                        'threshold': threshold,
                                        'smaller_threshold': smaller_threshold,
                                        'target': target,
                                        'stoploss': stop_loss,
                                        'net': np.sum(results) if len(results) > 0 else 0,
                                        'avg_net': np.mean(results) if len(results) > 0 else 0,
                                        'total_trades': len(results),
                                        'win_rate': len([x for x in results if x > 0]) / len(results) if len(
                                            results) > 0 else 0,
                                        'max_profit': np.max(results) if len(results) > 0 else 0,
                                        'min_profit': np.min(results) if len(results) > 0 else 0,
                                        'params': {'count_threshold': count_threshold,
                                                   'at_least_threshold': at_least_threshold}
                                    }
                                    large_df = uiui.append(large_df, new_obj)
                                    pbar.update(1)
                                    if new_obj['net'] > current_best:
                                        current_best = new_obj['net']
                                        if show_report: printc(
                                            f'\tNew best: {new_obj["net"]}\n\t with params: {new_obj}', 'green')
        pbar.close()
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            printc(f'{large_df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on Custom Score [net, avg, win_rate] = [0.35, 0.35, 0.3]',
                   color='green')
            large_df['custom_score'] = 0.35 * large_df['net'] + 0.35 * large_df['avg_net'] + 0.3 * large_df['win_rate']
            printc(f'{large_df.sort_values(by="custom_score", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
        return large_df


'''CNN SPECIAL'''
class GIANNIS(PSC):
    service = utilities()

    def queue_core(self, filter=0.5, target=None, stoploss=None):

        if filter is not None:
            filtered_df = self.service.filter_cnn(self.df.copy(), self.predictions_column, self.predictions_probabilities_column, filter=filter)
        else:
            filtered_df = self.df.copy()

        filtered_df = self.service.reconstruct_synthetic_prices(filtered_df, actual_column=self.actual_columns)
        trades = []
        position = 'out'
        entry_row = None
        entry_type = None
        entry_price = None
        for idx, row in self.df.iterrows():
            actions = list(row[self.predictions_column])  # ['BUY', 'SELL', 'HOLD', ...]

            for horizon_idx, action in enumerate(actions):  # For each of the 5 predicted hours
                if position == 'out':
                    if action == 'BUY':
                        position = 'long'
                        entry_type = 'BUY'
                        entry_price = row['synthetic_price']
                        break
                    elif action == 'SELL':
                        position = 'short'
                        entry_type = 'SELL'
                        entry_price = row['synthetic_price']
                        break
                else:
                    # We're already in a position and get an opposite signal
                    if (position == 'long' and action == 'SELL') or (position == 'short' and action == 'BUY'):
                        exit_row = idx
                        exit_price = row['synthetic_price']

                        pnl = (exit_price - entry_price) / entry_price * 100 if position == 'long' else (entry_price - exit_price) / entry_price * 100
                        if target is not None:
                            if pnl > target: pnl = target
                        if stoploss is not None:
                            if pnl < -stoploss: pnl = -stoploss
                        trades.append({
                            'Side': position,
                            'PnL': pnl
                        })
                        # Reset state
                        position = 'out'
                        entry_row = None
                        entry_type = None
                        entry_price = None
                        break  # Prevent acting twice in the same row

        trades_df = pd.DataFrame(trades)
        return trades_df

    def total_probabilities_core(self, filter=0.5, hold_filter=0.5, target=None, stoploss=None):
        results = []
        for _, row in self.df.iterrows():

            actual_pnls = [float(x) for x in row[self.actual_columns]]
            predictions = [str(x) for x in row[self.predictions_column]]
            probabilities = row[self.predictions_probabilities_column]

            long, short, hold  = self.service.return_propabiltiies(probabilities)
            if hold_filter is not None:
                if hold > hold_filter: continue
            direction = 'BUY' if long > short else 'SELL' if short > long else 'HOLD'
            if direction == 'HOLD': continue
            if direction == 'BUY':
                if long < filter: continue
            elif direction == 'SELL':
                if short < filter: continue

            net = abs(actual_pnls[-1]) if (actual_pnls[-1] > 0 and direction=='BUY' or actual_pnls[-1]<0 and direction=='SELL') else -abs(actual_pnls[-1])
            if stoploss is not None:
                if net < -stoploss: net = -stoploss
            if target is not None:
                if net > target: net = target
            results.append(net)
        return results
    def queue_analysis(self, trades_df, show_report=True):
        if trades_df.empty:
            print("No trades executed.")
            return {
            'net_pnl': 0,
            'avg_pnl': 0,
            'win_rate': 0,
            'max_pnl': 0,
            'min_pnl': 0,
            'total_trades': 0,
            'pct_of_long_won_trades': 0,
            'pct_of_short_won_trades': 0,
            'pct_of_long_lost_trades': 0,
            'pct_of_short_lost_trades': 0
        }

        net_pnl = trades_df['PnL'].sum()
        avg_pnl = trades_df['PnL'].mean()
        win_rate = len(trades_df[trades_df['PnL'] > 0]) / len(trades_df) * 100
        max_pnl = trades_df['PnL'].max()
        min_pnl = trades_df['PnL'].min()
        total_trades = len(trades_df)
        pct_of_long_won_trades = len(trades_df[trades_df['Side'] == 'long'][trades_df['PnL'] > 0]) / len(trades_df[trades_df['Side'] == 'long']) if len(trades_df[trades_df['Side'] == 'long']) > 0 else 0
        pct_of_short_won_trades = len(trades_df[trades_df['Side'] == 'short'][trades_df['PnL'] > 0]) / len(trades_df[trades_df['Side'] == 'short']) if len(trades_df[trades_df['Side'] == 'short']) > 0 else 0
        pct_of_long_lost_trades = len(trades_df[trades_df['Side'] == 'long'][trades_df['PnL'] < 0]) / len(trades_df[trades_df['Side'] == 'long']) if len(trades_df[trades_df['Side'] == 'long']) > 0 else 0
        pct_of_short_lost_trades = len(trades_df[trades_df['Side'] == 'short'][trades_df['PnL'] < 0]) / len(trades_df[trades_df['Side'] == 'short']) if len(trades_df[trades_df['Side'] == 'short']) > 0 else 0
        obj = {
            'net_pnl': net_pnl,
            'avg_pnl': avg_pnl,
            'win_rate': win_rate,
            'max_pnl': max_pnl,
            'min_pnl': min_pnl,
            'total_trades': total_trades,
            'pct_of_long_won_trades': pct_of_long_won_trades,
            'pct_of_short_won_trades': pct_of_short_won_trades,
            'pct_of_long_lost_trades': pct_of_long_lost_trades,
            'pct_of_short_lost_trades': pct_of_short_lost_trades
        }
        if show_report:
            print("📊 TRADE STATS")
            print(f"Net PnL: {net_pnl:.4f}")
            print(f"Total Trades: {total_trades}")
            print(f"Average PnL: {avg_pnl:.4f}")
            print(f"Win Rate: {win_rate:.2f}")
            print(f"Max Profit: {max_pnl:.4f}")
            print(f"Max Loss: {min_pnl:.4f}")
            print(f"Percentage of Long Trades Won: {pct_of_long_won_trades:.2f}")
            print(f"Percentage of Short Trades Won: {pct_of_short_won_trades:.2f}")
            print(f"Percentage of Long Trades Lost: {pct_of_long_lost_trades:.2f}")
            print(f"Percentage of Short Trades Lost: {pct_of_short_lost_trades:.2f}")
            print("--------------------------------------------------------")
        return obj

    def giannis(self, show_report = True):
        self.df = self.service.reconstruct_synthetic_prices(self.df, actual_column=self.actual_columns)
        all_possible_targets = [None, 0.5, 1, 2, 3, 4, 5]
        all_possible_stoplosses = [None, 0.5, 1, 2, 3, 4, 5]
        all_probs_filter = [None, 0.5, 0.6, 0.7, 0.8, 0.9]
        best_net = 0
        results = []
        pbar = tqdm(total=len(all_probs_filter) * len(all_possible_targets) * len(all_possible_stoplosses), desc='Backtesting')
        for probs_filter in all_probs_filter:
            for target in all_possible_targets:
                for stop_loss in all_possible_stoplosses:
                    trades_df = self.queue_core(filter=probs_filter, target=target, stoploss=stop_loss)
                    response = self.queue_analysis(trades_df, show_report=False)
                    results.append(response)
                    pbar.update(1)
                    if response['net_pnl'] > best_net:
                        best_net = response['net_pnl']
                        printc(f'\tNew best: {response["net_pnl"]}\n\t with params: {response}', 'green')
        pbar.close()
        large_Df = pd.DataFrame(results)
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_Df.sort_values(by="net_pnl", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_Df.sort_values(by="avg_pnl", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')

            printc(f'{large_Df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
            printc(f'Last note: \n\tWinRate unique values: {large_Df["win_rate"].unique()}', color='green')
        return large_Df

    def propabilistic_giannis(self, show_report=True):
        all_props = [0.4,0.5,0.6,0.7,0.75,0.8,0.85,0.9,0.95]
        all_holds = [None, 0.3,0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
        all_possible_targets = [None, 0.5, 1, 2, 3, 4, 5]
        all_possible_stoplosses = [None, 0.5, 1, 2, 3, 4, 5]
        best_net = 0
        results = []
        pbar = tqdm(total=len(all_props) * len(all_possible_targets) * len(all_possible_stoplosses)*len(all_holds), desc='Backtesting')
        for filter in all_props:
            for hold_filter in all_holds:
                for target in all_possible_targets:
                    for stop_loss in all_possible_stoplosses:
                        response = self.total_probabilities_core(filter=filter, hold_filter=hold_filter, target=target, stoploss=stop_loss)
                        total_net = np.sum(response) if len(response) > 0 else 0
                        if total_net> best_net:
                            best_net = total_net
                            printc(f'\tNew best: {total_net}\n\t with params: {filter, hold_filter, target, stop_loss}', 'green')
                        avg_net = np.mean(response) if len(response) > 0 else 0
                        total_trades = len(response)
                        win_rate = len([x for x in response if x > 0]) / len(response) if len(response) > 0 else 0
                        max_profit = np.max(response) if len(response) > 0 else 0
                        min_profit = np.min(response) if len(response) > 0 else 0
                        consequtive_wins = self.service.find_consequtives(response, 1)
                        consequtive_losses = self.service.find_consequtives(response, -1)
                        new_obj = {
                            'probs_filter': filter,
                            'hold_filter': hold_filter,
                            'target': target,
                            'stoploss': stop_loss,
                            'net': total_net,
                            'avg_net': avg_net,
                            'total_trades': total_trades,
                            'win_rate': win_rate,
                            'max_profit': max_profit,
                            'min_profit': min_profit,
                            'consequtive_wins': consequtive_wins,
                            'consequtive_losses': consequtive_losses
                        }
                        results.append(new_obj)
                        pbar.update(1)

        pbar.close()
        large_df = pd.DataFrame(results)
        if show_report:
            printc('----------------------REPORT START----------------------', color='green')
            printc(f'Continuing to show top results based on NET', color='green')
            printc(f'{large_df.sort_values(by="net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on AVG NET', color='green')
            printc(f'{large_df.sort_values(by="avg_net", ascending=False).head(10)}', color='blue')
            printc(f'Continuing to show top results based on WIN RATE', color='green')
            printc(f'{large_df.sort_values(by="win_rate", ascending=False).head(10)}', color='blue')
            printc('-----------------------REPORT END-----------------------', color='green')
            printc(f'Last note: \n\tWinRate unique values: {large_df["win_rate"].unique()}', color='green')
        return large_df





# file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_NKFSSM.csv'

file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/TFT_VERBAL_OUTPUT_15KTRAIN_ADA_ONLY_LARGER_WINDOW_SIZES_with_more_features_meta_and_uncorell_50.csv'

tide_df = pd.read_csv(file_path)
# model_analysis = StandardModelAnalysis(df=tide_df, predictions_len=5)
# print(f'Successfully set columns :{model_analysis.manual_set_target_columns(prediction_columns_name='predicted', actual_columns_name='actual_pnls')}')
# model_analysis.pseudo_combined_models_analysis(show_report=True, filter=5)

# nesto = NESTORAS(df=tide_df, predictions_len=5)
# print(f'Successfully set columns :{nesto.manual_set_target_columns(prediction_columns_name='predicted', actual_columns_name='actual_pnls')}')
# nesto.pureBloodNesto(show_report=True)

jojos = GEORGIOS(df=tide_df, predictions_len=5)
# print(f'Successfully set columns :{jojos.manual_set_target_columns(prediction_columns_name='predicted', actual_columns_name='actual_pnls')}')
print(f'Successfully set columns :{jojos.manual_configure_cnn(predictions_column='predictions', predictions_probabilities_columns='predictions_probs', actual_column='actual_pnls')}')
jojos.jojo_cnn(show_report=True)
# jojos.jojo(show_report=True)

giannis = GIANNIS(df=tide_df, predictions_len=5)
print(f'Successfully set columns :{giannis.manual_configure_cnn(predictions_column='predictions', predictions_probabilities_columns='predictions_probs', actual_column='actual_pnls')}')
giannis.giannis(show_report=True)
giannis.propabilistic_giannis(show_report=True)

# spyros = SPYRIDWN(df=tide_df, predictions_len=5)
# print(f'Successfully set columns :{spyros.manual_set_target_columns(prediction_columns_name='predicted', actual_columns_name='actual_pnls')}')
# spyros.spyros(show_report=True)

# aggelos = AGGELOS(df=tide_df, predictions_len=5)
# print(f'Successfully set columns :{aggelos.manual_set_target_columns(prediction_columns_name='predicted', actual_columns_name='actual_pnls')}')
# aggelos.aggelos(show_report=True)







#TODO: TOTAL PROBABILTIIES






































# service = utilities()
#
#
#
# current_import_file = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_TIMESERIES_GPT.csv'
# df = pd.read_csv(current_import_file)
# column_names = df.columns.tolist()
# for column in column_names:
#     df = df[df[column] != column]
# print(df)
# new_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/GROUP_A.csv')
#
#
# df['predicted_pnls_free_no_xgb'] = df['predicted_pnls_free_no_xgb'].apply(lambda x: literal_eval(x))
# new_df['TransGPT'] = df['predicted_pnls_free_no_xgb']
#
# df['TransGPT_normal_classified'] = df['predicted_pnls_free_no_xgb'].apply(lambda x: service.classify(x))
# new_df['TransGPT_normal_classified'] = df['TransGPT_normal_classified']
# df['TransGPT_strict_classified'] = df['predicted_pnls_free_no_xgb'].apply(lambda x: service.classify(x, sign_threshold=0))
# new_df['TransGPT_strict_classified'] = df['TransGPT_strict_classified']
# df['TransGPT_avg_classified'] = df['predicted_pnls_free_no_xgb'].apply(lambda x: service.classify(x, use_sign_flips=False))
# new_df['TransGPT_avg_classified'] = df['TransGPT_avg_classified']
# if new_df['tested_on'].values.tolist() != df['tested_on'].values.tolist() or new_df['actual_pnls'].values.tolist() != df['actual_pnls'].values.tolist():
#     warnings.warn(f'The tested_on columns are not the same, please check the data')
# df['predicted_pnls_free'] = df['predicted_pnls_free'].apply(lambda x: literal_eval(x))
# new_df['TransGPT_XGB'] = df['predicted_pnls_free']
#
# df['TransGPT_XGB_normal_classified'] = df['predicted_pnls_free'].apply(lambda x: service.classify(x))
# new_df['TransGPT_XGB_normal_classified'] = df['TransGPT_XGB_normal_classified']
# df['TransGPT_XGB_strict_classified'] = df['predicted_pnls_free'].apply(lambda x: service.classify(x, sign_threshold=0))
# new_df['TransGPT_XGB_strict_classified'] = df['TransGPT_XGB_strict_classified']
# df['TransGPT_XGB_avg_classified'] = df['predicted_pnls_free'].apply(lambda x: service.classify(x, use_sign_flips=False))
# new_df['TransGPT_XGB_avg_classified'] = df['TransGPT_XGB_avg_classified']
#
#
#
# new_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/GROUP_A.csv')
