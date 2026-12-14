import warnings
import numpy as np
import pandas as pd
def fill_nan_with_previous(df: pd.DataFrame):
    """
    Fills NaN values in the DataFrame using the value from the previous row.
    If the previous row also contains NaN, it uses the value from the row before that.
    Prints the total number of NaN values replaced.

    :param df: DataFrame to process.
    :return: DataFrame with NaN values filled.
    """
    total_replacements = 0

    for col in df.columns:
        # Count NaN values before filling
        nan_count_before = df[col].isna().sum()

        # Fill NaN values using the previous row
        df[col] = df[col].fillna(method='ffill')

        # Count NaN values after filling
        nan_count_after = df[col].isna().sum()

        # Calculate the number of replacements for this column
        total_replacements += nan_count_before - nan_count_after

    # print(f"Total NaN values replaced: {total_replacements}")
    return df


def check_X_fuel_integrity(features_df:pd.DataFrame)->(pd.DataFrame, bool):
    if features_df.isna().any().any() or features_df.isin([np.inf, -np.inf]).any().any():
        warnings.warn("Input contains NaN or infinite values.")
        for idx, row in features_df.iterrows():
            for column in features_df.columns:
                if np.isnan(row[column]):
                    return None, False
                if np.isinf(row[column]):
                    largest_value = features_df[column][~features_df[column].isin([np.inf, -np.inf, np.nan])].abs().max()
                    if np.isposinf(row[column]):
                        features_df.at[idx, column] = 10 * largest_value
                    elif np.isneginf(row[column]):
                        features_df.at[idx, column] = -10 * largest_value

    return features_df, True

def create_bins(Y_data, num_bins=10, min_val=None, max_val=None):
    # Flatten all target values to find min/max if not provided
    all_vals = Y_data.reshape(-1)
    if min_val is None:
        min_val = np.min(all_vals)
    if max_val is None:
        max_val = np.max(all_vals)
    bins = np.linspace(min_val, max_val, num_bins + 1)
    return bins

def create_bins_with_step(Y_data, step_size, min_val=None, max_val=None):
    """
    Create bins with fixed step size between bin edges.

    Parameters:
    - Y_data: array-like, data to determine min and max if not provided
    - step_size: float, desired width of each bin
    - min_val: float or None, minimum bin edge (if None, taken from Y_data)
    - max_val: float or None, maximum bin edge (if None, taken from Y_data)

    Returns:
    - bins: np.ndarray of bin edges, from min_val to max_val with step_size spacing
    """
    all_vals = np.asarray(Y_data).reshape(-1)
    if min_val is None:
        min_val = np.min(all_vals)
    if max_val is None:
        max_val = np.max(all_vals)

    # Ensure max_val is included by adding a small epsilon
    bins = np.arange(min_val, max_val + step_size * 0.5, step_size)
    return bins

def bin_targets(Y_data, bins):
    # Digitize targets to bin indices
    binned = np.digitize(Y_data, bins) - 1
    # Clip to valid bin indices
    binned = np.clip(binned, 0, len(bins) - 2)
    return binned.astype(np.int64)  # integer labels


def map_to_bin_indices(y_values, bins):
    """
    Map continuous y_values to nearest bin indices.
    y_values: np.array of shape (n_samples, ...) with continuous targets
    bins: np.array of unique bin centers (floats)
    Returns: np.array of integer bin indices with same shape as y_values
    """
    y_values = np.array(y_values)
    diff = np.abs(y_values[..., None] - bins[None, ...])
    bin_indices = diff.argmin(axis=-1)
    return bin_indices
