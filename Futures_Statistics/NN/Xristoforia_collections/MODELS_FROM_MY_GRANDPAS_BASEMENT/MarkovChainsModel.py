import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import pickle
import os
import math
from collections import Counter

from tqdm import tqdm


class MarkovChanges:
    def __init__(
            self,
            df,
            feature_cols,
            target_col,
            bins=None,
            window_size=1,
            output_size=1,
            n_clusters='auto',
            normalize_features=True,
            normalize_target=True,
            sample_step=1
    ):
        """
        Params:
        - df: Full input DataFrame for training.
        - feature_cols: list of feature column names used to form states.
        - target_col: column name used as target for transition.
        - bins: optional bins for discretizing target if numeric.
        - window_size: number of rows per state window.
        - output_size: number of rows per target window.
        - n_clusters: integer number of clusters or 'auto' to infer.
        - normalize_features: normalize feature columns by pct change if True.
        - normalize_target: normalize target column by pct change if True.
        - sample_step: stride step when sliding over data to create training samples.
        """
        self.df = df.reset_index(drop=True)
        self.feature_cols = feature_cols
        self.target_col = target_col
        self.bins = bins
        self.window_size = window_size
        self.output_size = output_size

        self.normalize_features = normalize_features
        self.normalize_target = normalize_target
        self.sample_step = sample_step

        # Preprocess the DataFrame globally
        # self._preprocess()

        # Extract samples depending on window_size/output_size
        # if self.window_size == 1 and self.output_size == 1:
        #     # Single-step mode, no rolling windows needed
        #     self.samples = {
        #         'X': self.df_processed[self.feature_cols_norm].values,
        #         'Y': self.df_processed['target_state'].values
        #     }
        #     feature_data = self.samples['X']
        # else:
        #     # Rolling windows mode; extract normalized windows and targets
        #     self._data_process(step=self.sample_step)
        #     feature_data = np.array(self.samples['X']).reshape(len(self.samples['X']), -1)
        #
        # # Determine n_clusters if 'auto'
        # if n_clusters == 'auto':
        #     self.n_clusters, score = self.find_optimal_clusters(
        #         feature_data,
        #         start=10,
        #         step=5,
        #         max_clusters=100,
        #         metric='silhouette',
        #         tol=0.01,
        #         max_iter=15
        #     )
        #     print(f"Optimal n_clusters found: {self.n_clusters} with silhouette score {score:.4f}")
        # else:
        #     self.n_clusters = n_clusters
        #
        # # Build discrete states and targets using clustering
        # if self.window_size == 1 and self.output_size == 1:
        #     self._build_single_step_states()
        # else:
        #     self._build_windowed_states_from_samples()
        #
        # # Build transition matrix
        # self._build_transition_matrix()
        #
        # # Store one sample shape info quietly for prediction input validation
        # # We'll store shape of one X sample and feature columns expected
        # if self.window_size == 1 and self.output_size == 1:
        #     self.sample_shape = (1, len(self.feature_cols_norm))
        # else:
        #     self.sample_shape = self.samples['X'][0].shape  # (window_size, n_features)

    # def _preprocess(self):
    #     df = self.df.copy()
    #
    #     # Normalize feature columns (pct change) or keep as is if categorical
    #     if self.normalize_features:
    #         for col in self.feature_cols:
    #             if np.issubdtype(df[col].dtype, np.number):
    #                 df[col + '_norm'] = df[col].pct_change().fillna(0)
    #             else:
    #                 df[col + '_norm'] = df[col]
    #         self.feature_cols_norm = [col + '_norm' for col in self.feature_cols]
    #     else:
    #         self.feature_cols_norm = self.feature_cols[:]
    #
    #     # Normalize or discretize target column
    #     if self.normalize_target and np.issubdtype(df[self.target_col].dtype, np.number):
    #         df[self.target_col + '_norm'] = df[self.target_col].pct_change().fillna(0)
    #         if self.bins is not None:
    #             df['target_state'] = pd.cut(df[self.target_col + '_norm'], bins=self.bins, labels=False)
    #         else:
    #             bins_auto = np.linspace(df[self.target_col + '_norm'].min(),
    #                                     df[self.target_col + '_norm'].max(),
    #                                     self.n_clusters + 1 if isinstance(self.n_clusters, int) else 21)
    #             df['target_state'] = pd.cut(df[self.target_col + '_norm'], bins=bins_auto, labels=False)
    #     else:
    #         if self.bins is not None:
    #             df['target_state'] = pd.cut(df[self.target_col], bins=self.bins, labels=False)
    #         else:
    #             df['target_state'] = df[self.target_col].astype(int)
    #
    #     self.df_processed = df
    #
    # def _data_process(self, step=1):
    #     """
    #     Extract state windows and output windows (targets) as normalized arrays.
    #     Stores results in self.samples = {'X': [...], 'Y': [...]}
    #     """
    #     df = self.df_processed
    #     min_len = len(df)
    #     self.samples = {'X': [], 'Y': []}
    #
    #     target_columns = [self.target_col + '_norm'] if self.normalize_target else [self.target_col]
    #
    #     # We slide the window from window_size + 1 offset to leave room for prev row reference for normalization
    #     for i in range(self.window_size + 1, min_len - self.output_size + 1, step):
    #         # Extract window including one previous row to normalize relative to that
    #         window_df = df.iloc[i - self.window_size - 1: i].copy()
    #         first_row = window_df.iloc[0]
    #         # Normalize window relative to first row (reference row)
    #         normed_window = (window_df / first_row) - 1
    #         normed_window = normed_window.iloc[1:].reset_index(drop=True)  # drop first row all zeros
    #
    #         self.samples['X'].append(normed_window[self.feature_cols_norm].values)
    #
    #         # Extract target output chunk(s)
    #         y_targets = []
    #         for tgt_col in target_columns:
    #             y_vals = df[tgt_col].iloc[i: i + self.output_size].values.tolist()
    #             y_targets.extend(y_vals)
    #
    #         self.samples['Y'].append(y_targets)

    def _build_single_step_states(self):
        feature_data = self.df_processed[self.feature_cols_norm].values

        if len(self.feature_cols_norm) > 1 or self.window_size > 1:
            # Cluster states
            kmeans = KMeans(
                n_clusters=self.n_clusters,
                init='k-means++',
                n_init='auto',
                random_state=42
            )
            self.state_labels = kmeans.fit_predict(feature_data)
            self.state_encoder = kmeans
        else:
            if self.bins:
                self.state_labels = pd.cut(feature_data.flatten(), bins=self.bins, labels=False).to_numpy()
                self.state_encoder = None
            else:
                self.state_labels = feature_data.flatten()
                self.state_encoder = None

        self.target_states = self.df_processed['target_state'].to_numpy()

    def _build_windowed_states_from_samples(self):
        # Flatten windows before clustering
        X_flat = np.array([x.flatten() for x in self.samples['X']])
        Y_flat = np.array(self.samples['Y'])

        self.window_clusterer = KMeans(
            n_clusters=self.n_clusters,
            init='k-means++',
            n_init='auto',
            random_state=42
        )
        self.state_labels = self.window_clusterer.fit_predict(X_flat)

        self.target_clusterer = KMeans(
            n_clusters=self.n_clusters,
            init='k-means++',
            n_init='auto',
            random_state=42
        )
        self.target_states = self.target_clusterer.fit_predict(Y_flat)

    def _build_transition_matrix(self):
        unique_states = np.unique(np.concatenate([self.state_labels, self.target_states]))
        # Create empty transition count matrix indexed by unique states
        self.transition_counts = pd.DataFrame(
            0,
            index=unique_states,
            columns=unique_states,
            dtype=int
        )

        # Fill transition counts (state -> target_state)
        for s_from, s_to in zip(self.state_labels[:-1], self.target_states[1:]):
            self.transition_counts.loc[s_from, s_to] += 1

        # Normalize to probabilities
        row_sums = self.transition_counts.sum(axis=1).replace(0, 1)
        self.transition_matrix = self.transition_counts.div(row_sums, axis=0).fillna(0)

    def find_optimal_clusters(self, data, start=10, step=10, max_clusters=100, metric='silhouette', tol=0.01,
                              max_iter=10):
        current_k = start
        direction = 1
        best_k = current_k
        best_score = -np.inf if metric == 'silhouette' else np.inf
        last_score = None

        for _ in range(max_iter):
            if current_k < 2 or current_k > max_clusters:
                break

            kmeans = KMeans(n_clusters=current_k, random_state=42).fit(data)
            if metric == 'silhouette':
                score = silhouette_score(data, kmeans.labels_)
                improved = score > best_score
            elif metric == 'inertia':
                score = kmeans.inertia_
                improved = score < best_score
            else:
                raise ValueError(f"Unsupported metric {metric}")

            if improved:
                best_k = current_k
                best_score = score
                current_k += step * direction
            else:
                if direction == 1:
                    direction = -1
                    current_k = best_k - step
                else:
                    break

            if last_score is not None:
                rel_change = abs(score - last_score) / (abs(last_score) + 1e-9)
                if rel_change < tol:
                    break
            last_score = score

        return best_k, best_score

    def predict(self, input_data):
        """
        Predict next state given input.

        Parameters:
        - input_data: pd.DataFrame (expects feature columns) or np.ndarray

        Behavior:
        - If DataFrame: extracts last `window_size` rows then converts to numpy array.
        - Checks shape of numpy array to be either:
            (window_size, n_features) exactly, or
            (1, window_size, n_features) (adds leading batch dim)
        - On mismatch, raises ValueError indicating expected sample shape.
        - Uses fitted encoders or clusterers to predict.
        """

        import numpy as np

        # Determine raw numpy array and check dimensionality
        if isinstance(input_data, pd.DataFrame):
            # Check input rows
            if len(input_data) < self.window_size:
                raise ValueError(f"Input DataFrame must have at least {self.window_size} rows; got {len(input_data)}")

            # Check feature columns presence
            missing_feats = [f for f in self.feature_cols if f not in input_data.columns]
            if missing_feats:
                raise ValueError(f"Input DataFrame is missing required features: {missing_feats}")

            # Extract last window_size rows and grab feature columns
            arr = input_data[self.feature_cols].iloc[-self.window_size:].to_numpy()

        elif isinstance(input_data, np.ndarray):
            arr = input_data
        else:
            raise TypeError("Input to 'predict' must be a pandas DataFrame or numpy.ndarray")

        # Check arr dimensionality or reshape if needed
        expected_n_features = self.sample_shape[-1]

        # Allowed arr shapes:
        # (window_size, n_features)
        # (1, window_size, n_features)
        # If arr is 1D? Not expected, raise error
        if arr.ndim == 1:
            raise ValueError(f"Input numpy array is 1D with shape {arr.shape}, but expected 2D or 3D sample.")

        if arr.ndim == 2:
            # Accept if shape matches (window_size, n_features)
            if arr.shape != (self.window_size, expected_n_features):
                raise ValueError(
                    f"Input numpy array shape {arr.shape} does not match expected ({self.window_size}, {expected_n_features})"
                )
            # reshape to add batch dim for model
            arr_reshaped = arr.reshape(1, self.window_size, expected_n_features)

        elif arr.ndim == 3:
            # e.g., (1, window_size, n_features)
            if arr.shape[1:] != (self.window_size, expected_n_features):
                raise ValueError(
                    f"Input numpy array shape {arr.shape} does not match expected (batch, {self.window_size}, {expected_n_features})"
                )
            arr_reshaped = arr

        else:
            raise ValueError(f"Unexpected numpy input array with ndim={arr.ndim}, shape={arr.shape}")

        # Prediction
        if self.window_size == 1 and self.output_size == 1:
            # Use single row vector for state encoder prediction
            vector = arr_reshaped[0]  # shape (1, n_features)
            if vector.shape[0] != 1:
                vector = vector.reshape(1, -1)

            if hasattr(self, 'state_encoder') and self.state_encoder:
                state = self.state_encoder.predict(vector)[0]
            else:
                raise RuntimeError("No state encoder available for prediction")

            if state not in self.transition_matrix.index:
                raise ValueError(f"Predicted state {state} not found in transition matrix")

            next_state = self.transition_matrix.loc[state].idxmax()
            return next_state

        else:
            # Windowed multi-row input: flatten each sample before prediction
            flattened = arr_reshaped.reshape(arr_reshaped.shape[0], -1)  # (batch=1, window_size*n_features)
            state = self.window_clusterer.predict(flattened)[0]

            if state not in self.transition_matrix.index:
                raise ValueError(f"Predicted state {state} not found in transition matrix")

            next_target_state = self.transition_matrix.loc[state].idxmax()
            target_center = self.target_clusterer.cluster_centers_[next_target_state]

            return next_target_state, target_center  # cluster index + centroid vector

    def store(self, filepath):
        if not filepath.lower().endswith('.gpm'):
            filepath += '.GPM'
        os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)

    @classmethod
    def load(cls, filepath):
        with open(filepath, 'rb') as f:
            obj = pickle.load(f)
        return obj

    @staticmethod
    def shannon_entropy(state_sequence):
        counts = Counter(state_sequence)
        n = len(state_sequence)
        probs = [count / n for count in counts.values()]
        entropy = -sum(p * math.log2(p) for p in probs if p > 0)
        return entropy

    @classmethod
    def from_samples(cls, X_samples, Y_samples, n_clusters=20):
        """
        Create a MarkovChanges instance directly from sample arrays X and Y.

        Params:
        - X_samples: np.ndarray or list of arrays of shape (num_samples, window_size, num_features)
        - Y_samples: np.ndarray or list of arrays of shape (num_samples, output_size, num_targets)
        - n_clusters: int number of clusters or 'auto' to infer via silhouette score with progress bar

        Returns:
        - MarkovChanges instance with fitted clusterers and transition matrix,
          and metadata to validate predict inputs.
        """

        # Convert to numpy arrays if lists
        X_samples = np.array(X_samples)
        Y_samples = np.array(Y_samples)

        # Validate sample dimensions
        if X_samples.ndim != 3:
            raise ValueError(
                f"X_samples must be 3D array: (samples, window_size, features). Got shape {X_samples.shape}")
        if Y_samples.ndim == 2:
            # Assume single target feature dimension
            Y_samples = Y_samples[..., np.newaxis]
        if Y_samples.ndim != 3:
            raise ValueError(
                f"Y_samples must be 3D array: (samples, output_size, targets). Got shape {Y_samples.shape}")
        if X_samples.shape[0] != Y_samples.shape[0]:
            raise ValueError(f"Number of samples in X and Y must match: {X_samples.shape[0]} != {Y_samples.shape[0]}")

        num_samples, window_size, num_features = X_samples.shape
        _, output_size, num_targets = Y_samples.shape

        # Flatten each sample to 2D arrays for clustering: (num_samples, window_size * num_features)
        X_flat = X_samples.reshape(num_samples, window_size * num_features)
        Y_flat = Y_samples.reshape(num_samples, output_size * num_targets)

        # Function to find best clusters with progress bar
        def find_best_k(data, max_k=100, start=10, step=5, metric='silhouette', tol=0.01, max_iter=15):
            current_k = start
            direction = 1
            best_k = current_k
            best_score = -np.inf if metric == 'silhouette' else np.inf
            last_score = None

            for _ in tqdm(range(max_iter), desc="Searching optimal clusters"):
                if current_k < 2 or current_k > max_k:
                    break
                kmeans = KMeans(n_clusters=current_k, random_state=42).fit(data)
                if metric == 'silhouette':
                    score = silhouette_score(data, kmeans.labels_)
                    improved = score > best_score
                else:
                    score = kmeans.inertia_
                    improved = score < best_score

                if improved:
                    best_k = current_k
                    best_score = score
                    current_k += step * direction
                else:
                    if direction == 1:
                        direction = -1
                        current_k = best_k - step
                    else:
                        break

                if last_score is not None:
                    rel_change = abs(score - last_score) / (abs(last_score) + 1e-9)
                    if rel_change < tol:
                        break
                last_score = score

            return best_k, best_score

        # Determine n_clusters if 'auto'
        if n_clusters == 'auto':
            print("Finding best n_clusters for state samples...")
            best_k_x, score_x = find_best_k(X_flat)
            print(f"Best n_clusters (states): {best_k_x}, silhouette={score_x:.4f}")

            print("Finding best n_clusters for target samples...")
            best_k_y, score_y = find_best_k(Y_flat)
            print(f"Best n_clusters (targets): {best_k_y}, silhouette={score_y:.4f}")

            # Choose max of both as clusters to cover state and target complexity
            final_k = max(best_k_x, best_k_y)
        else:
            final_k = n_clusters

        # Fit clusterers with chosen number of clusters
        state_clusterer = KMeans(n_clusters=final_k, random_state=42, init='k-means++', n_init='auto')
        target_clusterer = KMeans(n_clusters=final_k, random_state=42, init='k-means++', n_init='auto')

        state_labels = state_clusterer.fit_predict(X_flat)
        target_labels = target_clusterer.fit_predict(Y_flat)

        # Build transition count matrix
        unique_states = np.unique(np.concatenate([state_labels, target_labels]))
        transition_counts = pd.DataFrame(0, index=unique_states, columns=unique_states, dtype=int)

        for s_from, s_to in zip(state_labels[:-1], target_labels[1:]):
            transition_counts.loc[s_from, s_to] += 1

        row_sums = transition_counts.sum(axis=1).replace(0, 1)
        transition_matrix = transition_counts.div(row_sums, axis=0).fillna(0)

        # Create model instance without calling __init__
        obj = cls.__new__(cls)

        # Assign all useful attributes for prediction and validation
        obj.window_clusterer = state_clusterer
        obj.target_clusterer = target_clusterer
        obj.state_labels = state_labels
        obj.target_states = target_labels
        obj.transition_counts = transition_counts
        obj.transition_matrix = transition_matrix
        obj.n_clusters = final_k

        # Store sample shape and dimension info for predict validations
        obj.window_size = window_size
        obj.output_size = output_size
        obj.num_features = num_features
        obj.num_targets = num_targets
        obj.sample_shape = X_samples[0].shape

        # Store feature cols length for prediction validation (optional)
        obj.feature_cols = None

        return obj
