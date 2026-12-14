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
# # pd.set_option('display.max_columns', None)
# # pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
# # pd.set_option('display.max_colwidth', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

def train_lstm_model(prices):
    """
    Trains an LSTM model on the given prices.

    :param prices: DataFrame or array of prices to train on.
    :return: Trained LSTM model and scaler.
    """
    scaler = MinMaxScaler(feature_range=(0, 1))

    if isinstance(prices, pd.DataFrame):
        features = prices[['open', 'high', 'low', 'close', 'volume']].values
        features_scaled = scaler.fit_transform(features)
        X_train = features_scaled[:-1]
        y_train = features_scaled[1:, 3]  # Predicting the 'close' price
        input_shape = (X_train.shape[1],)
    else:
        prices_scaled = scaler.fit_transform(prices.reshape(-1, 1))
        X_train = prices_scaled[:-1]  # All but the last element
        y_train = prices_scaled[1:]   # All but the first element
        input_shape = (1,)

    # Reshape for LSTM: (samples, timesteps, features)
    X_train = X_train.reshape((X_train.shape[0], 1, X_train.shape[1]))

    # Define LSTM model
    model = Sequential([
        Input(shape=(1, input_shape[0])),
        LSTM(64, return_sequences=True),
        LSTM(32, return_sequences=False),
        Dense(16, activation='relu'),
        Dense(1, activation='linear')
    ])
    model.compile(optimizer='adam', loss='mse')

    # Train model
    model.fit(X_train, y_train, epochs=10, batch_size=32, verbose=0)

    return model, scaler

def predict(prices, model, scaler, predict_hours, debug_statements=False):
    """
    Predicts future prices for the given number of hours.

    :param prices: DataFrame or array of prices.
    :param model: Trained LSTM model.
    :param scaler: Scaler used for normalizing the prices.
    :param predict_hours: Number of hours to predict forward.
    :param debug_statements: Boolean to print debug statements.
    :return: Array of predictions.
    """
    if isinstance(prices, pd.Series):
        prices = pd.DataFrame(prices)

    # Handling OHLCV vs. Close Price Only
    if isinstance(prices, pd.DataFrame):
        features = prices[['open', 'high', 'low', 'close', 'volume']].values  # Extract OHLCV
        features_scaled = scaler.transform(features)
        input_shape = (features_scaled.shape[1],)  # Shape based on number of features
    else:
        features_scaled = scaler.transform(prices.reshape(-1, 1))  # Handle single feature
        input_shape = (1,)

    # Reshape for LSTM: (samples, timesteps, features)
    X_fuel = features_scaled.reshape((features_scaled.shape[0], 1, input_shape[0]))

    predictions_scaled = []
    input_data = X_fuel  # Keep full input sequence

    for _ in range(predict_hours):
        if debug_statements:
            printc(f'Using input : {input_data}', color='yellow')
        temp = []
        for i in range(10):
            prediction = model.predict(input_data[-1].reshape((1, 1, input_shape[0])), verbose=0)  # Predict using last step
            temp.append(prediction.flatten()[0])
        predictions_scaled.append(sum(x for x in temp)/len(temp))  # Store scaled value

        # if debug_statements:
        #     printc(f'Predicted (scaled): {prediction.flatten()[0]} for the {_}th hour', color='yellow')

        # **Handling different input formats when appending predictions**
        if isinstance(prices, pd.DataFrame):
            # Placeholder for full feature set, keeping prediction only for 'close' price (index 3)
            new_features = np.zeros((1, input_shape[0]))
            new_features[0, 3] = prediction.flatten()[0]  # Set 'close' price prediction
            new_input = scaler.transform(new_features)  # Transform placeholder to match scale
            new_input = new_input.reshape((1, 1, input_shape[0]))  # Keep shape consistent
        else:
            new_input = prediction.reshape((1, 1, 1))  # Single feature case

        input_data = np.vstack([input_data, new_input])  # Append prediction to input sequence

    # Convert all stored scaled predictions back to actual price format
    if isinstance(prices, pd.DataFrame):
        # Create a placeholder with the correct number of features (5 for OHLCV)
        placeholder = np.zeros((len(predictions_scaled), input_shape[0]))
        placeholder[:, 3] = predictions_scaled  # Assuming 'close' is at index 3
        predictions = scaler.inverse_transform(placeholder)[:, 3]  # Extract only close prices
    else:
        # If input was only close prices (1 feature)
        predictions = scaler.inverse_transform(np.array(predictions_scaled).reshape(-1, 1)).flatten()

    if debug_statements:
        printc(f'Final Predictions: {predictions}', 'yellow')

    return predictions
def test_instance(df_after_train, model, scaler, train_range='rather not say', train_hours='unknown',fuel_range=None):
    results = []
    # Configurational
    fuel_hours_list = [10, 20, 30, 40, 50]#, 60, 75, 90, 100]
    predictive_horizon_hours = [2,5,10, 20, 30, 40, 50]#, 60,75,90,100]
    max_horizon = max(predictive_horizon_hours) + max(fuel_hours_list)
    total_iterations = len(fuel_hours_list) * len(predictive_horizon_hours)
    pbar = tqdm(total=total_iterations, desc='running tests')
    for fuel_hour in fuel_hours_list:
        for predictive_horizon in predictive_horizon_hours:
            if fuel_range is None:
                fuel_range_start, fuel_range_end = uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], fuel_hour, 'hour')[0]
                fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start) & (df_after_train['timestamp'] <= fuel_range_end)]
                if df_after_train['timestamp'].iloc[-1] < fuel_range_end:
                    printc(f'End reached, fuel range doesnt fit', 'yellow')
                    return pd.DataFrame(results), False
                printc(f'Fuel range determined for {fuel_hour} hours: {fuel_range_start} - {fuel_range_end} with : {len(fuel_df)} total candles', 'blue')
                fuel_prices = fuel_df['close'].values

                predictive_range_start, predictive_range_end = uiui.split_ranges(fuel_range_end, df_after_train['timestamp'].iloc[-1], predictive_horizon, 'hour')[0]
                actual_df = df_after_train[(df_after_train['timestamp'] >= predictive_range_start) & (df_after_train['timestamp'] <= predictive_range_end)]

                if df_after_train['timestamp'].iloc[-1] < predictive_range_end:
                    printc(f'End reached, predictive range doesnt fit', 'yellow')
                    return pd.DataFrame(results), False
                printc(f'Predictive range determined for {predictive_horizon} hours: {predictive_range_start} - {predictive_range_end} with : {len(actual_df)} total candles', 'blue')

            else:
                fuel_range_start = fuel_range['timestamp'].iloc[0]
                fuel_range_end = fuel_range['timestamp'].iloc[-1]
                fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start) & (df_after_train['timestamp'] <= fuel_range_end)]
                fuel_prices = fuel_range['close'].iloc[-fuel_hour:].values
                printc(
                    f'Fuel range determined for {fuel_hour} hours: {fuel_range_start} - {fuel_range_end} with : {len(fuel_prices)} total candles',
                    'blue')

                predictive_range_start, predictive_range_end = \
                uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], predictive_horizon, 'hour')[0]
                actual_df = df_after_train[(df_after_train['timestamp'] >= predictive_range_start) & (
                            df_after_train['timestamp'] <= predictive_range_end)]

                if df_after_train['timestamp'].iloc[-1] < predictive_range_end:
                    printc(f'End reached, predictive range doesnt fit', 'yellow')
                    return pd.DataFrame(results), False
                printc(
                    f'Predictive range determined for {predictive_horizon} hours: {predictive_range_start} - {predictive_range_end} with : {len(actual_df)} total candles',
                    'blue')

            actual_prices = actual_df['close'].values

            open_price = fuel_prices[-1]
            eventual_price = actual_prices[-1]
            actual_pnl = (eventual_price - open_price) / open_price * 100
            fuel_df = fuel_df[['open', 'high', 'low', 'close', 'volume']]
            predicted_prices = predict(prices, model, scaler, predictive_horizon, debug_statements=False)
            predicted_eventual_price = predicted_prices[-1]
            predicted_pnl = (predicted_eventual_price - open_price) / open_price * 100

            if len(actual_prices) != len(predicted_prices):
                printc(f'Warning: Predictive prices and predicted prices have different lengths: {len(actual_prices)} vs {len(predicted_prices)}', 'red')

            results.append({
                'train_hours': train_hours,
                'fuel_hours': fuel_hour,
                'predictive_horizon': predictive_horizon,
                'actual_pnl': actual_pnl,
                'predicted_pnl': predicted_pnl,
                'fueled_on': f'[{fuel_range_start} -> {fuel_range_end}]',
                'predicted_on': f'[{predictive_range_start} -> {predictive_range_end}]',
                'trained_on': train_range,
                'actual_price_on_trade_end': eventual_price,
                'predicted_price_on_trade_end': predicted_eventual_price,
                'min_trade_range': min(actual_prices),
                'max_trade_range': max(actual_prices),
                'open_price': open_price,
                'avg_prediction': sum(predicted_prices) / len(predicted_prices) if predicted_prices is not None else 0
            })
            pbar.update(1)
    pbar.close()
    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2023-11-01 00:00:00'
    end_date = '2025-02-27 23:59:59'
    train_hours = [2000, 2500, 3500]
    # train_hours.reverse()
    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    print(df.head(20))

    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            iteration_count = 0
            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')
            prices = df_for_initial_train['close'].values
            model, scaler = train_lstm_model(prices)
            # print('train compeplted')
            test_df = df[(df['timestamp'] > initial_train_end)]

            new_train_start = initial_train_start
            new_train_end = initial_train_end

            while True:
                response, continue_testing = test_instance(test_df, model, scaler, train_range=f'[{new_train_start} -> {new_train_end}]', train_hours=f'{train_hour}')
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)

                iteration_count += 1
                if iteration_count % 10 == 0:
                    print('saving')
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_LSTM_C_FOR_C_INVERSE_AFTER_random_s.csv', mode='a', header=False, index=False)
                    print('emptying')
                    large_df = pd.DataFrame()
                    is_first = True

                if not continue_testing:
                    break

                new_train_start = uiui.add_time(new_train_start, 50, 'hour')
                new_train_end = uiui.add_time(new_train_end, 50, 'hour')
                df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')
                prices = df_for_train['close'].values
                tensorflow.keras.backend.clear_session()
                model, scaler = train_lstm_model(prices)
                test_df = df[(df['timestamp'] > new_train_end)]

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_LSTM_C_FOR_C_INVERSE_AFTER_random_s.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_LSTM_C_FOR_C_INVERSE_AFTER_random_s.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True