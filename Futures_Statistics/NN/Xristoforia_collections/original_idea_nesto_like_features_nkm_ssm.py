import numpy as np
import pandas as pd
import talib
import torch
import torch.nn as nn
import torch.optim as optim
from pykalman import UnscentedKalmanFilter
from matplotlib import pyplot as plt
import seaborn as sns
from tensorflow.keras.layers import LSTM, Dense, Input, Dropout, Bidirectional, Attention, LayerNormalization, MultiHeadAttention, GlobalAveragePooling1D
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.optimizers import Adam
from tensorflow.keras import Sequential, Model
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
import tensorflow as tf
import xgboost as xgb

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
    horizons = [12, 18, 24, 36, 48]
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



features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']


def add_features(df, colums=features_to_use):
    """
    Adds selected features to the DataFrame.
    """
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


def train_nkfssm_model(df, window_size, accepted_range, epochs=25, lr=0.001):
    """
    Trains a Kalman Filter-based model using the LSTM-like data preparation.

    :param df: DataFrame containing market data.
    :param window_size: Number of past steps to use as input.
    :param epochs: Number of training epochs.
    :param lr: Learning rate.
    :return: Trained model and scalers.
    """
    X_samples = []
    y_samples = []
    seen_list = []
    accepted = 0
    denied = 0

    for i in range(window_size + 1, len(df) - 4):
        window_df = df.iloc[i - window_size - 1:i]
        first_price = window_df['close'].iloc[0]
        first_row = window_df.iloc[0]
        # Normalize all features with the value of the first row
        for column in window_df.columns:
            if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

        window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

        if CLEAN_DATA and any(
                x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
            denied += 1
            continue
        else:
            accepted += 1

        window_df = window_df.drop(window_df.index[0])

        x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'])
        X_samples.append(x_sample_df.values)

        if window_size == 12:
            y_samples.append((df['close'].iloc[i] - first_price) / first_price * 100)
        elif window_size == 18:
            y_samples.append((df['close'].iloc[i + 1] - first_price) / first_price * 100)
        elif window_size == 24:
            y_samples.append((df['close'].iloc[i + 2] - first_price) / first_price * 100)
        elif window_size == 36:
            y_samples.append((df['close'].iloc[i + 3] - first_price) / first_price * 100)
        elif window_size == 48:
            y_samples.append((df['close'].iloc[i + 4] - first_price) / first_price * 100)


    X_data = np.array(X_samples)  # (samples, timesteps, features)
    y_data = np.array(y_samples).reshape(-1, 1)  # Reshape to (samples, 1)

    # Scale X_data
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data_shape = X_data.shape  # Save shape before reshaping
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data_shape[2])).reshape(X_data_shape)

    # Scale y_data separately
    y_scaler = MinMaxScaler(feature_range=(0, 1))
    y_data = y_scaler.fit_transform(y_data)

    # Convert to tensors
    X_train = torch.tensor(X_data, dtype=torch.float32)
    Y_train = torch.tensor(y_data, dtype=torch.float32)

    # Define the model
    class NKFModel(nn.Module):
        def __init__(self, input_dim):
            super(NKFModel, self).__init__()
            self.lstm = nn.LSTM(input_dim, 64, batch_first=True)
            self.fc1 = nn.Linear(64, 32)
            self.fc2 = nn.Linear(32, 1)  # Predict a single value

        def forward(self, x):
            _, (hn, _) = self.lstm(x)
            x = self.fc1(hn[-1])
            x = torch.relu(x)
            x = self.fc2(x)
            return x

    model = NKFModel(X_data.shape[2])
    optimizer = optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    # Train the model
    for epoch in range(epochs):
        optimizer.zero_grad()
        output = model(X_train)
        loss = loss_fn(output, Y_train)
        loss.backward()
        optimizer.step()

        if epoch % 5 == 0:
            print(f'Epoch {epoch}, Loss: {loss.item()}')

    printc(f'Accepted: {accepted}, Denied: {denied}, Train rate acceptance success : {accepted/(accepted+denied)*100}', 'blue')

    return model, x_scaler, y_scaler


def predict(df, model, x_scaler, y_scaler, window_size=12, debug_statements=False):
    """
    Predicts the next pct_change value.

    :param df: DataFrame with historical data.
    :param model: Trained model.
    :param x_scaler: Scaler used for X features.
    :param y_scaler: Scaler used for y target (pct_change).
    :param window_size: Number of past rows used for prediction.
    :param debug_statements: Whether to print debugging info.
    :return: Predicted next row's pct_change (inverse transformed).
    """
    # Drop irrelevant columns (keep only features used in training)
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'], errors='ignore')

    features = df.values

    if len(features) < window_size:
        raise ValueError(f"Not enough data to create a window of size {window_size}. Available: {len(features)}")

    # Get last `window_size` rows
    input_data = features[-window_size:]

    # Normalize input using X scaler
    input_data = x_scaler.transform(input_data)
    input_data = torch.tensor(input_data, dtype=torch.float32).unsqueeze(0)  # Add batch dimension

    # Predict next row's y value (scaled)
    pred_scaled = model(input_data).detach().numpy()

    # Ensure correct shape
    pred_scaled = pred_scaled.squeeze(0)  # Remove batch dimension if exists
    pred_scaled = pred_scaled.reshape(-1, 1)  # Ensure 2D shape for y_scaler inverse transform

    # Inverse transform the predicted pct_change value
    pred_pct_change = y_scaler.inverse_transform(pred_scaled).flatten()[0]  # Extract single value

    if debug_statements:
        print(f"Predicted Next pct_change (Inverse Transformed): {pred_pct_change}")

    return pred_pct_change


def test_instance(df_after_train, models, this_x_scalers, this_y_scalers, train_range='rather not say', train_hours='unknown'):
    results = []
    window_sizes = [12, 18, 24, 36, 48]
    prediction_horizons = [1, 2, 3, 4, 5]

    # Use the first 48 hours as blank
    fuel_df = df_after_train.iloc[:49]
    actual_df = df_after_train.iloc[49:]

    while len(actual_df) >= 5:
        open_price = fuel_df['close'].iloc[-1]
        predictions_free = []
        predictions_restricted = []
        predicted_pnls_free = []
        predicted_pnls_free_no_xgb = []
        predicted_pnls_restricted = []
        actual_prices = []
        actual_pnls = []

        for (window_size, model) in models.items():
            this_x_scaler = this_x_scalers[window_size]
            this_y_scaler = this_y_scalers[window_size]
            df_for_predict = fuel_df.iloc[-window_size - 1:]
            first_price = df_for_predict['close'].iloc[0]
            df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
            df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

            # Predict
            prediction = predict(df_for_predict, model, this_x_scaler, this_y_scaler, window_size,
                                                             debug_statements=False)

            # Decode predictions into prices
            predicted_price_free = first_price * (1 + prediction / 100)

            # Convert new predicted prices back to percentage changes using open_price
            predicted_pnl_free = (predicted_price_free - open_price) / open_price * 100

            predictions_free.append(predicted_price_free)
            predicted_pnls_free.append(predicted_pnl_free)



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

            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)

        results.append({
            'train_hours': train_hours,
            'fuel_hours': window_sizes,
            'predictive_horizons': prediction_horizons,
            'predicted_pnls_free': [float(x) for x in predicted_pnls_free],
            'actual_pnls': [float(x) for x in actual_pnls],
            'trained_on': train_range,
            'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]'
        })

        # Move the first price to the end
        fuel_df = pd.concat([fuel_df, actual_df.iloc[:5]])
        actual_df = actual_df.iloc[5:]

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'

    train_hours = [10000]  # Train for longer, not just 2500-4000
    test_hours = 30*24 # Test for ~2 months before retraining

    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
    df = add_features(df)

    plt.figure(figsize=(12, 8))
    correlation_matrix = df[features_to_use].corr()
    sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    plt.title('Correlation Matrix of Features')
    plt.show()

    start_date = '2024-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    start_date = uiui.subtract_time(start_date, 10000, 'hour')
    x = calculate_pct_change_and_anomalies(df)
    print(x)

    df = df[(df['timestamp'] >= start_date)]
    print(df.head(20))

    window_sizes = [12, 18, 24, 36, 48]
    models = {}
    x_scalers = {}
    y_scalers = {}
    seen_dfs = {}

    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            counter_of_test_intervals = 0

            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            prices = df_for_initial_train['close'].values
            printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                model, x_scaler, y_scaler = train_nkfssm_model(df_for_initial_train, window_size, x[window_size])
                models[window_size] = model

                x_scalers[window_size] = x_scaler
                y_scalers[window_size] = y_scaler



            # test_range = uiui.split_ranges(initial_train_end, df['timestamp'].iloc[-1], test_hours, 'hour')[0]
            # test_start, test_end = test_range
            # printc(f'Test range configured for : [{test_start}->{test_end}]!!!', color='blue')
            # test_df = df[(df['timestamp'] >= test_start) & (df['timestamp'] <= test_end)]
            new_train_start = initial_train_start
            new_train_end = initial_train_end
            while True:
                test_range = uiui.split_ranges(new_train_end, df['timestamp'].iloc[-1], test_hours, 'hour')
                test_range = test_range[0]
                test_start, test_end = test_range
                printc(f'Train range configured for : [{new_train_start}->{new_train_end} and Test range configured for [{test_start}->{test_end}]!!!', color='blue')
                test_df = df[(df['timestamp'] >= test_start) & (df['timestamp'] <= test_end)]
                response, continue_testing = test_instance(
                        test_df, models, x_scalers, y_scalers,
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
                if new_train_end >= df['timestamp'].iloc[-1]:
                    printc(f'Train doesn\'t fit, so we end test here...', color='red')
                    break
                temp = uiui.split_ranges(df['timestamp'].iloc[0], df['timestamp'].iloc[-1], test_hours, 'hour')
                rangee = temp[counter_of_test_intervals]
                _, new_train_start = rangee
                counter_of_test_intervals += 1

                df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]

                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    tf.keras.backend.clear_session()
                    model, x_scaler, y_scaler = train_nkfssm_model(df_for_train, window_size, x[window_size])
                    models[window_size] = model
                    x_scalers[window_size] = x_scaler
                    y_scalers[window_size] = y_scaler


                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/nkmssm2.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/nkmssm2.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True