import itertools
import warnings
import time
import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from scipy.stats import zscore
from tqdm import tqdm
from scipy.signal import hilbert
from scipy.spatial import distance
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.random import G_R_E_M_editor as Grem
ANH = ANH_backTest(fees=0)
# Suppress specific RuntimeWarning
warnings.filterwarnings("ignore", message="invalid value encountered in subtract")
# Configure pandas to display all columns
pd.set_option('display.max_columns', None)


def NOOH_CENTRIC_TRAIN_RANGE(df, start='Not Provided', end='Not provided', do_parallel=False):
    fees = 0
    look_backs = [30, 45, 60 ,90, 60 * 2, 60 * 3, 60 * 4, 60 * 5, 60 * 6, 60 * 7, 60 * 8, 60 * 9, 60 * 10, 60 * 11, 60 * 12]
    central_Areas = [80, 75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 10 ,5]
    how_many_targets = 3
    takeouts = [[50, 50, 0], [50, 40, 10], [50, 30, 20], [40, 30, 30], [40, 40, 20], [40, 30, 30], [30, 30, 40],
                 [30, 40, 30], [30, 30, 40], [20, 20, 60], [20, 30, 50], [20, 40, 40], [50, 25, 25]]

    results = []

    with tqdm(total=len(look_backs) * len(central_Areas) * len(takeouts),
              desc=f"Processing (sequential) Train for time interval {start}-->{end}") as pbar:
        for look_back in look_backs:
            for central_Area in central_Areas:
                for takeout in takeouts:
                    profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=df.copy(),
                                                                                            how_many_targets=how_many_targets,
                                                                                            takeouts=takeout,
                                                                                            leverage=1,
                                                                                            print_statements=False,
                                                                                            look_back=look_back,
                                                                                            central_area=central_Area)
                    net = profits - cases_counter * fees
                    results.append({
                        'look_back': look_back,
                        'central_area': central_Area,
                        'takeouts': takeout,
                        'gross': profits,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': net / cases_counter if cases_counter != 0 else 0,
                        'avg_trade_duration': 'not logged yet',
                        'statistics': statistics,
                    })
                    pbar.update(1)
    results = pd.DataFrame(results)
    return results
def compute_features(df, key_columns=None):
    """
    Compute selected and normalized features for a given DataFrame.

    Parameters:
    df (pd.DataFrame): OHLCV DataFrame with columns ['timestamp', 'open', 'high', 'low', 'close', 'volume']
    key_columns (list): List of feature names to include in the output.

    Returns:
    dict: Dictionary of selected features.
    """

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
        features['zscore'] =zscox[len(zscox)-1]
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

    # Handle NaN and Inf values
    features = {key: (9999 if np.isinf(val) and val > 0 else
                      -9999 if np.isinf(val) and val < 0 else
                      0 if pd.isna(val) else val)
                for key, val in features.items()}

    # Select only requested features
    if key_columns is not None:
        features = {key: features[key] for key in key_columns if key in features}

    return features
def split_ranges(start_date, end_date, n, mode):
    return uiui.generate_time_interval_ranges(start=start_date, end=end_date, number=n, mode=mode)


def main(start_date, end_date, n, mode, coin, test_start_date, test_end_date):
    # Initialize large_df to store results
    large_df = pd.DataFrame(columns=['how_many_features_used', 'threshold', 'score_weights', 'net',
                                     'trades_counter', 'avg_profit_per_trade', 'which_features_used',
                                     'redundant_features_correl'])

    # Load test data
    test_ohlcv_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    # Model setup
    # file_path = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/test_grem.grem"
    file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/APT_GOOD.grem'

    model = Grem.GremEditor()
    model.open(file_path=file_path)

    # List of all possible features
    all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std',
                            'sma_50', 'ema_50', 'macd', 'macd_signal', 'rsi', 'stoch_k', 'stoch_d',
                            'williams_r', 'atr', 'boll_upper', 'boll_middle', 'boll_lower', 'obv',
                            'cmf', 'zscore', 'hilbert_transform', 'adx', 'mfi', 'vwap']
    all_possible_columns = ['close_mean', 'close_std', 'price_change_mean', 'price_change_std','sma_50', 'macd', 'rsi', 'atr', 'mfi', 'vwap', 'williams_r', 'adx']


    # Parameter and reward columns (not features, but part of the model's output)
    parameter_columns = ['look_back', 'central_area', 'takeouts']
    reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']

    # Testing thresholds and score weight combinations
    best_row = []
    best_net = 0
    thresholds = [2.5,5,10]
    avg_pnl_and_net_weights = [[0.5, 0.5], [0.4, 0.6], [0.3, 0.7], [0.6, 0.4], [0.7, 0.3]]

    # Total iterations for progress bar
    total_iterations = sum(
        len(list(itertools.combinations(all_possible_columns, size))) * len(thresholds) * len(avg_pnl_and_net_weights)
        for size in range(4, 6)#, len(all_possible_columns) + 1)
    )
    pbar = tqdm(total=total_iterations, desc="Running Back-tests")

    egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
    egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    def reverse_timestamp_conversion(df):
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    egirl_plays_valorant_df = reverse_timestamp_conversion(egirl_plays_valorant_df)
    print(egirl_plays_valorant_df.head(2))
    # Iterate over all possible feature combinations (from 1 feature up to all features)
    for feature_combo_size in range(4, 6):#len(all_possible_columns) + 1):
        for key_columns in itertools.combinations(all_possible_columns, feature_combo_size):
            key_columns = list(key_columns)  # Convert tuple to list
            temp_df = pd.DataFrame(columns=key_columns)
            ranges = split_ranges(start_date, end_date, n, mode)

            skip_firsts = True
            # Training: Generate features from historical data
            for range_start, range_end in ranges:
                if skip_firsts:
                    skip_firsts = False
                    continue
                # ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
                # df = egirl_plays_valorant_df[(egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
                # df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                df = egirl_plays_valorant_df[
                    (egirl_plays_valorant_df['timestamp'] >= range_start) & (
                                egirl_plays_valorant_df['timestamp'] <= range_end)]
                # print(f"got df of length {len(df)}")
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
                # Compute selected features only
                features = compute_features(df, key_columns)
                features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}
                temp_df.loc[len(temp_df)] = features

            # Update the model with new feature set
            model.update_features_df(temp_df, file_path=file_path)
            model.save(file_path=file_path)
            model.open(file_path=file_path)

            # Compute feature correlation matrix
            corr = model.features_df.corr()
            redundant_features = [col for col in corr.columns if any(corr[col] > 0.9)]  # Highly correlated features

            # Iterate over all thresholds and weight combinations
            for threshold in thresholds:
                for weights in avg_pnl_and_net_weights:
                    current_index = 60 * 12  # Start after 12 hours of data
                    profits_list = []
                    similarity_list = []
                    cases_counter = 0

                    while current_index < len(test_df) - 1:
                        # Compute current features using the last 30 candles before reopening
                        if current_index >= 180:
                            current_features = compute_features(test_df.iloc[current_index - 180:current_index],
                                                                key_columns)
                        else:
                            current_features = compute_features(test_df.iloc[:current_index], key_columns)

                        current_features = {key: (0 if pd.isna(val) else val) for key, val in current_features.items()}

                        start_time = time.time()
                        best_row, familiarity = model.make_prediction(current_features=current_features,
                                                                      method="kdtree", weights=weights)

                        if best_row['net'] < threshold:
                            current_index += 1
                            continue  # Skip if the net profit is below threshold

                        # Extract trade parameters
                        params = best_row.to_dict()
                        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params[
                            'takeouts']
                        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else \
                            params['look_back']
                        central_area = int(params['central_area']) if isinstance(params['central_area'],
                                                                                 (str, pd.Series)) else params[
                            'central_area']

                        # Execute trade simulation
                        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
                            df=test_df,
                            current_i=current_index,
                            how_many_targets=3,
                            takeouts=takeouts,
                            look_back=look_back,
                            central_area=central_area,
                        )

                        cases_counter += 1
                        profits_list.append(net)
                        similarity_list.append(familiarity)

                        if net == 0:
                            break  # Stop if no profit

                        current_index = end_index

                    # Store results in large_df **after while loop ends**
                    avg_profit_per_trade = np.mean(profits_list) if profits_list else 0
                    new_row = {
                        'how_many_features_used': len(key_columns),
                        'threshold': threshold,
                        'score_weights': weights,
                        'net': sum(profits_list),
                        'trades_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'which_features_used': key_columns,
                        'redundant_features_correl': redundant_features
                    }
                    if new_row['net'] > best_net:
                        best_net = new_row['net']
                        best_row = new_row
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")

                    large_df.loc[len(large_df)] = new_row

                    # Save results incrementally
                    large_df.to_csv(
                        "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/NOOH_CENTRIC_TRAIN_RANGE1.csv",
                        index=False)

                    # Update progress bar
                    pbar.update(1)

    pbar.close()
    print("Backtest Completed. Results saved.")


# if __name__ == "__main__":
#     train_start_date = '2024-01-01T00:00:00Z'
#     train_end_date = '2024-10-31T00:00:00Z'
#     test_start_date = '2024-11-01T00:00:00Z'
#     test_end_date = '2025-01-21T00:00:00Z'
#     n = 1
#     mode = 'day'
#     coin = 'APT/USDT'
#     main(train_start_date, train_end_date, n, mode, coin, test_start_date, test_end_date)
