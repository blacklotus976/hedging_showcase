import numpy as np
import pandas as pd
import talib
from scipy.stats import zscore
from scipy.signal import hilbert
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from itertools import combinations

def get_combinations_with_column(column, all_columns, n, m=2):
    """
    Returns all possible combinations of length more than 2 and up to n that include the specified column and other columns.

    :param column: The column name to be included in each combination.
    :param all_columns: A list of all possible columns.
    :param n: The maximum length of each combination.
    :return: A list of combinations.
    """
    if all_columns is None: all_columns = get_available_features()
    # if column not in all_columns:
    #     raise ValueError(f"Column '{column}' not found in all_columns list.")

    # Remove the specified column from the list of all columns
    remaining_columns = [col for col in all_columns if col != column]

    # Generate all combinations of length more than 2 and up to n-1 from the remaining columns
    combinations_with_column = []
    for i in range(m, n):
        for comb in combinations(remaining_columns, i):
            combinations_with_column.append(tuple([column] + list(comb)))

    return combinations_with_column

def get_available_features():
    return [
        "close_mean",
        "close_std",
        "price_change_mean",
        "price_change_std",
        "sma_50",
        "ema_50",
        "macd",
        "macd_signal",
        "rsi",
        "stoch_k",
        "stoch_d",
        "williams_r",
        "atr",
        "boll_upper",
        "boll_middle",
        "boll_lower",
        "obv",
        "cmf",
        "zscore",
        "hilbert_transform",
        "adx",
        "mfi",
        "vwap",
        "volume_mean",
        "volume_std",
        "volume_pct_change",
    ]


def add_feature_to_df(df, feature_name):
    """
    Adds a column with the specified feature to the DataFrame.

    :param df: DataFrame containing 'open', 'high', 'low', 'close', and 'volume' prices.
    :param feature_name: The name of the feature to add.
    :return: DataFrame with the new feature column.
    """
    if feature_name == "close_mean":
        df[feature_name] = df["close"].rolling(window=20).mean()
    elif feature_name == "close_std":
        df[feature_name] = df["close"].rolling(window=20).std()
    elif feature_name == "price_change_mean":
        df[feature_name] = df["close"].pct_change().rolling(window=20).mean() * 100
    elif feature_name == "price_change_std":
        df[feature_name] = df["close"].pct_change().rolling(window=20).std() * 100
    elif feature_name == "sma_50":
        df[feature_name] = talib.SMA(df["close"], timeperiod=50)
    elif feature_name == "ema_50":
        df[feature_name] = talib.EMA(df["close"], timeperiod=50)
    elif feature_name == "macd":
        df[feature_name], _, _ = talib.MACD(df["close"], fastperiod=12, slowperiod=26, signalperiod=9)
    elif feature_name == "macd_signal":
        _, df[feature_name], _ = talib.MACD(df["close"], fastperiod=12, slowperiod=26, signalperiod=9)
    elif feature_name == "rsi":
        df[feature_name] = talib.RSI(df["close"], timeperiod=14)
    elif feature_name == "stoch_k":
        df[feature_name], _ = talib.STOCH(df["high"], df["low"], df["close"])
    elif feature_name == "stoch_d":
        _, df[feature_name] = talib.STOCH(df["high"], df["low"], df["close"])
    elif feature_name == "williams_r":
        df[feature_name] = talib.WILLR(df["high"], df["low"], df["close"], timeperiod=14)
    elif feature_name == "atr":
        df[feature_name] = talib.ATR(df["high"], df["low"], df["close"], timeperiod=14)
    elif feature_name == "boll_upper":
        df[feature_name], _, _ = talib.BBANDS(df["close"], timeperiod=20)
    elif feature_name == "boll_middle":
        _, df[feature_name], _ = talib.BBANDS(df["close"], timeperiod=20)
    elif feature_name == "boll_lower":
        _, _, df[feature_name] = talib.BBANDS(df["close"], timeperiod=20)
    elif feature_name == "obv":
        df[feature_name] = talib.OBV(df["close"], df["volume"])
    elif feature_name == "cmf":
        df[feature_name] = talib.ADOSC(df["high"], df["low"], df["close"], df["volume"], fastperiod=3, slowperiod=10)
    elif feature_name == "zscore":
        df[feature_name] = zscore(df["close"])
    elif feature_name == "hilbert_transform":
        df[feature_name] = np.abs(hilbert(df["close"]))
    elif feature_name == "adx":
        df[feature_name] = talib.ADX(df["high"], df["low"], df["close"], timeperiod=14)
    elif feature_name == "mfi":
        df[feature_name] = talib.MFI(df["high"], df["low"], df["close"], df["volume"], timeperiod=14)
    elif feature_name == "vwap":
        typical_price = (df["high"] + df["low"] + df["close"]) / 3
        df[feature_name] = (typical_price * df["volume"]).cumsum() / df["volume"].cumsum()
    elif feature_name == "volume_mean":
        df[feature_name] = df["volume"].rolling(window=20).mean()
    elif feature_name == "volume_std":
        df[feature_name] = df["volume"].rolling(window=20).std()
    elif feature_name == "volume_pct_change":
        df[feature_name] = df["volume"].pct_change().rolling(window=20).mean() * 100
    else:
        raise ValueError(f"Feature '{feature_name}' is not recognized.")

    return df

def compute_features(df, key_columns=None, normalize=False, return_df=False):
    if len(df) == 0:
        raise ValueError(f"Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES/FEATURES/compute_features/error:Empty DataFrame provided. len = {len(df)}")

    df = df.copy()
    df['volume'] += 1e-9  # Avoid division by zero
    features = {}

    # Price-Based Features
    features.update({
        "close_mean": df["close"].mean(),
        "close_std": df["close"].std(),
        "price_change_mean": df["close"].pct_change().mean() * 100,
        "price_change_std": df["close"].pct_change().std() * 100,
    })

    # Trend Indicators
    features.update({
        "sma_50": talib.SMA(df["close"], timeperiod=50).iloc[-1],
        "ema_50": talib.EMA(df["close"], timeperiod=50).iloc[-1],
    })

    # MACD
    macd, macdsignal, _ = talib.MACD(df["close"], fastperiod=12, slowperiod=26, signalperiod=9)
    features.update({
        "macd": macd.iloc[-1],
        "macd_signal": macdsignal.iloc[-1],
    })

    # Momentum Indicators
    slowk, slowd = talib.STOCH(df["high"], df["low"], df["close"])
    features.update({
        "rsi": talib.RSI(df["close"], timeperiod=14).iloc[-1],
        "stoch_k": slowk.iloc[-1],
        "stoch_d": slowd.iloc[-1],
        "williams_r": talib.WILLR(df["high"], df["low"], df["close"], timeperiod=14).iloc[-1],
    })

    # Volatility Indicators
    upper, middle, lower = talib.BBANDS(df["close"], timeperiod=20)
    features.update({
        "atr": talib.ATR(df["high"], df["low"], df["close"], timeperiod=14).iloc[-1],
        "boll_upper": upper.iloc[-1],
        "boll_middle": middle.iloc[-1],
        "boll_lower": lower.iloc[-1],
    })

    # Volume Indicators
    features.update({
        "obv": talib.OBV(df["close"], df["volume"]).iloc[-1],
        "cmf": talib.ADOSC(df["high"], df["low"], df["close"], df["volume"], fastperiod=3, slowperiod=10).iloc[-1],
    })

    # Mean Reversion Indicators
    zscox = zscore(df['close'])
    try:
        features['zscore'] = zscox[len(zscox)-1]
    except:
        zscor = zscox.tolist()
        features['zscore'] = zscor[-1]

    # Cyclic Indicators
    features["hilbert_transform"] = np.abs(hilbert(df["close"]))[-1]

    # Rare Indicators
    features.update({
        "adx": talib.ADX(df["high"], df["low"], df["close"], timeperiod=14).iloc[-1],
        "mfi": talib.MFI(df["high"], df["low"], df["close"], df["volume"], timeperiod=14).iloc[-1],
    })

    # VWAP Calculation
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (typical_price * df["volume"]).cumsum() / df["volume"].cumsum()
    features["vwap"] = vwap.iloc[-1]

    features["volume_pct_change"] = df["volume"].pct_change().mean() * 100
    features["volume_std"] = df["volume"].std()
    features["volume_mean"] = df["volume"].mean()

    # Handle NaN and Inf values
    features = {key: (9999 if np.isinf(val) and val > 0 else
                      -9999 if np.isinf(val) and val < 0 else
                      0 if pd.isna(val) else val)
                for key, val in features.items()}



    # Normalize features if requested
    if normalize:
        close_mean = df['close'].mean()
        price_features = ['sma_50', 'ema_50', 'boll_upper', 'boll_middle', 'boll_lower', 'vwap', 'volume_mean', 'volume_std']
        for key in price_features:
            if key in features:
                if key == ' volume_mean' or key == 'volume_std':
                    features[key] = (features[key] - features['volume_mean']) / features['volume_mean'] * 100
                else:
                    features[key] = (features[key] - close_mean) / close_mean * 100
        features['close_std'] = (features['close_std'] / close_mean) * 100


    # Select only requested features
    if key_columns is None: key_columns = get_available_features()
    if key_columns is not None:
        features = {key: features[key] for key in key_columns if key in features}
        if return_df:
            features_df = pd.DataFrame([features])
            return features_df

    return features


def advanced_features_calculation(this_start, this_end, df, columns, sub_analysis_interval, normalize_features=False, return_df=False):
    sub_analysis_n, sub_analysis_mode = sub_analysis_interval
    sub_ranges = uiui.split_ranges(this_start, this_end, sub_analysis_n, sub_analysis_mode)
    temp_df = pd.DataFrame(columns=columns)
    for sub_range_start, sub_range_end in sub_ranges:
        sub_df = df[(df['timestamp'] >= sub_range_start) & (df['timestamp'] <= sub_range_end)]
        features = compute_features(sub_df, key_columns=columns, normalize=normalize_features,return_df=True)
        temp_df = uiui.append(temp_df, features)
    features_row = uiui.flatten(temp_df)
    if return_df:
        return temp_df
    return features_row.to_dict()

def find_largest_valid_combination(df, max_correlation=0.5):
    """
    Finds the largest combination of features where no pairwise correlation exceeds the specified threshold.

    Args:
        df (pd.DataFrame): DataFrame containing the features.
        max_correlation (float): Maximum allowed correlation between features.

    Returns:
        list: The largest valid combination of features.
    """

    df = df.drop(columns=['timestamp', 'close', 'high', 'low', 'open', 'volume', 'coin'], errors='ignore')

    # Calculate the absolute correlation matrix
    correlation_matrix = df.corr().abs()

    # Get all feature names
    features = df.columns.tolist()

    # Start with the largest combination and reduce size iteratively
    for size in range(len(features), 1, -1):  # Start from all features down to size 2
        for combination in combinations(features, size):
            # Check if the combination satisfies the correlation criterion
            is_valid = True
            for i, feature1 in enumerate(combination):
                for feature2 in combination[i + 1:]:
                    if correlation_matrix.loc[feature1, feature2] > max_correlation:
                        is_valid = False
                        break
                if not is_valid:
                    break
            if is_valid:
                return list(combination)  # Return the first valid combination

    return []  # Return an empty list if no valid combination is found

# Example usage
if __name__ == "__main__":
    # Example DataFrame with features
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    df = mdfc.get_ohlcv_data('ADA/USDT', '2023-01-01 00:00:00', '2025-03-01 00:00:00')

    # Get the list of all available features
    features_to_apply = get_available_features()

    # Apply each feature to the DataFrame
    for feature in features_to_apply:
        try:
            df = add_feature_to_df(df, feature)
            print(f"Feature '{feature}' added successfully.")
        except Exception as e:
            print(f"Error adding feature '{feature}': {e}")

    # Get the combination of features with low correlation
    result = find_largest_valid_combination(df, max_correlation=0.75)
    print("Features with low correlation:", result)