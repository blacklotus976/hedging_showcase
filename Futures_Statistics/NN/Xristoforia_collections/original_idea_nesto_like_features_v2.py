import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from tensorflow.keras.layers import LSTM, Dense, Input, Dropout, Bidirectional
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
        df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100

        # Exclude NaN values from tail shift
        pct_changes = df[f'pct_change_{h}'].dropna()

        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [7.5, 92.5])
        anomaly_thresholds[h] = (lower_threshold, upper_threshold)

        print(f"For horizon {h} hours, normal pct_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")

    return anomaly_thresholds

def add_supertrend(df, period=7, multiplier=3):
    """
    Adds Supertrend indicator to the DataFrame.
    """
    atr = talib.ATR(df['high'], df['low'], df['close'], timeperiod=period)
    hl2 = (df['high'] + df['low']) / 2
    upperband = hl2 + (multiplier * atr)
    lowerband = hl2 - (multiplier * atr)
    supertrend = np.zeros(len(df))
    in_uptrend = True

    for i in range(1, len(df)):
        if df['close'].iloc[i] > upperband.iloc[i - 1]:
            in_uptrend = True
        elif df['close'].iloc[i] < lowerband.iloc[i - 1]:
            in_uptrend = False

        if in_uptrend:
            supertrend[i] = lowerband.iloc[i]
        else:
            supertrend[i] = upperband.iloc[i]

    df['supertrend'] = supertrend
    return df

def add_volatility(df, window=20):
    """
    Adds volatility (standard deviation of returns) to the DataFrame.
    """
    df['volatility'] = df['close'].pct_change().rolling(window=window).std() * 100
    return df
features_to_use = ['close', 'macd', 'macd_signal', 'macd_hist', 'stoch_k', 'stoch_d', 'bol_b_percent', 'bol_width', 'bol_upper', 'bol_middle', 'bol_lower', 'cmf', 'obv', 'rsi', 'atr', 'vwap', 'adx', 'mfi']

features_to_use = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi']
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


def train_lstm_model(df, window_size, accepted_range):
    """
    Trains an LSTM model on percentage moves of close prices using a sliding window approach.

    :param df: DataFrame of features and close prices.
    :param window_size: Number of previous time steps to use for prediction.
    :return: Trained LSTM model, scaler, and DataFrame of percentage changes.
    """
    X_samples = []
    y_samples = []
    seen_list = []
    accepted = 0
    denied = 0
    for i in range(window_size + 1, len(df) - 4):
        window_df = df.iloc[i - window_size - 1:i]
        first_price = window_df['close'].iloc[0]
        window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100  # Convert to % change
        if CLEAN_DATA and any(
                x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
            denied += 1
            continue
        else:
            accepted += 1

        window_df = window_df.drop(window_df.index[0])  # Drop the first row
        # print(window_df.head())
        x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'])
        # print(f'for train use fuel : \n{x_sample_df}')
        X_samples.append(x_sample_df.values)

        if window_size == 12:
            y_samples.append((df['close'].iloc[i] - first_price) / first_price * 100)
            seen_list.append((df['close'].iloc[i] - first_price) / first_price * 100)
        elif window_size == 18:
            y_samples.append((df['close'].iloc[i + 1] - first_price) / first_price * 100)
            seen_list.append((df['close'].iloc[i + 1] - first_price) / first_price * 100)
        elif window_size == 24:
            y_samples.append((df['close'].iloc[i + 2] - first_price) / first_price * 100)
            seen_list.append((df['close'].iloc[i + 2] - first_price) / first_price * 100)
        elif window_size == 36:
            y_samples.append((df['close'].iloc[i + 3] - first_price) / first_price * 100)
            seen_list.append((df['close'].iloc[i + 3] - first_price) / first_price * 100)
        elif window_size == 48:
            y_samples.append((df['close'].iloc[i + 4] - first_price) / first_price * 100)
            seen_list.append((df['close'].iloc[i + 4] - first_price) / first_price * 100)

    X_data = np.array(X_samples)
    y_data = np.array(y_samples)

    # Reshape for LSTM
    X_data_shape = X_data.shape
    X_data = X_data.reshape(-1, X_data_shape[2])

    # Scale features
    scaler = MinMaxScaler(feature_range=(0, 1))
    X_data = scaler.fit_transform(X_data)
    X_data = X_data.reshape(X_data_shape)

    # Define Bidirectional LSTM model
    model = Sequential([
        Input(shape=(window_size, X_data.shape[2])),
        Bidirectional(LSTM(64, return_sequences=True)),
        Dropout(0.2),
        Bidirectional(LSTM(32, return_sequences=False)),
        Dropout(0.2),
        Dense(16, activation='relu'),
        Dense(1, activation='linear')
    ])
    model.compile(optimizer='adam', loss='mse')

    # Train model
    model.fit(X_data, y_data, epochs=10, batch_size=32, verbose=0)


    if CLEAN_DATA:
        printc(f'Model denied {denied} trains over total {denied+accepted} due to extreme values',color='yellow')
        printc(f'Total train success : {accepted/(accepted+denied) * 100}%')
    return model, scaler, seen_list

def predict(df, model, scaler, pct_changes_list, window_size=24, debug_statements=False):
    if isinstance(pct_changes_list, pd.DataFrame):
        pct_changes_list = pct_changes_list['pct_change'].values.tolist()

    # Drop unnecessary columns
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'], errors='ignore')

    # Check if the first pct_change value is 0
    # if df['pct_change'].iloc[0] == 0:
    #     raise ValueError("Mismatch in pct_change values. The first pct_change value is 0.")

    # Drop the pct_change column for features
    # print('for predict we use fuel : \n{}'.format(df))
    features = df.values
    if len(features) < window_size:
        raise ValueError(
            f"Not enough data to create a window of size {window_size}. Available data size: {len(features)}")

    # Ensure the input data has the correct shape
    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))

    # Scale the input data
    input_data_shape = input_data.shape
    input_data = input_data.reshape(-1, input_data_shape[2])
    input_data = scaler.transform(input_data)
    input_data = input_data.reshape(input_data_shape)

    if debug_statements:
        print(f'Using input: {input_data}')

    # Predict the next value
    prediction = model.predict(input_data, verbose=0).flatten()

    if debug_statements:
        print(f'Predicted (scaled): {prediction}')

    # Find the most similar seen percentage change
    def find_most_similar(prediction, pct_changes_list):
        similarities = np.abs(pct_changes_list - prediction)
        most_similar = pct_changes_list[np.argmin(similarities)]
        return most_similar

    most_similar = find_most_similar(prediction, pct_changes_list)

    return prediction, most_similar
def test_instance(df_after_train, models, scalers, seen_dfs, train_range='rather not say', train_hours='unknown'):
    results = []
    extra_results = []
    fuel_df = df_after_train.iloc[:49]
    actual_df = df_after_train.iloc[49:]
    if len(fuel_df) < 48:
        printc(f'Not enough data to run tests', 'yellow')
        return pd.DataFrame(results), False

    open_price = fuel_df['close'].iloc[-1]
    # printc(f"about open price : {open_price} of :\n{fuel_df.iloc[-1]}", 'yellow')
    predictions_free = []
    predictions_restricted = []
    predicted_pnls_free = []
    predicted_pnls_restricted = []
    actual_prices = []
    actual_pnls = []
    window_sizes = [12, 18, 24, 36, 48]

    prediction_horizons = [1, 2, 3, 4, 5]
    for (window_size, model) in models.items():
        scaler = scalers[window_size]
        seen_df = seen_dfs[window_size]
        #for prices get the close values of fuel df, but for last window_size values
        prices = fuel_df['close'].values[-window_size:]
        df_for_predict = fuel_df.iloc[-window_size-1:]
        first_price = df_for_predict['close'].iloc[0]
        df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
        df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

        # Predict
        prediction_free, prediction_restricted = predict(df_for_predict, model, scaler, seen_df, window_size, debug_statements=False)

        # Decode predictions into prices
        predicted_price_free = first_price * (1 + prediction_free / 100)
        predicted_price_restricted = first_price * (1 + prediction_restricted / 100)

        # Convert new predicted prices back to percentage changes using open_price
        predicted_pnl_free = (predicted_price_free - open_price) / open_price * 100
        predicted_pnl_restricted = (predicted_price_restricted - open_price) / open_price * 100

        predictions_free.append(predicted_price_free)
        predictions_restricted.append(predicted_price_restricted)
        predicted_pnls_free.append(predicted_pnl_free)
        predicted_pnls_restricted.append(predicted_pnl_restricted)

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
        'predictive_horizons': [1, 2, 3, 4, 5],
        'predicted_pnls_free': [float(x) for x in predicted_pnls_free],
        'predicted_pnls_restricted': [float(x) for x in predicted_pnls_restricted],
        # 'predicted_prices_free': [float(x) for x in predictions_free],
        # 'predicted_prices_restricted': [float(x) for x in predictions_restricted],
        'actual_pnls': [float(x) for x in actual_pnls],
        # 'actual_prices': [float(x) for x in actual_prices],
        'trained_on': train_range,
        'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]'
    })

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2023-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'
    train_hours = [2500, 3000,4000]
    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    df = add_features(df)

    plt.figure(figsize=(12, 8))
    correlation_matrix = df[features_to_use + ['close']].corr()
    sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    plt.title('Correlation Matrix of Features')
    plt.show()

    start_date = '2023-10-01 00:00:00'
    x=calculate_pct_change_and_anomalies(df)
    print(x)
    # exit()
    df = df[(df['timestamp'] >= start_date)]
    print(df.head(20))

    window_sizes = [12, 18, 24, 36, 48]
    models = {}
    scalers = {}
    seen_dfs = {}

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
                model, scaler, seen_df = train_lstm_model(df_for_initial_train, window_size, x[window_size])
                models[window_size] = model
                scalers[window_size] = scaler
                seen_dfs[window_size] =seen_df

            test_df = df[(df['timestamp'] > initial_train_end)]

            new_train_start = initial_train_start
            new_train_end = initial_train_end

            while True:
                response, continue_testing = test_instance(test_df, models, scalers, seen_dfs, train_range=f'[{new_train_start} -> {new_train_end}]', train_hours=f'{train_hour}')
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)

                iteration_count += 1
                if iteration_count % 10 == 0:
                    print('saving')
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_FEATURES_FOR_C_macd_hist_stoch_k_bol_b_percent_atr_vwap_adx_mfi_V2.csv', mode='a', header=False, index=False)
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
                    model, scaler, seen_df = train_lstm_model(df_for_train, window_size,x[window_size])
                    models[window_size] = model
                    scalers[window_size] = scaler
                    seen_dfs[window_size] = seen_df

                test_df = df[(df['timestamp'] > new_train_end)]

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_FEATURES_FOR_C_macd_hist_stoch_k_bol_b_percent_atr_vwap_adx_mfi_V2.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/NESTO_ADA_FEATURES_FOR_C_macd_hist_stoch_k_bol_b_percent_atr_vwap_adx_mfi_V2.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True