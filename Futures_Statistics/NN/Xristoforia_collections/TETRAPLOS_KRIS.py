import numpy as np
import pandas as pd
from tensorflow.keras.layers import LSTM, Dense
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

def train_lstm_models(df):
    """
    Trains LSTM models on the given prices for open, high, low, close, and volume.

    :param df: DataFrame containing 'open', 'high', 'low', 'close', and 'volume' prices.
    :return: Dictionary of trained LSTM models and scalers for 'open', 'high', 'low', 'close', and 'volume'.
    """
    models = {}
    scalers = {}
    price_types = ['open', 'high', 'low', 'close', 'volume']

    for price_type in price_types:
        prices = df[price_type].values
        scaler = MinMaxScaler(feature_range=(0, 1))
        prices_scaled = scaler.fit_transform(prices.reshape(-1, 1))

        X_train = prices_scaled[:-1]  # All but the last element
        y_train = prices_scaled[1:]   # All but the first element

        # Reshape for LSTM: (samples, timesteps, features)
        X_train = X_train.reshape((X_train.shape[0], 1, 1))

        # Define LSTM model
        model = Sequential([
            LSTM(64, return_sequences=True, input_shape=(1, 1)),
            LSTM(32, return_sequences=False),
            Dense(16, activation='relu'),
            Dense(1, activation='linear')
        ])
        model.compile(optimizer='adam', loss='mse')

        # Train model
        model.fit(X_train, y_train, epochs=10, batch_size=32, verbose=0)

        models[price_type] = model
        scalers[price_type] = scaler

    return models, scalers

def predict(prices, model, scaler, predict_hours, debug_statements=False):
    """
    Predicts future prices for the given number of hours.

    :param prices: Array of prices.
    :param model: Trained LSTM model.
    :param scaler: Scaler used for normalizing the prices.
    :param predict_hours: Number of hours to predict forward.
    :param debug_statements: Boolean to print debug statements.
    :return: Array of predictions.
    """
    X_fuel = scaler.transform(prices.reshape(-1, 1))

    # Reshape for LSTM: (samples, timesteps, features)
    X_fuel = X_fuel.reshape((X_fuel.shape[0], 1, 1))

    predictions = []
    input_data = X_fuel

    for _ in range(predict_hours):
        prediction = model.predict(input_data[-1].reshape((1, 1, 1)), verbose=0)
        predictions.append(prediction.flatten()[0])
        next_input = np.append(input_data[-1, 1:], prediction.flatten()).reshape(1, 1, 1)
        input_data = np.vstack([input_data, next_input])

    predictions = scaler.inverse_transform(np.array(predictions).reshape(-1, 1)).flatten()
    if debug_statements:
        printc(f'Predictions: {predictions}', 'yellow')
    return predictions

def test_instance(df_after_train, models, scalers, train_range='rather not say', train_hours='unknown'):
    results = []
    # Configurational
    fuel_hours_list = [1, 2, 5, 10, 20, 30, 40, 50]
    predictive_horizon_hours = [1, 2, 5, 10, 20, 30, 40, 50]
    max_horizon = max(predictive_horizon_hours) + max(fuel_hours_list)
    total_iterations = len(fuel_hours_list) * len(predictive_horizon_hours)
    pbar = tqdm(total=total_iterations, desc='running tests')

    for fuel_hour in fuel_hours_list:
        for predictive_horizon in predictive_horizon_hours:
            fuel_range_start, fuel_range_end = uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], fuel_hour, 'hour')[0]
            fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start) & (df_after_train['timestamp'] <= fuel_range_end)]
            if df_after_train['timestamp'].iloc[-1] < fuel_range_end:
                printc(f'End reached, fuel range doesnt fit', 'yellow')
                return pd.DataFrame(results), False
            printc(f'Fuel range determined for {fuel_hour} hours: {fuel_range_start} - {fuel_range_end} with : {len(fuel_df)} total candles', 'blue')

            predictive_range_start, predictive_range_end = uiui.split_ranges(fuel_range_end, df_after_train['timestamp'].iloc[-1], predictive_horizon, 'hour')[0]
            actual_df = df_after_train[(df_after_train['timestamp'] >= predictive_range_start) & (df_after_train['timestamp'] <= predictive_range_end)]

            if df_after_train['timestamp'].iloc[-1] < predictive_range_end:
                printc(f'End reached, predictive range doesnt fit', 'yellow')
                return pd.DataFrame(results), False
            printc(f'Predictive range determined for {predictive_horizon} hours: {predictive_range_start} - {predictive_range_end} with : {len(actual_df)} total candles', 'blue')

            actual_prices = {price_type: actual_df[price_type].values for price_type in ['open', 'high', 'low', 'close', 'volume']}
            fuel_prices = {price_type: fuel_df[price_type].values for price_type in ['open', 'high', 'low', 'close', 'volume']}

            predictions = {}
            for price_type in ['open', 'high', 'low', 'close', 'volume']:
                open_price = fuel_prices[price_type][-1]
                eventual_price = actual_prices[price_type][-1]
                actual_pnl = (eventual_price - open_price) / open_price * 100

                predicted_prices = predict(fuel_prices[price_type], models[price_type], scalers[price_type], predictive_horizon, debug_statements=True)
                predicted_eventual_price = predicted_prices[-1]
                predicted_pnl = (predicted_eventual_price - open_price) / open_price * 100

                if len(actual_prices[price_type]) != len(predicted_prices):
                    printc(f'Warning: Actual prices and predicted prices for {price_type} have different lengths: {len(actual_prices[price_type])} vs {len(predicted_prices)}', 'red')

                predictions[price_type] = {
                    'actual_pnl': actual_pnl,
                    'predicted_pnl': predicted_pnl,
                    'actual_price_on_trade_end': eventual_price,
                    'predicted_price_on_trade_end': predicted_eventual_price,
                    'min_trade_range': min(actual_prices[price_type]),
                    'max_trade_range': max(actual_prices[price_type]),
                    'open_price': open_price
                }

            results.append({
                'train_hours': train_hours,
                'fuel_hours': fuel_hour,
                'predictive_horizon': predictive_horizon,
                'fueled_on': f'[{fuel_range_start} -> {fuel_range_end}]',
                'predicted_on': f'[{predictive_range_start} -> {predictive_range_end}]',
                'trained_on': train_range,
                **{f'{price_type}_actual_pnl': predictions[price_type]['actual_pnl'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_predicted_pnl': predictions[price_type]['predicted_pnl'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_actual_price_on_trade_end': predictions[price_type]['actual_price_on_trade_end'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_predicted_price_on_trade_end': predictions[price_type]['predicted_price_on_trade_end'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_min_trade_range': predictions[price_type]['min_trade_range'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_max_trade_range': predictions[price_type]['max_trade_range'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                **{f'{price_type}_open_price': predictions[price_type]['open_price'] for price_type in ['open', 'high', 'low', 'close', 'volume']},
                #add avg prediction for each price type
                **{f'{price_type}_avg_predicted_price': (np.mean(predictions[price_type]['predicted_price_on_trade_end']) if predictions[price_type] else 0)for price_type in ['open', 'high', 'low', 'close', 'volume']},
            })
            pbar.update(1)
    pbar.close()
    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    # Load your data
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2023-11-01 00:00:00'
    end_date = '2025-02-27 23:59:59'
    train_hours = [2000, 3500, 5000] #[1000, 1500],
    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    print(df.head(20))
    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        # Initial training
        try:
            iteration_count = 0
            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')
            models, scalers = train_lstm_models(df_for_initial_train)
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
                    large_df.to_csv(
                        'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_OHLCV_4X_LSTM.csv',
                        mode='a', index=False)
                    print('emptying')
                    large_df = pd.DataFrame()
                    is_first = True
                if not continue_testing:
                    break

                # Reconfigure training range
                new_train_start = uiui.add_time(new_train_start, 50, 'hour')
                new_train_end = uiui.add_time(new_train_end, 50, 'hour')
                df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')
                tensorflow.keras.backend.clear_session()
                models, scalers = train_lstm_models(df_for_train)
                # Update test range
                test_df = df[(df['timestamp'] > new_train_end)]

            large_df.to_csv(
                'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_OHLCV_4X_LSTM.csv',
                mode='a', index=False)
            large_df = pd.DataFrame()
            is_first = True


        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_OHLCV_4X_LSTM.csv', mode='a', index=False)
            large_df = pd.DataFrame()
            is_first = True


    #TODO: USE NESTO COOKS TECHNIQUES ON IT, SINCE IT PRODUCES MANY PREDICITONS, CONSISTENT DIRECTED PREDICITONS COULD BE STABILER
    #TODO: ALSO MAKE IT GO UP IN TIME PER HORIZON NOT ALWAYS 50


    #TODO: NESTORA DIAVASE AYTO: https://www.kdnuggets.com/2021/11/time-series-forecasting-lstm.html KAI AMA EXEIS APOPSI GIA TO POSES WRES TRAIN ARKOUN GIA TO POSES WRES KALO PREDICTION ALLAJE TO AKTALLILA, DANKE IM VORAUS<3