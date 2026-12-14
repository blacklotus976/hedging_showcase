from datetime import datetime
from itertools import groupby

import numpy as np
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from tqdm import tqdm
import os
from Futures_Statistics.Wrappers import printc, safe_literal_eval
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.SignalTestingCollection import ranged_trading_simulator
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH = ANH_backTest()
import warnings
from Futures_Statistics.Wrappers import print_dataframe_to_txt, pretty_print_statistics

# Suppress specific warnings
warnings.filterwarnings("ignore", message="Boolean Series key will be reindexed to match DataFrame index")
warnings.filterwarnings("ignore", message="invalid value encountered in scalar divide")







class configuration_for_different_timeframes_model():
    def __init__(self, csv_path, predictions_column='predictions', actual_pnls_column='actual_pnls', tested_on_range_column='tested_on', for_coin_column='for_coin', train_hours_column='train_hours', window_size_column='window_size', scaling_used_column='scaling_method', debug_statements=True, coins_col='for_coin'):
        self.df = pd.read_csv(csv_path)
        self.columns = self.df.columns.tolist()
        if debug_statements: printc(f'Columns in the dataframe: {self.columns}', 'green')
        # Identify rows where all values match the column names
        if debug_statements: printc(f'Initial df length: {len(self.df)}', 'green')
        # Identify rows where all values match the column names
        rows_to_drop = self.df.apply(lambda row: all(row[column] == column for column in self.columns), axis=1)
        # Drop the identified rows
        self.df = self.df[~rows_to_drop].reset_index(drop=True)
        if debug_statements: printc(f'Final df length (after dropping duplicate headers: {len(self.df)}', 'green')
        self.coins_col = coins_col

        if scaling_used_column not in self.df.columns:
            self.df[scaling_used_column] = 'no scaler info'

        self.predictions_column = predictions_column
        #debug
        self.df['predictions_type'] = self.df[self.predictions_column].apply(lambda x: type(x))
        self.df[self.predictions_column] = self.df[self.predictions_column].apply(lambda x: safe_literal_eval(x))
        self.actual_pnls_column = actual_pnls_column
        #debug
        self.df['actual_pnls_type'] = self.df[self.actual_pnls_column].apply(lambda x: type(x))
        self.df[self.actual_pnls_column] = self.df[self.actual_pnls_column].apply(lambda x: safe_literal_eval(x))
        self.df.drop(columns=['predictions_type', 'actual_pnls_type'], inplace=True)
        self.tested_on_range_column = tested_on_range_column
        if predictions_column not in self.df.columns:
            raise ValueError(f"Column {predictions_column} not found in the dataframe. Please assign it manually")
        if actual_pnls_column not in self.df.columns:
            raise ValueError(f"Column {actual_pnls_column} not found in the dataframe. Please assign it manually")
        if tested_on_range_column not in self.df.columns:
            raise ValueError(f"Column {tested_on_range_column} not found in the dataframe. Please assign it manually")

        if len(self.df[self.predictions_column]) != len(self.df[self.actual_pnls_column]):
            raise ValueError(f"Length of predictions column [{len(self.df[self.predictions_column])} and actual pnls column [{len(self.df[self.actual_pnls_column])}] columns do not match.")
        self.predictive_horizons = len(self.df[predictions_column].iloc[int(len(self.df)/2)])
        if debug_statements: printc(f'Predictive horizons: {self.predictive_horizons}', 'green')
        if self.predictive_horizons != len(self.df[actual_pnls_column].iloc[int(len(self.df)/2)]):
            mssg = f"Length of predictions column [{len(self.df[self.predictions_column].iloc[int(len(self.df)/2)])}] and actual pnls column [{len(self.df[self.actual_pnls_column].iloc[int(len(self.df)/2)])}] columns do not match.\nShowcasing a mini df with just these columns:\n{self.df[[self.predictions_column, self.actual_pnls_column]]}"
            raise  ValueError(mssg)
        self.unique_coins = self.df[for_coin_column].unique()
        if debug_statements: printc(f'Unique coins: {self.unique_coins}', 'green')


        all_training_hours = self.df[train_hours_column].values.tolist()
        unique_training_hours = self.df[train_hours_column].unique()
        if debug_statements:
            for x in unique_training_hours:
                printc(f'Training hour found : {x}, with type : {type(x)}', 'green')
        all_training_hours = ['max' if (pd.isna(x) or x is np.nan or x is None or x is np.NAN or x is np.NaN ) else x for x in all_training_hours]
        self.df[train_hours_column] = all_training_hours
        if debug_statements: printc(f'final training hours : {all_training_hours}')



        self.different_train_hours = self.df[train_hours_column].unique()
        if debug_statements: printc(f'Different train hours: {self.different_train_hours}', 'green')
        self.different_window_sizes = self.df[window_size_column].unique()
        if debug_statements: printc(f'Different window sizes: {self.different_window_sizes}', 'green')
        if debug_statements: printc(f'there is a set of {len(self.unique_coins)} coins, {len(self.different_train_hours)} different train hours and {len(self.different_window_sizes)} different window sizes, giving: {len(self.different_train_hours)*len(self.different_window_sizes)} predictions on coins: {len(self.unique_coins)}', 'green')


        self.different_combinations_of_predictive_power = {}
        #we need to create a dictionary with keys (training_hours, window_size, coin) for each different combination found in main df
        if debug_statements: pbar = tqdm(total=len(self.df), desc="Sorting rows in sub dfs")
        for index, row in self.df.iterrows():
            training_hours = row[train_hours_column]
            window_size = row[window_size_column]
            coin = row[for_coin_column]
            scaler_used = row[scaling_used_column]
            if (training_hours, window_size, coin, scaler_used) not in self.different_combinations_of_predictive_power:
                self.different_combinations_of_predictive_power[(training_hours, window_size, coin, scaler_used)] = []
            self.different_combinations_of_predictive_power[(training_hours, window_size, coin, scaler_used)].append(row)
            if debug_statements: pbar.update(1)
        if debug_statements: pbar.close()
        for value in self.different_combinations_of_predictive_power.values():
            value = pd.DataFrame(value, columns=self.columns)
        # Remove combinations with zero-length DataFrame as value
        keys_to_remove = [key for key, value in self.different_combinations_of_predictive_power.items() if
                          len(value) == 0]
        for key in keys_to_remove:
            del self.different_combinations_of_predictive_power[key]
        if debug_statements: printc(f'We have {len(self.different_combinations_of_predictive_power)} different combinations of predictive power', 'green')
        if debug_statements: printc(f'More specifically, we cover sub dfs with predictions for the following pairs: \n\t{self.different_combinations_of_predictive_power.keys()}', 'green')
        if debug_statements: printc(f'Analysis is now done, if you want to remove logs, just set debug_statements to False when calling this class', 'green')
        self.all_available_dfs_keys = list(self.different_combinations_of_predictive_power.keys())

        self.timeframes_weights = {}
        for key in self.all_available_dfs_keys:
            # Convert the list of dictionaries to a DataFrame
            self.different_combinations_of_predictive_power[key] = pd.DataFrame(self.different_combinations_of_predictive_power[key], columns=self.columns)
            self.timeframes_weights[key] = 1/self.predictive_horizons
            if debug_statements:
                printc(f'Key: {key}', 'green')
                printc(f'DataFrame:\n{self.different_combinations_of_predictive_power[key].head(10)}', 'green')

        self.trading_simulator = ranged_trading_simulator()

    def save(self):
        #create a folder and save there all dfs according to the available keys
        folder_name = f'saving_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
        folder_path = os.path.join(os.getcwd(), folder_name)
        os.makedirs(folder_path, exist_ok=True)
        for key in self.all_available_dfs_keys:
            # Convert the list of dictionaries to a DataFrame
            df = self.different_combinations_of_predictive_power[key]
            # Save the DataFrame to a CSV file
            file_name = f"{key[0]}_{key[1]}_{key[2]}.csv"
            file_path = os.path.join(folder_path, file_name)
            df.to_csv(file_path, index=False)
            printc(f'Saved {file_path}', 'green')

    def horizon_accuracy(self):
        flag = False
        for value in self.timeframes_weights.values():
            if value != 1 / self.predictive_horizons:
                flag = True
                break
        if flag:
            printc(
                f'The weights are not equal to 1/horizons, so we will not be able to calculate the horizon accuracy correctly, this function has been called before',
                'red')
            return

        printc(f'====================== Horizon Accuracy ===================', 'green')
        horizon_weights = {}  # Dictionary to store weights for each key

        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')

            this_df = self.different_combinations_of_predictive_power[key]
            horizon_accuracies = []  # To store accuracies for weight calculation

            for i in range(self.predictive_horizons):
                # Extract predictions and actual PnLs for the current horizon
                this_df[f'predictions_{i}'] = this_df[self.predictions_column].apply(lambda x: x[i])
                this_df[f'actual_pnls_{i}'] = this_df[self.actual_pnls_column].apply(lambda x: x[i])

                # Calculate accuracy
                this_df[f'accuracy_{i}'] = this_df.apply(
                    lambda row: 0 if pd.isna(row[f'predictions_{i}']) or pd.isna(row[f'actual_pnls_{i}'])
                    else (1 if row[f'predictions_{i}'] * row[f'actual_pnls_{i}'] > 0 else 0), axis=1
                ).astype(int)

                # Filter valid rows
                valid_rows = this_df[this_df[f'accuracy_{i}'] != 0]

                # Overall accuracy
                accuracy = (this_df[f'accuracy_{i}'].sum() / len(this_df[f'accuracy_{i}'])) * 100
                horizon_accuracies.append(accuracy)

                # Log results
                printc(f'\n\tHorizon {i}:', 'green')
                printc(f'\t\tOverall Accuracy: {accuracy:.2f}%, determined over {len(this_df)} examples', 'purple')

            # Calculate weights based on accuracies
            total_accuracy = sum(horizon_accuracies)
            weights = [acc / total_accuracy for acc in horizon_accuracies] if total_accuracy > 0 else [
                                                                                                          1 / self.predictive_horizons] * self.predictive_horizons

            # Store weights for this key
            horizon_weights[key] = weights

            del this_df

        # Save weights for future use
        self.timeframes_weights =horizon_weights
        printc(f'Set weights for each timeframe based on this check:\n{self.timeframes_weights}', 'blue')
        printc(f'======================= Horizon Accuracy ===================', 'green')
        print(f'\n\n')

    def total_strength_accuracy_core(self, this_df):

        # Calculate strength accuracy by summing predictions and handling None values
        this_df['strength_accuracy_spec'] = this_df[self.predictions_column].apply(
            lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None]) if len([i for i in x if i is not None]) != 0  else 0
        )
        # Convert strength accuracy to 1 (positive) or -1 (negative)
        this_df['strength_accuracy'] = this_df['strength_accuracy_spec'].apply(
            lambda x: 1 if x > 0 else -1
        )

        # Calculate the sum of actual PnLs for each row
        this_df['actual_pnls_sum'] = this_df[self.actual_pnls_column].apply(
            lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None])
        )

        # Calculate success metrics
        this_df['success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 else 0, axis=1
        )
        this_df['long_success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                'strength_accuracy_spec'] > 0 else 0, axis=1
        )
        this_df['short_success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                'strength_accuracy_spec'] < 0 else 0, axis=1
        )

        # Calculate overall, long, and short win rates
        overall_accuracy = (this_df['success'].sum() / len(this_df)) * 100
        long_accuracy = (this_df['long_success'].sum() / len(this_df[(this_df['strength_accuracy_spec'] > 0)])) * 100
        short_accuracy = (this_df['short_success'].sum() / len(this_df[(this_df['strength_accuracy_spec'] < 0)])) * 100

        # Log the results
        printc(f'\tOverall Win Rate: {overall_accuracy:.2f}%, determined over {len(this_df)} examples', 'green')
        printc(
            f'\tLong Trades Win Rate: {long_accuracy:.2f}%, determined over {len(this_df[(this_df['strength_accuracy_spec'] > 0)])} examples',
            'cyan')
        printc(
            f'\tShort Trades Win Rate: {short_accuracy:.2f}%, determined over {len(this_df[(this_df['strength_accuracy_spec'] < 0)])} examples',
            'yellow')

        # Threshold-based accuracy analysis
        printc(f'\tAdditionally, a look in accuracy using threshold in some cases:', 'yellow')
        mini_df = pd.DataFrame(
            columns=['threshold', 'overall_accuracy', 'long_accuracy', 'short_accuracy', 'over_n_examples']
        )
        thresholds = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]

        for threshold in thresholds:
            # Filter valid rows based on the threshold
            valid_rows = this_df[
                (this_df['strength_accuracy_spec'] > threshold) | (this_df['strength_accuracy_spec'] < -threshold)
                ]

            if len(valid_rows) > 0:
                overall_accuracy = (valid_rows['success'].sum() / len(valid_rows)) * 100
                long_accuracy = (valid_rows['long_success'].sum() / len(
                    valid_rows[(valid_rows['strength_accuracy_spec'] > 0)])) * 100
                short_accuracy = (valid_rows['short_success'].sum() / len(
                    valid_rows[(valid_rows['strength_accuracy_spec'] < 0)])) * 100
            else:
                overall_accuracy = 0
                long_accuracy = 0
                short_accuracy = 0

            # Append results to mini_df
            mini_df = uiui.append(mini_df, {
                'threshold': threshold,
                'overall_accuracy': overall_accuracy,
                'long_accuracy': long_accuracy,
                'short_accuracy': short_accuracy,
                'over_n_examples': len(valid_rows)
            })

        # Sort and display the mini_df
        mini_df = mini_df.sort_values(by='overall_accuracy', ascending=False)
        printc(f'\t{mini_df}', 'yellow')

        # Clean up
        del this_df
        del mini_df
    def total_strength_accuracy(self):
        printc(f'====================== Total Strength Accuracy ===================', 'green')
        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]
            self.total_strength_accuracy_core(this_df)

        printc(f'======================= Total Strength Accuracy ===================', 'green')
        print('\n\n')

    def total_strength_accuracy_with_weights(self):
        printc(f'====================== Total Strength Accuracy (With Weights) ===================', 'green')
        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]

            # Retrieve weights for the current key
            weights = self.timeframes_weights.get(key, [1 / self.predictive_horizons] * self.predictive_horizons)

            # Calculate weighted strength accuracy by summing weighted predictions
            this_df['strength_accuracy_spec'] = this_df[self.predictions_column].apply(
                lambda x: sum(w * i if i is not None else 0 for w, i in zip(weights, x))
            )

            # Convert strength accuracy to 1 (positive) or -1 (negative)
            this_df['strength_accuracy'] = this_df['strength_accuracy_spec'].apply(
                lambda x: 1 if x > 0 else -1
            )

            # Calculate the sum of actual PnLs for each row
            this_df['actual_pnls_sum'] = this_df[self.actual_pnls_column].apply(
                lambda x: sum(i if i is not None else 0 for i in x)
            )

            # Calculate success metrics
            this_df['success'] = this_df.apply(
                lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 else 0, axis=1
            )
            this_df['long_success'] = this_df.apply(
                lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                    'strength_accuracy_spec'] > 0 else 0, axis=1
            )
            this_df['short_success'] = this_df.apply(
                lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                    'strength_accuracy_spec'] < 0 else 0, axis=1
            )

            # Calculate overall, long, and short win rates
            overall_accuracy = (this_df['success'].sum() / len(this_df)) * 100
            long_accuracy = (this_df['long_success'].sum() / len(
                this_df[(this_df['strength_accuracy_spec'] > 0)])) * 100
            short_accuracy = (this_df['short_success'].sum() / len(
                this_df[(this_df['strength_accuracy_spec'] < 0)])) * 100

            # Log the results
            printc(f'\tOverall Win Rate: {overall_accuracy:.2f}%, determined over {len(this_df)} examples', 'green')
            printc(
                f'\tLong Trades Win Rate: {long_accuracy:.2f}%, determined over {len(this_df[(this_df['strength_accuracy_spec'] > 0)])} examples',
                'cyan')
            printc(
                f'\tShort Trades Win Rate: {short_accuracy:.2f}%, determined over {len(this_df[(this_df['strength_accuracy_spec'] < 0)])} examples',
                'yellow')

            # Threshold-based accuracy analysis
            printc(f'\tAdditionally, a look in accuracy using threshold in some cases:', 'yellow')
            mini_df = pd.DataFrame(
                columns=['threshold', 'overall_accuracy', 'long_accuracy', 'short_accuracy', 'over_n_examples']
            )
            thresholds = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]

            for threshold in thresholds:
                # Filter valid rows based on the threshold
                valid_rows = this_df[
                    (this_df['strength_accuracy_spec'] > threshold) | (this_df['strength_accuracy_spec'] < -threshold)
                    ]

                if len(valid_rows) > 0:
                    overall_accuracy = (valid_rows['success'].sum() / len(valid_rows)) * 100
                    long_accuracy = (valid_rows['long_success'].sum() / len(
                        valid_rows[(valid_rows['strength_accuracy_spec'] > 0)])) * 100
                    short_accuracy = (valid_rows['short_success'].sum() / len(
                        valid_rows[(valid_rows['strength_accuracy_spec'] < 0)])) * 100
                else:
                    overall_accuracy = 0
                    long_accuracy = 0
                    short_accuracy = 0

                # Append results to mini_df
                mini_df = uiui.append(mini_df, {
                    'threshold': threshold,
                    'overall_accuracy': overall_accuracy,
                    'long_accuracy': long_accuracy,
                    'short_accuracy': short_accuracy,
                    'over_n_examples': len(valid_rows)
                })

            # Sort and display the mini_df
            mini_df = mini_df.sort_values(by='overall_accuracy', ascending=False)
            printc(f'\t{mini_df}', 'yellow')

            # Clean up
            del this_df
            del mini_df
        printc(f'======================= Total Strength Accuracy (With Weights) ===================', 'green')
        print('\n\n')

    def btc_guided_strength_accuracy(self):
        printc(f'====================== BTC-Guided Strength Accuracy ===================', 'green')

        # Find all BTC keys
        btc_keys = [key for key in self.all_available_dfs_keys if 'BTC/USDT' in key]

        if not btc_keys:
            printc('No BTC keys found. Exiting...', 'red')
            return

        for btc_key in btc_keys:
            printc(f'Processing BTC key: {btc_key}', 'green')

            # Get the BTC DataFrame
            btc_df = self.different_combinations_of_predictive_power[btc_key]

            # Extract training hours and window size for the current BTC key
            btc_training_hours, btc_window_size, _, btc_scaler = btc_key

            # Validate the `tested_on` column across DataFrames
            btc_tested_on = btc_df[self.tested_on_range_column].iloc[0]
            valid_keys = [
                key for key in self.all_available_dfs_keys
                if self.different_combinations_of_predictive_power[key][self.tested_on_range_column].iloc[
                       0] == btc_tested_on
                   and key[0] == btc_training_hours and key[1] == btc_window_size
            ]

            if not valid_keys:
                printc(f'No valid DataFrames found for BTC key: {btc_key}. Skipping...', 'yellow')
                continue

            printc(f'Valid keys with matching `tested_on`, training hours, and window size: {valid_keys}', 'green')

            # Perform calculations using BTC predictions
            btc_predictions = btc_df[self.predictions_column].apply(
                lambda x: sum(i if i is not None else 0 for i in x) if isinstance(x, list) else x
            )

            # Ensure indices are aligned
            btc_predictions = btc_predictions.reset_index(drop=True)

            for key in valid_keys:
                if key == btc_key:
                    continue  # Skip BTC itself

                printc(f'For combination df of {key} we have:', 'green')
                this_df = self.different_combinations_of_predictive_power[key]

                # Ensure indices are aligned
                this_df = this_df.reset_index(drop=True)

                # Use BTC predictions for calculations
                this_df['btc_guided_success'] = this_df.apply(
                    lambda row: 1 if row.name < len(btc_predictions) and btc_predictions.iloc[row.name] * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 else 0, axis=1
                )
                this_df['btc_guided_long_success'] = this_df.apply(
                    lambda row: 1 if row.name < len(btc_predictions) and btc_predictions.iloc[row.name] * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 and btc_predictions.iloc[
                                         row.name] > 0 else 0, axis=1
                )
                this_df['btc_guided_short_success'] = this_df.apply(
                    lambda row: 1 if row.name < len(btc_predictions) and btc_predictions.iloc[row.name] * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 and btc_predictions.iloc[
                                         row.name] < 0 else 0, axis=1
                )

                # Calculate BTC-advised predictions
                this_df['btc_advised_predictions'] = this_df.apply(
                    lambda row: [(btc_predictions.iloc[row.name] + (i if i is not None else 0)) / 2 for i in
                                 row[self.predictions_column]]
                    if row.name < len(btc_predictions) and isinstance(row[self.predictions_column], list) else [],
                    axis=1
                )

                # Calculate BTC-advised success metrics
                this_df['btc_advised_success'] = this_df.apply(
                    lambda row: 1 if sum(row['btc_advised_predictions']) * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 else 0, axis=1
                )
                this_df['btc_advised_long_success'] = this_df.apply(
                    lambda row: 1 if sum(row['btc_advised_predictions']) * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 and sum(
                        row['btc_advised_predictions']) > 0 else 0, axis=1
                )
                this_df['btc_advised_short_success'] = this_df.apply(
                    lambda row: 1 if sum(row['btc_advised_predictions']) * sum(
                        i if i is not None else 0 for i in row[self.actual_pnls_column]) > 0 and sum(
                        row['btc_advised_predictions']) < 0 else 0, axis=1
                )

                # Threshold-based analysis
                thresholds = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]
                guided_mini_df = pd.DataFrame(
                    columns=['threshold', 'overall_accuracy', 'long_accuracy', 'short_accuracy', 'over_n_examples'])
                advised_mini_df = pd.DataFrame(
                    columns=['threshold', 'overall_accuracy', 'long_accuracy', 'short_accuracy', 'over_n_examples'])

                for threshold in thresholds:
                    # BTC-guided threshold analysis
                    guided_valid_rows = this_df[
                        (btc_predictions.abs() > threshold)
                    ]
                    if len(guided_valid_rows) > 0:
                        guided_overall_accuracy = (guided_valid_rows['btc_guided_success'].sum() / len(
                            guided_valid_rows)) * 100
                        guided_long_accuracy = (guided_valid_rows['btc_guided_long_success'].sum() / len(
                            guided_valid_rows[btc_predictions > 0])) * 100
                        guided_short_accuracy = (guided_valid_rows['btc_guided_short_success'].sum() / len(
                            guided_valid_rows[btc_predictions < 0])) * 100
                    else:
                        guided_overall_accuracy = guided_long_accuracy = guided_short_accuracy = 0

                    guided_mini_df = uiui.append(guided_mini_df, {
                        'threshold': threshold,
                        'overall_accuracy': guided_overall_accuracy,
                        'long_accuracy': guided_long_accuracy,
                        'short_accuracy': guided_short_accuracy,
                        'over_n_examples': len(guided_valid_rows)
                    })

                    # BTC-advised threshold analysis
                    advised_valid_rows = this_df[
                        (this_df['btc_advised_predictions'].apply(lambda x: abs(sum(x))) > threshold)
                    ]
                    if len(advised_valid_rows) > 0:
                        advised_overall_accuracy = (advised_valid_rows['btc_advised_success'].sum() / len(
                            advised_valid_rows)) * 100
                        advised_long_accuracy = (advised_valid_rows['btc_advised_long_success'].sum() / len(
                            advised_valid_rows[
                                advised_valid_rows['btc_advised_predictions'].apply(lambda x: sum(x) > 0)])) * 100
                        advised_short_accuracy = (advised_valid_rows['btc_advised_short_success'].sum() / len(
                            advised_valid_rows[
                                advised_valid_rows['btc_advised_predictions'].apply(lambda x: sum(x) < 0)])) * 100
                    else:
                        advised_overall_accuracy = advised_long_accuracy = advised_short_accuracy = 0

                    advised_mini_df = uiui.append(advised_mini_df, {
                        'threshold': threshold,
                        'overall_accuracy': advised_overall_accuracy,
                        'long_accuracy': advised_long_accuracy,
                        'short_accuracy': advised_short_accuracy,
                        'over_n_examples': len(advised_valid_rows)
                    })

                # Log the mini DataFrames
                printc(f'\tBTC-Guided Threshold Analysis:\n{guided_mini_df}', 'yellow')
                printc(f'\tBTC-Advised Threshold Analysis:\n{advised_mini_df}', 'cyan')

            printc(f'======================= BTC-Guided Strength Accuracy ===================', 'green')
            print('\n\n')

    def add_prediction_count_and_accuracy_with_pnl_check_core(self, this_df):
        # Add a column for the count of positive predictions
        this_df['positive_count'] = this_df[self.predictions_column].apply(
            lambda x: sum(1 for i in x if i is not None and i > 0) if isinstance(x, list) else 0
        )

        # Classify as long (1), short (-1), or neutral (0)
        this_df['classification'] = this_df.apply(
            lambda row: 1 if row['positive_count'] > len(row[self.predictions_column]) / 2 else
            (0 if row['positive_count'] == len(row[self.predictions_column]) / 2 else -1),
            axis=1
        )

        # Add a column for the count of positive actual PnLs
        this_df['final_pnl'] = this_df[self.actual_pnls_column].apply(
            lambda x: sum(i for i in x if i is not None) / len([i for i in x if i is not None]) if isinstance(x,
                                                                                                              list) else 0
        )

        # Calculate counts for positive predictions and their positive PnLs
        positive_predictions = this_df[this_df['classification'] == 1]
        positive_with_positive_pnl = positive_predictions[positive_predictions['final_pnl'] > 0].shape[0]
        long_winrate = (positive_with_positive_pnl / len(positive_predictions)) * 100 if len(
            positive_predictions) > 0 else 0

        # Calculate counts for negative predictions and their positive PnLs
        negative_predictions = this_df[this_df['classification'] == -1]
        negative_with_positive_pnl = negative_predictions[negative_predictions['final_pnl'] > 0].shape[0]
        short_winrate = (negative_with_positive_pnl / len(negative_predictions)) * 100 if len(
            negative_predictions) > 0 else 0

        # Calculate overall counts
        total_predictions = this_df[this_df['classification'] != 0]
        total_correct = total_predictions[
            ((total_predictions['final_pnl'] > 0) & (total_predictions['classification'] == 1)) |
            ((total_predictions['final_pnl'] < 0) & (total_predictions['classification'] == -1))
            ].shape[0]
        overall_winrate = (total_correct / len(total_predictions)) * 100 if len(total_predictions) > 0 else 0

        # Log the results
        printc(f'\tOverall Win Rate: {overall_winrate:.2f}%, determined over {len(total_predictions)} examples',
               'green')
        printc(f'\tLong Trades Win Rate: {long_winrate:.2f}%, determined over {len(positive_predictions)} examples',
               'cyan')
        printc(
            f'\tShort Trades Win Rate: {short_winrate:.2f}%, determined over {len(negative_predictions)} examples',
            'yellow')

        # Mini DataFrame for threshold analysis
        printc(f'\tThreshold-based Win Rate Analysis:', 'yellow')
        thresholds = [4, 5, 6, 7]  # Define thresholds
        mini_df = pd.DataFrame(
            columns=['threshold', 'winrate', 'type', 'over_n_examples'])

        for threshold in thresholds:
            filtered_df_long = this_df[this_df['positive_count'] > threshold]
            filtered_df_short = this_df[this_df['positive_count'] < self.predictive_horizons - threshold]
            if len(filtered_df_long) > 0 and len(filtered_df_short) > 0:
                total_correct_long = filtered_df_long[
                    ((filtered_df_long['final_pnl'] > 0) & (filtered_df_long['classification'] == 1)) |
                    ((filtered_df_long['final_pnl'] < 0) & (filtered_df_long['classification'] == -1))
                    ].shape[0]
                long_overall_winrate = (total_correct_long / len(filtered_df_long)) * 100 if len(
                    filtered_df_long) > 0 else 0

                total_correct_short = filtered_df_short[
                    ((filtered_df_short['final_pnl'] > 0) & (filtered_df_short['classification'] == 1)) |
                    ((filtered_df_short['final_pnl'] < 0) & (filtered_df_short['classification'] == -1))
                    ].shape[0]
                short_overall_winrate = (total_correct_short / len(filtered_df_short)) * 100 if len(
                    filtered_df_short) > 0 else 0
            else:
                long_overall_winrate = short_overall_winrate = 0

            mini_df = uiui.append(mini_df, {
                'threshold': threshold,
                'winrate': long_overall_winrate,
                'type': 'long',
                'over_n_examples': len(filtered_df_long)
            })
            mini_df = uiui.append(mini_df, {
                'threshold': self.predictive_horizons - threshold,
                'winrate': short_overall_winrate,
                'type': 'short',
                'over_n_examples': len(filtered_df_short)
            })

        # Display the mini DataFrame
        printc(f'\t{mini_df.sort_values(by=['winrate'], ascending=False)}', 'yellow')
        del this_df
        del mini_df
    def add_prediction_count_and_accuracy_with_pnl_check(self):
        printc(f'====================== Prediction Count and Accuracy with PnL Check ===================', 'green')

        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]

            self.add_prediction_count_and_accuracy_with_pnl_check_core(this_df)

        printc(f'======================= Prediction Count and Accuracy with PnL Check ===================', 'green')
        print('\n\n')

    def combined_count_and_strength_analysis(self):
        printc(f'====================== Combined Count and Strength Analysis ===================', 'green')

        # Define thresholds
        count_thresholds = [4, 5, 6, 7]
        strength_thresholds = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]

        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]

            # Add a column for the count of positive predictions
            this_df['positive_count'] = this_df[self.predictions_column].apply(
                lambda x: sum(1 for i in x if i is not None and i > 0) if isinstance(x, list) else 0
            )

            # Add a column for the weighted strength of predictions
            this_df['strength'] = this_df[self.predictions_column].apply(
                lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None]) if isinstance(x, list) and len([i for i in x if i is not None]) !=0 else 0
            )

            # Add a column for the sum of actual PnLs
            this_df['actual_pnl_sum'] = this_df[self.actual_pnls_column].apply(
                lambda x: sum(i for i in x if i is not None) / len([i for i in x if i is not None]) if isinstance(x, list) else 0
            )

            # Initialize a DataFrame to store results
            results_df = pd.DataFrame(
                columns=['count_threshold', 'strength_threshold', 'long_winrate', 'short_winrate', 'over_n_examples'])
            pbar = tqdm(total=len(count_thresholds) * len(strength_thresholds), desc="Processing combinations")
            for count_threshold in count_thresholds:
                for strength_threshold in strength_thresholds:
                    pbar.update(1)
                    filtered_df = this_df.copy()

                    #for long:
                    long_df = filtered_df[((filtered_df['positive_count'] > count_threshold) & (filtered_df['strength'] > strength_threshold))]


                    #for short:
                    short_df = filtered_df[((filtered_df['positive_count'] < self.predictive_horizons - count_threshold) & (filtered_df['strength'] < -strength_threshold))]

                    long_win_rate = len(long_df[long_df['actual_pnl_sum']>0])/ len(long_df) * 100 if len(long_df) > 0 else 0
                    short_win_rate = len(short_df[short_df['actual_pnl_sum']>0]) / len(short_df) * 100 if len(short_df) > 0 else 0
                    overall_winrate = (long_win_rate + short_win_rate) / 2

                    results_df = uiui.append(results_df,{
                        'count_threshold': count_threshold,
                        'strength_threshold': strength_threshold,
                        'long_winrate': long_win_rate,
                        'short_winrate': short_win_rate,
                        'total_winrate': overall_winrate,
                        'over_n_examples': len(long_df)+len(short_df),
                    })
            pbar.close()
            # Print the results DataFrame
            printc(
                f'\tResults for {key}:\n{results_df.sort_values(by=["total_winrate"], ascending=False)}',
                'yellow')

        printc(f'======================= Combined Count and Strength Analysis ===================', 'green')


    #TODO: check that it works
    def many_models_composition_prediction_strength_accuracy(self):
        printc(f'====================== Many Models Composition Prediction Strength Accuracy ===================',
               'green')

        # Group keys by coin
        coin_keys = {}
        for key in self.all_available_dfs_keys:
            coin = key[2]  # Assuming the coin is the third element in the key tuple
            if coin not in coin_keys:
                coin_keys[coin] = []
            coin_keys[coin].append(key)

        for coin, keys in coin_keys.items():
            if len(keys) < 2:
                continue  # Skip coins with only one key

            # Check if all DataFrames for the coin have the same `tested_on` column
            tested_on_values = [
                self.different_combinations_of_predictive_power[key][self.tested_on_range_column].iloc[0] for key in
                keys]
            if len(set(tested_on_values)) > 1:
                printc(f'Skipping coin {coin} due to inconsistent `tested_on` values.', 'red')
                continue

            printc(f'Processing coin: {coin}', 'green')

            # Merge predictions
            dfs = [self.different_combinations_of_predictive_power[key] for key in keys]
            merged_df = dfs[0][['timestamp', self.actual_pnls_column]].copy()
            merged_df['final_predictions'] = merged_df.apply(
                lambda row: [
                    sum(df[self.predictions_column].iloc[row.name][i] for df in dfs if
                        df[self.predictions_column].iloc[row.name][i] is not None) / len(dfs)
                    for i in range(self.predictive_horizons)
                ],
                axis=1
            )

           #... make the strength accuracy function callable for df only
            self.total_strength_accuracy_core(merged_df)

        printc(f'======================= Many Models Composition Prediction Strength Accuracy ===================',
               'green')

    # TODO: check that it works
    def many_models_composition_count_accuracy(self):
        printc(f'====================== Many Models Composition Count Accuracy ===================', 'green')

        # Group keys by coin
        coin_keys = {}
        for key in self.all_available_dfs_keys:
            coin = key[2]  # Assuming the coin is the third element in the key tuple
            if coin not in coin_keys:
                coin_keys[coin] = []
            coin_keys[coin].append(key)

        for coin, keys in coin_keys.items():
            if len(keys) < 2:
                continue  # Skip coins with only one key

            # Check if all DataFrames for the coin have the same `tested_on` column
            tested_on_values = [
                self.different_combinations_of_predictive_power[key][self.tested_on_range_column].iloc[0] for key in
                keys
            ]
            if len(set(tested_on_values)) > 1:
                printc(f'Skipping coin {coin} due to inconsistent `tested_on` values.', 'red')
                continue

            printc(f'Processing coin: {coin}', 'green')

            # Merge count predictions
            dfs = [self.different_combinations_of_predictive_power[key] for key in keys]
            merged_df = dfs[0][['timestamp', self.actual_pnls_column]].copy()
            merged_df['final_counts'] = merged_df.apply(
                lambda row: [
                    sum(df['positive_count'].iloc[row.name] for df in dfs) / len(dfs)
                    for _ in range(self.predictive_horizons)
                ],
                axis=1
            )

            # Apply count-based logic
            merged_df['count_signal'] = merged_df['final_counts'].apply(
                lambda counts: 1 if sum(counts) > len(counts) / 2 else
                (-1 if sum(counts) < len(counts) / 2 else 0)
            )

            # ...
            self.add_prediction_count_and_accuracy_with_pnl_check_core(merged_df)

        printc(f'======================= Many Models Composition Count Accuracy ===================', 'green')


    def total_strength_accuracy_with_pnls_core(self, this_df, coin=None, reversed=False):
        mini_df = pd.DataFrame(
            columns=['threshold', 'strategy', 'strategy_params', 'win_rate', 'long_win_rate', 'short_win_rate', 'trades', 'net', 'long_net', 'short_net', 'avg_net', 'avg_long_net', 'avg_short_net', 'avg_win', 'avg_long_win', 'avg_short_win', 'avg_loss', 'avg_long_loss', 'avg_short_loss', 'max_conseq_wins', 'max_conseq_losses', 'max_conseq_long_wins', 'max_conseq_long_losses', 'max_conseq_short_wins', 'max_conseq_short_losses']
        )
        all_coin_data = mdfc.get_ohlcv_data(coin=coin, start_date=this_df[self.tested_on_range_column].iloc[0].split(' to ')[0], end_date=this_df[self.tested_on_range_column].iloc[-1].split(' to ')[1])
        thresholds = [0, 1, 2, 3, 4, 5]
        strategies = ['time_trade', 'trade_with_targets_and_stoploss', 'time_trade_with_stop_loss']#, 'trade_with_target', 'trade_with_targets_and_trailing_stoploss', 'trade_with_target_and_stoploss', 'trade_with_trailing_stoploss', 'trade_with_trailing_stoploss_and_target', 'trade_with_targets', 'trade_with_targets_and_stoploss']
        different_target = [0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10]
        different_stoploss = [-0.5, -1, -1.5, -2, -3]
        different_targets = [[0.5,1], [1,2],  [0.5,1,1.5], [0.75, 1.5, 2], [1, 2, 3], [2,3,5], [0.75,1.5,'moon'] ]#[1,'moon'],
        different_stoplosses = [[-0.5, -1], [-1, -2, -3], [-0.5, -1.5, -3]]
        different_takeouts = [[35,35,30], [50, 25, 25], [50,50], [70, 30]]
        # pbar = tqdm(total=len(this_df)*len(strategies)*len(thresholds), desc=f"Processing valid rows and combinations for coin : {coin}")
        for threshold in thresholds:
            # Filter valid rows based on the threshold
            valid_rows = this_df[
                (this_df['strength_accuracy_spec'] > threshold) | (this_df['strength_accuracy_spec'] < -threshold)
                ]

            if len(valid_rows) > 0:
                for strategy in strategies:
                    if strategy == 'time_trade':
                        strategy_pnls = []
                        strategy_durations = []
                        strategy_dirs = []
                        for _, row in valid_rows.iterrows():
                            # pbar.update(1)
                            trade_range = row[self.tested_on_range_column]
                            # 2024-06-17 16:00:00 to 2024-06-18 00:00:00
                            trade_start = trade_range.split(' to ')[0]
                            trade_end = trade_range.split(' to ')[1]
                            this_trade_data = all_coin_data[((all_coin_data['timestamp']>=trade_start) & (all_coin_data['timestamp']<=trade_end))]

                            net, duration = self.trading_simulator.time_trade(df=this_trade_data, dir='Long' if row['strength_accuracy_spec']>0 else 'Short')
                            strategy_pnls.append(net)
                            strategy_durations.append(duration)
                            strategy_dirs.append('Long' if row['strength_accuracy_spec']>0 else 'Short')
                            strategy_params = 'empty'
                            if reversed: strategy_params = {
                                'main':'empty',
                                'condition':'reversed'
                            }

                        obj = {
                            'threshold': threshold,
                            'strategy': strategy,
                            'strategy_params': strategy_params,
                            'win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if pnl > 0]) / len(
                                strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                            'long_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'short_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'trades': len(strategy_pnls),
                            'net': sum(strategy_pnls),
                            'long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Long']),
                            'short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Short']),
                            'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(strategy_pnls) > 0 else 0,
                            'avg_long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_net': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                            'avg_long_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                            'avg_long_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl < 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl < 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'max_conseq_wins': max([len(list(g)) for k, g in groupby(strategy_pnls) if k > 0], default=0),
                            'max_conseq_losses': max([len(list(g)) for k, g in groupby(strategy_pnls) if k < 0], default=0),
                            'max_conseq_long_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Long'], default=0),
                            'max_conseq_long_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Long'], default=0),
                            'max_conseq_short_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Short'], default=0),
                            'max_conseq_short_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Short'], default=0),
                            'avg_trade_duration': sum(strategy_durations) / len(strategy_durations) if len(
                                strategy_durations) > 0 else 0,
                            'avg_long_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        }
                        mini_df = uiui.append(mini_df, obj)
                    elif strategy == 'time_trade_with_stop_loss':
                        for stoploss in different_stoploss:
                            strategy_pnls = []
                            strategy_durations = []
                            strategy_dirs = []
                            for _, row in valid_rows.iterrows():
                                # pbar.update(1)
                                trade_range = row[self.tested_on_range_column]
                                trade_start = trade_range.split(' to ')[0]
                                trade_end = trade_range.split(' to ')[1]
                                this_trade_data = all_coin_data[((all_coin_data['timestamp']>=trade_start) & (all_coin_data['timestamp']<=trade_end))]

                                net, duration = self.trading_simulator.time_trade_with_stop_loss(df=this_trade_data, dir='Long' if row['strength_accuracy_spec']>0 else 'Short', stop_loss=stoploss)
                                strategy_pnls.append(net)
                                strategy_durations.append(duration)
                                strategy_dirs.append('Long' if row['strength_accuracy_spec']>0 else 'Short')
                                strategy_params = {'sl':stoploss}
                            if reversed:
                                strategy_params['condition']='reversed'
                            obj = {
                                'threshold': threshold,
                                'strategy': strategy,
                                'strategy_params': strategy_params,
                                'win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if pnl > 0]) / len(
                                strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                            'long_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'short_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'trades': len(strategy_pnls),
                            'net': sum(strategy_pnls),
                            'long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Long']),
                            'short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Short']),
                            'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(strategy_pnls) > 0 else 0,
                            'avg_long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_net': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                            'avg_long_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                            'avg_long_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl < 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl < 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'max_conseq_wins': max([len(list(g)) for k, g in groupby(strategy_pnls) if k > 0], default=0),
                            'max_conseq_losses': max([len(list(g)) for k, g in groupby(strategy_pnls) if k < 0], default=0),
                            'max_conseq_long_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Long'], default=0),
                            'max_conseq_long_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Long'], default=0),
                            'max_conseq_short_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Short'], default=0),
                            'max_conseq_short_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Short'], default=0),
                            'avg_trade_duration': sum(strategy_durations) / len(strategy_durations) if len(
                                strategy_durations) > 0 else 0,
                            'avg_long_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        }
                            mini_df = uiui.append(mini_df, obj)

                        # pbar.update(1)
                    elif strategy == 'trade_with_targets_and_trailing_stoploss':
                        smaller_pbar = tqdm(total=len(different_targets)*len(different_stoplosses)*len(different_takeouts)*len(different_takeouts), desc=f"Processing valid rows and combinations for coin : {coin}")
                        for targets in different_targets:
                            for stoplosses in different_stoplosses:
                                for takeouts in different_takeouts:
                                    for sl_takeouts in different_takeouts:
                                        smaller_pbar.update(1)
                                        if len(targets) == len(takeouts) and len(stoplosses) == len(sl_takeouts):
                                            strategy_pnls = []
                                            strategy_durations = []
                                            strategy_dirs = []
                                            for _, row in valid_rows.iterrows():
                                                # pbar.update(1)
                                                trade_range = row[self.tested_on_range_column]
                                                trade_start = trade_range.split(' to ')[0]
                                                trade_end = trade_range.split(' to ')[1]
                                                this_trade_data = all_coin_data[((all_coin_data['timestamp']>=trade_start) & (all_coin_data['timestamp']<=trade_end))]

                                                net, duration = self.trading_simulator.trade_with_targets_and_trailing_stoploss(df=this_trade_data, dir='Long' if row['strength_accuracy_spec']>0 else 'Short', targets=targets, stoplosses=stoplosses, target_takeouts=takeouts, stoploss_takeouts=sl_takeouts)
                                                strategy_pnls.append(net)
                                                strategy_durations.append(duration)
                                                strategy_dirs.append('Long' if row['strength_accuracy_spec']>0 else 'Short')
                                                strategy_params = {'targets': targets, 'stoplosses': stoplosses, 'takeouts': takeouts, 'sl_takeouts': sl_takeouts}
                                                if reversed:
                                                    strategy_params['condition'] = 'reversed'
                                                obj = {
                                                    'threshold': threshold,
                                                    'strategy': strategy,
                                                    'strategy_params': strategy_params,
                                                    'win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0]) / len(
                                                        strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                                                    'long_win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) * 100 if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'short_win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) * 100 if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'trades': len(strategy_pnls),
                                                    'net': sum(strategy_pnls),
                                                    'long_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Long']),
                                                    'short_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Short']),
                                                    'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(
                                                        strategy_pnls) > 0 else 0,
                                                    'avg_long_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                                        [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                                        [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                                                    'avg_long_win': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_win': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                                        [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                                        [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                                                    'avg_long_loss': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl < 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_loss': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl < 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'max_conseq_wins': max(
                                                        [len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                                        default=0),
                                                    'max_conseq_losses': max(
                                                        [len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                                        default=0),
                                                    'max_conseq_long_wins': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] > 0 and k[1] == 'Long'], default=0),
                                                    'max_conseq_long_losses': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] < 0 and k[1] == 'Long'], default=0),
                                                    'max_conseq_short_wins': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] > 0 and k[1] == 'Short'], default=0),
                                                    'max_conseq_short_losses': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] < 0 and k[1] == 'Short'], default=0),
                                                    'avg_trade_duration': sum(strategy_durations) / len(
                                                        strategy_durations) if len(
                                                        strategy_durations) > 0 else 0,
                                                    'avg_long_trade_duration': sum(
                                                        [duration for duration, direction in
                                                         zip(strategy_durations, strategy_dirs) if
                                                         direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_trade_duration': sum(
                                                        [duration for duration, direction in
                                                         zip(strategy_durations, strategy_dirs) if
                                                         direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                }
                                                mini_df = uiui.append(mini_df, obj)

                        smaller_pbar.close()
                        # print(mini_df)
                    elif strategy == 'trade_with_targets_and_stoploss':
                        smaller_pbar = tqdm(total=len(different_targets)*len(different_stoploss)*len(different_takeouts), desc=f"Processing valid rows and combinations for coin : {coin}")
                        for targets in different_targets:
                            for stoploss in different_stoploss:
                                for takeouts in different_takeouts:
                                        smaller_pbar.update(1)
                                        if len(targets) == len(takeouts):
                                            strategy_pnls = []
                                            strategy_durations = []
                                            strategy_dirs = []
                                            for _, row in valid_rows.iterrows():
                                                # pbar.update(1)
                                                trade_range = row[self.tested_on_range_column]
                                                trade_start = trade_range.split(' to ')[0]
                                                trade_end = trade_range.split(' to ')[1]
                                                this_trade_data = all_coin_data[((all_coin_data['timestamp']>=trade_start) & (all_coin_data['timestamp']<=trade_end))]

                                                net, duration,_ = self.trading_simulator.trade_with_targets_and_stoploss(df=this_trade_data, dir='Long' if row['strength_accuracy_spec']>0 else 'Short', targets=targets, stoploss=stoploss, takeouts=takeouts)
                                                strategy_pnls.append(net)
                                                strategy_durations.append(duration)
                                                strategy_dirs.append('Long' if row['strength_accuracy_spec']>0 else 'Short')
                                                strategy_params = {'targets': targets, 'stoploss': stoploss, 'takeouts': takeouts}
                                                if reversed:
                                                    strategy_params['condition'] = 'reversed'
                                                obj = {
                                                    'threshold': threshold,
                                                    'strategy': strategy,
                                                    'strategy_params': strategy_params,
                                                    'win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0]) / len(
                                                        strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                                                    'long_win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) * 100 if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'short_win_rate': len(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) * 100 if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'trades': len(strategy_pnls),
                                                    'net': sum(strategy_pnls),
                                                    'long_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Long']),
                                                    'short_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Short']),
                                                    'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(
                                                        strategy_pnls) > 0 else 0,
                                                    'avg_long_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_net': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                                        [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                                        [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                                                    'avg_long_win': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_win': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl > 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                                        [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                                        [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                                                    'avg_long_loss': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl < 0 and direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_loss': sum(
                                                        [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                         pnl < 0 and direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                    'max_conseq_wins': max(
                                                        [len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                                        default=0),
                                                    'max_conseq_losses': max(
                                                        [len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                                        default=0),
                                                    'max_conseq_long_wins': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] > 0 and k[1] == 'Long'], default=0),
                                                    'max_conseq_long_losses': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] < 0 and k[1] == 'Long'], default=0),
                                                    'max_conseq_short_wins': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] > 0 and k[1] == 'Short'], default=0),
                                                    'max_conseq_short_losses': max(
                                                        [len(list(g)) for k, g in
                                                         groupby(zip(strategy_pnls, strategy_dirs)) if
                                                         k[0] < 0 and k[1] == 'Short'], default=0),
                                                    'avg_trade_duration': sum(strategy_durations) / len(
                                                        strategy_durations) if len(
                                                        strategy_durations) > 0 else 0,
                                                    'avg_long_trade_duration': sum(
                                                        [duration for duration, direction in
                                                         zip(strategy_durations, strategy_dirs) if
                                                         direction == 'Long']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Long']) > 0 else 0,
                                                    'avg_short_trade_duration': sum(
                                                        [duration for duration, direction in
                                                         zip(strategy_durations, strategy_dirs) if
                                                         direction == 'Short']) / len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) if len(
                                                        [direction for direction in strategy_dirs if
                                                         direction == 'Short']) > 0 else 0,
                                                }
                                                mini_df = uiui.append(mini_df, obj)

                        smaller_pbar.close()
                        # print(mini_df)
            else:
                continue



        # Sort and display the mini_df
        mini_df = mini_df.sort_values(by=['net', 'win_rate'], ascending=False)
        printc(f'\t{mini_df.head(100)}', 'yellow')

        # Clean up
        del this_df
        del mini_df


    def total_strength_accuracy_one_strategy_report(self, strategy:str, strategy_params:dict, filename:str=None, current_fees=0.02, coins_weights:dict=None):

        # this_df = self.df
        # if len(coins) == 0:
        #     coins = this_df[self.coins_col].unique().tolist()
        # print(f'For coins : {coins}')

        acceptable_strategies = ['time_trade', 'trade_with_targets_and_stoploss',
                                 'time_trade_with_stop_loss']  # , 'trade_with_target', 'trade_with_targets_and_trailing_stoploss', 'trade_with_target_and_stoploss', 'trade_with_trailing_stoploss', 'trade_with_trailing_stoploss_and_target', 'trade_with_targets', 'trade_with_targets_and_stoploss']
        if strategy not in acceptable_strategies:
            raise ValueError(f"Strategy {strategy} not recognized. Acceptable strategies are: {acceptable_strategies}")


        trades_df = pd.DataFrame(columns=['start', 'end', 'dir', 'open', 'close', 'pnl', 'case', 'coin', ])
        statistics = {}



        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]
            # Calculate strength accuracy by summing predictions and handling None values
            this_df['strength_accuracy_spec'] = this_df[self.predictions_column].apply(
                lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None]) if len(
                    [i for i in x if i is not None]) is not 0 else 0
            )
            coin = key[2]  # Assuming the coin is the third element in the key tuple

            all_coin_data = mdfc.get_ohlcv_data(coin=coin,
                                                start_date=this_df[self.tested_on_range_column].iloc[0].split(' to ')[
                                                    0],
                                                end_date=this_df[self.tested_on_range_column].iloc[-1].split(' to ')[1])
            try:
                threshold = strategy_params[coin]['threshold'] if 'threshold' in strategy_params else 0
            except Exception:
                threshold = strategy_params['threshold'] if 'threshold' in strategy_params else 0
            valid_rows = this_df[
                (this_df['strength_accuracy_spec'] > threshold) | (this_df['strength_accuracy_spec'] < -threshold)
                ]
            print(f' For coin {coin}, found {len(valid_rows)} valid rows')

            if len(valid_rows) > 0:
                if strategy == 'time_trade':
                    strategy_pnls = []
                    strategy_durations = []
                    strategy_dirs = []
                    for _, row in valid_rows.iterrows():
                        # pbar.update(1)
                        trade_range = row[self.tested_on_range_column]
                        # 2024-06-17 16:00:00 to 2024-06-18 00:00:00
                        trade_start = trade_range.split(' to ')[0]
                        trade_end = trade_range.split(' to ')[1]
                        this_trade_data = all_coin_data[((all_coin_data['timestamp'] >= trade_start) & (
                                    all_coin_data['timestamp'] <= trade_end))]
                        net, duration = self.trading_simulator.time_trade(df=this_trade_data, dir='Long' if row[
                                                                                                                'strength_accuracy_spec'] > 0 else 'Short')
                        strategy_pnls.append(net)
                        strategy_durations.append(duration)
                        strategy_dirs.append('Long' if row['strength_accuracy_spec'] > 0 else 'Short')
                        strategy_params = 'empty'
                        if reversed: strategy_params = {
                            'main': 'empty',
                            'condition': 'reversed'
                        }

                    obj = {
                        'threshold': threshold,
                        'strategy': strategy,
                        'strategy_params': strategy_params,
                        'win_rate': len(
                            [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if pnl > 0]) / len(
                            strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                        'long_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                              pnl > 0 and direction == 'Long']) / len(
                            [direction for direction in strategy_dirs if direction == 'Long']) * 100 if len(
                            [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                        'short_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                               pnl > 0 and direction == 'Short']) / len(
                            [direction for direction in strategy_dirs if direction == 'Short']) * 100 if len(
                            [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        'trades': len(strategy_pnls),
                        'net': sum(strategy_pnls),
                        'long_net': sum(
                            [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Long']),
                        'short_net': sum(
                            [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if direction == 'Short']),
                        'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(strategy_pnls) > 0 else 0,
                        'avg_long_net': sum(
                            [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                             direction == 'Long']) / len(
                            [direction for direction in strategy_dirs if direction == 'Long']) if len(
                            [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                        'avg_short_net': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                              direction == 'Short']) / len(
                            [direction for direction in strategy_dirs if direction == 'Short']) if len(
                            [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                            [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                            [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                        'avg_long_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                             pnl > 0 and direction == 'Long']) / len(
                            [direction for direction in strategy_dirs if direction == 'Long']) if len(
                            [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                        'avg_short_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                              pnl > 0 and direction == 'Short']) / len(
                            [direction for direction in strategy_dirs if direction == 'Short']) if len(
                            [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                            [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                            [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                        'avg_long_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                              pnl < 0 and direction == 'Long']) / len(
                            [direction for direction in strategy_dirs if direction == 'Long']) if len(
                            [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                        'avg_short_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                               pnl < 0 and direction == 'Short']) / len(
                            [direction for direction in strategy_dirs if direction == 'Short']) if len(
                            [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        'max_conseq_wins': max([len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                               default=0),
                        'max_conseq_losses': max([len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                                 default=0),
                        'max_conseq_long_wins': max(
                            [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                             k[0] > 0 and k[1] == 'Long'], default=0),
                        'max_conseq_long_losses': max(
                            [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                             k[0] < 0 and k[1] == 'Long'], default=0),
                        'max_conseq_short_wins': max(
                            [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                             k[0] > 0 and k[1] == 'Short'], default=0),
                        'max_conseq_short_losses': max(
                            [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                             k[0] < 0 and k[1] == 'Short'], default=0),
                        'avg_trade_duration': sum(strategy_durations) / len(strategy_durations) if len(
                            strategy_durations) > 0 else 0,
                        'avg_long_trade_duration': sum(
                            [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                             direction == 'Long']) / len(
                            [direction for direction in strategy_dirs if direction == 'Long']) if len(
                            [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                        'avg_short_trade_duration': sum(
                            [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                             direction == 'Short']) / len(
                            [direction for direction in strategy_dirs if direction == 'Short']) if len(
                            [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                    }

                elif strategy == 'time_trade_with_stop_loss':
                        stoploss = strategy_params['stoploss']
                        strategy_pnls = []
                        strategy_durations = []
                        strategy_dirs = []
                        for _, row in valid_rows.iterrows():
                            # pbar.update(1)
                            trade_range = row[self.tested_on_range_column]
                            trade_start = trade_range.split(' to ')[0]
                            trade_end = trade_range.split(' to ')[1]
                            this_trade_data = all_coin_data[((all_coin_data['timestamp'] >= trade_start) & (
                                        all_coin_data['timestamp'] <= trade_end))]

                            net, duration = self.trading_simulator.time_trade_with_stop_loss(df=this_trade_data,
                                                                                             dir='Long' if row[
                                                                                                               'strength_accuracy_spec'] > 0 else 'Short',
                                                                                             stop_loss=stoploss)
                            strategy_pnls.append(net)
                            strategy_durations.append(duration)
                            strategy_dirs.append('Long' if row['strength_accuracy_spec'] > 0 else 'Short')
                            strategy_params = {'sl': stoploss}
                        if reversed:
                            strategy_params['condition'] = 'reversed'
                        obj = {
                            'threshold': threshold,
                            'strategy': strategy,
                            'strategy_params': strategy_params,
                            'win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if pnl > 0]) / len(
                                strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                            'long_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'short_win_rate': len([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) * 100 if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'trades': len(strategy_pnls),
                            'net': sum(strategy_pnls),
                            'long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']),
                            'short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Short']),
                            'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(strategy_pnls) > 0 else 0,
                            'avg_long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_net': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                            'avg_long_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_win': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                            'avg_long_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                  pnl < 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_loss': sum([pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                                   pnl < 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                            'max_conseq_wins': max([len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                                   default=0),
                            'max_conseq_losses': max([len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                                     default=0),
                            'max_conseq_long_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Long'], default=0),
                            'max_conseq_long_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Long'], default=0),
                            'max_conseq_short_wins': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Short'], default=0),
                            'max_conseq_short_losses': max(
                                [len(list(g)) for k, g in groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Short'], default=0),
                            'avg_trade_duration': sum(strategy_durations) / len(strategy_durations) if len(
                                strategy_durations) > 0 else 0,
                            'avg_long_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if direction == 'Long']) > 0 else 0,
                            'avg_short_trade_duration': sum(
                                [duration for duration, direction in zip(strategy_durations, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if direction == 'Short']) > 0 else 0,
                        }

                elif strategy == 'trade_with_targets_and_trailing_stoploss':
                    targets = strategy_params['targets']
                    stoplosses = strategy_params['stoplosses']
                    takeouts = strategy_params['takeouts']
                    sl_takeouts = strategy_params['stoploss_takeouts']
                    if len(targets) == len(takeouts) and len(stoplosses) == len(sl_takeouts):
                        strategy_pnls = []
                        strategy_durations = []
                        strategy_dirs = []
                        for _, row in valid_rows.iterrows():
                            # pbar.update(1)
                            trade_range = row[self.tested_on_range_column]
                            trade_start = trade_range.split(' to ')[0]
                            trade_end = trade_range.split(' to ')[1]
                            this_trade_data = all_coin_data[(
                                        (all_coin_data['timestamp'] >= trade_start) & (
                                            all_coin_data['timestamp'] <= trade_end))]

                            net, duration = self.trading_simulator.trade_with_targets_and_trailing_stoploss(
                                df=this_trade_data,
                                dir='Long' if row['strength_accuracy_spec'] > 0 else 'Short',
                                targets=targets, stoplosses=stoplosses, target_takeouts=takeouts,
                                stoploss_takeouts=sl_takeouts)
                            strategy_pnls.append(net)
                            strategy_durations.append(duration)
                            strategy_dirs.append(
                                'Long' if row['strength_accuracy_spec'] > 0 else 'Short')
                            strategy_params = {'targets': targets, 'stoplosses': stoplosses,
                                               'takeouts': takeouts, 'sl_takeouts': sl_takeouts}

                        obj = {
                            'threshold': threshold,
                            'strategy': strategy,
                            'strategy_params': strategy_params,
                            'win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0]) / len(
                                strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                            'long_win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) * 100 if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'short_win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) * 100 if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'trades': len(strategy_pnls),
                            'net': sum(strategy_pnls),
                            'long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']),
                            'short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Short']),
                            'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(
                                strategy_pnls) > 0 else 0,
                            'avg_long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                            'avg_long_win': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_win': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                            'avg_long_loss': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl < 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_loss': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl < 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'max_conseq_wins': max(
                                [len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                default=0),
                            'max_conseq_losses': max(
                                [len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                default=0),
                            'max_conseq_long_wins': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Long'], default=0),
                            'max_conseq_long_losses': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Long'], default=0),
                            'max_conseq_short_wins': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Short'], default=0),
                            'max_conseq_short_losses': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Short'], default=0),
                            'avg_trade_duration': sum(strategy_durations) / len(
                                strategy_durations) if len(
                                strategy_durations) > 0 else 0,
                            'avg_long_trade_duration': sum(
                                [duration for duration, direction in
                                 zip(strategy_durations, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_trade_duration': sum(
                                [duration for duration, direction in
                                 zip(strategy_durations, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                        }
                    else:
                        raise ValueError("Length of targets and takeouts must be the same.")

                elif strategy == 'trade_with_targets_and_stoploss':
                    try:
                        targets = strategy_params[coin]['targets']
                        stoploss = strategy_params[coin]['stoploss']
                        takeouts = strategy_params[coin]['takeouts']
                    except Exception:
                        targets = strategy_params['targets']
                        stoploss = strategy_params['stoploss']
                        takeouts = strategy_params['takeouts']
                    if len(targets) == len(takeouts):
                        strategy_pnls = []
                        strategy_durations = []
                        strategy_dirs = []
                        for _, row in valid_rows.iterrows():
                            # pbar.update(1)
                            trade_range = row[self.tested_on_range_column]
                            trade_start = trade_range.split(' to ')[0]
                            trade_end = trade_range.split(' to ')[1]
                            this_trade_data = all_coin_data[(
                                        (all_coin_data['timestamp'] >= trade_start) & (
                                            all_coin_data['timestamp'] <= trade_end))]

                            net, duration, case = self.trading_simulator.trade_with_targets_and_stoploss(
                                df=this_trade_data,
                                dir='Long' if row['strength_accuracy_spec'] > 0 else 'Short',
                                targets=targets, stoploss=stoploss, takeouts=takeouts)
                            strategy_pnls.append(net)
                            strategy_durations.append(duration)
                            strategy_dirs.append(
                                'Long' if row['strength_accuracy_spec'] > 0 else 'Short')
                            mini_obj = {'start': trade_start,
                                        'end': this_trade_data['timestamp'].iloc[duration],
                                        'dir':'Long' if row['strength_accuracy_spec'] > 0 else 'Short',
                                        'open': this_trade_data['close'].iloc[0],
                                        'close': this_trade_data['close'].iloc[duration],
                                        'pnl': net,
                                        'case': case,
                                        'coin': coin
                                        }
                            trades_df = uiui.append(trades_df, mini_obj)

                        obj = {
                            'win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0]) / len(
                                strategy_pnls) * 100 if len(strategy_pnls) > 0 else 0,
                            'long_win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) * 100 if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'short_win_rate': len(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) * 100 if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'trades': len(strategy_pnls),
                            'net': sum(strategy_pnls),
                            'long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']),
                            'short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Short']),
                            'avg_net': sum(strategy_pnls) / len(strategy_pnls) if len(
                                strategy_pnls) > 0 else 0,
                            'avg_long_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_net': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'avg_win': sum([pnl for pnl in strategy_pnls if pnl > 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl > 0]) > 0 else 0,
                            'avg_long_win': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_win': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl > 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'avg_loss': sum([pnl for pnl in strategy_pnls if pnl < 0]) / len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) if len(
                                [pnl for pnl in strategy_pnls if pnl < 0]) > 0 else 0,
                            'avg_long_loss': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl < 0 and direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_loss': sum(
                                [pnl for pnl, direction in zip(strategy_pnls, strategy_dirs) if
                                 pnl < 0 and direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                            'max_conseq_wins': max(
                                [len(list(g)) for k, g in groupby(strategy_pnls) if k > 0],
                                default=0),
                            'max_conseq_losses': max(
                                [len(list(g)) for k, g in groupby(strategy_pnls) if k < 0],
                                default=0),
                            'max_conseq_long_wins': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Long'], default=0),
                            'max_conseq_long_losses': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Long'], default=0),
                            'max_conseq_short_wins': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] > 0 and k[1] == 'Short'], default=0),
                            'max_conseq_short_losses': max(
                                [len(list(g)) for k, g in
                                 groupby(zip(strategy_pnls, strategy_dirs)) if
                                 k[0] < 0 and k[1] == 'Short'], default=0),
                            'avg_trade_duration': sum(strategy_durations) / len(
                                strategy_durations) if len(
                                strategy_durations) > 0 else 0,
                            'avg_long_trade_duration': sum(
                                [duration for duration, direction in
                                 zip(strategy_durations, strategy_dirs) if
                                 direction == 'Long']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Long']) > 0 else 0,
                            'avg_short_trade_duration': sum(
                                [duration for duration, direction in
                                 zip(strategy_durations, strategy_dirs) if
                                 direction == 'Short']) / len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) if len(
                                [direction for direction in strategy_dirs if
                                 direction == 'Short']) > 0 else 0,
                        }
                    else:
                        raise ValueError("Length of targets and takeouts must be the same.")

            else:
                raise ValueError(f"No Valid rows")

            statistics[coin] = obj

        statistics['overall_net'] = sum([statistics[coin]['net'] for coin in statistics if coin != 'overall_net'])
        statistics['overall_trades'] = sum([statistics[coin]['trades'] for coin in statistics if coin != 'overall_net'])
        statistics['overall_avg_profit'] = statistics['overall_net'] / statistics['overall_trades'] if statistics['overall_trades'] > 0 else 0
        statistics['overall_net_with_fees'] = statistics['overall_net'] - (statistics['overall_trades'] * current_fees)

        temp_flag= False
        if coins_weights is not None:

            list_of_coins = list(coins_weights.keys())
            if list_of_coins != [x[2] for x in self.all_available_dfs_keys]:
                printc(f'[WARNING] The list of coins in weights {list_of_coins} is not the same as the list of coins in the data { [x[2] for x in self.all_available_dfs_keys] }. Pay attention to the order pls!!!\nNO ADVANCED NET FOR YOU!!!', 'red')
            else:
                total_amount_to_invest = sum(coins_weights.values())
                if total_amount_to_invest != 100 * len(self.all_available_dfs_keys):
                    printc(f'[WARNING] The total amount to invest is not the same as the default total amount (100 x {len(self.all_available_dfs_keys)})!!!\nPay attention to the order pls!!!\nNO ADVANCED NET FOR YOU!!!\n\nInstructions:\n\tWe assume as default 100$ per coin, because we base everything on % format. So the total sum of all amounts of all coins should be (how many coins) * 100. We will take it from there...', 'red')
                else:
                    normal_coins_weights = (total_amount_to_invest) / len(self.all_available_dfs_keys)
                    print(f'Normal coin amount is {normal_coins_weights} based on the fact that we have {len(self.all_available_dfs_keys)} coins and total amount: {total_amount_to_invest}')
                    specified_coins_weights = {coin: coins_weights[coin]/normal_coins_weights for coin in coins_weights}
                    multiplication_factor = {coin: specified_coins_weights[coin]/ normal_coins_weights *100 for coin in coins_weights}
                    print(multiplication_factor)
                    statistics['coin_weights co-efficients'] = multiplication_factor
                    statistics['weighted_net'] = sum([statistics[coin]['net'] * multiplication_factor[coin] for coin in coins_weights])
                    statistics['weighted_overall_avg_profit'] = statistics['weighted_net'] / statistics['overall_trades'] if statistics['overall_trades'] > 0 else 0
                    temp_flag = True

        statistics['real_money'] = f'The above results represent % returns, given the fact that 100 units where allocated for each coin. in reality, on the total amount (100 x {len(self.all_available_dfs_keys)}) units, the returns would be:\n[net] {statistics["overall_net"] / len(self.all_available_dfs_keys)} % (without fees),\n[net with fees] {statistics["overall_net_with_fees"] / len(self.all_available_dfs_keys)} %,'
        if temp_flag:
            statistics[
                'real_money'] += f'\n[weighted net] {statistics["weighted_net"] / len(self.all_available_dfs_keys)} % (without fees),\n[weighted net with fees] {(statistics["weighted_net"] - (statistics["overall_trades"] * current_fees)) / len(self.all_available_dfs_keys)} %,'

        print_dataframe_to_txt(
            df=trades_df,
            initial_comment=f'Total Strength Accuracy with PnLs for strategy {strategy} with params {strategy_params})',
            last_comment=f'Statistics on the data above:\n{pretty_print_statistics(statistics)}',
            filename=filename if filename is not None else f'PRODUCED_STRATANAL.txt',
        )




    def total_strength_accuracy_with_pnls(self, special_coins=[], reversed=False, skip_initial=False):
        printc(f'====================== Total Strength Accuracy ===================', 'green')
        if not skip_initial:
            for key in self.all_available_dfs_keys:
                printc(f'For combination df of {key} we have:', 'green')
                this_df = self.different_combinations_of_predictive_power[key]
                # Calculate strength accuracy by summing predictions and handling None values
                this_df['strength_accuracy_spec'] = this_df[self.predictions_column].apply(
                    lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None]) if len([i for i in x if i is not None]) is not 0 else 0
                )
                coin = key[2]  # Assuming the coin is the third element in the key tuple

                # Call the core function for total strength accuracy with PnLs
                self.total_strength_accuracy_with_pnls_core(this_df, coin=coin)
                # exit('exit to test till now')

        if len(special_coins)!=0 :
            for key in self.all_available_dfs_keys:
                if key[2] in special_coins:
                    printc(f'For combination df of {key} we have [REVERSED TEST: {reversed}]:', 'green')
                    this_df = self.different_combinations_of_predictive_power[key]
                    # Calculate strength accuracy by summing predictions and handling None values
                    this_df['strength_accuracy_spec'] = this_df[self.predictions_column].apply(
                        lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None]) if len([i for i in x if i is not None]) is not 0 else 0
                    )
                    if reversed:
                        this_df['strength_accuracy_spec'] = this_df['strength_accuracy_spec'] * -1
                    coin = key[2]  # Assuming the coin is the third element in the key tuple
                    # Call the core function for total strength accuracy with PnLs
                    self.total_strength_accuracy_with_pnls_core(this_df, coin=coin, reversed=reversed)
                    # exit('exit to test till now')





        printc(f'======================= Total Strength Accuracy ===================', 'green')
        print('\n\n')

    def custom_halhhalf_strategy_accuracy_core(self, this_df):
        # Split predictions into two halves
        def split_predictions(predictions):
            mid = len(predictions) // 2
            first_half = predictions[:mid]
            second_half = predictions[mid:] if len(predictions) % 2 == 0 else predictions[mid:]
            return first_half, second_half

        # Calculate strength for each half and determine final direction
        def calculate_strength_and_direction(row):
            first_half, second_half = split_predictions(row[self.predictions_column])
            if len([x for x in first_half if x is not None])==0 or len([x for x in second_half if x is not None])==0: return 0,0,0,0
            first_strength = sum(i for i in first_half if i is not None) / len(
                [i for i in first_half if i is not None]) if first_half else 0
            second_strength = sum(i for i in second_half if i is not None) / len(
                [i for i in second_half if i is not None]) if second_half else 0
            agree = (first_strength > 0 and second_strength > 0) or (first_strength < 0 and second_strength < 0)
            final_direction = second_strength if not agree else first_strength
            return first_strength, second_strength, agree, final_direction

        # Apply the calculation to the DataFrame
        this_df[['first_strength', 'second_strength', 'agree', 'strength_accuracy_spec']] = this_df.apply(
            lambda row: pd.Series(calculate_strength_and_direction(row)), axis=1
        )

        # Convert strength accuracy to 1 (positive) or -1 (negative)
        this_df['strength_accuracy'] = this_df['strength_accuracy_spec'].apply(lambda x: 1 if x > 0 else -1)

        # Calculate the sum of actual PnLs for each row
        this_df['actual_pnls_sum'] = this_df[self.actual_pnls_column].apply(
            lambda x: sum(i if i is not None else 0 for i in x) / len([i for i in x if i is not None])
        )

        # Calculate success metrics
        this_df['success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 else 0, axis=1
        )
        this_df['long_success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                'strength_accuracy_spec'] > 0 else 0, axis=1
        )
        this_df['short_success'] = this_df.apply(
            lambda row: 1 if row['strength_accuracy'] * row['actual_pnls_sum'] > 0 and row[
                'strength_accuracy_spec'] < 0 else 0, axis=1
        )

        # Track agreement/disagreement metrics
        total_agree = this_df['agree'].sum()
        total_disagree = len(this_df) - total_agree
        accuracy_when_agree = (this_df[this_df['agree']]['success'].sum() / total_agree) * 100 if total_agree > 0 else 0
        accuracy_when_disagree = (this_df[~this_df['agree']][
                                      'success'].sum() / total_disagree) * 100 if total_disagree > 0 else 0

        # Calculate overall, long, and short win rates
        overall_accuracy = (this_df['success'].sum() / len(this_df)) * 100
        long_accuracy = (this_df['long_success'].sum() / len(this_df[(this_df['strength_accuracy_spec'] > 0)])) * 100
        short_accuracy = (this_df['short_success'].sum() / len(this_df[(this_df['strength_accuracy_spec'] < 0)])) * 100

        # Log the results
        printc(f'\tOverall Win Rate: {overall_accuracy:.2f}%, determined over {len(this_df)} examples', 'green')
        printc(
            f'\tLong Trades Win Rate: {long_accuracy:.2f}%, determined over {len(this_df[(this_df["strength_accuracy_spec"] > 0)])} examples',
            'cyan')
        printc(
            f'\tShort Trades Win Rate: {short_accuracy:.2f}%, determined over {len(this_df[(this_df["strength_accuracy_spec"] < 0)])} examples',
            'yellow')
        printc(
            f'\tAgreement Accuracy: {accuracy_when_agree:.2f}%, Disagreement Accuracy: {accuracy_when_disagree:.2f}%',
            'blue')

        # # Threshold-based accuracy analysis (only on the second half)
        # printc(f'\tAdditionally, a look in accuracy using threshold on the second half:', 'yellow')
        # mini_df = pd.DataFrame(
        #     columns=['threshold', 'overall_accuracy', 'long_accuracy', 'short_accuracy', 'over_n_examples'])
        # thresholds = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]
        #
        # for threshold in thresholds:
        #     # Filter valid rows based on the threshold on the second half
        #     valid_rows = this_df[this_df['second_strength'].abs() > threshold]
        #
        #     if len(valid_rows) > 0:
        #         overall_accuracy = (valid_rows['success'].sum() / len(valid_rows)) * 100
        #         long_accuracy = (valid_rows['long_success'].sum() / len(
        #             valid_rows[(valid_rows['second_strength'] > 0)])) * 100
        #         short_accuracy = (valid_rows['short_success'].sum() / len(
        #             valid_rows[(valid_rows['second_strength'] < 0)])) * 100
        #     else:
        #         overall_accuracy = 0
        #         long_accuracy = 0
        #         short_accuracy = 0
        #
        #     # Append results to mini_df
        #     mini_df = uiui.append(mini_df, {
        #         'threshold': threshold,
        #         'overall_accuracy': overall_accuracy,
        #         'long_accuracy': long_accuracy,
        #         'short_accuracy': short_accuracy,
        #         'over_n_examples': len(valid_rows)
        #     })
        #
        # # Sort and display the mini_df
        # mini_df = mini_df.sort_values(by='overall_accuracy', ascending=False)
        # printc(f'\t{mini_df}', 'yellow')

        # Clean up
        del this_df
        # del mini_df



    def custom_halfhalf_strategy_accuracy(self):
        printc(f'====================== Total Half-Half Accuracy ===================', 'green')
        for key in self.all_available_dfs_keys:
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]
            self.custom_halhhalf_strategy_accuracy_core(this_df)

        printc(f'======================= Total Half-Half Accuracy ===================', 'green')
        print('\n\n')



    def evaluate_prediction(self, list_value, mode):
        list_value = [x for x in list_value if not(x is None or pd.isna(x))]
        avg_prediction = sum(list_value)/ len(list_value)
        count_prediction = len([x for x in list_value if x>0])
        long_count_pred = count_prediction/len(list_value)*100
        short_count_pred = (len(list_value) - count_prediction)/len(list_value)*100

        if mode=='count':
            if long_count_pred> 50:
                return 1
            elif long_count_pred == 50:
                return 1 if avg_prediction>0 else -1
            else:
                return -1
        elif mode=='avg':
            if avg_prediction == 0:
                if long_count_pred == 50:
                    warnings.warn(f'strange prediction found, count and avg are 0: {list_value}, counting it as long')
                    return 1
                else:
                    return 1 if long_count_pred>50 else -1
            else:
                return 1 if avg_prediction>50 else -1

    def custom_strategy_correlated_coins_agreed(self, correlated_coins=['BTC/USDT', 'ETH/USDT', 'SOL/USDT'], mode='count'):
        """
        This function evaluates predictions for correlated coins and calculates the accuracy of the strategy.
        It checks if the predictions for correlated coins agree and evaluates the performance of the strategy.
        """
        printc(f'====================== Total CorrelatedPreds Accuracy (MODE={mode})===================', 'green')

        dfs = {}
        # Step 1: Collect dataframes for all correlated coins
        for key in self.all_available_dfs_keys:
            #(training_hours, window_size, coin, scaler_used)
            for coin in correlated_coins:
                if coin == key[2]:
                    dfs[coin] = self.different_combinations_of_predictive_power[key]


        # Step 2: Ensure all dataframes have the same 'tested_on' column
        tested_on_values = None
        for coin, df in dfs.items():
            if tested_on_values is None:
                tested_on_values = df[self.tested_on_range_column].values.tolist()
            if df[self.tested_on_range_column].values.tolist() != tested_on_values:
                raise ValueError(f"Tested on values do not match for {coin}.")


        #STEP 2.5: apply predictions clear out
        # STEP 2.5: Apply predictions and clear out
        for coin, df in dfs.items():
            # Assuming `predictions` is a column in the DataFrame
            df['evaluated_predictions'] = df[self.predictions_column].apply(
                lambda x: self.evaluate_prediction(x, mode=mode))


        # Step 3: Create a results dataframe to track predictions and actual PnLs
        results = []
        temp = [f'coin_{coin.split('/')[0]}_prediction' for coin in correlated_coins]
        temp1 = [f'coin_{coin.split('/')[0]}_actual' for coin in correlated_coins]
        mini_df = pd.DataFrame(columns=['tested_on', 'generic_prediction']+temp+temp1)

        for i, tested_on in enumerate(tested_on_values):
            row = {'tested_on': tested_on}
            generic_prediction = 0
            # Step 4: Collect predictions and actual PnLs for all correlated coins
            for coin, df in dfs.items():
                prediction = 1 if df['evaluated_predictions'].iloc[i] > 0 else -1
                generic_prediction+=prediction
                actual_pnl = sum(df[self.actual_pnls_column].iloc[i]) / len(df[self.actual_pnls_column].iloc[i])
                row[f'coin_{coin.split('/')[0]}_prediction'] = prediction
                row[f'coin_{coin.split('/')[0]}_actual'] = actual_pnl
                row['generic_prediction'] = generic_prediction



            mini_df = uiui.append(mini_df, row)


        for coin in correlated_coins:
            temp = mini_df[f'coin_{coin.split('/')[0]}_prediction'] * mini_df[f'coin_{coin.split('/')[0]}_actual']
            temp = temp.values.tolist()
            mini_df[f'coin_{coin.split('/')[0]}_win'] = ['won' if x>0 else 'lost' for x in temp]
            this_coins_accuracy = len([x for x in temp if x>0])/ len(temp) * 100
            printc(f'Coin: {coin}, Accuracy: {this_coins_accuracy}')

            temp = mini_df[f'generic_prediction'] * mini_df[f'coin_{coin.split('/')[0]}_actual']
            temp = temp.values.tolist()
            mini_df[f'coin_{coin.split('/')[0]}_win_generic_prediction'] = ['won' if x > 0 else 'lost' for x in temp]
            this_coins_accuracy = len([x for x in temp if x > 0]) / len(temp) * 100
            printc(f'Coin: {coin}, Accuracy using Generic Prediction: {this_coins_accuracy}')

        del mini_df
        printc(f'====================== Total CorrelatedPreds Accuracy ===================', 'green')

    def custom_halhhalf_strategy_NET_RETURNS(self):
        return NotImplemented
    def custom_diff_strategy_accuracy(self):
        return NotImplemented


    def return_count_long(self, list_values):
        list_values = [x for x in list_values if x is not None]
        return len([x for x in list_values if x > 0])
    def custom_hedge_strategy(self):
        targets = [[1,2], [2,5], [2,4,6,8], [2.5,5,7.5,10], [2.5, 7.5, 25,20], [1,2,3], [0.75,1.5,2], [2,4,6], [1,2,3,4]]
        takeouts = [[50,50], [75,25], [25,25,25,25], [50,25,15,10], [40,30,30]]


        printc(f'========================HedgeStrategy========================')
        for key in self.all_available_dfs_keys:
            mini_df = pd.DataFrame(columns=['targets', 'takeouts', 'trades', 'net', 'avg_net', 'win_rate'])
            all_possible_rows = []
            printc(f'For combination df of {key} we have:', 'green')
            this_df = self.different_combinations_of_predictive_power[key]
            all_coin_data = mdfc.get_ohlcv_data(coin=key[2],
                                                start_date=this_df[self.tested_on_range_column].iloc[0].split(' to ')[
                                                    0],
                                                end_date=this_df[self.tested_on_range_column].iloc[-1].split(' to ')[1])
            for _,row in this_df.iterrows():
                predictions = row[self.predictions_column]
                long_count = self.return_count_long(predictions)
                if long_count in [self.predictive_horizons//2, self.predictive_horizons//2-1,self.predictive_horizons//2+1]:
                    all_possible_rows.append(row)
            printc(f'\tNote: all possible rows configured for this coin, starting backtest...')
            pbar = tqdm(total=len(all_possible_rows)*len(targets)*len(takeouts))
            for target in targets:
                for takeout in takeouts:
                    if len(target) != len(takeout):
                        continue
                    all_net = []
                    all_cases = 0
                    win_rate_total = []
                    for row in all_possible_rows:
                        range = row[self.tested_on_range_column]
                        trade_start = range.split(' to ')[0]
                        trade_end = range.split(' to ')[1]
                        this_trade_data = all_coin_data[
                            ((all_coin_data['timestamp'] >= trade_start) & (all_coin_data['timestamp'] <= trade_end))]

                        net, total_cases, this_win_rate = ANH.NOOH(df=this_trade_data, takeouts=takeout, targets=target)
                        all_net.append(net)
                        all_cases +=total_cases
                        win_rate_total.append(this_win_rate)
                        pbar.update(1)

                    total_net_of_combo = sum(all_net)
                    avg_net = total_net_of_combo/all_cases if all_cases!=0 else 0
                    win_rate = sum(win_rate_total)/len(win_rate_total)
                    obj = {
                        'targets':target,
                        'takeouts':takeout,
                        'trades':all_cases,
                        'net':total_net_of_combo,
                        'avg_net': avg_net,
                        'win_rate':win_rate,
                    }
                    mini_df = uiui.append(mini_df, obj)
            pbar.close()
            printc(f'Results:\n{mini_df.sort_values(by=['net', 'avg_net'], ascending=[False,False])}\n')


        printc(f'========================HedgeStrategy========================')

csv_path = "lalaloopsi.csv"
csv_path = "C:/Users/james/Downloads/EXPORT_ALL_DAF1_FEB25.csv"
csv_path = "C:/Users/james/Downloads/EXPORT_ALL_DAF1_JUN24FEB25.csv"
obj = configuration_for_different_timeframes_model(csv_path=csv_path, predictions_column='predictions_last', actual_pnls_column='actual_max')
# obj.total_strength_accuracy()
# obj.total_strength_accuracy_with_weights()
# obj.btc_guided_strength_accuracy()
# obj.add_prediction_count_and_accuracy_with_pnl_check()
obj.total_strength_accuracy_with_pnls()
exit()
#JUN24
strat_params = {
        'ADA/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -1, 'takeouts': [35, 35, 30]},
        'SOL/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -1, 'takeouts': [50, 25, 25]},
        'BNB/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [50, 25, 25]},
        'ETH/USDT':{'threshold':0,'targets': [0.75, 1.5, 2], 'stoploss': -1.5, 'takeouts': [35, 35, 30]},
        'BTC/USDT':{'threshold':0,'targets': [1, 2, 3], 'stoploss': -1.5, 'takeouts': [35, 35, 30]},
        'LTC/USDT':{'threshold':0,'targets': [1, 2, 3], 'stoploss': -1.5, 'takeouts': [50, 25, 25]},
        'XRP/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [50, 25, 25]},
        'YFI/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -1.5, 'takeouts': [50, 25, 25]},
    }
#FEB25
strat_params = {
        'ADA/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -3, 'takeouts': [35, 35, 30]},
        'SOL/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -3, 'takeouts': [35, 35, 30]},
        'BNB/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [35, 35, 30]},
        'ETH/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -3, 'takeouts': [35, 35, 30]},
        'BTC/USDT':{'threshold':0,'targets': [0.75, 1.5, 'moon'], 'stoploss': -3, 'takeouts': [35, 35, 30]},
        'LTC/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -3, 'takeouts': [50, 25, 25]},
        'XRP/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -3, 'takeouts': [50, 25, 25]},
        'YFI/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [35, 35, 30]},
    }
#MIX OF JUN24 AND FEB25
strat_params = {
        'ADA/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [35, 35, 30]},
        'SOL/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [40, 40, 20]},
        'BNB/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [40, 40, 20]},
        'ETH/USDT':{'threshold':0,'targets': [1, 2.5, 4], 'stoploss': -2, 'takeouts': [35, 35, 30]},
        'BTC/USDT':{'threshold':0,'targets': [1, 2, 4], 'stoploss': -2, 'takeouts': [35, 35, 30]},
        'LTC/USDT':{'threshold':0,'targets': [1, 2, 4], 'stoploss': -2, 'takeouts': [50, 25, 25]},
        'XRP/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2.5, 'takeouts': [50, 25, 25]},
        'YFI/USDT':{'threshold':0,'targets': [2, 3, 5], 'stoploss': -2, 'takeouts': [40, 40, 20]},
    }


path = obj.total_strength_accuracy_one_strategy_report(
    strategy='trade_with_targets_and_stoploss',
    strategy_params=strat_params,
    filename='my_new_report.txt',
    current_fees=0.02,
    coins_weights={'ADA/USDT':10,'SOL/USDT':200,'BNB/USDT':100,'ETH/USDT':30,'BTC/USDT':30,'LTC/USDT':80,'XRP/USDT':150,'YFI/USDT':200},
)
print(path)
# obj.combined_count_and_strength_analysis()
# obj.custom_hedge_strategy()

# obj.custom_halfhalf_strategy_accuracy()
# obj.custom_strategy_correlated_coins_agreed(mode='count')
#TODO: CHECK PREDICTIONS ACCURACY INS TART VS AT END OF MONTH