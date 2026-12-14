import numpy as np
import pandas as pd
from tensorflow.keras.layers import LSTM, Dense, Input
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras import Sequential
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
import tensorflow

show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

def train_lstm_model(prices, window_size=24):
    """
    Trains an LSTM model on the given prices using a sliding window approach.

    :param prices: List or DataFrame of prices to train on.
    :param window_size: Number of previous prices to use for predicting the next price.
    :return: Trained LSTM model and scaler.
    """
    scaler = MinMaxScaler(feature_range=(0, 1))

    if isinstance(prices, pd.DataFrame):
        features = prices[['open', 'high', 'low', 'close', 'volume']].values
        target = prices['close'].values
    else:
        features = np.array(prices).reshape(-1, 1)
        target = features

    features_scaled = scaler.fit_transform(features)
    target_scaled = scaler.fit_transform(target.reshape(-1, 1))

    X_samples = []
    y_samples = []

    for i in range(window_size, len(features_scaled)-4):
        X_samples.append(features_scaled[i-window_size:i])
        if window_size == 12:
            y_samples.append(target_scaled[i])
        elif window_size == 18:
            y_samples.append(target_scaled[i+1])
        elif window_size == 24:
            y_samples.append(target_scaled[i+2])
        elif window_size == 36:
            y_samples.append(target_scaled[i+3])
        elif window_size == 48:
            y_samples.append(target_scaled[i+4])

    X_data = np.array(X_samples)
    y_data = np.array(y_samples)

    # Reshape for LSTM: (samples, timesteps, features)
    X_data = X_data.reshape((X_data.shape[0], X_data.shape[1], features_scaled.shape[1]))

    # Define LSTM model
    model = Sequential([
        Input(shape=(window_size, features_scaled.shape[1])),
        LSTM(64, return_sequences=True),
        LSTM(32, return_sequences=False),
        Dense(16, activation='relu'),
        Dense(1, activation='linear')
    ])
    model.compile(optimizer='adam', loss='mse')

    # Train model
    model.fit(X_data, y_data, epochs=10, batch_size=32, verbose=0)

    return model, scaler

def predict(prices, model, scaler, window_size=24, debug_statements=False):
    """
    Predicts future prices for the given number of hours.

    :param prices: List or DataFrame of prices.
    :param model: Trained LSTM model.
    :param scaler: Scaler used for normalizing the prices.
    :param window_size: Number of previous prices used for prediction.
    :param debug_statements: Boolean to print debug statements.
    :return: Array of predictions.
    """
    if isinstance(prices, pd.DataFrame):
        features = prices[['open', 'high', 'low', 'close', 'volume']].values
        close_index = 3  # Assuming 'close' is at index 3
    else:
        features = np.array(prices).reshape(-1, 1)
        close_index = 0  # Only one feature

    features_scaled = scaler.transform(features)

    # Ensure the input data has the correct shape
    input_data = features_scaled[-window_size:].reshape((1, window_size, features_scaled.shape[1]))

    if debug_statements:
        print(f'Input data shape: {input_data.shape}')
        print(f'Model input shape: {model.input_shape}')

    predictions_scaled = []

    if debug_statements:
        print(f'Using input: {input_data}')

    # Predict the next value
    prediction = model.predict(input_data, verbose=0)
    predictions_scaled.append(prediction.flatten()[0])

    if debug_statements:
        print(f'Predicted (scaled): {prediction.flatten()[0]}')

    # Convert all stored scaled predictions back to actual price format
    if isinstance(prices, pd.DataFrame):
        placeholder = np.zeros((len(predictions_scaled), features_scaled.shape[1]))
        placeholder[:, close_index] = predictions_scaled
        predictions = scaler.inverse_transform(placeholder)[:, close_index]
    else:
        predictions = scaler.inverse_transform(np.array(predictions_scaled).reshape(-1, 1)).flatten()

    if debug_statements:
        print(f'Final Predictions: {predictions}')

    return predictions

def test_instance(df_after_train, models, scalers, train_range='rather not say', train_hours='unknown'):
    results = []
    extra_results = []
    fuel_df = df_after_train.iloc[:48]
    actual_df = df_after_train.iloc[48:]
    if len(fuel_df) < 48:
        printc(f'Not enough data to run tests', 'yellow')
        return pd.DataFrame(results), False

    open_price = fuel_df['close'].iloc[-1]
    # printc(f"about open price : {open_price} of :\n{fuel_df.iloc[-1]}", 'yellow')
    predictions = []
    predicted_pnls = []
    actual_prices = []
    actual_pnls = []
    window_sizes = [12, 18, 24, 36, 48]
    prediction_horizons = [1, 2, 3, 4, 5]
    for (window_size, model) in models.items():
        scaler = scalers[window_size]
        #for prices get the close values of fuel df, but for last window_size values
        prices = fuel_df['close'].values[-window_size:]
        # printc(f'sending total prices : {len(prices)} for prediciton with model of window size: {window_size}', 'yellow')
        prediction = predict(prices, model, scaler, window_size, debug_statements=False)
        predictions.append(prediction)
        predicted_pnl = (prediction - open_price) / open_price * 100
        predicted_pnls.append(predicted_pnl)
        if window_size == 12:
            # printc(f"about window size : {window_size} of :\n{actual_df.iloc[0]}", 'yellow')
            actual_price = actual_df['close'].iloc[0]
            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)
        elif window_size == 18:
            # printc(f"about window size : {window_size} of :\n{actual_df.iloc[1]}", 'yellow')
            actual_price = actual_df['close'].iloc[1]
            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)
        elif window_size == 24:
            # printc(f"about window size : {window_size} of :\n{actual_df.iloc[2]}", 'yellow')
            actual_price = actual_df['close'].iloc[2]
            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)
        elif window_size == 36:
            # printc(f"about window size : {window_size} of :\n{actual_df.iloc[3]}", 'yellow')
            actual_price = actual_df['close'].iloc[3]
            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)
        elif window_size == 48:
            # printc(f"about window size : {window_size} of :\n{actual_df.iloc[3]}", 'yellow')
            actual_price = actual_df['close'].iloc[4]
            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)

    results.append({
        'train_hours': train_hours,
        'fuel_hours': [12, 18, 24, 36, 48],
        'predictive_horizons': [1,2,3,4,5],
        'predicted_pnls': [float(x) for x in predicted_pnls],
        'predicted_prices': [float(x) for x in predictions],
        'actual_pnls':[float(x) for x in  actual_pnls],
        'actual_prices': [float(x) for x in actual_prices],
        'trained_on': train_range,
        'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]'
    })

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2023-11-01 00:00:00'
    end_date = '2025-02-27 23:59:59'
    train_hours = [3000, 3500]
    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    print(df.head(20))

    window_sizes = [12, 18, 24, 36, 48]
    models = {}
    scalers = {}

    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            iteration_count = 0
            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            prices = df_for_initial_train['close'].values
            printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                model, scaler = train_lstm_model(prices, window_size)
                models[window_size] = model
                scalers[window_size] = scaler

            test_df = df[(df['timestamp'] > initial_train_end)]

            new_train_start = initial_train_start
            new_train_end = initial_train_end

            while True:
                response, continue_testing = test_instance(test_df, models, scalers, train_range=f'[{new_train_start} -> {new_train_end}]', train_hours=f'{train_hour}')
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)

                iteration_count += 1
                if iteration_count % 10 == 0:
                    print('saving')
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_C_FOR_C_pc.csv', mode='a', header=False, index=False)
                    print('emptying')
                    large_df = pd.DataFrame()
                    is_first = True

                if not continue_testing:
                    break

                new_train_start = uiui.add_time(new_train_start, 24, 'hour')
                new_train_end = uiui.add_time(new_train_end, 24, 'hour')
                df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                prices = df_for_train['close'].values
                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    tensorflow.keras.backend.clear_session()
                    model, scaler = train_lstm_model(prices, window_size)
                    models[window_size] = model
                    scalers[window_size] = scaler

                test_df = df[(df['timestamp'] > new_train_end)]

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_C_FOR_C_pc.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_C_FOR_C_pc.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True