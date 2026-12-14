import numpy as np
from tqdm import tqdm
from Futures_Statistics.Wrappers import printc
from sklearn.preprocessing import MinMaxScaler
import xgboost as xgb
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
from sklearn.utils import shuffle

##################################################CUSTOM TiDE VERSION 0##################################################
# class TiDE(nn.Module):
#     def __init__(self, input_dim, hidden_dim, output_dim, num_layers=2):
#         super(TiDE, self).__init__()
#         self.hidden_dim = hidden_dim
#
#         # Input Encoding (MLP Layers)
#         self.input_mlp = nn.Sequential(
#             nn.Linear(input_dim, hidden_dim),
#             nn.ReLU(),
#             nn.Linear(hidden_dim, hidden_dim)
#         )
#
#         # Temporal Memory (Recurrent Connections)
#         self.temporal_memory = nn.GRU(hidden_dim, hidden_dim, num_layers, batch_first=True)
#
#         # Output Decoding
#         self.output_mlp = nn.Sequential(
#             nn.Linear(hidden_dim, hidden_dim),
#             nn.ReLU(),
#             nn.Linear(hidden_dim, output_dim)
#         )
#
#     def forward(self, x):
#         x = self.input_mlp(x)  # Feature Extraction
#         x, _ = self.temporal_memory(x)  # Sequence Modeling
#         x = self.output_mlp(x[:, -1, :])  # Predict next time step
#         return x
########################################################################################################################





##################################################CUSTOM TiDE VERSION 2##################################################
class PositionalEncoding(nn.Module):
    def __init__(self, hidden_dim, max_len=5000):
        super(PositionalEncoding, self).__init__()
        self.encoding = torch.zeros(max_len, hidden_dim)
        position = torch.arange(0, max_len).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, hidden_dim, 2) * -(torch.log(torch.tensor(10000.0)) / hidden_dim))
        self.encoding[:, 0::2] = torch.sin(position * div_term)
        self.encoding[:, 1::2] = torch.cos(position * div_term)
        self.encoding = self.encoding.unsqueeze(0)

    def forward(self, x):
        return x + self.encoding[:, :x.size(1), :]

class AttentionBlock(nn.Module):
    def __init__(self, hidden_dim):
        super(AttentionBlock, self).__init__()
        self.query = nn.Linear(hidden_dim, hidden_dim)
        self.key = nn.Linear(hidden_dim, hidden_dim)
        self.value = nn.Linear(hidden_dim, hidden_dim)

    def forward(self, x):
        q = self.query(x)
        k = self.key(x)
        v = self.value(x)
        attention_weights = F.softmax(torch.bmm(q, k.transpose(1, 2)) / (x.size(-1) ** 0.5), dim=-1)
        return torch.bmm(attention_weights, v)

class TiDE(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim, num_layers=2, dropout_rate=0.2):
        super(TiDE, self).__init__()
        self.hidden_dim = hidden_dim

        # Linear layer to project input to hidden_dim
        self.input_projection = nn.Linear(input_dim, hidden_dim)

        # Positional Encoding
        self.positional_encoding = PositionalEncoding(hidden_dim)

        # Input Encoding (MLP Layers with Layer Normalization and Dropout)
        self.input_mlp = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.LayerNorm(hidden_dim),
            nn.Dropout(dropout_rate),
            nn.Linear(hidden_dim, hidden_dim)
        )

        # Attention Block
        self.attention = AttentionBlock(hidden_dim)

        # Output Decoding (MLP Layers with Layer Normalization and Dropout)
        self.output_mlp = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.LayerNorm(hidden_dim),
            nn.Dropout(dropout_rate),
            nn.Linear(hidden_dim, output_dim)
        )

    def forward(self, x):
        # Project input to hidden_dim
        x = self.input_projection(x)

        # Apply Positional Encoding
        x = self.positional_encoding(x)

        # Input MLP with Skip Connection
        x_encoded = self.input_mlp(x)
        x = x + x_encoded  # Skip connection

        # Attention Block with Skip Connection
        x_attention = self.attention(x)
        x = x + x_attention  # Skip connection

        # Output MLP
        x = self.output_mlp(x[:, -1, :])  # Predict next time step
        return x
#########################################################################################################################

def train_core(X_samples, y_samples, debug_statements, epochs=30, lr=0.0005):
    X_data = np.array(X_samples)
    y_data = np.array(y_samples).reshape(-1, 1)
    X_data, y_data = shuffle(X_data, y_data, random_state=42)
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    y_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[2])).reshape(X_data.shape)
    y_data = y_scaler.fit_transform(y_data)
    input_dim = X_data.shape[2]
    hidden_dim = 64
    output_dim = 1
    model = TiDE(input_dim, hidden_dim, output_dim)
    optimizer = optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    X_train = torch.tensor(X_data, dtype=torch.float32)
    y_train = torch.tensor(y_data, dtype=torch.float32)
    pbar = tqdm(total=epochs, desc='Training TiDE', unit='epoch')
    for epoch in range(epochs):
        optimizer.zero_grad()
        output = model(X_train)
        loss = loss_fn(output.squeeze(), y_train.squeeze())
        loss.backward()
        optimizer.step()
        pbar.update(1)
        if epoch % 5 == 0:
            if debug_statements: printc(f'At: TiDE/train_tide_model: Epoch {epoch}, Loss: {loss.item()}',
                                        color='yellow')
    pbar.close()

    lstm_predictions = output.detach().numpy().flatten().reshape(-1, 1)
    xgb_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.001)
    xgb_model.fit(lstm_predictions, y_data.ravel())
    return model, x_scaler, y_scaler, xgb_model

def train_tide_model(dfs, window_size, accepted_range, step=2, window_sizes=[12,18,24,36,48], forward_windows=[0,1,2,3,4],debug_statements=False, epochs=30, lr=0.0005):
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0
    min_len = min([len(df) for df in dfs])
    for df in (dfs):
        for i in range(window_size + 1, min_len - len(window_sizes)-1, int(window_size / step)):
            window_df = df.iloc[i - window_size - 1:i]
            first_price = window_df['close'].iloc[0]

            first_row = window_df.iloc[0]
            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100
            if accepted_range is not None:
                if any(
                    x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
                    denied += 1
                    continue
            else:
                accepted += 1

            window_df = window_df.drop(window_df.index[0])

            x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'])
            X_samples.append(x_sample_df.values)

            for x in window_sizes:
                if x == window_size:
                    y_samples.append((df['close'].iloc[i+forward_windows[window_sizes.index(x)]] - first_price) / first_price * 100)
                    break

            # if window_size == window_sizes[0]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[0]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[1]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[1]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[2]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[2]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[3]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[3]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[4]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[4]] - first_price) / first_price * 100)

    return train_core(X_samples, y_samples, debug_statements, epochs=epochs, lr=lr)

def train_tide_model_multiple_timeframes(original_dfs, current_train_range, window_size, features_to_use, accepted_range, step=2, window_sizes=[12,18,24,36,48], forward_windows=[0,1,2,3,4], debug_statements=False, epochs=30, lr=0.0005):
    for original_df in original_dfs:
        for column in original_df.columns:
            if column not in ['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp']:
                raise ValueError(f"At: train_tide_model_multiple_timeframes: DataFrame columns must be ['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp']. External column found: {column}")
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0
    skipped = 0
    all_dfs_for_train = list()
    for original_df in original_dfs:
        # minute_df = original_df.copy()
        # minute_df = ff.add_features(minute_df, features_to_use)
        # minute_df = minute_df[(minute_df['timestamp']>=current_train_range[0]) & (minute_df['timestamp']<=current_train_range[1])]
        # print(f'{minute_df.head(5)}\n{minute_df.tail(5)}\n\n\n')
        # all_dfs_for_train.append(minute_df)
        hourly_df = original_df.copy()
        hourly_df = hourly_df[hourly_df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        hourly_df = ff.add_features(hourly_df, features_to_use)
        hourly_df = hourly_df[(hourly_df['timestamp']>=current_train_range[0]) & (hourly_df['timestamp']<=current_train_range[1])]
        # print(f'{hourly_df.head(5)}\n{hourly_df.tail(5)}\n\n\n')
        all_dfs_for_train.append(hourly_df)
        # five_minute_df = original_df.copy()
        # five_mins_values = ['00', '05', '10', '15', '20', '25', '30', '35', '40', '45', '50', '55']
        # five_minute_df = five_minute_df[five_minute_df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] in five_mins_values)]
        # five_minute_df = ff.add_features(five_minute_df, features_to_use)
        # five_minute_df = five_minute_df[(five_minute_df['timestamp']>=current_train_range[0]) & (five_minute_df['timestamp']<=current_train_range[1])]
        # print(f'{five_minute_df.head(5)}\n{five_minute_df.tail(5)}\n\n\n')
        # all_dfs_for_train.append(five_minute_df)
        fifteen_minute_df = original_df.copy()
        fifteen_mins_values = ['00', '15', '30', '45']
        fifteen_minute_df = fifteen_minute_df[fifteen_minute_df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] in fifteen_mins_values)]
        fifteen_minute_df = ff.add_features(fifteen_minute_df, features_to_use)
        fifteen_minute_df = fifteen_minute_df[(fifteen_minute_df['timestamp']>=current_train_range[0]) & (fifteen_minute_df['timestamp']<=current_train_range[1])]
        # print(f'{fifteen_minute_df.head(5)}\n{fifteen_minute_df.tail(5)}\n\n\n')
        all_dfs_for_train.append(fifteen_minute_df)
        thirty_minute_df = original_df.copy()
        thirty_mins_values = ['00', '30']
        thirty_minute_df = thirty_minute_df[thirty_minute_df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] in thirty_mins_values)]
        thirty_minute_df = ff.add_features(thirty_minute_df, features_to_use)
        thirty_minute_df = thirty_minute_df[(thirty_minute_df['timestamp']>=current_train_range[0]) & (thirty_minute_df['timestamp']<=current_train_range[1])]
        # print(f'{thirty_minute_df.head(5)}\n{thirty_minute_df.tail(5)}\n\n\n')
        all_dfs_for_train.append(thirty_minute_df)

    total_iterations = sum(
        max(0, (len(df) - window_size - len(window_sizes) - 1) // int(window_size / step))
        for df in all_dfs_for_train
    )

    # Initialize tqdm with the correct total
    pbar = tqdm(total=total_iterations, desc='Training a MultiTiDE')

    for df in all_dfs_for_train:
        for i in range(window_size + 1, len(df) - len(window_sizes)-1, int(window_size/step)):
            window_df = df.iloc[i - window_size - 1:i]

            first_price = window_df['close'].iloc[0]

            first_row = window_df.iloc[0]
            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100
            if accepted_range is not None:
                if any(x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
                    denied += 1
                    continue
                else:
                     accepted+=1
            else:
                accepted += 1

            window_df = window_df.drop(window_df.index[0])
            x_sample_df = window_df.drop(columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'])
            if x_sample_df.isnull().values.any():
                skipped += 1
                continue
            X_samples.append(x_sample_df.values)

            for x in window_sizes:
                if x == window_size:
                    y_samples.append((df['close'].iloc[i+forward_windows[window_sizes.index(x)]] - first_price) / first_price * 100)
                    break


            # if window_size == window_sizes[0]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[0]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[1]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[1]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[2]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[2]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[3]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[3]] - first_price) / first_price * 100)
            # elif window_size == window_sizes[4]:
            #     y_samples.append((df['close'].iloc[i+forward_windows[4]] - first_price) / first_price * 100)
            pbar.update(1)

    pbar.close()
    printc(f'At: train_tide_model_multiple_timeframes: Accepted: {accepted}, Denied: {denied}, Skipped: {skipped}. Out of total {accepted+denied+skipped}, {accepted/(accepted+denied+skipped)*100 if accepted+denied+skipped!=0 else 0} where accepted, {denied/(accepted+denied+skipped)*100 if accepted+denied+skipped!=0 else 0} where denied, {skipped/(accepted+denied+skipped)*100 if accepted+denied+skipped!=0 else 0} where skipped,', color='yellow')
    return train_core(X_samples, y_samples, debug_statements, epochs=epochs, lr=lr)

def predict_tide(model, xgb_model, X_input, y_scaler):
    X_input = torch.tensor(X_input, dtype=torch.float32)
    tide_pred = model(X_input).detach().numpy().flatten()[0]
    tide_pred_unscaled = y_scaler.inverse_transform(np.array([[tide_pred]])).flatten()[0]
    xgb_pred = xgb_model.predict(np.array([[tide_pred]]))[0]
    xgb_pred_unscaled = y_scaler.inverse_transform(np.array([[xgb_pred]])).flatten()[0]
    return tide_pred_unscaled, xgb_pred_unscaled

def predict(df, model, xgb_model, XSCALER, YSCALER, window_size=24, debug_statements=False):
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'], errors='ignore')
    features = df.values
    if len(features) < window_size:
        raise ValueError(
            f"Not enough data to create a window of size {window_size}. Available data size: {len(features)}")

    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))
    input_data = XSCALER.transform(input_data.reshape(-1, input_data.shape[2])).reshape(input_data.shape)
    if debug_statements:
        print(f'Using input: {input_data}')
    tide_pred_unscaled, xgb_pred_unscaled = predict_tide(model, xgb_model, input_data, YSCALER)
    if debug_statements:
        print(f'TiDE prediction (unscaled): {tide_pred_unscaled}')
        print(f'XGBoost prediction (unscaled): {xgb_pred_unscaled}')

    return tide_pred_unscaled, xgb_pred_unscaled


def TiDE_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    import pandas as pd
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    pd.set_option('display.colheader_justify', 'left')
    pd.set_option('display.precision', 7)
    pd.set_option('display.max_colwidth', None)
    from Futures_Statistics.Services import UiUiTheAnalyser as uiui
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function
    def test_instance(df_after_train, models, this_xgb_models, this_x_scalers, this_y_scalers,
                      train_range='rather not say', train_hours='unknown', window_sizes=[12, 18, 24, 36, 48]):
        results = []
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

                this_xgb_model = this_xgb_models[window_size]
                df_for_predict = fuel_df.iloc[-window_size - 1:]
                first_price = df_for_predict['close'].iloc[0]
                df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
                df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

                # Predict
                prediction1, prediction2 = predict(df_for_predict, model, this_xgb_model, this_x_scaler, this_y_scaler,
                                                   window_size,
                                                   debug_statements=False)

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


    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT', 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT']

    coin = 'ADA/USDT'
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'

    train_hours = [20000]  # Train for longer, not just 2500-4000
    test_hours = 30*24  # Test for ~2 months before retraining


    original_df_target = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
    original_df_target = uiui.reverse_timestamp_conversion(original_df_target)
    start_date, _ = uiui.check_and_update_start_date(original_df_target, start_date)
    df_target = original_df_target[original_df_target['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
    # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
    df_target = ff.add_features(df_target, colums=features_to_use)
    df_target = df_target[(df_target['timestamp'] >= start_date)]

    original_dfs = {}
    dfs_for_Train = {}
    for coin in coins_to_use:
        df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
        df = uiui.reverse_timestamp_conversion(df)
        # start_date, _ = uiui.check_and_update_start_date(df)
        original_dfs[coin] = df
        df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        # df = df[df['timestamp'].apply(lambda x: (x.split(' ')[0]).split(':')[1] == '00')]
        df = ff.add_features(df, colums=features_to_use)
        dfs_for_Train[coin] = df

    # plt.figure(figsize=(12, 8))
    # correlation_matrix = df[features_to_use].corr()
    # sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    # plt.title('Correlation Matrix of Features')
    # plt.show()

    start_date = '2024-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    start_date = uiui.subtract_time(start_date, 10000, 'hour')


    x = features_function.calculate_pct_change_and_anomalies(df_target)
    print(x)


    print(df.head(20))

    # window_sizes = [12, 18, 24, 36, 48]
    window_sizes = [50,100,150,200,250]
    models = {}
    x_scalers = {}
    y_scalers = {}
    xgb_models = {}


    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            counter_of_test_intervals = 0

            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            original_Dfs_for_initial_train = []
            for coin in coins_to_use:
                df = original_dfs[coin]
                # df = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
                original_Dfs_for_initial_train.append(df)
            # df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            printc(f'Initial train contains {len(original_Dfs_for_initial_train[0])} rows', 'blue')

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                model, x_scal, y_scal, xgb_mod = train_tide_model_multiple_timeframes(original_dfs=original_Dfs_for_initial_train, current_train_range=[initial_train_start, initial_train_end], window_size=window_size, accepted_range=x[window_size], features_to_use=features_to_use, window_sizes=window_sizes)
                models[window_size] = model
                x_scalers[window_size] = x_scal
                y_scalers[window_size] = y_scal
                xgb_models[window_size] = xgb_mod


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
                        test_df, models, xgb_models, x_scalers, y_scalers,
                        train_range=f'[{new_train_start} -> {new_train_end}]',
                        train_hours=f'{train_hour}',
                        window_sizes=window_sizes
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

                # df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                original_Dfs_for_train = []
                for coin in coins_to_use:
                    df = original_dfs[coin]
                    # df = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                    original_Dfs_for_train.append(df)


                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    model, x_scal, y_scal, xgb_mod = train_tide_model_multiple_timeframes(
                        original_dfs=original_Dfs_for_initial_train, current_train_range=[new_train_start, new_train_end], window_size=window_size,
                        accepted_range=x[window_size], features_to_use=features_to_use, window_sizes=window_sizes)

                    models[window_size] = model
                    x_scalers[window_size] = x_scal
                    y_scalers[window_size] = y_scal
                    xgb_models[window_size] = xgb_mod

                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/MultiTiDETest_allCoins.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/MultiTiDETest_allCoins.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

# TiDE_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST()