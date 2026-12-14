import numpy as np
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.preprocessing import MinMaxScaler
from sklearn.utils import shuffle
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function
from Futures_Statistics.Wrappers import show_framework_status, printc
show_framework_status()

class NKFModel(nn.Module):
    def __init__(self, input_dim):
        super(NKFModel, self).__init__()
        self.lstm = nn.LSTM(input_dim, 64, batch_first=True)
        self.fc1 = nn.Linear(64, 32)
        self.fc2 = nn.Linear(32, 1)  # Predict a single value

    def forward(self, x):
        _, (hn, _) = self.lstm(x)
        x = self.fc1(hn[-1])
        x = torch.relu(x)
        x = self.fc2(x)
        return x


def train_nkfssm_model(dfs, window_size, columns_to_drop, normalizing_features, non_normalzing_features, accepted_range=None, step=2, window_sizes=[12,18,24,36,48],  forward_windows=[0,1,2,3,4], epochs=30, lr=0.0001):
    """
    Trains a Kalman Filter-based model using the LSTM-like data preparation.

    :param dfs: DataFrames containing market data.
    :param window_size: Number of past steps to use as input.
    :param epochs: Number of training epochs.
    :param lr: Learning rate.
    :return: Trained model and scalers.
    """
    # if accepted_range is not None: accepted_range = accepted_range['close']
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0

    min_len = min([len(df) for df in dfs])
    for df in (dfs):
        for i in range(window_size + 1, min_len - len(window_sizes) - 1, int(window_size / step)):

            window_df = df.iloc[i - window_size - 1:i]
            first_price = window_df['close'].iloc[0]
            first_row = window_df.iloc[0]
            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in non_normalzing_features+columns_to_drop:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

            if accepted_range is not None:

                if any(
                        x > accepted_range[-1] or x < accepted_range[0] for x in
                        window_df['pct_change'].values.tolist()):
                    denied += 1
                    # print(f'denying train because: {window_df["pct_change"].values.tolist()} was found out of range')
                    continue
                # if any(
                #         x > accepted_range[col][1] or x < accepted_range[col][0]
                #         for col in normalizing_features
                #         for x in window_df[col].values.tolist()
                # ):
                #     print(f'denying train because: {window_df[normalizing_features].values.tolist()} was found oout of range')
                #     denied += 1
                #     continue
                else:
                    accepted += 1

            window_df = window_df.drop(window_df.index[0])


            x_sample_df = window_df.drop(columns=columns_to_drop)
            X_samples.append(x_sample_df.values)

            y_value = None
            for z in window_sizes:
                if z == window_size:
                    y_value = df['close'].iloc[i + forward_windows[window_sizes.index(z)]]
                    break
            if y_value is None:
                raise ValueError(f"y_value not found for window size {window_size} in df.")
            y_samples.append((y_value - first_price) / first_price * 100)

            # if window_size == window_sizes[0]:
            #     y_samples.append((df['close'].iloc[i] - first_price) / first_price * 100)
            # elif window_size == window_sizes[1]:
            #     y_samples.append((df['close'].iloc[i + 1] - first_price) / first_price * 100)
            # elif window_size == window_sizes[2]:
            #     y_samples.append((df['close'].iloc[i + 2] - first_price) / first_price * 100)
            # elif window_size == window_sizes[3]:
            #     y_samples.append((df['close'].iloc[i + 3] - first_price) / first_price * 100)
            # elif window_size == window_sizes[4]:
            #     y_samples.append((df['close'].iloc[i + 4] - first_price) / first_price * 100)


    #
    # for x in X_samples:
    #     if x.isin([np.inf, -np.inf]).any() or x.isna().any():
    #         printc(f"Found NaN or Inf in {x}!!!", 'red')
    #         # raise ValueError(f"Found NaN or Inf in column '{column}' of DataFrame for coin: {coin}!!!")


    X_data = np.array(X_samples)  # (samples, timesteps, features)
    y_data = np.array(y_samples).reshape(-1, 1)  # Reshape to (samples, 1)
    X_data, y_data = shuffle(X_data, y_data, random_state=42)

    # Scale X_data
    x_scaler = MinMaxScaler(feature_range=(0, 1))
    X_data_shape = X_data.shape  # Save shape before reshaping
    X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data_shape[2])).reshape(X_data_shape)

    # Scale y_data separately
    y_scaler = MinMaxScaler(feature_range=(0, 1))
    y_data = y_scaler.fit_transform(y_data)

    # Convert to tensors
    X_train = torch.tensor(X_data, dtype=torch.float32)
    Y_train = torch.tensor(y_data, dtype=torch.float32)

    # Define the model
    model = NKFModel(X_data.shape[2])
    optimizer = optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    # Train the model
    for epoch in range(epochs):
        optimizer.zero_grad()
        output = model(X_train)
        loss = loss_fn(output, Y_train)
        loss.backward()
        optimizer.step()
        # if epoch % 5 == 0:
        #     print(f'Epoch {epoch}, Loss: {loss.item()}')

    if accepted_range is not None: printc(f'Accepted: {accepted}, Denied: {denied}, Train rate acceptance success : {accepted/(accepted+denied)*100}', 'blue')
    # predictions = model.predict(X_data, verbose=0).flatten().reshape(-1, 1)
    # xgb_model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, learning_rate=0.001)
    # xgb_model.fit(predictions, y_data.ravel())  # XGBoost corrects LSTM predictions
    return model, x_scaler, y_scaler


def predict(df, model, x_scaler, y_scaler, columns_to_drop=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'], window_size=12, debug_statements=False):
    """
    Predicts the next pct_change value.

    :param df: DataFrame with historical data.
    :param model: Trained model.
    :param x_scaler: Scaler used for X features.
    :param y_scaler: Scaler used for y target (pct_change).
    :param window_size: Number of past rows used for prediction.
    :param debug_statements: Whether to print debugging info.
    :return: Predicted next row's pct_change (inverse transformed).
    """
    # Drop irrelevant columns (keep only features used in training)
    df = df.drop(columns=columns_to_drop, errors='ignore')

    features = df.values

    if len(features) < window_size:
        raise ValueError(f"Not enough data to create a window of size {window_size}. Available: {len(features)}")

    # Get last `window_size` rows
    input_data = features[-window_size:]

    # Normalize input using X scaler
    input_data = x_scaler.transform(input_data)
    input_data = torch.tensor(input_data, dtype=torch.float32).unsqueeze(0)  # Add batch dimension

    # Predict next row's y value (scaled)
    pred_scaled = model(input_data).detach().numpy()

    # Ensure correct shape
    pred_scaled = pred_scaled.squeeze(0)  # Remove batch dimension if exists
    pred_scaled = pred_scaled.reshape(-1, 1)  # Ensure 2D shape for y_scaler inverse transform

    # Inverse transform the predicted pct_change value
    pred_pct_change = y_scaler.inverse_transform(pred_scaled).flatten()[0]  # Extract single value

    if debug_statements:
        print(f"Predicted Next pct_change (Inverse Transformed): {pred_pct_change}")

    return pred_pct_change


def NKFSSM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    def test_instance(dfs_after_train, models, x_scalers, y_scalers, columns_to_NOT_normalize, columns_to_drop,
                      train_range='rather not say', train_hours='unknown', window_sizes=[12, 18, 24, 36, 48], forward_windows=[0,1,2,3,4]):
        results = []
        prediction_horizons = [x+1 for x in forward_windows]

        fuel_dfs = [df_after_train.iloc[:window_sizes[-1]+1] for df_after_train in dfs_after_train]
        actual_dfs = [df_after_train.iloc[window_sizes[-1]+1:] for df_after_train in dfs_after_train]

        pbar = tqdm(total=len(dfs_after_train[0])*len(dfs_after_train) / len(window_sizes), desc='Testing NKFSSM')
        for i in range(len(fuel_dfs)):
            print(f'for coin : {ff.get_coin_from_index(fuel_dfs[i]["coin"].iloc[0])}')
            fuel_df = fuel_dfs[i]
            actual_df = actual_dfs[i]


            while len(actual_df) >= prediction_horizons[-1]:

                open_price = fuel_df['close'].iloc[-1]

                pbar.update(1)
                predictions = []

                actual_prices = []
                actual_pnls = []

                for window_size in window_sizes:

                    this_normal_model = models[window_size]
                    this_xscaler = x_scalers[window_size]
                    df_for_predict = fuel_df.iloc[-window_size - 1:]
                    first_price = df_for_predict['close'].iloc[0]
                    # df_for_predict.drop(columns=columns_to_drop, inplace=True, errors='ignore')

                    first_row = df_for_predict.iloc[0]

                    # Normalize all features with the value of the first row
                    for column in df_for_predict.columns:
                        if column not in columns_to_NOT_normalize+dropping_features:
                            # print(f'predict: normalized column {column}')
                            df_for_predict[column] = (df_for_predict[column] - first_row[column]) / first_row[
                                column] * 100


                    df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
                    df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

                    prediction = preldict(df_for_predict, this_normal_model, this_xscaler, y_scalers[window_size],window_size=window_size, columns_to_drop=columns_to_drop)


                    predicted_price = first_price * (1 + prediction / 100)
                    predicted_pnl = (predicted_price - open_price) / open_price * 100
                    predictions.append(predicted_pnl)

                    # Get actual prices and PnLs
                    actual_price=None
                    for z in window_sizes:
                        if z == window_size:
                            actual_price = actual_df['close'].iloc[forward_windows[window_sizes.index(z)]]

                    if actual_price is None:
                        raise ValueError(f"Actual price not found for window size {window_size} in actual_df.")

                    actual_pnl = (actual_price - open_price) / open_price * 100
                    actual_pnls.append(actual_pnl)
                    actual_prices.append(actual_price)

                results.append({
                    'train_hours': train_hours,
                    'fuel_hours': window_sizes,
                    'predictive_horizons': prediction_horizons,
                    'predictions': predictions,
                    'actual_pnls': [float(x) for x in actual_pnls],
                    'trained_on': train_range,
                    'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]',
                    'for_coin': features_function.get_coin_from_index(fuel_df['coin'].iloc[0]),
                })

                # Move the first price to the end
                fuel_df = pd.concat([fuel_df, actual_df.iloc[:5]])
                actual_df = actual_df.iloc[5:]

        pbar.close()
        print(pd.DataFrame(results))
        return pd.DataFrame(results), True

    all_features = ['open','high', 'low', 'close', 'volume', 'coin', 'timestamp', 'macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi', 'hour', 'is_weekend', 'day_of_week', 'is_asia_session', 'is_eu_session', 'is_us_session', 'fgi_value', 'max_pct_change_up', 'max_pct_change_down', 'HH', 'HL', 'LH', 'LL', 'bullish_engulfing', 'bearish_engulfing', 'hammer', 'inverted_hammer', 'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross']
    normalizing_features = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi',]
    non_normalizing_fetures = ['coin', 'hour', 'is_weekend', 'day_of_week', 'is_asia_session', 'is_eu_session', 'is_us_session', 'fgi_value', 'max_pct_change_up', 'max_pct_change_down', 'HH', 'HL', 'LH', 'LL',  'bullish_engulfing', 'bearish_engulfing', 'hammer', 'inverted_hammer', 'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross']
    dropping_features = ['open','high', 'low', 'close', 'volume', 'timestamp',]
    # features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    window_sizes = [12,24,48,72,96,120,144,168] #TODO FIGURE THIS OUT
    forward_sizes = [0, 1, 2, 3, 4,5,6,7]
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT', 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'DOGE/USDT']
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-02-27 23:59:59'

    train_hours = [10000] #[15000]  # Train for longer, not just 2500-4000
    test_hours = 30 * 24  # Test for ~2 months before retraining


    dfs = {}
    for coin in coins_to_use:
        df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
        df = uiui.reverse_timestamp_conversion(df)
        printc(f'Showcasing end of df for coin: {coin}\n{df.tail(5)}', 'blue')
        # start_date, _ = uiui.check_and_update_start_date(df)
        df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        for column in df.columns:
            if column in ['open', 'high', 'low', 'close', 'volume']:
                df[column] = df[column].astype(float)
        printc(f'applying indicators', 'blue')
        df = ff.add_features(df, all_features, add_meta_features=True)
        df['coin'] = ff.get_coins_index(coin)
        printc(f'Showcasing end of df with features for coin: {coin}\n{df.tail(5)}', 'blue')
        dfs[coin] = df

    example_df = dfs[coins_to_use[0]]


    # plt.figure(figsize=(12, 8))
    # correlation_matrix = df[features_to_use].corr()
    # sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    # plt.title('Correlation Matrix of Features')
    # plt.show()

    start_date = '2024-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    start_date = uiui.subtract_time(start_date, train_hours[0], 'hour')

    anomalies = []

    # Calculate anomalies for each DataFrame
    for x in dfs.values():
        # anomalies.append(ff.calculate_pct_change_and_anomalies(x, normalizing_features, horizons=window_sizes))
        anomalies.append(ff.calculate_pct_change_and_anomalies(x, horizons=window_sizes))
    print(anomalies)
    new_anomalies = {}
    for ws in window_sizes:
        new_anomalies[ws] = [min(x[ws][0] for x in anomalies), max(x[ws][1] for x in anomalies)]

    print(new_anomalies)
    # Initialize a dictionary to store aggregated thresholds
    # aggregated_anomalies = {h: {col: (float('inf'), float('-inf')) for col in normalizing_features} for h in window_sizes}
    # print(aggregated_anomalies)
    # Iterate through the anomalies list to aggregate thresholds
    # for anomaly_dict in anomalies:
    #     for window_size, columns in anomaly_dict.items():
    #         for column, (low, high) in columns.items():
    #             current_low, current_high = aggregated_anomalies[window_size][column]
    #             aggregated_anomalies[window_size][column] = (
    #                 min(current_low, low),  # Update the lowest threshold
    #                 max(current_high, high)  # Update the highest threshold
    #             )
    import matplotlib.pyplot as plt
    import seaborn as sns
    for coin in coins_to_use:
        df = dfs[coin]
        plt.figure(figsize=(12, 8))
        features_for_correlation = normalizing_features + non_normalizing_fetures
        correlation_matrix = df[features_for_correlation].corr()
        sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
        plt.title(f'Correlation Matrix of Features for coin: {features_function.get_coin_from_index(df["coin"].iloc[0])}')
        plt.show()

    # print(aggregated_anomalies)

    # for coin, df in dfs.items():
    #     for column in df.columns:
    #         if df[column].isin([np.inf, -np.inf]).any() or df[column].isna().any():
    #             printc(f"Found NaN or Inf in column '{column}' of DataFrame for coin: {coin}!!!", 'red')
    #             # raise ValueError(f"Found NaN or Inf in column '{column}' of DataFrame for coin: {coin}!!!")

    # for coin, df in dfs.items():
    #     # Count rows before dropping
    #     rows_before = len(df)
    #     # Replace infinite values with NaN
    #     df.replace([np.inf, -np.inf], np.nan, inplace=True)
    #     # Drop rows with NaN values
    #     df.dropna(inplace=True)
    #     # Count rows after dropping
    #     rows_after = len(df)
    #     # Calculate how many rows were dropped
    #     rows_dropped = rows_before - rows_after
    #     printc(f"Dropped {rows_dropped} rows with infinite or NaN values for coin: {coin}", 'yellow')





    models = {}
    xscalers = {}
    yscalers = {}



    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            counter_of_test_intervals = 0

            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            dfs_for_this_train = []
            for coin in coins_to_use:
                df = dfs[coin]
                df = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
                dfs_for_this_train.append(df)

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                model, x_scaler, y_scaler = train_nkfssm_model(dfs=dfs_for_this_train, window_size=window_size, columns_to_drop=dropping_features, normalizing_features=normalizing_features, non_normalzing_features=non_normalizing_fetures, accepted_range=new_anomalies[window_size], window_sizes=window_sizes, forward_windows=forward_sizes)
                models[window_size] = model
                xscalers[window_size] = x_scaler
                yscalers[window_size] = y_scaler


            # test_range = uiui.split_ranges(initial_train_end, df['timestamp'].iloc[-1], test_hours, 'hour')[0]
            # test_start, test_end = test_range
            # printc(f'Test range configured for : [{test_start}->{test_end}]!!!', color='blue')
            # test_df = df[(df['timestamp'] >= test_start) & (df['timestamp'] <= test_end)]
            new_train_start = initial_train_start
            new_train_end = initial_train_end
            while True:
                test_range = uiui.split_ranges(new_train_end, example_df['timestamp'].iloc[-1], test_hours, 'hour')
                test_range = test_range[0]
                test_start, test_end = test_range
                printc(
                    f'Train range configured for : [{new_train_start}->{new_train_end} and Test range configured for [{test_start}->{test_end}]!!!',
                    color='blue')
                test_dfs = [x[(x['timestamp'] >= test_start) & (x['timestamp'] <= test_end)] for x in dfs.values()]
                response, continue_testing = test_instance(
                    dfs_after_train=test_dfs, models=models,
                    x_scalers=xscalers,y_scalers=yscalers,
                    train_range=f'[{new_train_start} -> {new_train_end}]',
                    train_hours=f'{train_hour}', window_sizes=window_sizes, forward_windows=forward_sizes,
                    columns_to_NOT_normalize=non_normalizing_fetures,
                    columns_to_drop=dropping_features,
                )
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)
                printc(f'Finished testing..., moving train range...')

                new_train_end = test_end
                if new_train_end >= example_df['timestamp'].iloc[-1]:
                    printc(f'Train doesn\'t fit, so we end test here...', color='red')
                    break
                temp = uiui.split_ranges(example_df['timestamp'].iloc[0], example_df['timestamp'].iloc[-1],
                                         test_hours, 'hour')
                rangee = temp[counter_of_test_intervals]
                _, new_train_start = rangee
                counter_of_test_intervals += 1

                dfs_for_this_train = []
                for coin in coins_to_use:
                    df = dfs[coin]
                    df = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
                    dfs_for_this_train.append(df)

                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    model, x_scaler, y_scaler = train_nkfssm_model(dfs=dfs_for_this_train, window_size=window_size,
                                                                   columns_to_drop=dropping_features,
                                                                   normalizing_features=normalizing_features,
                                                                   non_normalzing_features=non_normalizing_fetures,
                                                                   accepted_range=new_anomalies[window_size],
                                                                   window_sizes=window_sizes, forward_windows=forward_sizes)
                    models[window_size] = model
                    xscalers[window_size] = x_scaler
                    yscalers[window_size] = y_scaler

                large_df.to_csv(
                    'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NKFSSM_allcoins.csv',
                    mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv(
                'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/NKFSSM_allcoins.csv',
                mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True


NKFSSM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST()

