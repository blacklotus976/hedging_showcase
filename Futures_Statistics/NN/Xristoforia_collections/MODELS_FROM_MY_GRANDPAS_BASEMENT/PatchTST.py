import warnings

import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from sklearn.utils import shuffle
import numpy as np
from torch.utils.data import DataLoader, random_split
from sklearn.preprocessing import MinMaxScaler
import copy
from tqdm import tqdm
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function
import torch
from torch.utils.data import Dataset

class PatchTSTDataset(Dataset):
    def __init__(self, X, Y, num_features):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.Y = torch.tensor(Y, dtype=torch.float32)
        self.num_features = num_features  # Number of features in predictions

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        X_item = self.X[idx]
        Y_item = self.Y[idx]

        # Ensure Y_item has the correct shape
        Y_item = Y_item.unsqueeze(-1)  # Add feature dimension: [seq_len, 1]
        Y_item = Y_item.expand(-1, self.num_features)  # Expand to [seq_len, num_features]

        return X_item, Y_item

from transformers import PatchTSTConfig, PatchTSTForPrediction
from torch.utils.data import DataLoader
from torch.optim import Adam
from torch.nn import MSELoss

def train_patchtst_core_hf(X_data, Y_data, epochs=100, val_split=0.2):

    print(f'Training Note: \nTrained in {X_data[0].columns} features')
    X_data = np.array(X_data)
    Y_data = np.array(Y_data).reshape(-1, 1)  # Ensure 2D shape (n_samples, 1)

    X_data, Y_data = shuffle(X_data, Y_data, random_state=42)

    # Scaling
    scaler_X = MinMaxScaler()
    scaler_y = MinMaxScaler()

    n_samples, seq_len, n_features = X_data.shape
    print(f'n_samples: {n_samples}, seq_len: {seq_len}, n_features: {n_features}')
    X_scaled = scaler_X.fit_transform(X_data.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)
    Y_scaled = scaler_y.fit_transform(Y_data)

    # Dataset and dataloader
    full_dataset = PatchTSTDataset(X_scaled, Y_scaled, num_features=n_features)
    val_size = int(val_split * len(full_dataset))
    train_size = len(full_dataset) - val_size
    train_dataset, val_dataset = random_split(full_dataset, [train_size, val_size])

    dataloader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    val_dataloader = DataLoader(val_dataset, batch_size=32)

    # Model config
    config = PatchTSTConfig(
        num_input_channels=n_features,
        context_length=seq_len,
        patch_length=16,
        patch_stride=8,
        d_model=96,
        num_attention_heads=8,
        num_hidden_layers=3,
        attention_dropout=0.1,
        ff_dropout=0.1,
        positional_dropout=0.1,
        head_dropout=0.1,
        prediction_length=Y_scaled.shape[1],
        num_targets=Y_scaled.shape[1],
    )
    model = PatchTSTForPrediction(config)

    optimizer = Adam(model.parameters(), lr=0.00005)
    loss_fn = MSELoss()

    # Training loop setup
    best_val_loss = float('inf')
    best_train_loss = float('inf')
    best_epoch = -1
    best_model_state = None
    train_losses = []
    val_losses = []

    for epoch in tqdm(range(epochs), desc="Training PatchTST"):
        model.train()
        epoch_train_loss = 0

        for X_batch, Y_batch in dataloader:
            optimizer.zero_grad()
            output = model(X_batch)
            predictions = output.prediction_outputs
            loss = loss_fn(predictions, Y_batch)
            loss.backward()
            optimizer.step()
            epoch_train_loss += loss.item()

        avg_train_loss = epoch_train_loss / len(dataloader)
        train_losses.append(avg_train_loss)

        model.eval()
        epoch_val_loss = 0
        with torch.no_grad():
            for X_val, Y_val in val_dataloader:
                val_output = model(X_val)
                val_predictions = val_output.prediction_outputs
                val_loss = loss_fn(val_predictions, Y_val)
                epoch_val_loss += val_loss.item()

        avg_val_loss = epoch_val_loss / len(val_dataloader)
        val_losses.append(avg_val_loss)

        # tqdm.write(f"Epoch {epoch + 1}/{epochs} | Train Loss: {avg_train_loss:.4f} | Val Loss: {avg_val_loss:.4f}")

        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            best_train_loss = avg_train_loss
            best_epoch = epoch
            best_model_state = copy.deepcopy(model.state_dict())
            # tqdm.write("New best model found (validation loss improved)")

    # Restore best model
    model.load_state_dict(best_model_state)

    # Final summary
    print("\nTraining completed.")
    print(f"Best Epoch: {best_epoch + 1} | Train Loss: {best_train_loss:.6f} | Val Loss: {best_val_loss:.6f}")

    return model, scaler_X, scaler_y




def train_patchTST(dfs, window_size, forward_size, columns_to_drop, normalizing_features, non_normalzing_features, accepted_range=None, step='custom'):
    """
    Trains a TSMixer-based model.

    :param dfs: DataFrames containing market data.
    :param window_size: Number of past steps to use as input.
    :param columns_to_drop: Columns to drop from the DataFrame.
    :param normalizing_features: Features to normalize.
    :param non_normalzing_features: Features to keep as is.
    :param accepted_range: Range of acceptable values for the target variable.
    :param step: Step size for moving the window.

    :...
    :return: Trained model and scalers.
    """
    if step=='custom':
        step = max(5, window_size // 10)

    # if accepted_range is not None: accepted_range = accepted_range['close']
    X_samples = []
    y_samples = []
    accepted = 0
    denied = 0
    nan_denied = 0
    all_accepted = 0

    min_len = min([len(df) for df in dfs])
    for df in (dfs):
        for i in range(window_size + 1, min_len - window_size - 1, int(window_size / step)):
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
                    continue
                else:
                    accepted += 1

            window_df = window_df.drop(window_df.index[0])

            x_sample_df = window_df.drop(columns=columns_to_drop)
            x_sample_df = window_df.drop(columns=columns_to_drop)
            if x_sample_df.isna().any().any() or x_sample_df.isin([np.inf, -np.inf]).any().any():
                for _, row in x_sample_df.iterrows():
                    for column in x_sample_df.columns:
                        if np.isnan(row[column]):
                            nan_denied += 1
                            printc(f'\tTraining logs, found Nan or Inf value here:\n{x_sample_df}', 'red')
                            continue
                        if np.isinf(row[column]):
                            # Find the largest absolute value in the column, ignoring inf and NaN
                            largest_value = x_sample_df[column][
                                ~x_sample_df[column].isin([np.inf, -np.inf, np.nan])].abs().max()
                            if np.isposinf(row[column]):
                                x_sample_df.at[_, column] = 10 * largest_value
                            elif np.isneginf(row[column]):
                                x_sample_df.at[_, column] = -10 * largest_value
            else:
                X_samples.append(x_sample_df)#.values)
                all_accepted+=1

            y_value = df['close'].iloc[i]
            y_samples.append((y_value - first_price) / first_price * 100)


    if accepted_range is not None: printc(f'TSMixer train on window_size: {window_size}: \n\tAccepted: {accepted}, Denied: {denied}, Train rate acceptance success : {accepted / (accepted + denied) * 100}', color='blue')
    printc(f'Denied due to NaN or Inf values: {nan_denied}, total nan acceptance: {(all_accepted)/(all_accepted+nan_denied)*100}%', color='blue')


    return train_patchtst_core_hf(X_samples, y_samples)

def predict(df, model, window_size, x_scaler, y_scaler, columns_to_drop, debug_statements=True):
    """
    Predicts the future price change using a trained PatchTST model.

    :param df: A DataFrame of the latest market data.
    :param model: Trained PatchTST model.
    :param window_size: Number of past timesteps to use.
    :param x_scaler: Fitted MinMaxScaler for X.
    :param y_scaler: Fitted MinMaxScaler for Y.
    :param columns_to_NOT_normalize: Features to skip normalization.
    :param columns_to_drop: Features to drop entirely.
    :param debug_statements: Whether to print debug logs.
    :return: Unscaled prediction (e.g., percentage price change).
    """

    # Extract the most recent `window_size` rows
    recent_df = df.tail(window_size).copy()
    print(f'incoming features :\n{recent_df}')


    # Drop specified columns
    recent_df = recent_df.drop(columns=columns_to_drop)

    print(f'recent df after dropping necessary columns :\n{recent_df}')

    # Sanity check for NaN/Inf
    if recent_df.isna().any().any() or recent_df.isin([np.inf, -np.inf]).any().any():
        print(recent_df)
        warnings.warn("Input contains NaN or infinite values.")
        for _,row in recent_df.iterrows():
            for column in recent_df.columns:
                if np.isnan(row[column]):
                    return None
                if np.isinf(row[column]):
                    # Find the largest absolute value in the column, ignoring inf and NaN
                    largest_value = recent_df[column][~recent_df[column].isin([np.inf ,-np.inf, np.nan])].abs().max()
                    if np.isposinf(row[column]):
                        recent_df.at[_, column] = 10 * largest_value
                    elif np.isneginf(row[column]):
                        recent_df.at[_, column] = -10 * largest_value

    # Reshape and scale
    x_input = recent_df.values.reshape(1, window_size, -1)
    n_features = x_input.shape[2]
    x_scaled = x_scaler.transform(x_input.reshape(-1, n_features)).reshape(1, window_size, n_features)

    # Convert to torch tensor
    x_tensor = torch.tensor(x_scaled, dtype=torch.float32)

    # Forward pass
    model.eval()
    with torch.no_grad():
        output = model(x_tensor)
        y_pred_scaled = output.prediction_outputs.numpy().flatten()

    # Unscale the prediction
    y_pred_unscaled = y_scaler.inverse_transform(y_pred_scaled.reshape(-1, 1)).flatten()[0]

    if debug_statements:
        print(f"Scaled prediction: {y_pred_scaled}")
        print(f"Unscaled prediction: {y_pred_unscaled}")

    return y_pred_unscaled


def PatchTST_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    def test_instance(original_dfs_of_default_timeframe, test_start, test_hours, models, x_scalers, y_scalers, columns_to_NOT_normalize, columns_to_drop, coins_to_use, timeframes=[1,2,3,4,5], train_range='rather not say', train_hours=0, window_size=75):
        print(f'test start: {test_start} and test hours: {test_hours}')
        attempts = int(test_hours / max(timeframes))
        results = []
        pbar = tqdm(total=attempts, desc="Testing", unit="attempt")
        for i in range(1, attempts+1):
            pbar.update(1)
            current_test_start = uiui.add_time(timestamp=test_start, n=(i-1)*max(timeframes), mode='hour')
            predictions = {}
            actual_pnls = {}
            print(f'For attempt : {i}/{attempts} we have start: {current_test_start}')




            for timeframe in timeframes:
                this_model = models[timeframe]
                this_xscaler = x_scalers[timeframe]
                this_yscaler = y_scalers[timeframe]

                for coin in coins_to_use:
                    # print(f'for coin {coin} and timeframe {timeframe}')

                    #FOR FUEL
                    this_df = original_dfs_of_default_timeframe[coin].copy()
                    # print(f'Before reformating, this df is:\n{this_df.tail(5)}')
                    if timeframe !=1:
                        this_df = this_df.iloc[::timeframe]
                    else:
                        this_df = this_df.copy()
                    this_df = ff.add_features(this_df, all_features, add_meta_features=True, show_progress=False, window=timeframes[-1])
                    this_df = this_df[this_df['timestamp'] <= current_test_start]
                    # print(f'after reformating, this df is:\n{this_df.tail(5)}')

                    fuel_df=this_df.iloc[-window_size-1:].reset_index(drop=True)
                    printc(f'[DEBUG LOGS IN TESTING:]\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(fuel_df)}', 'blue')
                    # print(f'debug logs, fuel df [{window_size} last values] selected:\n{fuel_df}')
                    if fuel_df.isna().any().any():
                        printc(f'Fuel df contains nan values', 'red')
                        printc(f'Fuel df:\n{fuel_df}', 'red')



                    #FOR ACTUAL
                    this_df1 = original_dfs_of_default_timeframe[coin].copy()
                    this_df1 = this_df1[this_df1['timestamp'] > current_test_start]
                    actual_df=this_df1.iloc[:max(timeframes)].reset_index(drop=True)
                    print(f'[DEBUG LOGS IN TESTING:]\n\tactual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(actual_df)}')
                    # print(f'debug logs, actual df selected:\n{actual_df}')

                    # printc(f'Test logs:\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]}', 'blue')
                    # printc(f'Test logs:\n\tActual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]}', 'blue')
                    open_price = fuel_df['close'].iloc[-1]
                    first_price = fuel_df['close'].iloc[0]
                    first_row = fuel_df.iloc[0]
                    printc(f'printing fuel df to detect nan or inf values left by accident [BEFORE NORMALIZING]:\n{fuel_df}')

                    for column in fuel_df.columns:
                        if column not in columns_to_NOT_normalize+columns_to_drop:
                            print(f'Normalizing column : {column}')
                            fuel_df[column] = (fuel_df[column] - first_row[column]) / first_row[column] * 100


                    fuel_df['pct_change'] = (fuel_df['close'] - first_price) / first_price * 100
                    fuel_df = fuel_df.drop(fuel_df.index[0])  # Drop the first row
                    prediction = predict(df=fuel_df, model=this_model, window_size=window_size, x_scaler=this_xscaler, y_scaler=this_yscaler, columns_to_NOT_normalize=columns_to_NOT_normalize, columns_to_drop=columns_to_drop, debug_statements=False)
                    predicted_price = first_price * (1 + prediction / 100)
                    predicted_pnl = (predicted_price - open_price) / open_price * 100
                    predictions[(coin, timeframe)] = predicted_pnl

                    # Calculate actual PnL
                    actual_price = actual_df['close'].iloc[timeframe-1]
                    actual_pnl = (actual_price - open_price) / open_price * 100
                    actual_pnls[(coin, timeframe)] = actual_pnl

                    # print(f'Debug logs: predicted vs actual :{predicted_pnl} vs {actual_pnl} for coin: {coin} and timeframe: {timeframe}')

            # After exiting the inner loops
            reshaped_predictions = {coin: [predictions[(coin, timeframe)] for timeframe in timeframes] for coin in
                                    coins_to_use}
            reshaped_actual_pnls = {coin: [actual_pnls[(coin, timeframe)] for timeframe in timeframes] for coin in
                                    coins_to_use}

            for coin in coins_to_use:
                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'predictions': reshaped_predictions[coin],
                    'actual_pnls': [float(x) for x in reshaped_actual_pnls[coin]],
                    'trained_on': train_range,
                    'fueled on': f'{fuel_df['timestamp'].iloc[0]} to {current_test_start} (max timeframe is : {max(timeframes)})',
                    'tested_on': f'{current_test_start} to {actual_df['timestamp'].iloc[-1]}',
                    'for_coin': coin,
                }
                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)


        pbar.close()
        return pd.DataFrame(results)

    all_features = ['open', 'high', 'low', 'close', 'volume', 'coin', 'timestamp', 'macd_hist', 'stoch_k',
                    'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi', 'hour', 'is_weekend', 'day_of_week',
                    'is_asia_session', 'is_eu_session', 'is_us_session', 'max_pct_change_up',
                    'max_pct_change_down', 'HH', 'HL', 'LH', 'LL', 'bullish_engulfing', 'bearish_engulfing', 'hammer',
                    'inverted_hammer', 'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross', 'shannon-entropy', 'tsallis-entropy', 'volatility',
                    'high_close_pct_diff', 'Lyapunov', 'attraction_force', 'attractor_distance'] #'vwap', , 'fgi_value'
    normalizing_features = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'adx', 'mfi', 'shannon-entropy', 'tsallis-entropy', 'volatility', 'vwap']
    non_normalizing_features = ['coin', 'hour', 'is_weekend', 'day_of_week', 'is_asia_session', 'is_eu_session',
                               'is_us_session', 'max_pct_change_up', 'max_pct_change_down', 'HH', 'HL',
                               'LH', 'LL', 'bullish_engulfing', 'bearish_engulfing', 'hammer', 'inverted_hammer',
                               'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross', 'high_close_pct_diff', 'Lyapunov', 'attraction_force', 'attractor_distance'] # 'fgi_value',
    dropping_features = ['open', 'high', 'low', 'volume','close', 'timestamp', ]
    # features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    window_sizes = [50, 75,100]  # TODO FIGURE THIS OUT
    forward_sizes = [1, 2,3,4,5,6,7,8]
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']#, 'LTC/USDT', 'XRP/USDT', 'DOGE/USDT', 'ADA/USDT']
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-04-27 23:59:59'

    training_hours = [None, 5000, 10000]#,5000,10000,15000] # [15000]  # Train for longer, not just 2500-4000
    test_hours = 30 * 24  # Test for ~2 months before retraining
    for window_size in window_sizes:
        for train_hours in training_hours:

            dfs = {}
            original_dfs = {}

            anomalies = []

            for coin in coins_to_use:
                df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
                df = uiui.reverse_timestamp_conversion(df)
                df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
                df['coin'] = ff.get_coins_index(coin)
                original_dfs[coin] = df.copy()
                anomalies.append(
                    ff.calculate_pct_change_and_anomalies_timeframes(df, timeframes=forward_sizes, window_size=window_size))
                for timeframe in forward_sizes:

                    if timeframe !=1:
                        timed_df = df.iloc[::timeframe].copy()
                    else:
                        timed_df = df.copy()
                    # printc(f'Showcasing end of df for coin : {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}', 'blue')
                    # start_date, _ = uiui.check_and_update_start_date(df)

                    for column in timed_df.columns:
                        if column in ['open', 'high', 'low', 'close', 'volume']:
                            timed_df[column] = timed_df[column].astype(float)
                    # printc(f'applying indicators', 'blue')
                    timed_df = ff.add_features(timed_df, all_features, add_meta_features=True, window=forward_sizes[-1])
                    timed_df['coin'] = ff.get_coins_index(coin)
                    # printc(f'Showcasing end of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}', 'blue')
                    dfs[(coin, timeframe)] = timed_df
                    # printc(f'check for adding df with timeframe: {timeframe} and coin: {coin} with total values: {len(timed_df)} and values from {timed_df['timestamp'].iloc[0]} to {timed_df['timestamp'].iloc[-1]}\n{timed_df.tail(10)}', 'pink')

            print(anomalies)
            new_anomalies = {}
            for timeframe in forward_sizes:
                new_anomalies[timeframe] = [min(x[timeframe][0] for x in anomalies), max(x[timeframe][1] for x in anomalies)]
            print(new_anomalies)
            example_df = original_dfs[coins_to_use[0]].copy()

            # import matplotlib.pyplot as plt
            # import seaborn as sns
            # for coin in coins_to_use:
            #     df = original_dfs[coin]
            #     plt.figure(figsize=(12, 8))
            #     features_for_correlation = [col for col in (normalizing_features + non_normalizing_features) if col in df.columns]
            #     correlation_matrix = df[features_for_correlation].corr()
            #     sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
            #     plt.title(
            #         f'Correlation Matrix of Features for coin: {features_function.get_coin_from_index(df["coin"].iloc[0])}')
            #     plt.show()
            #     #print the columns in normalizing_features and non_normalizing_features that re not in the features_for_correlation
            #     print(f'Features in normalizing_features and non_normalizing_features that are not in the dataframe: {set(normalizing_features + non_normalizing_features) - set(features_for_correlation)}')

            start_date = '2024-06-01 00:00:00'
            # start_date = uiui.subtract_time(start_date, train_hours, 'hour')



            # first_possible_timestamp_to_fit_train = window_size*max(forward_sizes)+1*max(training_hours) #train_hours
            # current_timestamp = example_df['timestamp'].iloc[first_possible_timestamp_to_fit_train]

            # locate the index of startdate in the example df
            start_date_index = example_df[example_df['timestamp'] == start_date].index[0]
            current_timestamp=start_date
            printc(f'First possible timestamp to fit train: {start_date_index}-->{current_timestamp}', 'blue')

            iterator = start_date_index
            printc(f'Current timestamp: {current_timestamp} and iterator is : {iterator}', 'blue')
            printc(f'total values in example df: {len(example_df)}', 'blue')
            while current_timestamp<uiui.subtract_time(timestamp=end_date, n=test_hours, mode='hour'):


                #training part;
                models = {}
                xscalers = {}
                yscalers = {}



                for timeframe in forward_sizes:
                    dfs_for_this_train = []
                    for coin in coins_to_use:
                        this_df = dfs[(coin, timeframe)].copy()
                        this_df = this_df[this_df['timestamp'] <= current_timestamp]
                        this_df = this_df[-train_hours:] if train_hours is not None else this_df.copy()
                        #take last window size values of this df
                        # this_df = this_df.iloc[-window_size:]
                        printc(f'Appending df for coin: {coin} and timeframe: {timeframe} with total values: {len(this_df)} and values from {this_df['timestamp'].iloc[0]} to {this_df['timestamp'].iloc[-1]}', 'blue')
                        dfs_for_this_train.append(this_df)
                    printc(f'Training on {coins_to_use} for timeframe: {timeframe}', 'blue')
                    model, xscaler, yscaler = train_patchTST(dfs_for_this_train, window_size, timeframe, dropping_features,
                                                            normalizing_features, non_normalizing_features,
                                                            accepted_range=new_anomalies[timeframe])
                    models[timeframe] = model
                    xscalers[timeframe] = xscaler
                    yscalers[timeframe] = yscaler

                #testing part
                print(f'Finished training..., moving test range...')
                # print(f'train end: {example_df['timestamp'].iloc[iterator]}')
                printc(f'burning {window_size*max(forward_sizes)} to have fuel in the future (not feed seen data)', 'blue')
                test_start = uiui.add_time(timestamp=current_timestamp, n=window_size*max(forward_sizes), mode='hour')
                test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
                print(f'Test start: {test_start} and test end: {test_end}')

                # dfs_for_test = {}
                # for coin in coins_to_use:
                #     for timeframe in forward_sizes:
                #         this_df = dfs[(coin, timeframe)].copy()
                #         this_df = this_df[this_df['timestamp'] > this_df['timestamp'].iloc[iterator]]
                #         dfs_for_test[(coin, timeframe)] = this_df
                response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, models=models, x_scalers=xscalers, y_scalers=yscalers, columns_to_NOT_normalize=non_normalizing_features, columns_to_drop=dropping_features, coins_to_use=coins_to_use, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours)
                response.to_csv('TSMixerBTCETHSOL.csv', mode='a', index=False)
                print(response)
                exit()
                # if is_first:
                #     large_df = response
                #     is_first = False
                # else:
                #     large_df = uiui.append(large_df, response)
                printc(f'Finished testing..., moving train range...')
                #to update iterator we need to reverse index the test end in the example df
                iterator = example_df[example_df['timestamp'] == test_end].index[0]
                print(f'iterator: {iterator}')
                print(f'iterator is {iterator} out of {len(example_df)}')
                current_timestamp = test_end

    # large_df.to_csv('TSMixer.csv', index=False)


PatchTST_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST()
