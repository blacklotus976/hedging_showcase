import numpy as np
import pandas as pd
from tensorflow.keras.layers import LSTM, Dense
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras import Sequential
import tensorflow
# from tensorflow.keras.backend import clear_session
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status

show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

def train_lstm_model(prices):
    scaler = MinMaxScaler(feature_range=(0, 1))
    prices_scaled = scaler.fit_transform(prices.reshape(-1, 1))

    X_train = prices_scaled[:-1]
    y_train = prices_scaled[1:]

    X_train = X_train.reshape((X_train.shape[0], 1, 1))

    model = Sequential([
        LSTM(64, return_sequences=True, input_shape=(1, 1)),
        LSTM(32, return_sequences=False),
        Dense(16, activation='relu'),
        Dense(1, activation='linear')
    ])
    model.compile(optimizer='adam', loss='mse')
    model.fit(X_train, y_train, epochs=10, batch_size=32, verbose=0)

    return model, scaler

def predict(prices, model, scaler, predict_hours, debug_statements=False):
    X_fuel = scaler.transform(prices.reshape(-1, 1))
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

def test_instance(df_after_train, model, scaler, fuel_n, predict_n, mode, train_range='rather not say'):
    results = []
    fuel_range_start, fuel_range_end = uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], fuel_n, mode)[0]
    fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start) & (df_after_train['timestamp'] <= fuel_range_end)]
    if df_after_train['timestamp'].iloc[-1] < fuel_range_end:
        printc(f'End reached, fuel range doesnt fit', 'yellow')
        return pd.DataFrame(results), False
    printc(f'Fuel range determined for {fuel_n} hours: {fuel_range_start} - {fuel_range_end} with : {len(fuel_df)} total candles', 'blue')
    fuel_prices = fuel_df['close'].values

    predictive_range_start, predictive_range_end = uiui.split_ranges(fuel_range_end, df_after_train['timestamp'].iloc[-1], predict_n, mode)[0]
    actual_df = df_after_train[(df_after_train['timestamp'] >= predictive_range_start) & (df_after_train['timestamp'] <= predictive_range_end)]

    if df_after_train['timestamp'].iloc[-1] < predictive_range_end:
        printc(f'End reached, predictive range doesnt fit', 'yellow')
        return pd.DataFrame(results), False
    printc(f'Predictive range determined for {predict_n} hours: {predictive_range_start} - {predictive_range_end} with : {len(actual_df)} total candles', 'blue')
    actual_prices = actual_df['close'].values

    open_price = fuel_prices[-1]
    eventual_price = actual_prices[-1]
    actual_pnl = (eventual_price - open_price) / open_price * 100

    predicted_prices = predict(fuel_prices, model, scaler, predict_n, debug_statements=True)
    predicted_eventual_price = predicted_prices[-1]
    predicted_pnl = (predicted_eventual_price - open_price) / open_price * 100

    if len(actual_prices) != len(predicted_prices):
        printc(f'Warning: Predictive prices and predicted prices have different lengths: {len(actual_prices)} vs {len(predicted_prices)}', 'red')

    results.append({
        'fuel_hours': fuel_n,
        'predictive_horizon': predict_n,
        'actual_pnl': actual_pnl,
        'predicted_pnl': predicted_pnl,
        'fueled_on': f'[{fuel_range_start} -> {fuel_range_end}]',
        'predicted_on': f'[{predictive_range_start} -> {predictive_range_end}]',
        'trained_on': train_range,
        'price_on_trade_start_(fuel_end)': open_price,
        'actual_price_on_trade_end': eventual_price,
        'predicted_price_on_trade_end': predicted_eventual_price
    })

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    fuel_hours_list = [2, 5, 10, 20, 30, 40, 50]
    predictive_horizon_hours = [2, 5, 10, 20, 30, 40, 50]
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ETH/USDT'
    start_date = '2022-12-01 00:00:00'
    end_date = '2025-01-31 23:59:59'
    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    print(df.head(20))

    total_combinations = len(fuel_hours_list) * len(predictive_horizon_hours)
    pbar = tqdm(total=total_combinations, desc='Training LSTM Model')
    try:
        for fuel_hours in fuel_hours_list:
            for predictive_horizon in predictive_horizon_hours:
                printc(f'Fuel Hours: {fuel_hours} - Predictive Horizon: {predictive_horizon}', 'yellow')
                ranges = uiui.split_ranges(start_date, end_date, 2000, 'hour')
                initial_train_start, initial_train_end = ranges[0]
                printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
                df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
                printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')
                prices = df_for_initial_train['close'].values
                model, scaler = train_lstm_model(prices)
                test_df = df[(df['timestamp'] > initial_train_end)]

                new_train_start = initial_train_start
                new_train_end = initial_train_end

                while True:
                    response, continue_testing = test_instance(test_df, model, scaler, fuel_n=fuel_hours, predict_n=predictive_horizon, mode='hour', train_range=f'[{new_train_start} -> {new_train_end}]')
                    if is_first:
                        large_df = response
                        is_first = False
                    else:
                        large_df = uiui.append(large_df, response)

                    if len(large_df) > 100:
                        large_df.to_csv('ETH_USDT_XRISTOFOROS_LSTM_2K_H.csv', mode='a', index=False)
                        large_df = pd.DataFrame()
                        is_first = True
                    if not continue_testing:
                        break

                    new_train_start = uiui.add_time(new_train_start, fuel_hours, 'hour')
                    new_train_end = uiui.add_time(new_train_end, fuel_hours, 'hour')
                    df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                    printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')
                    prices = df_for_train['close'].values
                    # clear_session()  # Clear session to free up memory
                    tensorflow.python.keras.backend.clear_session()
                    model, scaler = train_lstm_model(prices)
                    test_df = df[(df['timestamp'] > new_train_end)]

                print(large_df)
                large_df.to_csv('ETH_USDT_XRISTOFOROS_LSTM_2K_H.csv', mode='a', index=False)
                large_df = pd.DataFrame()
                is_first = True
                pbar.update(1)
    except Exception as e:
        printc(f'Error occurred: {e}', 'red')
        large_df.to_csv('ETH_USDT_XRISTOFOROS_LSTM_2K_H.csv', mode='a', index=False)