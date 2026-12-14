import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset
import torch.nn.functional as F
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
import tensorflow
import torch
import torch.nn as nn
import torch.optim as optim

import torch.nn as nn
import torch.nn.functional as F
import tqdm
special_cooment = "TRANSFROMER GPT, MSE LOSS FUNCTION, YSCALER, 10K train, 1.44K TEST, harder"

show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

CLEAN_DATA=True

def calculate_pct_change_and_anomalies(df):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """
    horizons = [12, 18, 24, 36, 48, 60, 72,84,96, 108, 120, 144]
    anomaly_thresholds = {}

    for h in horizons:
        # df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100
        df[f'pct_change_{h}'] = (df['close'] - df['close'].shift(h)) / df['close'].shift(h) * 100

        # Exclude NaN values from tail shift
        pct_changes = df[f'pct_change_{h}'].dropna()

        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [7.5, 92.5])
        anomaly_thresholds[h] = (lower_threshold, upper_threshold)

        print(f"For horizon {h} hours, normal pct_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")
        df.drop(columns=[f'pct_change_{h}'], inplace=True)
    return anomaly_thresholds


features_to_use = ['close_mean', 'price_change_std', 'macd_signal', 'stoch_k', 'cmf', 'adx', 'mfi', 'volume_pct_change']   #['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']


def add_features(df, colums=features_to_use):
    """
    Adds selected features to the DataFrame.
    """
    df['volume'] += 1e-9  # Avoid division by zero
    if 'close_mean' in features_to_use:
        df['close_mean'] = df['close'].rolling(window=20).mean()

    if 'price_change_std' in features_to_use:
        df['price_change_std'] = df['close'].pct_change().rolling(window=20).std() * 100

    if 'volume_pct_change' in features_to_use:
        df['volume_pct_change'] = df['volume'].pct_change().rolling(window=20).mean() * 100
    macd, macd_signal, macd_hist = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    if 'macd' in features_to_use: df['macd'] = macd
    if 'macd_signal' in features_to_use: df['macd_signal'] = macd_signal
    if 'macd_hist' in features_to_use: df['macd_hist'] = macd_hist
    stoch_k, stock_d = talib.STOCH(df["high"], df["low"], df["close"])
    if 'stoch_k' in features_to_use: df['stoch_k'] = stoch_k
    if 'stoch_d' in features_to_use: df['stoch_d'] = stock_d
    bol_up, bol_mid, bol_low = talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2)
    if 'bol_upper' in features_to_use: df['bol_upper'] = bol_up
    if 'bol_middle' in features_to_use: df['bol_middle'] = bol_mid
    if 'bol_lower' in features_to_use: df['bol_lower'] = bol_low
    if 'bol_b_percent' in features_to_use: df['bol_b_percent'] = (df['close'] - bol_low) / (bol_up - bol_low)
    # Bollinger Band Width (Width = Upper Band - Lower Band)
    if 'bol_width' in features_to_use: df['bol_width'] = bol_up - bol_low
    if 'cmf' in features_to_use: df['cmf'] = talib.ADOSC(df["high"], df["low"], df["close"], df["volume"], fastperiod=3, slowperiod=10).iloc[-1]
    if 'obv' in features_to_use: df['obv'] = talib.OBV(df['close'], df['volume'])
    if 'rsi' in features_to_use: df['rsi'] = talib.RSI(df['close'], timeperiod=14)
    if 'atr' in features_to_use: df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    if 'vwap' in features_to_use: df['vwap'] = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
    if 'adx' in features_to_use: df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
    if 'mfi' in features_to_use: df['mfi'] = talib.MFI(df['high'], df['low'], df['close'], df['volume'], timeperiod=14)
    return df

class CNN2DModel(nn.Module):
    def __init__(self, input_shape, n_classes=3):
        super(CNN2DModel, self).__init__()
        c, h, w = input_shape

        self.conv1 = nn.Conv2d(c, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        self.dropout = nn.Dropout(0.3)

        # Compute size after conv/pool to flatten
        self.flat_size = (h // 2) * (w // 2) * 64

        self.fc1 = nn.Linear(self.flat_size, 128)
        self.fc2 = nn.Linear(128, n_classes)

    def forward(self, x):
        x = self.pool(F.relu(self.conv1(x)))  # -> (32, H/2, W/2)
        x = F.relu(self.conv2(x))             # -> (64, H/2, W/2)
        x = self.dropout(x)
        x = x.view(-1, self.flat_size)
        x = F.relu(self.fc1(x))
        return self.fc2(x)  # raw logits


import numpy as np


def merge_highly_correlated_samples(X_samples, y_samples, corr_threshold=0.75):
    """
    Merge X_samples with high correlation in flattened space.

    Args:
        X_samples: np.ndarray of shape (n_samples, window_size, num_features)
        y_samples: np.ndarray of shape (n_samples,) - categorical or continuous
        corr_threshold: float, threshold above which samples are considered too similar

    Returns:
        new_X: np.ndarray of shape (reduced_n_samples, window_size, num_features)
        new_y: np.ndarray of shape (reduced_n_samples,)
    """
    X = X_samples.copy()
    y = y_samples.copy()

    merged_indices = set()
    new_X = []
    new_y = []
    total_original = len(X)

    for i in range(len(X)):
        if i in merged_indices:
            continue

        current = X[i].flatten()
        merge_group = [i]

        for j in range(i + 1, len(X)):
            if j in merged_indices:
                continue

            comparison = X[j].flatten()
            corr = np.corrcoef(current, comparison)[0, 1]

            if corr > corr_threshold:
                merge_group.append(j)
                merged_indices.add(j)

        # Merge all in the group
        if len(merge_group) > 1:
            merged_x = np.mean([X[k] for k in merge_group], axis=0)
            merged_y = int(round(np.mean([y[k] for k in merge_group])))
        else:
            merged_x = X[i]
            merged_y = y[i]

        new_X.append(merged_x)
        new_y.append(merged_y)

    new_X = np.array(new_X)
    new_y = np.array(new_y)

    print(f"Merged from {total_original} → {len(new_X)} samples (reduced by {total_original - len(new_X)})")

    return new_X, new_y

from sklearn.utils import shuffle



# def train_transformer_model(df, window_size, accepted_range, batch_size=32, epochs=10, lr=0.001):
def train_cnn_model(train_dfs, window_size, accepted_range, batch_size=128, epochs=25, lr=0.0001):
    # Initialize scalers
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    #print th elenghts of all the incoming dfs
    min_len = min([len(df) for df in train_dfs])
    for df in train_dfs:
        print(f"Length of {df['coin'].iloc[0]}: {len(df)}")
    X_samples = []
    y_samples = []
    seen_list = []
    accepted = 0
    denied = 0
    sample_df = train_dfs[0]
    for i in range(window_size + 1, min_len - 11, int(window_size/2)):
        for df in train_dfs:
            window_df = df.iloc[i - window_size - 1:i]
            first_row = window_df.iloc[0]
            first_price = first_row['close']

            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

            if CLEAN_DATA and any(
                    x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()
            ):
                denied += 1
                continue
            else:
                accepted += 1

            window_df = window_df.drop(window_df.index[0])
            x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close', 'pct_change'])
            X_samples.append(x_sample_df.values)

            if window_size == 12:
                y_value = (df['close'].iloc[i] - first_price) / first_price * 100
            elif window_size == 18:
                y_value = (df['close'].iloc[i + 1] - first_price) / first_price * 100
            elif window_size == 24:
                y_value = (df['close'].iloc[i + 2] - first_price) / first_price * 100
            elif window_size == 36:
                y_value = (df['close'].iloc[i + 3] - first_price) / first_price * 100
            elif window_size == 48:
                y_value = (df['close'].iloc[i + 4] - first_price) / first_price * 100
            elif window_size == 60:
                y_value = (df['close'].iloc[i + 5] - first_price) / first_price * 100
            elif window_size == 72:
                y_value = (df['close'].iloc[i + 6] - first_price) / first_price * 100
            elif window_size == 84:
                y_value = (df['close'].iloc[i + 7] - first_price) / first_price * 100
            elif window_size == 96:
                y_value = (df['close'].iloc[i + 8] - first_price) / first_price * 100
            elif window_size == 108:
                y_value = (df['close'].iloc[i + 9] - first_price) / first_price * 100
            elif window_size == 120:
                y_value = (df['close'].iloc[i + 10] - first_price) / first_price * 100
            elif window_size == 144:
                y_value = (df['close'].iloc[i + 11] - first_price) / first_price * 100

            if y_value > 2:
                label = 0  # BUY 0.7 initially
            elif y_value < -2:
                label = 1  # SELL
            else:
                label = 2  # HOLD
            y_samples.append(label)
    # X_samples, y_samples = merge_highly_correlated_samples(X_samples, y_samples, corr_threshold=0.9)

    X_data = np.array(X_samples)  # (N, window, features)
    y_data = np.array(y_samples)
    X_data, y_data = shuffle(X_data, y_data, random_state=42)
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)


    # Convert to CNN shape: (N, 1, H, W)
    X_tensor = torch.tensor(X_data, dtype=torch.float32).unsqueeze(1)  # (N, 1, H, W)
    y_tensor = torch.tensor(y_data, dtype=torch.long)

    dataset = TensorDataset(X_tensor, y_tensor)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    input_shape = (1, X_data.shape[1], X_data.shape[2])
    model = CNN2DModel(input_shape=input_shape)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()
    for epoch in range(epochs):
        for batch_x, batch_y in dataloader:
            optimizer.zero_grad()
            output = model(batch_x)
            loss = criterion(output, batch_y)
            loss.backward()
            optimizer.step()

    return model, x_scaler


def predict(this_df, model, feature_scaler, window_size, debug_statements=False):


    # Drop unnecessary columns
    this_df = this_df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp', 'pct_change'], errors='ignore')
    features_np = this_df.values[-window_size:]

    # Scale features before passing them to the model
    features_np = feature_scaler.transform(features_np)
    input_tensor = torch.tensor(features_np, dtype=torch.float32).unsqueeze(0).unsqueeze(0)  # (1, 1, H, W)

    with torch.no_grad():
        logits = model(input_tensor)
        probs = F.softmax(logits, dim=1).squeeze().numpy()
        prediction = np.argmax(probs)

    label_map = {0: 'BUY', 1: 'SELL', 2: 'HOLD'}
    result = {
        'predicted_class': label_map[prediction],
        'confidence': {
            'BUY': float(probs[0]),
            'SELL': float(probs[1]),
            'HOLD': float(probs[2]),
        }
    }

    return result



def test_instance(df_after_train, models, x_scalers, train_range='rather not say', train_hours='unknown'):
    results = []
    window_sizes = [12, 18, 24, 36, 48, 60, 72,84,96, 108, 120, 144]
    prediction_horizons = [1, 2, 3, 4, 5]

    # Use the first 48 hours as blank
    fuel_df = df_after_train.iloc[:145]
    actual_df = df_after_train.iloc[145:]

    while len(actual_df) >= 12:
        open_price = fuel_df['close'].iloc[-1]
        class_predictions = []
        probs_predictions = []

        actual_prices = []
        actual_pnls = []

        for (window_size, model) in models.items():
            this_xscaler = x_scalers[window_size]

            df_for_predict = fuel_df.iloc[-window_size - 1:]


            first_row = df_for_predict.iloc[0]

            # Normalize all features with the value of the first row
            for column in df_for_predict.columns:
                if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                    df_for_predict[column] = (df_for_predict[column] - first_row[column]) / first_row[column] * 100



            first_price = df_for_predict['close'].iloc[0]
            df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
            df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

            # Predict
            # result = {
            #     'predicted_class': label_map[prediction],
            #     'confidence': {
            #         'BUY': float(probs[0]),
            #         'SELL': float(probs[1]),
            #         'HOLD': float(probs[2]),
            #     }
            # }
            prediction_response = predict(df_for_predict, model, this_xscaler, window_size,
                                                             debug_statements=True)
            prediction_class = prediction_response['predicted_class']

            prediction_confidence = prediction_response['confidence']
            class_predictions.append(prediction_class)
            probs_predictions.append(prediction_confidence)
            # Decode predictions into prices


            # Get actual prices and PnLs
            if window_size == 12:
                actual_price = actual_df['close'].iloc[0]
            elif window_size == 18:
                actual_price = actual_df['close'].iloc[1]
            elif window_size == 24:
                actual_price = actual_df['close'].iloc[2]
            elif window_size == 36:
                actual_price = actual_df['close'].iloc[3]
            elif window_size == 48:
                actual_price = actual_df['close'].iloc[4]
            elif window_size == 60:
                actual_price = actual_df['close'].iloc[5]
            elif window_size == 72:
                actual_price = actual_df['close'].iloc[6]
            elif window_size == 84:
                actual_price = actual_df['close'].iloc[7]
            elif window_size == 96:
                actual_price = actual_df['close'].iloc[8]
            elif window_size == 108:
                actual_price = actual_df['close'].iloc[9]
            elif window_size == 120:
                actual_price = actual_df['close'].iloc[10]
            elif window_size == 144:
                actual_price = actual_df['close'].iloc[11]

            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)

        results.append({
            'train_hours': train_hours,
            'fuel_hours': window_sizes,
            'predictive_horizons': prediction_horizons,
            'predictions': class_predictions,
            'predictions_probs': probs_predictions,
            'actual_pnls': [float(x) for x in actual_pnls],
            'trained_on': train_range,
            'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[11]}]',
            'comments': special_cooment
        })

        # Move the first price to the end
        fuel_df = pd.concat([fuel_df, actual_df.iloc[:12]])
        actual_df = actual_df.iloc[12:]

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT', 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT']

    coin = 'ADA/USDT'
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'

    train_hours = [20000]  # Train for longer, not just 2500-4000
    test_hours = 30*24  # Test for ~2 months before retraining

    df_target = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df_target = uiui.reverse_timestamp_conversion(df_target)
    start_date, _ = uiui.check_and_update_start_date(df_target, start_date)
    df_target = df_target[df_target['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
    df_target = add_features(df_target)
    dfs_for_Train = {}
    for coin in coins_to_use:
        df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
        df = uiui.reverse_timestamp_conversion(df)
        # start_date, _ = uiui.check_and_update_start_date(df)
        df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
        df = add_features(df)
        dfs_for_Train[coin] = df


    # plt.figure(figsize=(12, 8))
    # correlation_matrix = df[features_to_use].corr()
    # sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    # plt.title('Correlation Matrix of Features')
    # plt.show()

    start_date = '2024-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    start_date = uiui.subtract_time(start_date, train_hours[0], 'hour')

    x = calculate_pct_change_and_anomalies(df)
    print(x)

    df_target = df_target[(df_target['timestamp'] >= start_date)]
    print(df_target.head(20))

    window_sizes = [12, 18, 24, 36, 48, 60, 72, 84, 96, 108, 120, 144]
    models = {}
    xscalers = {}


    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            counter_of_test_intervals = 0

            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            dfs_for_this_train = []
            for coin in coins_to_use:
                df = dfs_for_Train[coin]
                df = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
                dfs_for_this_train.append(df)
            # df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            # dfs_for_this_train.append(df_for_initial_train)
            # prices = df_for_initial_train['close'].values
            # printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                model,  x_scaler = train_cnn_model(dfs_for_this_train, window_size, x[window_size])
                models[window_size] = model
                xscalers[window_size] = x_scaler



            # test_range = uiui.split_ranges(initial_train_end, df['timestamp'].iloc[-1], test_hours, 'hour')[0]
            # test_start, test_end = test_range
            # printc(f'Test range configured for : [{test_start}->{test_end}]!!!', color='blue')
            # test_df = df[(df['timestamp'] >= test_start) & (df['timestamp'] <= test_end)]
            new_train_start = initial_train_start
            new_train_end = initial_train_end
            while True:
                test_range = uiui.split_ranges(new_train_end, df_target['timestamp'].iloc[-1], test_hours, 'hour')
                test_range = test_range[0]
                test_start, test_end = test_range
                printc(f'Train range configured for : [{new_train_start}->{new_train_end} and Test range configured for [{test_start}->{test_end}]!!!', color='blue')
                test_df = df_target[(df_target['timestamp'] >= test_start) & (df_target['timestamp'] <= test_end)]
                response, continue_testing = test_instance(
                        test_df, models, xscalers,
                        train_range=f'[{new_train_start} -> {new_train_end}]',
                        train_hours=f'{train_hour}'
                    )
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)
                printc(f'Finished testing..., moving train range...')

                new_train_end = test_end
                if new_train_end >= df_target['timestamp'].iloc[-1]:
                    printc(f'Train doesn\'t fit, so we end test here...', color='red')
                    break
                temp = uiui.split_ranges(df_target['timestamp'].iloc[0], df_target['timestamp'].iloc[-1], test_hours, 'hour')
                rangee = temp[counter_of_test_intervals]
                _, new_train_start = rangee
                counter_of_test_intervals += 1

                dfs_for_this_train = []
                for coin in coins_to_use:
                    df = dfs_for_Train[coin]
                    df = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                    dfs_for_this_train.append(df)
                # df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]

                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    # tensorflow.keras.backend.clear_session()
                    model, x_scaler = train_cnn_model(dfs_for_this_train, window_size, x[window_size])
                    models[window_size] = model



                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_max_features_2DCNN_strict_shuffled_ALL_coins_12h_harder.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_max_features_2DCNN_strict_shuffled_ALL_coins_12h_harder.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True