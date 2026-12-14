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
              desc=f"Processing (sequential) Train for time interval {start}-->{end} [df length of {len(df)}]") as pbar:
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
    # print(f"got df of length {len(df)}")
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

def main(start_date, end_date, n, mode, coin):
    # file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/first_attempt_APT_20240101_20241031_day_2.grem'
    # file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/test.grem'
    # file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/second_attempt_APT_20240101_20241031_day_2.grem.grem'
    # file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/third_attempt_APT_20240101_20241031_day_2.grem'
    file_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/OurGOOD_CUSTOM_STUFF/NOOH_CENTRAL/APT_GOOD.grem'

    model = Grem.GremEditor()
    key_columns = ['close_mean', 'sma_50', 'rsi', 'adx']
    parameter_columns = ['look_back', 'central_area', 'takeouts']
    reward_columns = ['gross', 'net', 'avg_profit_per_trade', 'cases_counter', 'avg_trade_duration', 'statistics']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    model.set_description("ITS DESIGNED FOR APT/USDT PAIR, TRAINED AT RANGE 2024-01-01 TO 2024-10-31, TIME_INTERVAL->  (N x MODE) = 1 x day")
    model.save(file_path=file_path)
    model.open(file_path=file_path)

    egirl_plays_valorant_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
    egirl_plays_valorant_df = pd.DataFrame(egirl_plays_valorant_data,
                                           columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    def reverse_timestamp_conversion(df):
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df

    egirl_plays_valorant_df = reverse_timestamp_conversion(egirl_plays_valorant_df)
    # print(f"got df of length {len(egirl_plays_valorant_df)}")
    print(egirl_plays_valorant_df.head(2))
    ranges = split_ranges(start_date, end_date, n, mode)
    skip_firsts =True
    for range_start, range_end in ranges:
        if skip_firsts:
            skip_firsts = False
            continue
        # ohlcv_data = mdfc.get_ohlcv_data(coin, range_start, range_end)
        # df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        # print(f"split range: {range_start}-->{range_end}")
        df = egirl_plays_valorant_df[
            (egirl_plays_valorant_df['timestamp'] >= range_start) & (egirl_plays_valorant_df['timestamp'] <= range_end)]
        # print(f"got df of length {len(df)}")
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['timestamp'] = df['timestamp'].astype('int64') // 10 ** 6
        features = compute_features(df, key_columns=key_columns)
        features = {key: (0 if pd.isna(val) else val) for key, val in features.items()}  # Further cleaning if necessary
        idx = model.add_features_row(features)
        # Train the model on the current interval
        trained_df = NOOH_CENTRIC_TRAIN_RANGE(df, start=range_start, end=range_end)
        # Calculate features for each row of the trained DataFrame and append to large_df
        for _, row in trained_df.iterrows():
            model.add_params_row(row=row, feature_index=idx)


    model.save(file_path=file_path)
    # exit("premature exit to add manually the other parameters df!")
    model.open(file_path=file_path)
    print(model.get_key_columns())

    print(model.features_df.head(2))
    print(model.params_df.head(2))
    # model.analyze_space_coverage()
    print(f"\n\n\n")

    corr = model.features_df.corr()
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f")
    plt.title("Feature Correlation Matrix")
    plt.show()


    # model.analyze_space_coverage()
    # model.get_insights()

    # Request data from 2025-01-01 to 2025-01-26
    test_start_date = '2024-11-01T00:00:00Z'
    test_end_date = '2025-01-21T00:00:00Z'
    test_ohlcv_data = mdfc.get_ohlcv_data(coin, test_start_date, test_end_date)
    test_df = pd.DataFrame(test_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    # Initialize variables for the while loop
    current_index = 60*12
    print(f"{len(test_df)}")
    profits_list = []
    similarity_list = []
    while current_index < len(test_df) - 1:
        # Compute current features using the last 30 candles before reopening
        if current_index >= 180:
            current_features = compute_features(test_df.iloc[current_index - 180:current_index])
        else:
            current_features = compute_features(test_df.iloc[:current_index])

        current_features = {key: (0 if pd.isna(val) else val) for key, val in current_features.items()}  # Further cleaning if necessary

        # Get the model's prediction for the current features
        start_time = time.time()
        best_row, familiarity = model.make_prediction(current_features=current_features, method="kdtree")
        params = best_row.to_dict()

        # Calculate percentage likeness

        print('\n')
        print(f"took {time.time() -start_time} seconds for model to respond")
        # print(best_row)
        if best_row['net'] <5:
            print(f"Matched with bad terms, skipping iteration. Net: {best_row['net']}")
            current_index += 1
            continue

        # Extract parameters
        takeouts = eval(params['takeouts']) if isinstance(params['takeouts'], str) else params['takeouts']
        look_back = int(params['look_back']) if isinstance(params['look_back'], (str, pd.Series)) else params[
            'look_back']
        central_area = int(params['central_area']) if isinstance(params['central_area'], (str, pd.Series)) else params[
            'central_area']

        print(f"Model determined takeouts: {takeouts}, look_back: {look_back}, central_area: {central_area}, with features similarity: {familiarity}")
        # Call the function with the current index
        similarity_list.append(familiarity)
        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
            df=test_df,
            current_i=current_index,
            how_many_targets=3,
            takeouts=takeouts,
            look_back=look_back,
            central_area=central_area,
        )

        # Print session start and end indices along with net profit
        print(f"Session {current_index} -> {end_index}, Net: {net}")

        # Add net profit to the list
        profits_list.append(net)

        # Check if the simulation should end
        if net == 0:
            break

        # Update the current index
        current_index = end_index

    # Calculate cumulative PnL
    cumulative_pnl = [sum(profits_list[:i + 1]) for i in range(len(profits_list))]
    print(f"total predicted profit : {cumulative_pnl[-1]}")

    # # Plot cumulative PnL
    # plt.figure(figsize=(10, 6))
    # plt.plot(cumulative_pnl, label='Cumulative PnL')
    # plt.xlabel('Trade Number')
    # plt.ylabel('Cumulative PnL')
    # plt.title('Cumulative PnL Over Time')
    # plt.legend()
    # plt.grid(True)
    # plt.show()

    # print(profits_list)
    # print(similarity_list)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

    # Plot profits per trade on the upper subplot
    ax1.plot(profits_list, marker='o', linestyle='-', color='b')
    ax1.set_title('Profits per Trade')
    ax1.set_ylabel('Profit')
    ax1.grid(True)

    # Plot familiarity of that trade on the lower subplot
    ax2.plot(similarity_list, marker='o', linestyle='-', color='r')
    ax2.set_title('Familiarity of Trade')
    ax2.set_xlabel('Trade Number')
    ax2.set_ylabel('Familiarity')
    ax2.grid(True)

    # Adjust layout to prevent overlap
    plt.tight_layout()

    # Show the plot
    plt.show()

    # Filter trades where profit was above 0
    positive_profits = [profit for profit in profits_list if profit > 0]
    positive_familiarities = [similarity_list[i] for i in range(len(profits_list)) if profits_list[i] > 0]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

    # Plot profits per trade on the upper subplot
    ax1.plot(positive_profits, marker='o', linestyle='-', color='b')
    ax1.set_title('Profits of profitable Trades')
    ax1.set_ylabel('Profit')
    ax1.grid(True)

    # Plot familiarity of that trade on the lower subplot
    ax2.plot(positive_familiarities, marker='o', linestyle='-', color='r')
    ax2.set_title('Familiarity of Profitable Trades')
    ax2.set_xlabel('Trade Number')
    ax2.set_ylabel('Familiarity')
    ax2.grid(True)

    # Adjust layout to prevent overlap
    plt.tight_layout()

    # Show the plot
    plt.show()

if __name__ == "__main__":
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    n = 1
    mode = 'day'
    coin = 'APT/USDT'
    main(start_date, end_date, n, mode, coin)