import ast
import random
import shutil
import uuid
import warnings

import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import os
import io

from matplotlib import pyplot as plt
from scipy.spatial.distance import euclidean
from scipy.stats import pearsonr
from scipy.spatial import KDTree
import numpy as np
from Futures_Statistics.Wrappers import printc
import math
class GremFile:
    def __init__(self):
        self.features_df = None
        self.params_df = None
        self.description = ""
        self.key_columns = []
        self.parameter_columns = []


    def create(self, key_columns, parameter_columns):
        self.key_columns = key_columns
        self.parameter_columns = parameter_columns
        self.features_df = pd.DataFrame(columns=key_columns+['unique_id'])
        columns = parameter_columns  + ["feature_index"]
        self.params_df = pd.DataFrame(columns=columns)

    def save(self, file_path):
        if not file_path.endswith('.grem'):
            file_path += '.grem'

        with open(file_path, 'w') as file:
            # Write description
            file.write(f"# {self.description}\n")

            # Write features DataFrame
            file.write("# Features DataFrame\n")
            self.features_df.to_csv(file, index=False)

            # Separator
            file.write("# Here starts params DataFrame\n")

            # Write params DataFrame
            self.params_df.to_csv(file, index=False)

            # Save metadata about the columns
            file.write("# Column Metadata\n")
            file.write(f"# key_columns: {','.join(self.key_columns)}\n")
            file.write(f"# parameter_columns: {','.join(self.parameter_columns)}\n")

    def open(self, file_path):
        if not file_path.endswith('.grem'):
            raise ValueError("File must be a .grem file")

        with open(file_path, 'r') as file:
            lines = file.readlines()

        # Extract description
        self.description = lines[0].strip('#').strip()

        # Identify sections in the file
        features_start = lines.index("# Features DataFrame\n") + 1
        params_start = lines.index("# Here starts params DataFrame\n") + 1
        metadata_start = lines.index("# Column Metadata\n") + 1

        # Load features DataFrame
        features_lines = lines[features_start:params_start - 1]
        self.features_df = pd.read_csv(io.StringIO(''.join(features_lines)))

        # Load params DataFrame
        params_lines = lines[params_start:metadata_start - 1]
        self.params_df = pd.read_csv(io.StringIO(''.join(params_lines)))

        # Load metadata
        key_columns_line = lines[metadata_start].strip().split(": ")[1]
        parameter_columns_line = lines[metadata_start + 1].strip().split(": ")[1]

        self.key_columns = key_columns_line.split(",") if key_columns_line else []
        self.parameter_columns = parameter_columns_line.split(",") if parameter_columns_line else []

    def copy(self, original_path, new_path=None):
        """
        Copies a GREM file to a new path to avoid thread conflicts.
        :param original_path: Path to the original GREM file.
        :param new_path: Optional new path, otherwise a random path is generated.
        :return: The path of the copied file.
        """
        if new_path is None:
            new_path = f"{os.path.splitext(original_path)[0]}_copy_{uuid.uuid4().hex[:8]}.grem"

        shutil.copy(original_path, new_path)
        return new_path

    def delete(self, file_path):
        if os.path.exists(file_path):
            os.remove(file_path)
        else:
            raise FileNotFoundError(f"No such file: '{file_path}'")

    def erase_data(self):
        self.features_df = pd.DataFrame(columns=self.key_columns)
        self.params_df = pd.DataFrame(columns=self.parameter_columns  + ["feature_index"])

    def update_features_df(self, new_features_df, file_path, advance=False):
        if len(new_features_df) != len(self.features_df):
            # if advance:
            #     if len(self.features_df)
            raise ValueError(
                f"The new features DataFrame must have the same number of rows as the current features DataFrame. Incoming: {len(new_features_df)}, Current: {len(self.features_df)}")

        # Ensure the unique_id column is preserved
        if 'unique_id' not in new_features_df.columns:
            new_features_df['unique_id'] = self.features_df['unique_id'].values
        else:
            new_features_df['unique_id'] = self.features_df['unique_id'].values

        self.features_df = new_features_df
        self.key_columns = [col for col in new_features_df.columns if col != 'unique_id']
        self.save(file_path)

    def get_params_for_idx(self, idx):
        return self.params_df[self.params_df['feature_index'] == idx]
    def remove_oldest(self, n, debug_statements=False):
        # Ensure n is a positive integer
        if n <= 0:
            raise ValueError("Parameter n must be a positive integer.")

        # Get the unique identifiers of the n oldest rows in features_df
        oldest_ids = self.features_df.head(n)['unique_id'].tolist()
        if debug_statements : print(f"Removing the following unique IDs: {oldest_ids}")
        # Remove the n oldest rows from features_df
        self.features_df = self.features_df[~self.features_df['unique_id'].isin(oldest_ids)]

        # Remove the corresponding rows from params_df
        self.params_df = self.params_df[~self.params_df['feature_index'].isin(oldest_ids)]

    def set_description(self, description):
        self.description = description

    def get_key_columns(self):
        return self.key_columns

    def get_parameter_columns(self):
        return self.parameter_columns

from Futures_Statistics.Services import UiUiTheAnalyser as uiui

class GremEditor(GremFile):
    from scipy.spatial.distance import euclidean
    import numpy as np
    import pandas as pd

    from scipy.spatial.distance import euclidean
    import numpy as np
    import pandas as pd

    def clean_grem_by_merging(self, similarity_threshold=0.1):
        """
        Cleans the GREM by merging similar feature rows and their corresponding parameters.

        :param similarity_threshold: Max Euclidean distance for two feature rows to be merged.
        :return: Cleaned features_df and params_df.
        """
        features_df = self.features_df.copy()
        params_df = self.params_df.copy()

        # Ensure 'unique_id' exists in params_df
        if 'unique_id' not in params_df.columns:
            print("⚠️ Warning: 'unique_id' column not found in params_df! Creating a default index.")
            params_df['unique_id'] = range(len(params_df))

        merged_features = []
        merged_params = []
        visited = set()
        conflicts_found = 0  # Counter for merged conflicts

        for i in range(len(features_df)):
            if i in visited:
                continue

            base_row = features_df.iloc[i].drop(['unique_id'], errors='ignore').values
            base_unique_id = features_df.iloc[i].get('unique_id', i)  # Use index if unique_id is missing
            similar_indices = [i]

            # Compare with all other feature rows
            for j in range(i + 1, len(features_df)):
                if j in visited:
                    continue

                compare_row = features_df.iloc[j].drop(['unique_id'], errors='ignore').values
                distance = euclidean(base_row, compare_row)

                if distance < similarity_threshold:
                    similar_indices.append(j)
                    visited.add(j)
                    conflicts_found += 1  # Count how many rows we merge

            # Merge feature rows by averaging
            merged_feature_row = features_df.iloc[similar_indices].drop(columns=['unique_id'],
                                                                        errors='ignore').mean().to_dict()
            merged_feature_row['unique_id'] = base_unique_id  # Keep the unique_id of the first row
            merged_features.append(merged_feature_row)

            # Merge corresponding parameter rows
            param_rows = params_df[params_df['unique_id'].isin(similar_indices)].copy()

            if not param_rows.empty:
                # Handle merging param rows one by one
                grouped_params = param_rows.groupby("unique_id").mean().reset_index()

                # Handle list-type parameters
                for col in params_df.columns:
                    if col != "unique_id" and param_rows[col].apply(lambda x: isinstance(x, list)).any():
                        # Extract lists, convert to NumPy arrays, and average element-wise
                        list_values = param_rows[col].apply(
                            lambda x: np.array(x) if isinstance(x, list) else np.zeros(3))
                        avg_list = np.mean(np.vstack(list_values), axis=0).tolist()
                        grouped_params[col] = [avg_list] * len(grouped_params)  # Replace with averaged lists

                # Keep the first row's unique_id
                grouped_params["unique_id"] = base_unique_id
                merged_params.append(grouped_params.iloc[0].to_dict())

        # Convert back to DataFrame
        self.features_df = pd.DataFrame(merged_features)
        self.params_df = pd.DataFrame(merged_params)

        print(f"✅ Cleaning Complete: {conflicts_found} feature rows merged!")
        return self.features_df, self.params_df

    def check_params_consistency(self):
        # Dictionary to store the count of parameter rows for each feature index
        params_count = {}

        # Iterate through each unique feature index
        for unique_id in self.features_df['unique_id']:
            count = len(self.params_df[self.params_df['feature_index'] == unique_id])
            if count in params_count:
                params_count[count] += 1
            else:
                params_count[count] = 1

        # Check if there are differences in the counts
        if len(params_count) > 1:
            warnings.warn("Trains of multiple lengths were found.")
            for length, count in params_count.items():
                print(f"{length}: {count}")

    # def add_features_row(self, row):
    #     if set(row.keys()) == set(self.key_columns):
    #         # Generate a unique identifier for the new row
    #         unique_id = self.features_df[
    #                         'unique_id'].max() + 1 if 'unique_id' in self.features_df.columns and not self.features_df.empty else 0
    #         print(f"unique_id: {unique_id}")
    #
    #         row['unique_id'] = unique_id
    #         index = len(self.features_df)
    #         print(f"Actual index of the new row: {index}")
    #         print("len before adding new row: ", len(self.features_df))
    #         self.features_df.loc[index] =row
    #         print("len after adding new row: ", len(self.features_df))
    #         print(f"added")
    #         return unique_id
    #     else:
    #         raise ValueError("Row columns do not match key columns")
    def add_features_row(self, row):

        if set(row.keys()) != set(self.key_columns):
            if len(row.keys()) == len(self.key_columns):
                row = dict(zip(self.key_columns, row.values()))
            else:
                raise ValueError(f"Incoming features column names do not match and cannot be adjusted. row keys : {row.keys()} - key_columns: {self.key_columns}")

        if set(row.keys()) == set(self.key_columns):
            # Generate a unique identifier for the new row
            unique_id = self.features_df[
                            'unique_id'].max() + 1 if 'unique_id' in self.features_df.columns and not self.features_df.empty else 0
            row['unique_id'] = unique_id

            # Convert the row to a DataFrame
            new_row_df = pd.DataFrame([row])

            # Concatenate the new row to the features_df
            self.features_df = pd.concat([self.features_df, new_row_df], ignore_index=True)

            return unique_id
        else:
            raise ValueError("Row columns do not match key columns")
    def add_params_row(self, row, feature_index, use_concat=True):
        if set(row.keys()) != set(self.parameter_columns):
            if len(row.keys()) == len(self.parameter_columns):
                row = dict(zip(self.parameter_columns, row.values()))
            else:
                raise ValueError(f"Incoming features column names do not match and cannot be adjusted. row keys : {row.keys()} - key_columns: {self.parameter_columns}")


        current_lenght = len(self.params_df)

        if set(row.keys()) == set(self.parameter_columns):
            row["feature_index"] = feature_index

            if use_concat:
                new_row_df = pd.DataFrame([row])
                self.params_df = pd.concat([self.params_df, new_row_df], ignore_index=True)
            else:
                index = len(self.params_df)
                self.params_df.loc[index] = row
            if len(self.params_df) == current_lenght:
                raise ValueError(f"GREM EDITOR: add_params_row: Error: Row : {row} mapped with index : {feature_index} was not added to the params DataFrame. Option 'use_concat' was set to {use_concat}, if this is False, then try enabling it to resolve. if error persists, sorry you are doomed...")

        else:
            if use_concat==False:
                printc(f'Adding param row failed, gonna retry with use_concat set to True, if error persists, sorry you are doomed...', color='red')
                return self.add_params_row(row, feature_index, use_concat=True)
            else:
                raise ValueError(f"GREM EDITOR: add_params_row: Error: Row columns do not match parameter and reward columns: {row.keys()} vs {self.parameter_columns}")

    def add_train(self, idx, df, use_concat=False, debug_statements=False):
        counter = 0
        if debug_statements : print(f"[DEBUG] Received {len(df)} new rows for feature index {idx}.")
        current_params_rows = len(self.params_df)
        for i in range(len(df)):
            self.add_params_row(df.iloc[i].to_dict(), idx, use_concat=use_concat)
            counter+=1
        self.check_params_consistency()
        params_size_after_train = len(self.params_df)
        if debug_statements : print(f"[DEBUG] Counted {counter} Iterations")
        return params_size_after_train - current_params_rows

    # def find_similar_features_by_lambda(self, current_features):
    #     # Ignore the unique_id column during similarity search
    #     features_df_no_id = self.features_df.drop(columns=['unique_id'])
    #     distances = features_df_no_id.apply(lambda row: euclidean(row, current_features), axis=1)
    #     closest_index = distances.idxmin()
    #     return self.features_df.loc[closest_index]

    @staticmethod
    def flatten_features(features):
        flattened = []
        for value in features:
            if isinstance(value, (list, pd.Series)):
                flattened.extend(value)
            elif isinstance(value, dict):
                flattened.extend(value.values())
            else:
                flattened.append(value)
        return np.array(flattened)
    def train(self, X_data, Y_data, X_data_names=None, y_data_names=None, target_columns=None):
        # Step 1: Validate input data
        if not (isinstance(X_data, list) or isinstance(X_data, np.ndarray) or isinstance(X_data, tuple)) or not (isinstance(Y_data, list) or isinstance(Y_data, np.ndarray) or isinstance(Y_data, tuple)):
            raise ValueError("X_data and Y_data must be arrays of arrays.")

        # Step 2: Determine the number of features in X_data
        num_features = len(X_data[0][0]) if isinstance(X_data[0][0], (list, np.ndarray)) else len(X_data[0])

        # Use X_data_names if they match the number of features; otherwise, generate default names
        if X_data_names and len(X_data_names) == num_features:
            feature_columns = X_data_names
        else:
            feature_columns = [f"feature{i + 1}" for i in range(num_features)]


        # Step 3: Reconstruct X_data as an array of DataFrames
        X_data_dfs = [pd.DataFrame(sample, columns=feature_columns) for sample in X_data]

        # Step 4: Handle Y_data (targets)
        num_targets = len(Y_data[0]) if isinstance(Y_data[0], (list, np.ndarray)) else 1

        # Use y_data_names if they match the number of targets; otherwise, generate default names
        if y_data_names and len(y_data_names) == num_targets:
            target_columns = y_data_names
        elif target_columns is None:
            target_columns = [f"target{i + 1}" for i in range(num_targets)] if num_targets > 1 else ["target"]
        elif len(target_columns) != num_targets:
            raise ValueError("Provided target_columns do not match the number of targets in Y_data.")

        Y_data_dfs = [pd.DataFrame([sample], columns=target_columns) for sample in Y_data]



        self.create(key_columns=feature_columns, parameter_columns=target_columns)
        # Step 5: Add features and parameters to the model
        for idx, (x_df, y_df) in enumerate(zip(X_data_dfs, Y_data_dfs)):
            # Add features row
            # features_row = uiui.flatten(temp_df)
            # if return_df:
            #     return temp_df
            # return features_row.to_dict()
            feature_row = uiui.flatten(x_df).to_dict()
            # feature_row = x_df.mean().to_dict()  # Example: Use mean of features as a row
            unique_id = self.add_features_row(feature_row)

            # Add parameters row
            param_row = y_df.iloc[0].to_dict()  # Use the first row of Y_data as parameters
            self.add_params_row(param_row, feature_index=unique_id)

        print(f"Training completed with {len(X_data)} samples.")


    def find_similar_features_for_advanced_memory(self, current_features: pd.DataFrame, method='euclidean', debug_statements=False):
        def un_dict(row):
            try:
                if debug_statements: printc(f'Type of row : {type(row)}', color='yellow')
                if type(row) != str: row=str(row)
                new_row = eval(row) #row.to_dict()
                if debug_statements: printc(f'Type of new_row : {type(new_row)}', color='yellow')
                if isinstance(new_row, dict):
                    if debug_statements: printc(f"Returning values of dict: {new_row.values()}", color='yellow')
                    to_return = list(new_row.values())[0]
                    to_return = [float(x) for x in to_return]
                    if debug_statements: printc(f"cleaned values: {to_return}", color='yellow')
                else: raise ValueError(f"un_dict: Error: Could not convert row to dict. Got: {new_row}")
            except Exception as e:
                raise ValueError(f"un_dict: Error: Could not convert row to dict. Got: {row} with error: {e}")
                # return un_dict(str(row))
                # to_return = ast.literal_eval(row)
                # printc(f"un_dict: Error: Could not convert row to dict. Got: {row} with error: {e}", color='red')
                # printc(f"to return : {to_return}", color='red')
            return to_return

        def flatten_features(features):
            flattened = []
            for value in features:
                if isinstance(value, (list, pd.Series)):
                    flattened.extend(value)
                elif isinstance(value, dict):
                    flattened.extend(value.values())
                else:
                    flattened.append(value)
            return np.array(flattened)

        def calculate_euclidean_score(row, current_features):
            """
            Calculate the Euclidean distance score for a row.
            """
            if debug_statements: printc(f"Calculating euclidean score for row: {row}", color='blue')
            score = 0
            for col in self.key_columns:
                if debug_statements: printc(f"Col of row is {row[col]}", color='blue')
                features_from_row = un_dict(row[col])
                features_from_current = current_features[col].values.tolist()


                # Handle length mismatch by slicing the longer list to match the shorter list
                if len(features_from_row) > len(features_from_current):
                    features_from_row = features_from_row[-len(features_from_current):]

                if len(features_from_row) != len(features_from_current): return -1



                if debug_statements: printc(f"attempting to calculate euclidean score for {col} with {features_from_row} and {features_from_current}", color='yellow')
                score += euclidean(features_from_row, features_from_current)
            return score / len(self.key_columns)

        def calculate_correlation_score(row, current_features):
            """
            Calculate the correlation score for a row.
            """
            row_flattened = flatten_features(row)
            current_features_flattened = flatten_features(current_features)
            correlation, _ = pearsonr(row_flattened, current_features_flattened)
            return correlation

        def calculate_min_feature_distance_score(row, current_features):
            score = 0
            for col in self.key_columns:
                features_from_row = un_dict(row[col])
                features_from_current = current_features[col].values.tolist()

                if len(features_from_row) > len(features_from_current):
                    features_from_row = features_from_row[-len(features_from_current):]

                if len(features_from_row) != len(features_from_current):
                    return float('inf')

                feature_distances = [abs(a - b) for a, b in zip(features_from_row, features_from_current)]
                score += sum(feature_distances) / len(feature_distances)

            return score / len(self.key_columns)

        features_df_no_id = self.features_df.drop(columns=['unique_id'])
        if debug_statements: printc(f"features_df_no_id random row: {features_df_no_id.iloc[0]}", color='yellow')
        current_features = current_features[self.key_columns]
        # print(f'Incoming current features = {current_features}')
        # print(f'Example of stored memory: {features_df_no_id.head(5)}')

        # Calculate scores for each row
        if method == 'euclidean':
            features_df_no_id['score'] = features_df_no_id.apply(
                lambda row: calculate_euclidean_score(row, current_features), axis=1)
            features_df_no_id = features_df_no_id[features_df_no_id['score'] != -1]
        elif method == 'correlation':
            features_df_no_id['score'] = features_df_no_id.apply(
                lambda row: calculate_correlation_score(row, current_features), axis=1)
        elif method == 'min_feature_distance':
            features_df_no_id['score'] = features_df_no_id.apply(
                lambda row: calculate_min_feature_distance_score(row, current_features), axis=1)

        else:
            raise ValueError(f"Invalid method: {method}. Choose either 'euclidean' or 'correlation'.")

        # Sort by Euclidean score (ascending) and Correlation score (descending)
        if features_df_no_id.empty:
            if debug_statements: printc("Error: Euclidean distance was calculated for none rows. maybe because the incoming features were shortened as a last period. Else look it up...", color='red')
            return None
        how_to_sort = True if( method == 'euclidean' or method=='min_feature_distance') else False
        features_df_no_id = features_df_no_id.sort_values(by='score', ascending=how_to_sort)
        # print(f'Debugging in predict. The closest row is: \n{features_df_no_id.iloc[0]}')
        # print(f'Debugging in predict. \n{features_df_no_id.head()}\n\n\n{features_df_no_id.tail()}')
        # print(f'and incoming features are: \n{current_features}')

        # Get the row with the smallest Euclidean distance and highest correlation
        closest_row = features_df_no_id.iloc[0]
        #match it to the original features df to get the unique_id
        closest_row = self.features_df[self.features_df[self.key_columns].eq(closest_row[self.key_columns]).all(axis=1)]
        temp_Df = pd.DataFrame()
        for i in range(1,10):
            current_row = features_df_no_id.iloc[i]
            current_row = self.features_df[self.features_df[self.key_columns].eq(current_row[self.key_columns]).all(axis=1)]
            temp_Df = pd.concat([temp_Df, current_row], ignore_index=True)

        # print(f'closeste row: {closest_row}\n temp_df: {temp_Df}')
        return closest_row, temp_Df

    # def find_similar_features_for_advanced_memory_new(self, current_features: pd.DataFrame, method='euclidean', debug_statements=False):
    #     def calculate_euclidean_score(row, current_features):
    #         """
    #         Calculate the Euclidean distance score for a row.
    #         """
    #         if debug_statements: printc(f"Calculating euclidean score for row: {row}", color='blue')
    #         score = 0
    #         for col in self.key_columns:
    #             if debug_statements: printc(f"Col of row is {row[col]}", color='blue')
    #             features_from_row = un_dict(row[col])
    #             features_from_current = current_features[col].values.tolist()
    #
    #
    #             # Handle length mismatch by slicing the longer list to match the shorter list
    #             if len(features_from_row) > len(features_from_current):
    #                 features_from_row = features_from_row[-len(features_from_current):]
    #
    #             if len(features_from_row) != len(features_from_current): return -1
    #
    #
    #
    #             if debug_statements: printc(f"attempting to calculate euclidean score for {col} with {features_from_row} and {features_from_current}", color='yellow')
    #             score += euclidean(features_from_row, features_from_current)
    #         return score / len(self.key_columns)
    #
    #     def calculate_correlation_score(row, current_features):
    #         """
    #         Calculate the correlation score for a row.
    #         """
    #         row_flattened = flatten_features(row)
    #         current_features_flattened = flatten_features(current_features)
    #         correlation, _ = pearsonr(row_flattened, current_features_flattened)
    #         return correlation
    #
    #     def calculate_min_feature_distance_score(row, current_features):
    #         score = 0
    #         for col in self.key_columns:
    #             features_from_row = un_dict(row[col])
    #             features_from_current = current_features[col].values.tolist()
    #
    #             if len(features_from_row) > len(features_from_current):
    #                 features_from_row = features_from_row[-len(features_from_current):]
    #
    #             if len(features_from_row) != len(features_from_current):
    #                 return float('inf')
    #
    #             feature_distances = [abs(a - b) for a, b in zip(features_from_row, features_from_current)]
    #             score += sum(feature_distances) / len(feature_distances)
    #
    #         return score / len(self.key_columns)
    #
    #     features_df_no_id = self.features_df.drop(columns=['unique_id'])
    #     if debug_statements: printc(f"features_df_no_id random row: {features_df_no_id.iloc[0]}", color='yellow')
    #     current_features = current_features[self.key_columns]
    #
    #     # Calculate scores for each row
    #     if method == 'euclidean':
    #         features_df_no_id['score'] = features_df_no_id.apply(
    #             lambda row: calculate_euclidean_score(row, current_features), axis=1)
    #         features_df_no_id = features_df_no_id[features_df_no_id['score'] != -1]
    #     elif method == 'correlation':
    #         features_df_no_id['score'] = features_df_no_id.apply(
    #             lambda row: calculate_correlation_score(row, current_features), axis=1)
    #     elif method == 'min_feature_distance':
    #         features_df_no_id['score'] = features_df_no_id.apply(
    #             lambda row: calculate_min_feature_distance_score(row, current_features), axis=1)
    #
    #     else:
    #         raise ValueError(f"Invalid method: {method}. Choose either 'euclidean' or 'correlation'.")
    #
    #     # Sort by Euclidean score (ascending) and Correlation score (descending)
    #     if features_df_no_id.empty:
    #         if debug_statements: printc("Error: Euclidean distance was calculated for none rows. maybe because the incoming features were shortened as a last period. Else look it up...", color='red')
    #         return None
    #     how_to_sort = True if( method == 'euclidean' or method=='min_feature_distance') else False
    #     features_df_no_id = features_df_no_id.sort_values(by='score', ascending=how_to_sort)
    #     # print(f'Debugging in predict. The closest row is: \n{features_df_no_id.iloc[0]}')
    #     # print(f'Debugging in predict. \n{features_df_no_id.head()}\n\n\n{features_df_no_id.tail()}')
    #     # print(f'and incoming features are: \n{current_features}')
    #
    #     # Get the row with the smallest Euclidean distance and highest correlation
    #     closest_row = features_df_no_id.iloc[0]
    #     #match it to the original features df to get the unique_id
    #     closest_row = self.features_df[self.features_df[self.key_columns].eq(closest_row[self.key_columns]).all(axis=1)]
    #     temp_Df = pd.DataFrame()
    #     for i in range(1,10):
    #         current_row = features_df_no_id.iloc[i]
    #         current_row = self.features_df[self.features_df[self.key_columns].eq(current_row[self.key_columns]).all(axis=1)]
    #         temp_Df = pd.concat([temp_Df, current_row], ignore_index=True)
    #     return closest_row, temp_Df

    def find_similar_features_by_lambda(self, current_features: pd.DataFrame, advanced=False):
        features_df_no_id = self.features_df.drop(columns=['unique_id'])
        if advanced:
            distances = features_df_no_id.apply(
                lambda row: euclidean([item for sublist in row for item in sublist],
                                      [item for sublist in current_features for item in sublist]), axis=1)
        else:
            if any(isinstance(i, list) for i in current_features):
                printc(
                    "Error at G_R_EM_editor/GremEditor/find_similar_rows_by_lambda: List detected in incoming features. Trying to resolve by switching to advanced mode.",
                    color='red')
                return self.find_similar_features_by_lambda(current_features, advanced=True)

            # Ensure the columns match
            current_features = current_features[self.key_columns]

            distances = features_df_no_id.apply(lambda row: euclidean(current_features.values.flatten(), row.values.flatten()), axis=1)
        closest_index = distances.idxmin()
        closest_row = self.features_df.loc[closest_index]
        return closest_row
    def find_similar_features_with_kdtree(self, current_features: pd.DataFrame, advanced=False):
        features_df_no_id = self.features_df.drop(columns=['unique_id'])
        if advanced:
            features_list = features_df_no_id.apply(lambda row: [item for sublist in row for item in sublist],
                                                    axis=1).tolist()
            current_features_list = [item for sublist in current_features for item in sublist]
        else:
            if any(isinstance(i, list) for i in current_features):
                printc(
                    "Error at G_R_EM_editor/GremEditor/find_similar_rows_with_kdtree: List detected in incoming features. Trying to resolve by switching to advanced mode.",
                    color='red')
                return self.find_similar_features_with_kdtree(current_features, advanced=True)

            # Ensure the columns match
            current_features = current_features[self.key_columns]

            features_list = features_df_no_id.values.tolist()
            current_features_list = current_features.values.flatten().tolist()

        kdtree = KDTree(features_list)
        distance, index = kdtree.query(current_features_list)
        closest_row = self.features_df.iloc[index]
        return closest_row

    '''
    MikriFwkia's (@giorgoul) ultimate gift to this company, and humanity as well. We preserve this function as a 
    memorial to the intense battle he fought, and the sacrifice of his mental state, against the undocumented random
    acts of Python. With remarkable courage he debugged and debugged and discovered the randomness of the dictionaries
    (these bastards hash) and fixed the features so that they come in order and avoid out of place euclidean 
    distance calculations from mismatches. And for this he is considered on of the fathers of Grem model.
    Dear reader please bow to his name, applaud for his spirit and raise a torch in the church, for the Lord 
    to watch over him!
    '''
    #legendary base function mentioned before (working feb25), saved for future refferences, dont change!
    #def find_similar_features_with_column(self, current_features: pd.DataFrame, advanced=False):
    # features_df_no_id = self.features_df#.drop(columns=['unique_id'])
    #     if advanced:
    #         features_df_no_id["euclidean_distance"] = features_df_no_id.apply(
    #             lambda row: euclidean([item for sublist in row for item in sublist],
    #                                   [item for sublist in current_features for item in sublist]), axis=1)
    #     else:
    #         if any(isinstance(i, list) for i in current_features):
    #             printc("Error at G_R_EM_editor/GremEditor/find_similar_rows_with_column: List detected in incoming features. Trying to resolve by switching to advanced mode.", color='red')
    #             return self.find_similar_features_with_column(current_features, advanced=True)
    #         for index in features_df_no_id.index:
    #             distance = self.euclidean(current_features, features_df_no_id.iloc[[index]])
    #             features_df_no_id.loc[index, "euclidean_distance"] = distance
    #     print(features_df_no_id)
    #     closest_row = features_df_no_id.sort_values(by="euclidean_distance", ascending=True).iloc[0]
    #     print(current_features)
    #     print(features_df_no_id.sort_values(by='euclidean_distance', ascending=True).head(len(features_df_no_id)))
    #     if 'euclidean_distance' in self.features_df.columns:
    #         self.features_df.drop(columns=["euclidean_distance"], inplace=True)
    #     return closest_row
    def euclidean(self, u: pd.DataFrame, v: pd.DataFrame):
        sum = 0
        for col in u.columns:
            if (col == 'unique_id'):
                continue
            sum += math.pow((v[col].values[0] - u[col].values[0]), 2)
        sum = math.sqrt(sum)
        return sum

    def find_similar_features_with_column(self, current_features: pd.DataFrame, advanced=False):
        features_df_no_id = self.features_df.drop(columns=['unique_id'])

        if advanced:
            features_df_no_id["euclidean_distance"] = features_df_no_id.apply(
                lambda row: euclidean([item for sublist in row for item in sublist],
                                      [item for sublist in current_features for item in sublist]), axis=1)
        else:
            if any(isinstance(i, list) for i in current_features):
                printc(
                    "Error at G_R_EM_editor/GremEditor/find_similar_rows_with_column: List detected in incoming features. Trying to resolve by switching to advanced mode.",
                    color='red')
                return self.find_similar_features_with_column(current_features, advanced=True)

            # Ensure the columns match
            current_features = current_features[self.key_columns]

            features_df_no_id["euclidean_distance"] = features_df_no_id.apply(
                lambda row: euclidean(current_features.values.flatten(), row.values.flatten()), axis=1)

        closest_index = features_df_no_id["euclidean_distance"].idxmin()
        closest_row = self.features_df.loc[closest_index]

        if 'euclidean_distance' in self.features_df.columns:
            self.features_df.drop(columns=["euclidean_distance"], inplace=True)

        return closest_row


    def ambigious_prediction_check(self):
        printc("Running Ambiguous prediction check...", color='blue')
        # Create a demo random row by selecting random values from each column of the features_df
        random_row = {col: random.choice(self.features_df[col].dropna().values) for col in self.key_columns}
        random_row_df = pd.DataFrame([random_row])
        printc(f"Randomly selected row: {random_row}", color='blue')

        # Initialize a dictionary to store the results of each method
        results = {'lambda': [], 'column': [], 'kdtree': []}

        # Call each method three times and store the results
        for _ in range(3):
            results['lambda'].append(self.find_similar_features_by_lambda(random_row_df)['unique_id'])
            results['column'].append(self.find_similar_features_with_column(random_row_df)['unique_id'])
            results['kdtree'].append(self.find_similar_features_with_kdtree(random_row_df)['unique_id'])

        # Check if all methods found the same most similar row
        if all(x == results['lambda'][0] for x in results['lambda']) and \
                all(x == results['column'][0] for x in results['column']) and \
                all(x == results['kdtree'][0] for x in results['kdtree']) and \
                results['lambda'][0] == results['column'][0] == results['kdtree'][0]:
            printc("Ambiguous prediction check passed with a score of 9/9.", color='blue')
        else:
            printc("Ambiguous prediction check failed. The methods did not agree on the most similar row.", color='red')
            raise ValueError("Ambiguous predictions detected. The methods did not agree on the most similar row. Can't use the model, sorry. If you decide to proceed anyways, remove the raise of the ValueError in this function...")


    def get_best_params_for_features(self, feature_index, weights=None):
        if type(feature_index) != int:
            try:
                feature_index = int(feature_index)
            except ValueError:
                raise ValueError(f"Feature index must be an integer. got: {type(feature_index)} instead. param was {feature_index}")
        if type(feature_index) != int:
            print(self.features_df)
            raise ValueError(f"Feature index must be an integer. got: {type(feature_index)} instead. param was {feature_index}")
        subset = self.params_df[self.params_df["feature_index"] == feature_index]
        # print(f"Subset length: {len(subset)}")
        # print(f"Feature index searched: {feature_index}")

        if subset.empty:
            raise ValueError(f"No parameters found for the given feature index: int: {feature_index}")

        # Check reward columns exist in self.params_df
        # print(f"Reward columns stored in model: {self.reward_columns}")
        # print(f"Columns in params_df: {self.params_df.columns.tolist()}")

        # missing_columns = [col for col in self.reward_columns if col not in self.params_df.columns]
        # if missing_columns:
        #     raise ValueError(f"Missing reward columns in params_df: {missing_columns}")

        #option 1
        # sorted_df = subset.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
        # return sorted_df.iloc[0]


        #option 2
        # Extract best index
        # best_index = subset[self.reward_columns+self.parameter_columns].idxmax().dropna()
        # if best_index.empty:
        #     raise ValueError("idxmax() did not return a valid index, likely due to NaNs.")
        # best_index = best_index.iloc[0]
        # print(f"Best parameters index: {best_index}")
        # print(f"Best parameters: {subset.loc[best_index]}")
        # return subset.loc[best_index, self.parameter_columns+self.reward_columns]

        #option 3 (prefered)
        extra_df = subset.copy()
        if weights is None:
            extra_df['score'] = extra_df['avg_profit_per_trade'] * 0.5 + extra_df['net'] * 0.5
        else:
            extra_df['score'] = extra_df['avg_profit_per_trade'] * weights[0] + extra_df['net'] * weights[1]
        sorted_df = extra_df.sort_values(by=['score'], ascending=[False])
        return sorted_df.iloc[0]



    def make_prediction(self, current_features: pd.DataFrame, method="lambda", weights=None):

        if isinstance(current_features, pd.DataFrame) or isinstance(current_features, pd.Series):
            if set(current_features.columns) != set(self.key_columns):
                if len(current_features.columns) == len(self.key_columns):
                    current_features.columns = self.key_columns
                else:
                    raise ValueError("Incoming features column names do not match and cannot be adjusted.")

        elif isinstance(current_features, np.ndarray):
            if current_features.shape[1] == len(self.key_columns):
                current_features = pd.DataFrame(current_features, columns=self.key_columns)
            else:
                raise ValueError("Incoming features array shape does not match the number of key columns.")
        else:
            raise TypeError("Incoming features must be a DataFrame, Series, or numpy array.")



        # Proceed with finding the closest feature row
        try:
            if method == "lambda":
                similar_row = self.find_similar_features_by_lambda(current_features)
            elif method == "column":
                similar_row = self.find_similar_features_with_column(current_features)
            elif method == "kdtree":
                similar_row = self.find_similar_features_with_kdtree(current_features)
            else:
                raise ValueError("Unsupported method. Choose from 'lambda', 'column', or 'kdtree'.")
        except Exception as e:
            raise ValueError(f"Error finding similar features: {e}. features df len = {len(self.features_df)}")

        if similar_row is None:
            return None, 0

        feature_index = similar_row['unique_id']  # Get the unique_id of the most similar feature row

        # Calculate similarity percentage
        diff = np.abs(similar_row.drop('unique_id') - current_features.iloc[0])
        similarity_score = 100 - (
                    diff.sum() / (np.abs(current_features.iloc[0]).sum() + 1e-9)) * 100  # Avoid division by zero
        similarity_score = max(0, similarity_score)  # Ensure non-negative similarity

        return self.get_best_params_for_features(feature_index, weights=weights), similarity_score

    def make_prediction_advanced(self, current_features, method='euclidean', weights=None, debug_mode=False):
        if isinstance(current_features, pd.DataFrame) or isinstance(current_features, pd.Series):
            if set(current_features.columns) != set(self.key_columns):
                if len(current_features.columns) == len(self.key_columns):
                    current_features.columns = self.key_columns
                else:
                    raise ValueError("Incoming features column names do not match and cannot be adjusted.")

        elif isinstance(current_features, np.ndarray):
            if current_features.shape[1] == len(self.key_columns):
                current_features = pd.DataFrame(current_features, columns=self.key_columns)
            else:
                raise ValueError("Incoming features array shape does not match the number of key columns.")
        else:
            raise TypeError("Incoming features must be a DataFrame, Series, or numpy array.")

        current_features['unique_id'] = -1
        similar_row = self.find_similar_features_for_advanced_memory(
            current_features=current_features.drop(columns=['unique_id']), method=method,
            debug_statements=False)
        if similar_row is None:
            return None
        if debug_mode: printc(f"Similar row is {similar_row}", color='yellow')
        if isinstance(similar_row, list) or isinstance(similar_row, tuple):
            if len(similar_row) ==1:
                similar_row = similar_row[0]
            else:
                similar_row = similar_row[0]
                warnings.warn(f'strange siimilar row, pls take a look')
        # print(self.params_df)
        # except Exception as e:
        #     raise ValueError(f"Error finding similar features: {e}. features df len = {len(model.features_df)}")
        if similar_row is None:
            return None

        feature_index = similar_row['unique_id'].values[0]
        if debug_mode: printc(f"Feature index is {feature_index}", color='yellow')
        return self.params_df[self.params_df['feature_index'] == feature_index].drop(columns=['feature_index'])
        # return self.get_best_params_for_features(feature_index, weights=weights)

    def analyze_space_coverage(self, max_points_per_feature=200):
        coverage_info = {}
        total_coverage = 1

        for column in self.key_columns:
            min_value = self.features_df[column].min()
            max_value = self.features_df[column].max()
            unique_values = len(self.features_df[column].unique())

            # Dynamically determine step size (avoid exploding dimensions)
            step = (max_value - min_value) / max_points_per_feature

            coverage = unique_values / ((max_value - min_value) / step + 1)
            total_coverage *= coverage

            coverage_info[column] = {
                "min": min_value,
                "max": max_value,
                "unique_values": unique_values,
                "step": step,
                "coverage": coverage
            }

        print("=== Space Coverage Analysis ===")
        for column, info in coverage_info.items():
            print(f"Dimension: {column}")
            print(f"  Min: {info['min']}")
            print(f"  Max: {info['max']}")
            print(f"  Unique Values: {info['unique_values']}")
            print(f"  Step: {info['step']}")
            print(f"  Coverage: {info['coverage'] * 100:.2f}%")

        print("Overall Coverage:", f"{total_coverage * 100:.2f}%")

        # **Use KDTree to find missing points efficiently**
        feature_grid = np.array([
            np.linspace(coverage_info[col]["min"], coverage_info[col]["max"], max_points_per_feature)
            for col in self.key_columns
        ]).T  # Transpose to match feature shape

        # Convert existing feature points into KDTree
        existing_points = self.features_df[self.key_columns].values
        tree = KDTree(existing_points)

        # Find grid points **not** close to any existing data points
        threshold = 0.1  # Distance threshold for "missing" space
        missing_points = [point for point in feature_grid if tree.query(point)[0] > threshold]

        print(f"Identified {len(missing_points)} missing feature regions.")
        return missing_points

    def get_insights(self):
        if self.features_df.empty or self.params_df.empty:
            raise ValueError("Feature or parameter data is empty.")

        for feature in self.key_columns:  # Iterate over each feature
            print(f"Processing feature: {feature}")

            # Step 1: Sort features_df by the current feature
            sorted_features = self.features_df.sort_values(by=feature)
            feature_values = sorted_features[feature].values  # Extract sorted feature values
            feature_indices = sorted_features.index.tolist()  # Store sorted row indices

            # Step 2: Get the corresponding rows from params_df using feature indices
            param_rows = []
            for idx in feature_indices:
                matching_rows = self.params_df[self.params_df["feature_index"] == idx]
                if not matching_rows.empty:
                    best_row = matching_rows.sort_values(by="net", ascending=False).iloc[0]  # Best row by net profit
                    param_rows.append(best_row)

            if not param_rows:
                print(f"Skipping {feature}: No matching parameter data found.")
                continue

            # Convert list of Series objects into a DataFrame
            best_params_df = pd.DataFrame(param_rows)

            # Step 3: Identify numeric parameters (ignore lists)
            numeric_parameters = [
                param for param in self.parameter_columns
                if best_params_df[param].dtype in [int, float, "float64", "int64"]
            ]

            if not numeric_parameters:
                print(f"Skipping {feature}: No numeric parameters found.")
                continue

            # Step 4: Prepare lists for each numeric parameter
            param_values_dict = {param: [] for param in numeric_parameters}

            for row in param_rows:
                for param in numeric_parameters:
                    param_values_dict[param].append(row[param])

            # Step 5: Plot each parameter separately against the feature
            plt.figure(figsize=(12, 6))
            for param, values in param_values_dict.items():
                plt.plot(feature_values, values, marker='o', linestyle='-', label=param)

            # Reduce x-axis labels to avoid clutter
            num_labels = 10  # Adjust to fit better
            x_ticks = np.linspace(0, len(feature_values) - 1, num_labels, dtype=int)  # Select evenly spaced points
            plt.xticks(x_ticks, [f"{feature_values[i]:.2f}" for i in x_ticks], rotation=45)

            plt.xlabel(feature)
            plt.ylabel("Parameter Value")
            plt.title(f"Parameter Adjustments as {feature} Changes")
            plt.legend()
            plt.grid(True)
            plt.show()

# Example Usage:
# grem = GremEditor()
# grem.create(['x', 'y'], ['param1', 'param2'], ['reward'])
# grem.add_features_row({'x': 1, 'y': 2})
# grem.add_features_row({'x': 2, 'y': 3})
# grem.analyze_space_coverage()

#
# class GremEditor(GremFile):
#     def flatten_features(self, features):
#         flattened = []
#         for value in features:
#             if isinstance(value, (list, pd.Series)):
#                 flattened.extend(value)
#             else:
#                 flattened.append(value)
#         return np.array(flattened)
#
#     def find_similar_features_by_lambda(self, current_features):
#         features_df_no_id = self.features_df.drop(columns=['unique_id'])
#         distances = features_df_no_id.apply(lambda row: euclidean(self.flatten_features(row), self.flatten_features(current_features)), axis=1)
#         closest_index = distances.idxmin()
#         return self.features_df.loc[closest_index]
#
#     def find_similar_features_with_column(self, current_features):
#         features_df_no_id = self.features_df.drop(columns=['unique_id'])
#         features_df_no_id["euclidean_distance"] = features_df_no_id.apply(lambda row: euclidean(self.flatten_features(row), self.flatten_features(current_features)), axis=1)
#         closest_row = features_df_no_id.sort_values("euclidean_distance").iloc[0]
#         self.features_df.drop(columns=["euclidean_distance"], inplace=True)
#         return closest_row
#
#     def find_similar_features_with_kdtree(self, current_features):
#         features_df_no_id = self.features_df.drop(columns=['unique_id'])
#         flattened_features = features_df_no_id.apply(self.flatten_features, axis=1).tolist()
#         tree = KDTree(flattened_features)
#         distance, index = tree.query(self.flatten_features(current_features))
#         if index < 0 or index >= len(self.features_df):
#             return None
#         return self.features_df.iloc[index]
#
#     def advanced_make_prediction(self, current_features, method="lambda", weights=None):
#         if isinstance(current_features, pd.Series):
#             expected_columns = set(self.features_df.columns) - {'unique_id'}
#             if not set(current_features.index) == expected_columns:
#                 raise ValueError("current_features is a Series but does not match feature columns.")
#         else:
#             try:
#                 expected_columns = set(self.features_df.columns) - {'unique_id'}
#                 current_features = pd.Series({col: current_features[col] for col in expected_columns})
#                 current_features['unique_id'] = -1
#             except KeyError:
#                 error_string = f"current_features is not a DataFrame row and conversion failed.\nFeatures parsed were : {current_features}"
#                 raise ValueError(error_string)
#
#         try:
#             if method == "lambda":
#                 similar_row = self.find_similar_features_by_lambda(current_features.drop('unique_id'))
#             elif method == "column":
#                 similar_row = self.find_similar_features_with_column(current_features.drop('unique_id'))
#             elif method == "kdtree":
#                 similar_row = self.find_similar_features_with_kdtree(current_features.drop('unique_id'))
#             else:
#                 raise ValueError("Unsupported method. Choose from 'lambda', 'column', or 'kdtree'.")
#         except Exception as e:
#             raise ValueError(f"Error finding similar features: {e}. features df len = {len(self.features_df)}")
#         if similar_row is None:
#             return None, 0
#         feature_index = similar_row['unique_id']
#
#         diff = np.abs(self.flatten_features(similar_row.drop('unique_id')) - self.flatten_features(current_features.drop('unique_id')))
#         similarity_score = 100 - (diff.sum() / (np.abs(self.flatten_features(current_features.drop('unique_id'))).sum() + 1e-9)) * 100
#         similarity_score = max(0, similarity_score)
#
#         return self.get_best_params_for_features(feature_index, weights=weights), similarity_score