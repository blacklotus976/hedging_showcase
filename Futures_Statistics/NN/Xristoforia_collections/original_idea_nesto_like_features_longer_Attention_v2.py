import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from tensorflow.keras.layers import LSTM, Dense, Input, Dropout, Bidirectional, Attention
from sklearn.preprocessing import MinMaxScaler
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
# Custom Attention Layer
class AttentionLayer(tf.keras.layers.Layer):
    def __init__(self):
        super(AttentionLayer, self).__init__()

    def call(self, inputs):
        query, value = inputs, inputs
        scores = tf.matmul(query, value, transpose_b=True)  # Self-attention
        scores = tf.nn.softmax(scores, axis=-1)
        return tf.matmul(scores, value)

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



# features_to_use = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi']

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



def train_lstm_model(df, window_size, accepted_range):
    """
    Trains an LSTM model on percentage moves of close prices using a sliding window approach with Attention.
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

    # print(f'X SAMPLE:\n{X_samples[0]}\n mapped to Y TARGET:{y_samples[0]}')
    # print(f'X SAMPLE:\n{X_samples[-1]}\n mapped to Y TARGET:{y_samples[-1]}')
    X_data = np.array(X_samples)

    y_data = np.array(y_samples).reshape(-1, 1)

    x_scaler = MinMaxScaler(feature_range=(0, 1))
    y_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[2])).reshape(X_data.shape)
    y_data = y_scaler.fit_transform(y_data)

    # Define LSTM with Attention Model
    inputs = Input(shape=(window_size, X_data.shape[2]))
    lstm_out = Bidirectional(LSTM(64, return_sequences=True))(inputs)
    attention = AttentionLayer()(lstm_out)
    lstm_out2 = LSTM(32)(attention)
    drop = Dropout(0.2)(lstm_out2)
    output = Dense(1, activation='linear')(drop)

    model = Model(inputs, output)
    model.compile(optimizer='adam', loss='mse')
    model.fit(X_data, y_data, epochs=20, batch_size=64, verbose=0)

    # Train XGBoost on LSTM predictions
    lstm_predictions = model.predict(X_data, verbose=0).flatten().reshape(-1, 1)
    xgb_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.05)
    xgb_model.fit(lstm_predictions, y_data.ravel())  # XGBoost corrects LSTM predictions

    print(f'Training Complete. Denied: {denied}, Accepted: {accepted}')
    return model, x_scaler, y_scaler, xgb_model, seen_list
def predict(df, model, xgb_model, XSCALER, YSCALER, pct_changes_list, window_size=24, debug_statements=False):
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
        raise ValueError(f"Not enough data. Required: {window_size}, Available: {len(features)}")

    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))
    input_data = XSCALER.transform(input_data.reshape(-1, input_data.shape[2])).reshape(input_data.shape)

    if debug_statements:
        print(f'Using input: {input_data}')

    # Get LSTM Prediction (Scaled)
    lstm_pred_scaled = model.predict(input_data, verbose=0).flatten()[0]
    print(f'LSTM prediction (scaled):', lstm_pred_scaled)
    # Inverse Transform LSTM Prediction
    lstm_pred_unscaled = YSCALER.inverse_transform(np.array([[lstm_pred_scaled]])).flatten()[0]
    print(f'LSTM prediction (unscaled):', lstm_pred_unscaled)
    # XGBoost Correction (Uses Scaled LSTM Prediction)
    xgb_pred_scaled = xgb_model.predict(np.array([[lstm_pred_scaled]]))[0]
    print(f'XGBoost prediction (scaled):', xgb_pred_scaled)
    # Inverse Transform XGBoost Prediction
    xgb_pred_unscaled = YSCALER.inverse_transform(np.array([[xgb_pred_scaled]])).flatten()[0]
    print(f'XGBoost prediction (unscaled):', xgb_pred_unscaled)
    return lstm_pred_unscaled, xgb_pred_unscaled  # Return both LSTM and corrected XGBoost prediction


def test_instance(df_after_train, models, this_xgb_models, this_x_scalers, this_y_scalers, seen_dfs, train_range='rather not say', train_hours='unknown'):
    results = []
    window_sizes = [12, 18, 24, 36, 48]
    prediction_horizons = [1, 2, 3, 4, 5]

    # Use the first 48 hours as blank
    fuel_df = df_after_train.iloc[:49]
    actual_df = df_after_train.iloc[49:]

    while len(actual_df) >= 5:
        open_price = fuel_df['close'].iloc[-1]
        predictions_lstm = []
        predictions_xgb = []
        predicted_pnls_free = []
        predicted_pnls_restricted = []
        actual_prices = []
        actual_pnls = []

        for (window_size, model) in models.items():
            this_x_scaler = this_x_scalers[window_size]
            this_y_scaler = this_y_scalers[window_size]
            seen_df = seen_dfs[window_size]
            this_xgb_model = this_xgb_models[window_size]
            df_for_predict = fuel_df.iloc[-window_size - 1:]
            first_price = df_for_predict['close'].iloc[0]
            df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
            df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

            # Predict
            prediction1, prediction2 = predict(df_for_predict, model, this_xgb_model, this_x_scaler, this_y_scaler, seen_df, window_size,
                                                             debug_statements=True)

            # Decode predictions into prices
            predicted_price_lstm = first_price * (1 + prediction1 / 100)
            predicted_price_xgb = first_price * (1 + prediction2 / 100)

            # Convert new predicted prices back to percentage changes using open_price
            predicted_pnl_lstm = (predicted_price_lstm - open_price) / open_price * 100
            predicted_pnl_xgb = (predicted_price_xgb - open_price) / open_price * 100

            predictions_lstm.append(predicted_pnl_lstm)
            predictions_xgb.append(predicted_pnl_xgb)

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
            'predicted': [float(x) for x in predictions_lstm],
            'predicted_xgb': [float(x) for x in predictions_xgb],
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
    test_hours = 30*24  # Test for ~2 months before retraining

    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
    df = add_features(df)

    # plt.figure(figsize=(12, 8))
    # correlation_matrix = df[features_to_use].corr()
    # sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    # plt.title('Correlation Matrix of Features')
    # plt.show()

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
    xgb_models = {}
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

                model, x_scal, y_scal, xgb_mod, seen_df = train_lstm_model(df_for_initial_train, window_size, x[window_size])
                models[window_size] = model
                x_scalers[window_size] = x_scal
                y_scalers[window_size] = y_scal
                seen_dfs[window_size] = seen_df
                xgb_models[window_size] = xgb_mod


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
                        test_df, models, xgb_models, x_scalers, y_scalers, seen_dfs,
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
                    model, x_scal, y_scal, xgb_mod, seen_df = train_lstm_model(df_for_train, window_size, x[window_size])
                    models[window_size] = model
                    x_scalers[window_size] = x_scal
                    y_scalers[window_size] = y_scal
                    seen_dfs[window_size] = seen_df
                    xgb_models[window_size] = xgb_mod

                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_LDTM_ATTENTION_XGBOOST.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_LDTM_ATTENTION_XGBOOST.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True