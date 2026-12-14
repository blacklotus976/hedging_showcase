import numpy as np
import pandas as pd
import talib
from matplotlib import pyplot as plt
import seaborn as sns
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
from sklearn.preprocessing import MinMaxScaler
import tensorflow
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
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
def add_bjordum(df, short_window=50, long_window=200, volume_spike=1.2):
    df['short_ma'] = df['close'].rolling(window=short_window).mean()
    df['long_ma'] = df['close'].rolling(window=long_window).mean()
    df['volume_ma'] = df['volume'].rolling(window=short_window).mean()
    volume_spike = df['volume'] > (df['volume_ma'] * volume_spike)
    df['price_deviation'] = (df['close'] - df['long_ma']) / df['long_ma'] * 100
    overbought_condition = df['price_deviation'] > 2
    oversold_condition = df['price_deviation'] < -2
    df['bullish_signal_bjo'] = (df['close'] > df['long_ma']) & oversold_condition & volume_spike
    df['bearish_signal_bjo'] = (df['close'] < df['long_ma']) & overbought_condition & volume_spike
    df.drop(columns=['short_ma', 'long_ma', 'volume_ma', 'price_deviation'], inplace=True)
    return df

def calculate_bjorgum_key_levels(df, left=20, right=15, n_piv=4, atr_len=30, mult=0.5, per=5):
    atr = df['high'].rolling(atr_len).max() - df['low'].rolling(atr_len).min()
    atr = atr.rolling(atr_len).mean()
    pivot_high = df['high'].rolling(left).max().rolling(right).min()
    pivot_low = df['low'].rolling(left).min().rolling(right).max()
    band = np.minimum(atr * mult, df['close'] * per / 100)
    high_zone = pivot_high + band
    low_zone = pivot_low - band
    df['bullish_signal_bjokl'] = (df['close'] > high_zone)
    df['bearish_signal_bjokl'] = (df['close'] < low_zone)
    return df
def add_volatility(df, window=20):
    """
    Adds volatility (standard deviation of returns) to the DataFrame.
    """
    df['volatility'] = df['close'].pct_change().rolling(window=window).std() * 100
    return df

def adaptive_trend_finder_strategy(df):
    df['upper_line'] = df['close'].rolling(window=10).mean() + df['close'].rolling(window=10).std() * 2
    df['lower_line'] = df['close'].rolling(window=10).mean() - df['close'].rolling(window=10).std() * 2
    df['bullish_crossover_atf'] = df['close'] > df['upper_line']
    df['bearish_crossover_atf'] = df['close'] < df['lower_line']
    df.drop(columns=['upper_line', 'lower_line'], inplace=True)
    return df

def laguerre_multi_filter(df):
    df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3
    gammas = [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]
    for i, gamma in enumerate(gammas):
        l0 = (1 - gamma) * df['hlc3'] + gamma * df['hlc3'].shift(1)
        l1 = -gamma * l0 + l0.shift(1) + gamma * l0.shift(1)
        l2 = -gamma * l1 + l1.shift(1) + gamma * l1.shift(1)
        l3 = -gamma * l2 + l2.shift(1) + gamma * l2.shift(1)
        df[f'laguerre_{i + 1}'] = (l0 + 2 * l1 + 2 * l2 + l3) / 6
    df['avg_laguerre'] = df[[f'laguerre_{i + 1}' for i in range(18)]].mean(axis=1)
    df['signal'] = np.where(df['avg_laguerre'] > df['avg_laguerre'].shift(1), 'bullish', 'bearish')
    df['bullish_crossover_lmf'] = np.where(df['signal'] == 'bullish', 1, 0)
    df['bearish_crossover_lmf'] = np.where(df['signal'] == 'bearish', 1, 0)
    df.drop(columns=['hlc3', 'avg_laguerre', 'signal'], inplace=True)
    for i in range(len(gammas)):
        df.drop(columns=[f'laguerre_{i + 1}'], inplace=True)
    return df
def detect_flags(df, tolerance=0.02):
    """
    Detects Flag and Pennant patterns in OHLC data.

    :param df: DataFrame containing 'high', 'low', and 'close' prices.
    :param tolerance: Float, the percentage tolerance for flag pattern lines.
    :return: DataFrame with 'flag_pattern' column (boolean) indicating pattern occurrence.
    """
    df['flag_pattern'] = False

    for i in range(3, len(df) - 3):  # Enough data for flag/pennant detection
        highs = df['high'].iloc[i - 3:i + 1]
        lows = df['low'].iloc[i - 3:i + 1]
        closes = df['close'].iloc[i - 3:i + 1]

        # Detect Bull Flag (downward sloping channel after an upward price move)
        if closes.is_monotonic_increasing and highs.is_monotonic_decreasing and lows.is_monotonic_decreasing:
            df.at[df.index[i], 'flag_pattern'] = 'bull_flag'

        # Detect Bear Flag (upward sloping channel after a downward price move)
        elif closes.is_monotonic_decreasing and highs.is_monotonic_increasing and lows.is_monotonic_increasing:
            df.at[df.index[i], 'flag_pattern'] = 'bear_flag'

    return df

def detect_triangle(df, tolerance=0.02):
    """
    Detects Ascending, Descending, and Symmetrical Triangles in OHLC data.

    :param df: DataFrame containing 'high' and 'low' prices.
    :param tolerance: Float, the percentage tolerance for defining converging lines.
    :return: DataFrame with boolean columns indicating pattern occurrence.
    """
    # Initialize columns
    df['ascending_triangle'] = False
    df['descending_triangle'] = False
    df['symmetrical_triangle'] = False

    for i in range(3, len(df) - 3):  # Ensure enough data for pattern detection
        highs = df['high'].iloc[i - 3:i + 1]
        lows = df['low'].iloc[i - 3:i + 1]

        # Check for ascending triangle (higher lows, flat highs)
        if np.isclose(highs.max(), highs.min(), atol=tolerance * highs.max()) and lows.is_monotonic_increasing:
            df.at[df.index[i], 'ascending_triangle'] = True

        # Check for descending triangle (lower highs, flat lows)
        elif np.isclose(lows.max(), lows.min(), atol=tolerance * lows.max()) and highs.is_monotonic_decreasing:
            df.at[df.index[i], 'descending_triangle'] = True

        # Check for symmetrical triangle (lower highs, higher lows)
        elif highs.is_monotonic_decreasing and lows.is_monotonic_increasing:
            df.at[df.index[i], 'symmetrical_triangle'] = True

    return df
def detect_head_and_shoulders(df, tolerance=0.02, min_head_height=0.03):
    """
    Detects the Head and Shoulders pattern in OHLC data.

    :param df: DataFrame containing 'high', 'low', and 'close' prices.
    :param tolerance: Float, the percentage tolerance for shoulder height similarity.
    :param min_head_height: Float, the minimum percentage height difference between the head and the shoulders.
    :return: DataFrame with 'head_and_shoulders' column (boolean) indicating pattern occurrence.
    """
    df['head_and_shoulders'] = False

    for i in range(2, len(df) - 3):  # Ensure we have enough data for the pattern
        # Extract potential shoulder, head, and right shoulder points
        left_shoulder_high = df['high'].iloc[i - 2]
        head_high = df['high'].iloc[i]
        right_shoulder_high = df['high'].iloc[i + 2]

        left_low = df['low'].iloc[i - 2]  # Neckline on left side
        right_low = df['low'].iloc[i + 2]  # Neckline on right side

        # Ensure head is significantly higher than the shoulders
        if head_high > left_shoulder_high and head_high > right_shoulder_high:
            shoulder_diff = abs(left_shoulder_high - right_shoulder_high) / head_high
            head_neck_diff = (head_high - max(left_low, right_low)) / head_high

            # Validate shoulder symmetry and minimum head-neck difference
            if shoulder_diff < tolerance and head_neck_diff > min_head_height:
                # Check price drops below neckline after right shoulder (confirmation)
                post_right_prices = df['close'].iloc[i + 2:i + 5]
                neckline = max(left_low, right_low)  # Taking the higher of the two lows

                if all(price < neckline for price in post_right_prices):
                    df.at[df.index[i], 'head_and_shoulders'] = True

    return df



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
    if 'bjo' in features_to_use: df = add_bjordum(df)
    if 'bjokl' in features_to_use: df = calculate_bjorgum_key_levels(df)
    if 'atf' in features_to_use: df = adaptive_trend_finder_strategy(df)
    if 'lmf' in features_to_use: df = laguerre_multi_filter(df)
    if 'double_top' in features_to_use: df['double_top'] = talib.CDLDOJI(df['open'], df['high'], df['low'], df['close'])
    if 'double_bottom' in features_to_use: df['double_bottom'] = talib.CDLDRAGONFLYDOJI(df['open'], df['high'], df['low'], df['close'])
    if 'head_and_shoulders' in features_to_use: df = detect_head_and_shoulders(df)
    if 'triangle' in features_to_use: df = detect_triangle(df)
    if 'flag' in features_to_use: df = detect_flags(df)
    return df

class TransformerModel(nn.Module):
    def __init__(self, input_dim, d_model=64, nhead=4, num_layers=2, dropout=0.1):
        super(TransformerModel, self).__init__()
        self.embedding = nn.Linear(input_dim, d_model)
        self.positional_encoding = nn.Parameter(torch.zeros(1, 500, d_model))  # Max seq length
        self.transformer = nn.Transformer(d_model=d_model, nhead=nhead, num_encoder_layers=num_layers, dropout=dropout)
        self.fc = nn.Linear(d_model, 1)

    def forward(self, src):
        src = self.embedding(src) + self.positional_encoding[:, :src.size(1), :]
        output = self.transformer.encoder(src)
        output = self.fc(output[:, -1, :])  # Take last output
        return output


# def train_transformer_model(df, window_size, accepted_range, batch_size=32, epochs=10, lr=0.001):
def train_transformer_model(df, window_size, accepted_range, batch_size=64, epochs=20, lr=0.0005):
    # Initialize scalers
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    y_scaler = MinMaxScaler(feature_range=(0, 1))

    X_samples = []
    y_samples = []
    seen_list = []
    accepted = 0
    denied = 0

    for i in range(window_size + 1, len(df) - 4):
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

        y_samples.append(y_value)
        seen_list.append(y_value)
    # Convert to numpy arrays
    X_data = np.array(X_samples)
    y_data = np.array(y_samples).reshape(-1, 1)

    # Scale inputs and targets
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)
    y_data = y_scaler.fit_transform(y_data)

    # Convert to torch tensors
    X_tensor = torch.tensor(X_data, dtype=torch.float32)
    y_tensor = torch.tensor(y_data, dtype=torch.float32)

    # Create DataLoader
    dataset = TensorDataset(X_tensor, y_tensor)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # Define Transformer model
    input_dim = X_tensor.shape[2]
    model = TransformerModel(input_dim=input_dim)
    optimizer = optim.Adam(model.parameters(), lr=lr)

    ####### SELECT LOSS FUNCTION #######
    # Option 1: Binary Cross-Entropy Loss (for directional accuracy)
    # criterion = nn.BCEWithLogitsLoss()

    # Option 2: Hinge Loss (SVM-style classification, uncomment to use)
    # criterion = nn.
    criterion = nn.MSELoss()
    # criterion = nn.CTCLoss()
    ####################################

    # Training loop
    pbar = tqdm.tqdm(range(epochs), desc='Training model')
    for epoch in range(epochs):
        for batch_X, batch_y in dataloader:
            optimizer.zero_grad()
            predictions = model(batch_X)
            loss = criterion(predictions, batch_y)
            loss.backward()
            optimizer.step()
        pbar.update(1)

    if CLEAN_DATA:
        print(f'Model denied {denied} trains over total {denied + accepted} due to extreme values')
        print(f'Total train success : {accepted / (accepted + denied) * 100}%')


    return model, x_scaler, y_scaler, seen_list


def predict(this_df, model, feature_scaler, target_scaler, pct_changes_list, window_size, debug_statements=False):
    if isinstance(pct_changes_list, pd.DataFrame):
        pct_changes_list = pct_changes_list['pct_change'].values.tolist()

    # Drop unnecessary columns
    this_df = this_df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp', 'pct_change'], errors='ignore')
    features_np = this_df.values[-window_size:]

    # Scale features before passing them to the model
    features_np = feature_scaler.transform(features_np)
    features = torch.tensor(features_np, dtype=torch.float32).unsqueeze(0)

    # Get the model's prediction
    prediction = model(features).item()

    if debug_statements:
        print(f'Predicted (scaled): {prediction}')

    # Ensure the prediction is a 2D array before inverse transforming
    prediction = np.array([[prediction]])
    prediction = target_scaler.inverse_transform(prediction)[0][0]

    if debug_statements:
        print(f'Predicted (inverse-transformed): {prediction}')

    def find_most_similar(prediction, pct_changes_list):
        similarities = np.abs(pct_changes_list - prediction)
        most_similar = pct_changes_list[np.argmin(similarities)]
        return most_similar


    most_similar = find_most_similar(prediction, pct_changes_list)

    return prediction, most_similar  # Keeping your return structure



def test_instance(df_after_train, models, x_scalers, y_scalers, seen_dfs, train_range='rather not say', train_hours='unknown'):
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
        predicted_pnls_restricted = []
        actual_prices = []
        actual_pnls = []

        for (window_size, model) in models.items():
            this_xscaler = x_scalers[window_size]
            this_yscaler = y_scalers[window_size]
            seen_df = seen_dfs[window_size]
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
            prediction_free, prediction_restricted = predict(df_for_predict, model, this_xscaler, this_yscaler, seen_df, window_size,
                                                             debug_statements=True)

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
            'predictive_horizons': prediction_horizons,
            'predicted_pnls_free': [float(x) for x in predicted_pnls_free],
            'predicted_pnls_restricted': [float(x) for x in predicted_pnls_restricted],
            'actual_pnls': [float(x) for x in actual_pnls],
            'trained_on': train_range,
            'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]',
            'comments': special_cooment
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
    xscalers = {}
    yscalers = {}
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
                model,  x_scaler, y_scaler, seen_df = train_transformer_model(df_for_initial_train, window_size, x[window_size])
                models[window_size] = model
                xscalers[window_size] = x_scaler
                yscalers[window_size] = y_scaler
                seen_dfs[window_size] = seen_df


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
                        test_df, models, xscalers, yscalers, seen_dfs,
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
                    tensorflow.keras.backend.clear_session()
                    model, x_scaler, y_scaler, seen_df = train_transformer_model(df_for_train, window_size, x[window_size])
                    models[window_size] = model
                    xscalers[window_size] = x_scaler
                    yscalers[window_size] = y_scaler

                    seen_dfs[window_size] = seen_df

                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_TIMESERIES_GPT.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NESTO_ADA_FEATURES_LONG_TEST_10K_1440_log_returns_macd_hist_stochk_atr_adx_mfi_TIMESERIES_GPT.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True