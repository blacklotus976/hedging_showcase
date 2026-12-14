import numpy as np
import pandas as pd
import talib
from tensorflow.keras.layers import LSTM, Dense, Input
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras import Sequential
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
from Futures_Statistics.Tests.BackTesting.ANH_stuff import ANH_BackTestingService

ANH = ANH_BackTestingService.ANH_backTest()
import tensorflow
show_framework_status()
pd.set_option('display.max_rows', None)
# # pd.set_option('display.max_columns', None)
# # pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
# # pd.set_option('display.max_colwidth', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)


coin = 'ADA/USDT'
start_date = '2023-11-01 00:00:00'
end_date = '2025-02-27 23:59:59'

df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
df = uiui.reverse_timestamp_conversion(df)

start_date, _ = uiui.check_and_update_start_date(df, start_date)
minute_data = df.copy()
df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]

def find_best_params(prices, how_many_targets=3):
    profits = np.arange(0.5, 10, 0.75)
    # targets = uiui.generate_combinations_GENERAL(profits, 0.75, n=3)
    # how_many_targets = 3
    takeouts = [[45, 45, 10],[50, 35, 15],[40, 40, 20],[35, 35, 30],[30, 40, 30],[30, 30, 40],[25, 35, 40],[20, 30, 50],[20, 25, 55],[15, 30, 55], [10,45,45],[75,25,0],[0,50,50]]
    targets = [[0.5,1,1.5],[1,2,3],[2,4,6],[3,6,9],[4,8,12],[5,10,15],
 	[0.5,0.75,1],[1,1.5,2],[1,2,4],[1,3,6],[1.5,4,6],[2,6,10],[1,3,5],
 	[0.5,1,2], [1,2,4], [2,4,7], [0.5,0.75,1.5], [0.5,0.75,2], [1,3,7], [1,2,5], [3,5,10],
	]


    results = []
    def process_combination(targets, takeout):
        profits, avg_pnl, win_rate = ANH.NOOH(df=prices, targets=targets, takeouts=takeout)
        return {
            'targets': targets,
            'takeouts': takeout,
            'net': profits,
            'avg_profit_per_trade': avg_pnl,
            'win_rate': win_rate*100,
        }

    # with tqdm(total=len(targets) * len(takeouts),
    #           desc=f"finding optimal settings") as pbar:
    for target in targets:
            for takeout in takeouts:
                    results.append(process_combination(target, takeout))
                    # pbar.update(1)
    results = pd.DataFrame(results)

    results['score'] = results['net']*0.4 * results['avg_profit_per_trade']*0.6
    results = results.sort_values('score', ascending=False)
    best_targets, best_takeouts, best_net, best_avg_net = results['targets'].iloc[0], results['takeouts'].iloc[0], results['net'].iloc[0], results['avg_profit_per_trade'].iloc[0]

    # printc(f'returning best takeouts : {best_takeouts} and targets: {best_targets} with results net/avg_net: {best_net}/{best_avg_net} ', 'blue')

    return best_takeouts, best_targets, best_net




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
def add_features(df):
    """
    Adds selected features to the DataFrame.
    """
    df = add_supertrend(df)
    df = add_volatility(df)
    df['rsi'] = talib.RSI(df['close'], timeperiod=14)
    df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    df['sma_50'] = talib.SMA(df['close'], timeperiod=50)
    df['macd'], _, _ = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    df['boll_upper'], df['boll_middle'], df['boll_lower'] = talib.BBANDS(df['close'], timeperiod=20)
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    df['vwap'] = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
    df['volume_mean'] = df['volume'].rolling(window=20).mean()
    df['volume_std'] = df['volume'].rolling(window=20).std()
    return df

features = ['close', 'supertrend', 'volatility', 'rsi', 'atr', 'sma_50', 'macd', 'macd_signal', 'boll_upper', 'boll_middle', 'boll_lower', 'vwap', 'volume_mean', 'volume_std']
df = add_features(df)
def train_lstm_model(this_df, window_size=12):
    """
    Trains an LSTM model on the given prices using a sliding window approach.

    :param window_size: Number of previous prices to use for predicting the next price.
    :return: Trained LSTM model, scaler, and DataFrame of targets and takeouts.
    """
    successfully_added = 0
    total_skipped = 0
    X_samples = []
    y_samples = []
    targets_takeouts_df = pd.DataFrame(columns=['takeouts', 'targets', 'net'])

    for i in tqdm(range(window_size, len(this_df), window_size), desc='Training LSTM on ANH'):
        sub_df = this_df.iloc[i - window_size:i]
        current_set_of_features = sub_df.drop(columns=['open', 'high', 'low', 'volume','timestamp']).values
        currnet_set_of_minute_prices = minute_data[(minute_data['timestamp'] >= sub_df['timestamp'].iloc[0]) & (minute_data['timestamp'] <= sub_df['timestamp'].iloc[-1])]

        best_takeouts, best_targets, net = find_best_params(currnet_set_of_minute_prices, how_many_targets=3)
        if net <= 0:
            total_skipped += 1
            continue
        successfully_added += 1
        X_samples.append(current_set_of_features)
        y_samples.append(best_takeouts + best_targets + [net])  # Flatten the list and add net
        targets_takeouts_df = uiui.append(targets_takeouts_df, other={'takeouts': best_takeouts, 'targets': best_targets, 'net': net})

    scaler = MinMaxScaler(feature_range=(0, 1))

    X_data = np.array(X_samples)
    y_data = np.array(y_samples)

    # Scale the X_samples
    X_data_shape = X_data.shape
    X_data = X_data.reshape(-1, X_data_shape[2])
    X_data = scaler.fit_transform(X_data)
    X_data = X_data.reshape(X_data_shape)

    # Reshape for LSTM: (samples, timesteps, features)
    X_data = X_data.reshape((X_data.shape[0], X_data.shape[1], X_data.shape[2]))

    # Define LSTM model
    model = Sequential([
        Input(shape=(window_size, X_data.shape[2])),
        LSTM(64, return_sequences=True),
        LSTM(32, return_sequences=False),
        Dense(16, activation='relu'),
        Dense(7, activation='linear')  # Predicting seven values: 3 takeouts, 3 targets, and 1 net
    ])
    model.compile(optimizer='adam', loss='mse')

    # Train model
    model.fit(X_data, y_data, epochs=10, batch_size=32, verbose=0)
    if total_skipped > 0:
        printc(f'\tModel Training:\n\t--> Skipped {total_skipped} samples due to negative net', 'yellow')
    printc(f'\tModel Training:\n\t--> Successfully added {successfully_added} samples', 'green')
    total_complete = successfully_added / (successfully_added + total_skipped) * 100
    return model, scaler, targets_takeouts_df, total_complete

#close prices only
# def train_lstm_model(this_df, window_size=12):
#     """
#     Trains an LSTM model on the given prices using a sliding window approach.
#
#     :param window_size: Number of previous prices to use for predicting the next price.
#     :return: Trained LSTM model, scaler, and DataFrame of targets and takeouts.
#     """
#     successfully_added = 0
#     total_skipped = 0
#     X_samples = []
#     y_samples = []
#     targets_takeouts_df = pd.DataFrame(columns=['takeouts', 'targets', 'net'])
#
#     for i in tqdm(range(window_size, len(this_df), window_size), desc='Training LSTM on ANH'):
#         sub_df = this_df.iloc[i - window_size:i]
#         current_set_of_prices = sub_df['close'].values
#         currnet_set_of_minute_prices = minute_data[(minute_data['timestamp'] >= sub_df['timestamp'].iloc[0]) & (minute_data['timestamp'] <= sub_df['timestamp'].iloc[-1])]
#
#
#         best_takeouts, best_targets, net = find_best_params(currnet_set_of_minute_prices, how_many_targets=3)
#         if net <= 0:
#             # printc(f'\tModel Training:\n\t--> Skipping sample [{sub_df['timestamp'].iloc[0]}->{sub_df['timestamp'].iloc[-1]}] due to negative net: {net}', 'reset')
#             total_skipped+=1
#             continue
#         successfully_added+=1
#         X_samples.append(current_set_of_prices)
#         y_samples.append(best_takeouts + best_targets + [net])  # Flatten the list and add net
#         targets_takeouts_df = uiui.append(targets_takeouts_df, other={'takeouts': best_takeouts, 'targets': best_targets, 'net': net})
#
#     scaler = MinMaxScaler(feature_range=(0, 1))
#
#     features = np.array(prices).reshape(-1, 1)
#     features_scaled = scaler.fit_transform(features)
#
#     X_data = np.array(X_samples)
#     y_data = np.array(y_samples)
#
#     # Reshape for LSTM: (samples, timesteps, features)
#     X_data = X_data.reshape((X_data.shape[0], X_data.shape[1], 1))
#
#     # Define LSTM model
#     model = Sequential([
#         Input(shape=(window_size, 1)),
#         LSTM(64, return_sequences=True),
#         LSTM(32, return_sequences=False),
#         Dense(16, activation='relu'),
#         Dense(7, activation='linear')  # Predicting seven values: 3 takeouts, 3 targets, and 1 net
#     ])
#     model.compile(optimizer='adam', loss='mse')
#
#     # Train model
#     model.fit(X_data, y_data, epochs=10, batch_size=32, verbose=0)
#     if total_skipped>0:
#         printc(f'\tModel Training:\n\t--> Skipped {total_skipped} samples due to negative net', 'yellow')
#     printc(f'\tModel Training:\n\t--> Successfully added {successfully_added} samples', 'green')
#     total_complete = successfully_added / (successfully_added+ total_skipped) *100
#     return model, scaler, targets_takeouts_df, total_complete

#close prices only
# def predict(prices, model, scaler, targets_takeouts_df, window_size=12, debug_statements=False):
#     """
#     Predicts future takeouts, targets, and net for the given number of hours.
#
#     :param prices: List or DataFrame of prices.
#     :param model: Trained LSTM model.
#     :param scaler: Scaler used for normalizing the prices.
#     :param targets_takeouts_df: DataFrame of previously seen takeouts and targets.
#     :param window_size: Number of previous prices used for prediction.
#     :param debug_statements: Boolean to print debug statements.
#     :return: Tuple containing best_targets, best_takeouts, restrained_targets, restrained_takeouts, and predicted_net.
#     """
#     if isinstance(prices, pd.DataFrame):
#         features = prices[['open', 'high', 'low', 'close', 'volume']].values
#         close_index = 3  # Assuming 'close' is at index 3
#     else:
#         features = np.array(prices).reshape(-1, 1)
#         close_index = 0  # Only one feature
#
#     features_scaled = scaler.transform(features)
#
#     input_data = features_scaled[-window_size:].reshape((1, window_size, features_scaled.shape[1]))
#     predictions_scaled = []
#
#     if debug_statements:
#         print(f'Using input: {input_data}')
#
#     # Predict the next value
#     prediction = model.predict(input_data, verbose=0)
#     predictions_scaled.append(prediction.flatten())
#
#     if debug_statements:
#         print(f'Predicted (scaled): {prediction.flatten()}')
#
#     # Convert all stored scaled predictions back to actual price format
#     if isinstance(prices, pd.DataFrame):
#         placeholder = np.zeros((len(predictions_scaled), features_scaled.shape[1]))
#         placeholder[:, close_index] = [pred[0] for pred in predictions_scaled]
#         predictions = scaler.inverse_transform(placeholder)[:, close_index]
#     else:
#         predictions = scaler.inverse_transform(np.array([pred[0] for pred in predictions_scaled]).reshape(-1, 1)).flatten()
#
#     if debug_statements:
#         print(f'Final Predictions: {predictions}')
#
#     # Extract and normalize takeouts
#     takeouts = predictions_scaled[-1][:3]
#     takeouts = np.maximum(takeouts, 0)  # Ensure all positive
#     takeouts = (takeouts / np.sum(takeouts)) * 100  # Normalize to sum up to 100
#
#     # Extract and sort targets
#     targets = predictions_scaled[-1][3:6]
#     targets = np.maximum(targets, 0)  # Ensure all positive
#     targets.sort()  # Ensure ascending order
#
#     # Ensure targets[0] is not zero
#     if targets[0] == 0:
#         targets[0] = 0.25  # Set a small positive value
#
#     # Extract predicted net
#     predicted_net = predictions_scaled[-1][6]
#
#     # Find the most similar seen data
#     def find_most_similar(prediction, df):
#         prediction_targets = prediction[3:6]
#         similarities = df.apply(lambda row: np.linalg.norm(np.array(row['targets']) - prediction_targets), axis=1)
#         most_similar_index = similarities.idxmin()
#         return df.iloc[most_similar_index]
#
#     most_similar = find_most_similar(predictions_scaled[-1], targets_takeouts_df)
#
#     best_targets = targets.tolist()
#     best_takeouts = takeouts.tolist()
#     restrained_targets = most_similar['targets']
#     restrained_takeouts = most_similar['takeouts']
#
#     return best_targets, best_takeouts, restrained_targets, restrained_takeouts, predicted_net
def predict(df, model, scaler, targets_takeouts_df, window_size=12, debug_statements=False):
    """
    Predicts future takeouts, targets, and net for the given number of hours.

    :param df: DataFrame of prices and features.
    :param model: Trained LSTM model.
    :param scaler: Scaler used for normalizing the prices.
    :param targets_takeouts_df: DataFrame of previously seen takeouts and targets.
    :param window_size: Number of previous prices used for prediction.
    :param debug_statements: Boolean to print debug statements.
    :return: Tuple containing best_targets, best_takeouts, restrained_targets, restrained_takeouts, and predicted_net.
    """
    # Drop unnecessary columns
    features = df.drop(columns=['open', 'high', 'low', 'volume', 'timestamp']).values

    # Scale the features
    features_scaled = scaler.transform(features)

    # Prepare input data for the model
    input_data = features_scaled[-window_size:].reshape((1, window_size, features_scaled.shape[1]))
    predictions_scaled = []

    if debug_statements:
        print(f'Using input: {input_data}')

    # Predict the next value
    prediction = model.predict(input_data, verbose=0)
    predictions_scaled.append(prediction.flatten())

    if debug_statements:
        print(f'Predicted (scaled): {prediction.flatten()}')

    # Convert all stored scaled predictions back to actual price format
    placeholder = np.zeros((len(predictions_scaled), features_scaled.shape[1]))
    placeholder[:, 0] = [pred[0] for pred in predictions_scaled]  # Assuming 'close' is at index 0
    predictions = scaler.inverse_transform(placeholder)[:, 0]

    if debug_statements:
        print(f'Final Predictions: {predictions}')

    # Extract and normalize takeouts
    takeouts = predictions_scaled[-1][:3]
    takeouts = np.maximum(takeouts, 0)  # Ensure all positive
    takeouts = (takeouts / np.sum(takeouts)) * 100  # Normalize to sum up to 100

    # Extract and sort targets
    targets = predictions_scaled[-1][3:6]
    targets = np.maximum(targets, 0)  # Ensure all positive
    targets.sort()  # Ensure ascending order

    # Ensure targets[0] is not zero
    if targets[0] == 0:
        targets[0] = 0.25  # Set a small positive value

    # Extract predicted net
    predicted_net = predictions_scaled[-1][6]

    # Find the most similar seen data
    def find_most_similar(prediction, df):
        prediction_targets = prediction[3:6]
        similarities = df.apply(lambda row: np.linalg.norm(np.array(row['targets']) - prediction_targets), axis=1)
        most_similar_index = similarities.idxmin()
        return df.iloc[most_similar_index]

    most_similar = find_most_similar(predictions_scaled[-1], targets_takeouts_df)

    best_targets = targets.tolist()
    best_takeouts = takeouts.tolist()
    restrained_targets = most_similar['targets']
    restrained_takeouts = most_similar['takeouts']

    return best_targets, best_takeouts, restrained_targets, restrained_takeouts, predicted_net
def test_instance(df_after_train, model, scaler, targets_takeouts_df, train_range='rather not say', train_hours='unknown', model_status='unknown'):
    results = []
    # Configurational
    fuel_range_start_general, fuel_range_end_general = uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], 12, 'hour')[0]
    fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start_general) & (df_after_train['timestamp'] <= fuel_range_end_general)]
    if len(df) <12:
        printc(f'Not enough data to run tests', 'yellow')
        return pd.DataFrame(results), False, None


    test_range_start, test_range_end = (fuel_range_end_general, df_after_train['timestamp'].iloc[-1])
    if df_after_train['timestamp'].iloc[-1] < test_range_end:
        printc(f'End reached, predictive range doesnt fit', 'yellow')
        return pd.DataFrame(results), False, None


    # actual_df = df_after_train[(df_after_train['timestamp'] >= test_range_start) & (
    #             df_after_train['timestamp'] <= test_range_end)]
    actual_df = minute_data[(minute_data['timestamp'] >= test_range_start) & (
            minute_data['timestamp'] <= test_range_end)]
    actual_prices = actual_df['close'].values


    printc(
        f'Test range determined for: {test_range_start} - {test_range_end} with : {len(actual_df)} total candles',
        'blue')



    printc(f'\tFuel range determined for {12} hours: {fuel_range_start_general} - {fuel_range_end_general} with : {len(fuel_df)} total candles', 'blue')
    prices = fuel_df['close'].values

    best_targets, best_takeouts, restrained_targets, restrained_takeouts, predicted_net= predict(fuel_df, model, scaler, targets_takeouts_df, debug_statements=False)
    if any(x == 0 for x in best_targets) or any(
            best_targets[i] > best_targets[i + 1] for i in range(len(best_targets) - 1)) or any(
            best_targets[i] + 0.1 > best_targets[i + 1] for i in range(len(best_targets) - 1)):

        printc(f'Best targets contain zero, skipping', 'yellow')
        result_free = 0
        end_index = 0
    else:
        result_free, end_index = ANH.NOOH_ONE_SESSION(actual_df, 0, best_takeouts, best_targets)
    result_rstrained, end_index1 = ANH.NOOH_ONE_SESSION(actual_df, 0, restrained_takeouts, restrained_targets)
    #update test end
    test_range_end = actual_df['timestamp'].iloc[end_index]
    results.append({
        'train_hours': train_hours,
        'fuel_hours': 12,
        'parameters_used': f'{best_takeouts} - {best_targets}',
        'pnl': result_free,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'free',
        'model_status': model_status
    })

    test_range_end = actual_df['timestamp'].iloc[end_index1]
    results.append({
        'train_hours': train_hours,
        'fuel_hours': 12,
        'parameters_used': f'{restrained_takeouts} - {restrained_targets}',
        'pnl': result_rstrained,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'restrained',
        'model_status': model_status
    })



    result_mixed, end_index2 = ANH.NOOH_ONE_SESSION(actual_df, 0, best_takeouts, restrained_targets)
    test_range_end = actual_df['timestamp'].iloc[end_index2]
    results.append({
        'train_hours': train_hours,
        'fuel_hours': 12,
        'parameters_used': f'{best_takeouts} - {restrained_targets}',
        'pnl': result_mixed,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'free takeouts, restrained targets',
        'model_status': model_status
    })

    if any(x == 0 for x in best_targets) or any(
            best_targets[i] > best_targets[i + 1] for i in range(len(best_targets) - 1)) or any(
        best_targets[i] + 0.1 > best_targets[i + 1] for i in range(len(best_targets) - 1)):
        printc(f'Best targets contain zero, skipping', 'yellow')
        result_mixed1 = 0
        end_index3 = 0
    else:
        result_mixed1, end_index3 = ANH.NOOH_ONE_SESSION(actual_df, 0, restrained_takeouts, best_targets)
    test_range_end = actual_df['timestamp'].iloc[end_index3]
    results.append({
        'train_hours': train_hours,
        'fuel_hours': 12,
        'parameters_used': f'{restrained_takeouts} - {best_targets}',
        'pnl': result_mixed1,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'restrained takeouts, free targets',
        'model_status': model_status
    })


    test_end = max(end_index, end_index1, end_index2, end_index3)
    test_end = actual_df['timestamp'].iloc[test_end]

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True, test_end

if __name__ == "__main__":
    status_df = pd.DataFrame()
    large_df = pd.DataFrame()
    is_first = True
    train_hours = [1000,1500,2000,2500,3000, 3500]
    # train_hours.reverse()
    print(df.head(20))

    for train_hour in train_hours:
        printc(f'Running for {train_hour} hours training', 'yellow')
        try:
            iteration_count = 0
            ranges = uiui.split_ranges(start_date, end_date, train_hour, 'hour')
            initial_train_start, initial_train_end = ranges[0]
            printc(f'Initial Train Start: {initial_train_start} - Initial Train End: {initial_train_end}', 'blue')
            df_for_initial_train = df[(df['timestamp'] >= initial_train_start) & (df['timestamp'] <= initial_train_end)]
            printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')
            prices = df_for_initial_train['close'].values
            printc(f'Initial train called with {len(df_for_initial_train)} prices', 'blue')
            model, scaler, ttdf, status  = train_lstm_model(df_for_initial_train)
            # print('train compeplted')
            test_df = df[(df['timestamp'] > initial_train_end)]

            new_train_start = initial_train_start
            new_train_end = initial_train_end
            new_obj = {'train_range': f'[{new_train_start} -> {new_train_end}]', 'train_hours': f'{train_hour}',
                       'model_status': str(status)}
            status_df = uiui.append(status_df, new_obj)

            while True:
                response, continue_testing, current_end_date = test_instance(test_df, model, scaler, ttdf, train_range=f'[{new_train_start} -> {new_train_end}]', train_hours=f'{train_hour}', model_status=str(status))
                if is_first:
                    large_df = response
                    is_first = False
                else:
                    large_df = uiui.append(large_df, response)

                iteration_count += 1
                if iteration_count % 10 == 0:
                    print('saving')
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_HEDGE_CORRECT_with_net_for_filters__FEATURES_AND_C_chapter3.csv', mode='a', header=False, index=False)
                    print('emptying')
                    large_df = pd.DataFrame()
                    is_first = True

                if not continue_testing:
                    break

                new_train_end = current_end_date
                printc(f'New Train End: {new_train_end}', 'blue')
                new_train_start = uiui.subtract_time(new_train_end, train_hour, 'hour')

                df_for_train = df[(df['timestamp'] >= new_train_start) & (df['timestamp'] <= new_train_end)]
                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')
                prices = df_for_train['close'].values
                tensorflow.keras.backend.clear_session()
                model, scaler, ttdf, status = train_lstm_model(df_for_train)
                new_obj = {'train_range': f'[{new_train_start} -> {new_train_end}]', 'train_hours': f'{train_hour}',
                           'model_status': str(status)}
                status_df = uiui.append(status_df, new_obj)
                printc(f'New train called with {len(prices)} prices', 'blue')
                test_df = df[(df['timestamp'] > new_train_end)]

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_HEDGE_CORRECT_with_net_for_filters__FEATURES_AND_C_chapter3.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_HEDGE_CORRECT_with_net_for_filters__FEATURES_AND_C_chapter3.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

    printc(f'All done', 'green')
    status_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_HEDGE_CORRECT_with_net_for_filters_chapter3_statuses_to_check.csv', mode='a')


#supposed to wait 50 hours to pass, get predictions using last 5,10, for all possible hours of fifty ahead and according to a depth allow trade. avg for eachs ession based on how many fuel predicted the next