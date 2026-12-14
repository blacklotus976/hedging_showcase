import pickle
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
        #drop new column
        df.drop(columns=[f'pct_change_{h}'], inplace=True)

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
    print(f'df with features snapshot:\n{df.head()}')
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

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coin = 'ADA/USDT'
    start_date = '2022-12-01 00:00:00'
    end_date = '2025-03-31 23:59:59'

    train_hours = 10000  # Train for longer, not just 2500-4000

    df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    df = uiui.reverse_timestamp_conversion(df)
    start_date, _ = uiui.check_and_update_start_date(df, start_date)
    df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    df = add_features(df)



    start_date = '2023-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    x = calculate_pct_change_and_anomalies(df)
    print(x)
    df = df[(df['timestamp'] >= start_date)]
    print(df.head(20))

    window_sizes = [12, 18, 24, 36, 48]
    models = {}
    scalers = {}
    seen_dfs = {}

    printc(f'Running for {train_hours} hours training', 'yellow')
    try:
        counter_of_test_intervals = 0
        ranges = uiui.split_ranges(start_date, end_date, train_hours, 'hour')
        initial_train_end = df['timestamp'].iloc[-1]
        initial_train_start = uiui.subtract_time(initial_train_end, train_hours, 'hour')
        printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
        df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
        printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')

        for window_size in window_sizes:
            printc(f'Training model with window size {window_size}', 'green')
            model, scaler, seen_df = train_lstm_model(df_for_initial_train, window_size, x[window_size])
            models[window_size] = model
            scalers[window_size] = scaler
            seen_dfs[window_size] = seen_df

            # Save the model and scaler
            model.save(f'now_model_{window_size}.keras')
            with open(f'scaler{window_size}.pkl', 'wb') as f:
                pickle.dump(scaler, f)




    except Exception as e:
        printc(f'Error occurred: {e}', 'red')
