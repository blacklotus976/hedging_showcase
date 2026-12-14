import warnings
import pandas as pd
import numpy as np
from scipy.stats import entropy

def detect_markov_regime_change(df1: pd.DataFrame, df2: pd.DataFrame, n_bins=5):
    """
    Discretizes values into states and computes regime change matrix.
    Returns a transition matrix showing state changes from df1 to df2.
    """
    assert df1.shape == df2.shape, "DataFrames must have same shape"

    # Keep only numeric columns (excluding timestamp or object types)
    df1 = df1.select_dtypes(include=[np.number])
    df2 = df2.select_dtypes(include=[np.number])

    # Discretize both DataFrames into states
    bins = np.linspace(min(df1.min().min(), df2.min().min()), max(df1.max().max(), df2.max().max()), n_bins + 1)
    s1 = df1.apply(lambda col: np.digitize(col, bins) - 1)
    s2 = df2.apply(lambda col: np.digitize(col, bins) - 1)

    # Compute transition counts
    transitions = pd.DataFrame(0, index=range(n_bins), columns=range(n_bins))
    for i in range(n_bins):
        for j in range(n_bins):
            transitions.loc[i, j] = ((s1 == i) & (s2 == j)).sum().sum()

    # Normalize to get probabilities
    transition_probs = transitions.div(transitions.sum(axis=1), axis=0).fillna(0)
    return transition_probs


def create_and_get_markov_features(df1: pd.DataFrame, df2: pd.DataFrame, target_cols: list, n_bins=5, features=['diagonal', 'max', 'entropy'], _return='flattened_list'):
    """
    Computes transition probabilities for each target column from df1 to df2.
    """
    if _return not in ['list', 'dict', 'flattened_list']:
        raise ValueError(f'target_column_transition_probs can return only list or dict, got: {_return}')
    results = {}
    for col in target_cols:
        t_matrix = detect_markov_regime_change(df1[[col]], df2[[col]], n_bins)
        response = get_features_of_transition_matrix(t_matrix, features=features)
        results[col] = response
    if _return == 'dict':
        return results
    elif _return == 'list':
        return list(results.values())
    else:
        temp = list(results.values())
        to_return = []
        for x in temp:
            to_return.extend(x.values())
        return to_return

def get_features_of_transition_matrix(transition_matrix: pd.DataFrame, features=['diagonal', 'max', 'entropy']):
    result = {}
    matrix = transition_matrix.values

    if 'diagonal' in features:
        result['diagonal'] = np.trace(matrix)
    if 'max' in features:
        result['max'] = np.max(matrix)
    if 'entropy' in features:
        # Entropy for each row, averaged
        row_entropy = entropy(matrix)
        result['entropy'] = np.mean(row_entropy)
    return result

# Create two random DataFrames with 100 time steps and 5 features
# df1 = pd.DataFrame(np.random.rand(100, 5), columns=[f'feature_{i}' for i in range(5)])
# df2 = pd.DataFrame(np.random.rand(100, 5), columns=[f'feature_{i}' for i in range(5)])
#
# # Optional: Add a timestamp column
# df1['timestamp'] = pd.date_range(start='2023-01-01', periods=100, freq='H')
# df2['timestamp'] = pd.date_range(start='2023-01-01', periods=100, freq='H')
#
#
# trans_matrix_1 = detect_markov_regime_change(df1, df2)
# trans_matrix_2 = create_and_get_markov_features(df1,df2, ['feature_0', 'feature_1'])
# print(trans_matrix_2)
# print(f'halo')

class MarkovModel:
    def __init__(self, n_bins=10):
        self.n_bins = n_bins
        self.transition_counts = np.zeros((n_bins, n_bins))
        self.bins = None
        self.expected_shape = None

    def _flatten_numeric(self, df):
        return df.select_dtypes(include=[np.number]).values.flatten()

    def _discretize(self, sample):
        return np.digitize(sample, self.bins) - 1

    def update(self, sample_prev, sample_curr):
        sample_prev = self._flatten_numeric(sample_prev)
        sample_curr = self._flatten_numeric(sample_curr)

        if self.expected_shape is None:
            self.expected_shape = sample_prev.shape
        else:
            if sample_prev.shape != self.expected_shape or sample_curr.shape != self.expected_shape:
                raise ValueError(f"Shape mismatch. Expected {self.expected_shape}, got {sample_prev.shape} and {sample_curr.shape}")

        if self.bins is None:
            combined = np.concatenate([sample_prev, sample_curr])
            self.bins = np.linspace(combined.min(), combined.max(), self.n_bins + 1)

        s_prev = self._discretize(sample_prev)
        s_curr = self._discretize(sample_curr)

        for i, j in zip(s_prev, s_curr):
            if 0 <= i < self.n_bins and 0 <= j < self.n_bins:
                self.transition_counts[i, j] += 1

    def update_many(self, dataframes):
        for i in range(len(dataframes) - 1):
            self.update(dataframes[i], dataframes[i + 1])

    def update_single(self, df_prev, df_curr):
        self.update(df_prev, df_curr)

    def get_transition_matrix(self):
        row_sums = self.transition_counts.sum(axis=1, keepdims=True)
        return np.divide(self.transition_counts, row_sums, where=row_sums != 0)

    def get_features(self, df_prev, df_curr, _return='list'):
        sample_prev = self._flatten_numeric(df_prev)
        sample_curr = self._flatten_numeric(df_curr)

        if self.expected_shape and (sample_prev.shape != self.expected_shape or sample_curr.shape != self.expected_shape):
            raise ValueError(f"Shape mismatch. Expected {self.expected_shape}, got {sample_prev.shape} and {sample_curr.shape}")

        s_prev = self._discretize(sample_prev)
        s_curr = self._discretize(sample_curr)

        matrix = self.get_transition_matrix()

        probs = [matrix[i, j] if 0 <= i < self.n_bins and 0 <= j < self.n_bins else 0 for i, j in zip(s_prev, s_curr)]
        avg_prob = np.mean(probs)

        diagonal = np.trace(matrix)
        row_entropy = -np.nansum(matrix * np.log2(matrix + 1e-12), axis=1)
        entropy = np.mean(row_entropy)

        obj = {
            'markov_max': np.max(matrix),
            'markov_diagonal': diagonal,
            'markov_entropy': entropy,
            'markov_avg_transition_prob': avg_prob
        }
        return obj if _return =='dict' else list(obj.values())


# dataframes = []
# for i in range(100):
#     df = pd.DataFrame(np.random.rand(60, 10), columns=[f'feature_{j}' for j in range(10)])
#     dataframes.append(df)
#
# # Split into train and test
# train_dfs = dataframes[:75]
# test_dfs = dataframes[75:]
#
# # Initialize and fit the Markov model
# markov = MarkovModel(n_bins=5)
# markov.update_many(train_dfs)
#
# for idx, df in enumerate(train_dfs):
#     if idx == 0:
#         ffs = [0,0,0,0]
#     else:
#         ffs = markov.get_features(df_prev=train_dfs[idx-1], df_curr=df)
#     print(ffs)
# # Predict on next 25 by updating and scoring
# predicted_features = []
# for i in range(len(test_dfs)):
#     if i == 0:
#         # First test sample has no prior—use default
#         predicted_features.append([0,0,0,0])
#     else:
#         # Update model with previous test sample
#         markov.update_single(test_dfs[i - 1], test_dfs[i])
#         # Predict features for current sample
#         features = markov.get_features(test_dfs[i - 1], test_dfs[i])
#         predicted_features.append(features)

# # Optional: Convert to DataFrame for inspection
# features_df = pd.DataFrame(predicted_features)
# print(features_df)