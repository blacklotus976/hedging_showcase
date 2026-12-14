import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras import Sequential
from tensorflow.keras.layers import LSTM, Dense
import os
from tqdm import tqdm
from Futures_Statistics.random import G_R_E_M_editor as grem
grem_editor = grem.GremEditor()

class Stage2Grem:
    """
    Enhanced version of GREM using LSTM for AI predictions.
    """
    def __init__(self, features_df=None, params_df=None, grem_weights=None,):
        self.features_df = features_df if features_df is not None else pd.DataFrame()
        self.params_df = params_df if params_df is not None else pd.DataFrame()
        self.lstm_model = None
        self.grem_weights = grem_weights
        self.parameter_columns =  ['look_back', 'central_area', 'takeouts']
        self.depth = None
        self.key_columns = None

    def create_model(self, input_shape):
        """
        Create an LSTM-based model for learning feature-to-parameter relationships.
        :param input_shape: Shape of the input data (num_features, sequence_length).
        """
        num_params = len(['look_back', 'central_area', 'takeouts'])  # Ensure we're predicting only these columns
        output_size = len(self.parameter_columns)  # Should match the number of params you want
        model = Sequential([
            LSTM(units=64, return_sequences=True, input_shape=input_shape),
            LSTM(units=32, return_sequences=False),
            Dense(units=16, activation='relu'),
            Dense(units=output_size, activation='linear')  # Ensure output size matches parameters
        ])
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        self.lstm_model = model

    def train_lstm(self, epochs=50, batch_size=32):
        """
        Train the LSTM model using feature and parameter data.
        """
        if self.features_df.empty or self.params_df.empty:
            raise ValueError("Features and parameters must be loaded before training.")

        # Step 1: Drop index columns
        features = self.features_df.drop(columns=['unique_id'], errors='ignore').values

        # Step 2: Only keep parameter columns (not reward columns) for training targets
        target_columns = ['look_back', 'central_area', 'takeouts']
        params = self.params_df[target_columns].values

        # Step 3: Reshape features to (samples, timesteps, features)
        features = features.reshape((features.shape[0], 1, features.shape[1]))

        # Step 4: Ensure column count matches between model output and params
        if features.shape[1] != 1:
            raise ValueError("Features must be reshaped to have a single timestep.")
        if features.shape[2] != len(self.features_df.columns) - 1:  # Minus 'unique_id'
            raise ValueError(
                f"Mismatch in feature dimensions after reshaping. Expected {len(self.features_df.columns) - 1}, got {features.shape[2]}.")

        # Step 5: Adjust LSTM output layer to match parameter columns
        self.create_model(input_shape=(1, features.shape[2]))

        # Step 6: Train the model with a progress bar
        # with tqdm(total=epochs, desc="Training LSTM") as pbar:
        for epoch in range(epochs):
            self.lstm_model.fit(features, params, epochs=1, batch_size=batch_size, verbose=0)
                # pbar.update(1)

    def predict(self, feature_row):
        """
        Make predictions using the LSTM model based on a given feature row.
        :param feature_row: A single feature row for prediction.
        :return: Predicted parameters mapped to their original structure.
        """
        if self.lstm_model is None:
            raise ValueError("LSTM model must be trained or loaded before prediction.")

        # Ensure feature_row is a Series (convert if it's a dictionary)
        if isinstance(feature_row, dict):
            feature_row = pd.Series(feature_row)

        # Ensure proper shape for LSTM input (samples, timesteps, features)
        feature_row = feature_row.values.reshape((1, 1, len(feature_row)))

        # Predict parameters
        predicted_params = self.lstm_model.predict(feature_row).flatten()

        # Ensure the output size matches the expected parameter columns
        num_params = len(self.parameter_columns)
        if len(predicted_params) < num_params:
            raise ValueError(f"Mismatch: Expected at least {num_params} outputs, but got {len(predicted_params)}")

        # Map predictions to the original parameter columns
        param_predictions = dict(zip(self.parameter_columns, predicted_params[:num_params]))

        # Post-process each parameter to conform to expected formats
        # 1. Ensure 'look_back' is an integer
        param_predictions['look_back'] = max(1, int(round(param_predictions.get('look_back', 1))))

        # 2. Clip 'central_area' to be within the range 1–100
        param_predictions['central_area'] = np.clip(param_predictions.get('central_area', 50), 1, 100)

        # 3. Ensure 'takeouts' is a list of 3 values summing to 100%
        if 'takeouts' in self.parameter_columns:
            takeouts_index = self.parameter_columns.index('takeouts')
            takeouts = predicted_params[takeouts_index:takeouts_index + 3]
            if len(takeouts) < 3:
                takeouts = np.pad(takeouts, (0, 3 - len(takeouts)), 'constant')

            # Normalize takeouts to sum to 100
            takeouts_sum = np.sum(takeouts)
            if takeouts_sum > 0:
                takeouts = (takeouts / takeouts_sum) * 100
            else:
                takeouts = np.array([33.33, 33.33, 33.34])  # Default distribution if all values are zero

            param_predictions['takeouts'] = takeouts.tolist()

        return param_predictions


    def save_model(self, file_path="lstm_model.keras"):
        """ Save the trained LSTM model in the new Keras format. """
        if self.lstm_model is not None:
            self.lstm_model.save(file_path, save_format='keras')  # Use Keras format
            return file_path
        else: return None

    def load_model(self, file_path="lstm_model.keras"):
        """ Load a pre-trained LSTM model from the Keras format. """
        if os.path.exists(file_path):
            self.lstm_model = tf.keras.models.load_model(file_path)

    def reduce_params_to_best(self, grem_file_path):
        """
        Reduce params_df to have only the best row for each unique feature index based on GREM weights.
        """
        # Create an instance of GremEditor
        grem_model = grem.GremEditor()
        grem_model.open(file_path=grem_file_path)  # Call the instance method

        if self.grem_weights is None:
            raise ValueError("GREM weights must be loaded before reducing parameters.")

        if self.params_df.empty:
            raise ValueError("params_df is empty. Cannot reduce to best parameters.")

        # Create a new DataFrame to store the best parameter rows
        new_params_df = pd.DataFrame(columns=self.params_df.columns)

        # Iterate over each unique feature index
        for feature_index in grem_model.features_df['unique_id']:
            try:
                # Get the best parameter row for the given feature index
                best_row = grem_model.get_best_params_for_features(feature_index, weights=self.grem_weights)
                new_row_df = pd.DataFrame([best_row])
                new_params_df = pd.concat([new_params_df, new_row_df], ignore_index=True)

                # new_params_df = new_params_df.append(best_row, ignore_index=True)
            except ValueError as e:
                print(f"Warning: {e}")  # Log warnings if no parameters are found for a feature index

        # Ensure the params_df is aligned to have one row per feature in features_df
        # Ensure the params_df is aligned to have one row per feature in features_df
        self.params_df = new_params_df.reset_index(drop=True)

    def convert_to_lstm(self, grem_file_path, lstm_output_path="lstm_model.h5", reward_column='net'):
        """
        Convert a GREM file to an LSTM-based model by extracting feature-parameter relationships.
        :param grem_file_path: Path to the .grem file.
        :param lstm_output_path: Path to save the trained LSTM model.
        :param reward_column: The reward column used to select the best parameter row for each feature.
        """
        # Load GREM data
        features_df, params_df = Stage2Grem.load_grem_file(grem_file_path)
        self.features_df = features_df
        self.params_df = params_df


        # Reduce params_df to one row per feature
        self.reduce_params_to_best(grem_file_path)
        self.features_df = self.features_df.apply(pd.to_numeric, errors='coerce').fillna(0)
        self.params_df = self.params_df.apply(pd.to_numeric, errors='coerce').fillna(0)

        # Train LSTM model
        self.train_lstm()
        # Save the trained model
        where = self.save_model(lstm_output_path)
        return where

    def convert_to_lstm_with_horizon(self, grem_file_path, lstm_output_path="lstm_horizon_model.keras"):
        """
        Convert a GREM file to an LSTM-based model using price % change over the max depth horizon.
        Always trains on the full depth range.

        :param grem_file_path: Path to the .grem file.
        :param lstm_output_path: Path to save the trained LSTM model.
        """
        max_depth = 8  # Always train on full depth

        # Load GREM data
        features_df, params_df = Stage2Grem.load_grem_file(grem_file_path)

        self.features_df = features_df
        self.key_columns = self.features_df.columns
        # print(f"preview of features_df:\n {features_df.head(5)}")
        self.params_df = params_df
        # print(f"preview of params_df:\n {params_df.head(5)}")

        # Ensure 'feature_index' exists and is used for merging
        if 'feature_index' not in self.params_df.columns:
            raise ValueError("Missing 'feature_index' column in params_df. Ensure GREM file is correctly formatted.")

        # Pivot the params_df correctly by grouping by 'feature_index' and aligning all horizons on a single row
        pivoted_params_df = params_df.pivot(index='feature_index', columns='horizon', values='pnl_change').reset_index()

        # Rename columns for clarity
        pivoted_params_df.columns = ['feature_index'] + [f'pnl_change_horizon_{int(h)}' for h in
                                                         pivoted_params_df.columns[1:]]

        # print(f"preview of pivoted_params_df:\n {pivoted_params_df.head(10)}")

        # Ensure all horizons exist (fill missing ones with NaN)
        expected_columns = [f'pnl_change_horizon_{i * 60}' for i in range(1, max_depth + 1)]
        for col in expected_columns:
            if col not in pivoted_params_df.columns:
                pivoted_params_df[col] = np.nan  # Fill missing depths with NaN

        # print(pivoted_params_df)

        # Merge features_df with pivoted_params_df using feature_index
        self.params_df = pivoted_params_df
        self.features_df = self.features_df.apply(pd.to_numeric, errors='coerce').fillna(0)
        self.params_df = self.params_df.apply(pd.to_numeric, errors='coerce').fillna(0)

        # Align feature data with parameter data
        merged_df = self.features_df.merge(self.params_df, left_on="unique_id", right_on="feature_index", how="inner")
        merged_df.drop(columns=["feature_index"], inplace=True)  # Remove duplicate key

        # Prepare training data
        features = merged_df.drop(columns=['unique_id']+expected_columns, errors='ignore').values
        # targets = merged_df.drop(columns=['unique_id'], errors='ignore').values[:,
        #           -max_depth:]  # Only pnl_change columns
        targets = merged_df[expected_columns].values  # Only pnl_change columns

        # Reshape for LSTM

        features = features.reshape((features.shape[0], 1, features.shape[1]))
        # print(features)

        # Define the LSTM model
        self.lstm_model = Sequential([
            LSTM(units=64, return_sequences=True, input_shape=(1, features.shape[2])),
            LSTM(units=32, return_sequences=False),
            Dense(units=16, activation='relu'),
            Dense(units=targets.shape[1], activation='linear')  # Predict all horizons at once
        ])

        self.lstm_model.compile(optimizer='adam', loss='mse', metrics=['mae'])

        # Train with progress bar
        # with tqdm(total=50, desc="Training LSTM") as pbar:
        for _ in range(50):
            self.lstm_model.fit(features, targets, epochs=1, batch_size=32, verbose=0)
            # pbar.update(1)

        # Save model
        where = self.save_model(lstm_output_path)
        print(f"Based on training, current expectancy for features is :{self.features_df.columns}")
        return where

    def predict_horizon(self, feature_row: pd.DataFrame, depth=3, restrict_to_trained=True):
        """
        Predict pnl_change values for the given depth.

        :param feature_row: Input features for prediction.
        :param depth: Number of horizon steps to return.
        :param restrict_to_trained: If True, only returns values seen in training.
        :return: List of predicted pnl_change values.
        """




        if self.lstm_model is None:
            raise ValueError("LSTM model must be trained or loaded before prediction.")

        # Ensure proper shape for LSTM input (samples, timesteps, features)
        # print(f"incoming features : {feature_row}")

        feature_row = feature_row.values.reshape((1, 1, feature_row.shape[1]))
        # print(f"reshaped features : {feature_row}")




        # Predict pnl_changes for all horizons
        predicted_pnl_changes = self.lstm_model.predict(feature_row, verbose=0).flatten()
        # print(f"Predicted pnl_changes: {predicted_pnl_changes}")

        depth = int(depth)
        # Ensure depth is within trained range
        max_depth = min(len(predicted_pnl_changes), 8)  # Avoid exceeding training depth
        depth = min(depth, max_depth)
        depth = int(depth)
        max_depth = min(len(predicted_pnl_changes), 8)  # Avoid exceeding training depth
        depth = min(depth, max_depth)

        if restrict_to_trained:
            try:
                # Find closest historical match in training data
                trained_pnl_values = self.params_df.drop(columns=['unique_id'], errors='ignore').values

                if trained_pnl_values.shape[0] == 0:
                    raise ValueError("No historical PnL data found for restriction.")

                # Select only the relevant columns from trained_pnl_values
                trained_pnl_values = trained_pnl_values[:, -len(predicted_pnl_changes):]

                # Compute distances and find closest match
                closest_index = np.argmin(np.linalg.norm(trained_pnl_values - predicted_pnl_changes, axis=1))
                best_match = trained_pnl_values[closest_index]

                return best_match[:depth].tolist()  # Return only up to requested depth
            except Exception as e:
                print(f"Warning: {e}")
                print(f"predictions were: {predicted_pnl_changes}")
                print(f"trained pnl values were: {trained_pnl_values}")
                exit(e)
        # print(f"Returning free prediction: {predicted_pnl_changes[:depth].tolist()}")
        return predicted_pnl_changes[:depth].tolist()  # Free prediction mode

    @staticmethod
    def load_grem_file(file_path):
        """ Load features and parameters from a GREM file. """
        grem_editor.open(file_path)
        features_df = grem_editor.features_df
        params_df = grem_editor.params_df
        return features_df, params_df