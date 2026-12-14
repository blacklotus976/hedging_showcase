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
import torch

import torch.optim as optim
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import MinMaxScaler
from sklearn.utils import shuffle
from pytorch_forecasting.data import TimeSeriesDataSet, NaNLabelEncoder
from pytorch_forecasting import TemporalFusionTransformer, Baseline
from pytorch_lightning import Trainer

from pytorch_forecasting.metrics import CrossEntropy
import pytorch_lightning as pl

show_framework_status()
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

CLEAN_DATA=True
# Custom Attention Layer


def calculate_pct_change_and_anomalies(df, horizons=[12, 18, 24, 36, 48]):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """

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

class TFTLightningModule(pl.LightningModule):
    def __init__(self, tft_model, learning_rate=0.00005):
        super().__init__()
        self.tft_model = tft_model
        self.learning_rate = learning_rate

    def forward(self, x):
        return self.tft_model(x)

    def training_step(self, batch, batch_idx):
        x, y = batch
        # Extract the tensor from the Output object
        output = self.tft_model(x)
        y_pred = output["prediction"]  # Extract predictions from the output dictionary
        loss = self.tft_model.loss(y_pred, y)
        self.log("train_loss", loss)
        return loss

    def configure_optimizers(self):
        return torch.optim.Adam(self.parameters(), lr=self.learning_rate)


def train_tft_model(train_dfs, window_size, accepted_range, batch_size=128, epochs=25, lr=0.00005, window_sizes=[12, 18, 24, 36, 48]):
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    min_len = min([len(df) for df in train_dfs])
    for df in train_dfs:
        print(f"Length of {df['coin'].iloc[0]}: {len(df)}")

    X_samples = []
    y_samples = []
    group_ids = []
    time_indices = []
    accepted = 0
    denied = 0

    for df_id, df in enumerate(train_dfs):
        time_counter = 0
        for i in range(window_size + 1, min_len - 4, int(window_size / 2)):
            window_df = df.iloc[i - window_size - 1:i].copy()
            first_row = window_df.iloc[0]
            first_price = first_row['close']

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

            if window_size == window_sizes[0]:
                y_value = (df['close'].iloc[i] - first_price) / first_price * 100
            elif window_size == window_sizes[1]:
                y_value = (df['close'].iloc[i + 1] - first_price) / first_price * 100
            elif window_size == window_sizes[2]:
                y_value = (df['close'].iloc[i + 2] - first_price) / first_price * 100
            elif window_size == window_sizes[3]:
                y_value = (df['close'].iloc[i + 3] - first_price) / first_price * 100
            elif window_size == window_sizes[4]:
                y_value = (df['close'].iloc[i + 4] - first_price) / first_price * 100

            if y_value > 2:
                label = 0  # BUY
            elif y_value < -2:
                label = 1  # SELL
            else:
                label = 2  # HOLD

            y_samples.append(label)
            group_ids.append(df_id)
            time_indices.append(np.arange(time_counter, time_counter + window_size))
            time_counter += window_size

    X_data = np.array(X_samples)
    y_data = np.array(y_samples)
    X_data, y_data = shuffle(X_data, y_data, random_state=42)
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)

    flattened_data = []
    for i in range(len(X_data)):
        for t in range(window_size):
            flattened_data.append({
                "group": group_ids[i],
                "time_idx": time_indices[i][t],
                "target": y_data[i],
                **{f"feat_{j}": X_data[i, t, j] for j in range(X_data.shape[2])}
            })

    df_train = pd.DataFrame(flattened_data)

    dataset = TimeSeriesDataSet(
        df_train,
        time_idx="time_idx",
        target="target",
        group_ids=["group"],
        max_encoder_length=window_size,
        max_prediction_length=1,
        static_categoricals=[],
        time_varying_known_reals=[f"feat_{j}" for j in range(X_data.shape[2])],
        time_varying_unknown_reals=[],
        target_normalizer=NaNLabelEncoder(),
        allow_missing_timesteps=True
    )

    train_dataloader = dataset.to_dataloader(train=True, batch_size=batch_size)

    from pytorch_forecasting.models.temporal_fusion_transformer.tuning import optimize_hyperparameters

    # Wrap in LightningModule manually
    tft_model = TemporalFusionTransformer.from_dataset(
        dataset,
        learning_rate=lr,
        hidden_size=16,
        attention_head_size=1,
        dropout=0.1,
        loss=CrossEntropy(),
        log_interval=5,
        log_val_interval=1
    )

    # Create lightning module wrapper (this is the actual model Trainer accepts)
    lightning_module = TFTLightningModule(tft_model, learning_rate=lr)



    trainer = pl.Trainer(
        max_epochs=epochs,
        enable_model_summary=True,
        gradient_clip_val=0.1,
        logger=False,
        enable_checkpointing=False
    )

    trainer.fit(lightning_module, train_dataloader)

    return tft_model, x_scaler


def predict_tft(this_df, model, x_scaler, window_size):
    this_df = this_df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp', 'pct_change'], errors='ignore')
    features_np = this_df.values[-window_size:]

    if features_np.shape[0] != window_size:
        raise ValueError(f"Expected {window_size} rows, got {features_np.shape[0]}")

    features_np = x_scaler.transform(features_np)

    # Create encoder part
    encoder_data = pd.DataFrame({
        "group": 0,
        "time_idx": list(range(window_size)),
        "target": 0,  # dummy
        **{f"feat_{j}": features_np[:, j] for j in range(features_np.shape[1])},
    })

    # Add a decoder row (just one step into the future)
    decoder_data = pd.DataFrame({
        "group": [0],
        "time_idx": [window_size],
        "target": [0],
        **{f"feat_{j}": [features_np[-1, j]] for j in range(features_np.shape[1])},  # reuse last value
    })

    full_data = pd.concat([encoder_data, decoder_data], ignore_index=True)

    predict_dataset = TimeSeriesDataSet(
        full_data,
        time_idx="time_idx",
        target="target",
        group_ids=["group"],
        max_encoder_length=window_size,
        max_prediction_length=1,
        static_categoricals=[],
        time_varying_known_reals=[f"feat_{j}" for j in range(features_np.shape[1])],
        time_varying_unknown_reals=[],
        target_normalizer=NaNLabelEncoder(),
        allow_missing_timesteps=True
    )

    predict_dataloader = predict_dataset.to_dataloader(train=False, batch_size=1)

    prediction_output = model.predict(predict_dataloader, mode="raw", return_x=True, return_index=True)

    # Access internal parts
    raw_pred = prediction_output.output.prediction
    x = prediction_output.x
    index = prediction_output.index

    # if hasattr(prediction_output, "output"):
    #     raw_pred = prediction_output.output.prediction
    # else:
    #     raw_pred = prediction_output[0]

    probs = raw_pred[0].softmax(dim=-1).squeeze().detach().numpy()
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


def test_instance(df_after_train, models, x_scalers, train_range='rather not say', train_hours='unknown', window_sizes = [12, 18, 24, 36, 48]):
    results = []
    prediction_horizons = [1, 2, 3, 4, 5]

    # Use the first 48 hours as blank
    fuel_df = df_after_train.iloc[:window_sizes[-1]+1]
    actual_df = df_after_train.iloc[window_sizes[-1]+1:]

    while len(actual_df) >= 5:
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
            prediction_response = predict_tft(df_for_predict, model, this_xscaler, window_size)
            prediction_class = prediction_response['predicted_class']

            prediction_confidence = prediction_response['confidence']
            class_predictions.append(prediction_class)
            probs_predictions.append(prediction_confidence)
            # Decode predictions into prices


            # Get actual prices and PnLs
            if window_size == window_sizes[0]:
                actual_price = actual_df['close'].iloc[0]
            elif window_size == window_sizes[1]:
                actual_price = actual_df['close'].iloc[1]
            elif window_size == window_sizes[2]:
                actual_price = actual_df['close'].iloc[2]
            elif window_size == window_sizes[3]:
                actual_price = actual_df['close'].iloc[3]
            elif window_size == window_sizes[4]:
                actual_price = actual_df['close'].iloc[4]

            actual_pnl = (actual_price - open_price) / open_price * 100
            actual_pnls.append(actual_pnl)
            actual_prices.append(actual_price)

        results.append({
            'train_hours': train_hours,
            'fuel_hours': window_sizes,
            'predictive_horizons': prediction_horizons,
            'predictions': class_predictions,
            'actual_pnls': [float(x) for x in actual_pnls],
            'predictions_probs': probs_predictions,
            'trained_on': train_range,
            'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]',
        })

        # Move the first price to the end
        fuel_df = pd.concat([fuel_df, actual_df.iloc[:5]])
        actual_df = actual_df.iloc[5:]

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True

if __name__ == "__main__":
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT']#, 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT']

    coin = 'ADA/USDT'
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'

    train_hours = [15000]  # Train for longer, not just 2500-4000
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
    window_sizes = [50, 100, 150, 200, 250]
    x = calculate_pct_change_and_anomalies(df_target, horizons=window_sizes)
    print(x)

    df_target = df_target[(df_target['timestamp'] >= start_date)]
    print(df_target.head(20))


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
                model,  x_scaler = train_tft_model(dfs_for_this_train, window_size, x[window_size], window_sizes=window_sizes)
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
                        train_hours=f'{train_hour}', window_sizes=window_sizes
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
                    model, x_scaler = train_tft_model(dfs_for_this_train, window_size, x[window_size], window_sizes=window_sizes)
                    models[window_size] = model



                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/TFT_VERBAL_OUTPUT_15KTRAIN_ADA_ONLY_LARGER_WINDOW_SIZES.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/TFT_VERBAL_OUTPUT_15KTRAIN_ADA_ONLY_LARGER_WINDOW_SIZES.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True