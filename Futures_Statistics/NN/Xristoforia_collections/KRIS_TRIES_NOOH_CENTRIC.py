import numpy as np
import pandas as pd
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
start_date = '2023-10-01 00:00:00'
end_date = '2025-02-27 23:59:59'

df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
df = uiui.reverse_timestamp_conversion(df)
start_date, _ = uiui.check_and_update_start_date(df, start_date)
minute_data = df.copy()
df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]



def find_best_params(prices, how_many_targets=3):
    try:
        df = uiui.re_reverse_timestamp_conversion(prices)
    except:
        pass
    look_backs = [60, 60 * 3, 60 * 6, 60 * 9, 60 * 12]
    central_Areas = [90,75,50, 25, 10, 5]
    how_many_targets = 3
    takeouts = [[30, 40, 30], [75, 25, 0], [0, 50, 50]]

    results = []

    def process_combination(look_back, central_Area, takeout):
        profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=df.copy(),
                                                                                how_many_targets=how_many_targets,
                                                                                takeouts=takeout,
                                                                                leverage=1,
                                                                                print_statements=False,
                                                                                look_back=look_back,
                                                                                central_area=central_Area)
        return {
            'look_back': look_back,
            'central_area': central_Area,
            'takeouts': takeout,
            'net': profits,
            'avg_net': profits / cases_counter if cases_counter != 0 else 0,
        }



    for look_back in look_backs:
        for central_Area in central_Areas:
            for takeout in takeouts:
                results.append(process_combination(look_back, central_Area, takeout))

    results = pd.DataFrame(results)

    results['score'] = results['net'] * 0.4 * results['avg_net'] * 0.6
    results = results.sort_values('score', ascending=False)
    best_central_area, best_look_back, best_takeouts, best_net, best_avg_net = results['central_area'].iloc[0], results['look_back'].iloc[0],results['takeouts'].iloc[0], results['net'].iloc[0], results['avg_net'].iloc[0]

    return best_central_area, best_look_back, best_takeouts, best_net




def train_lstm_model(this_df, window_size=48):
    """
    Trains an LSTM model on the given prices using a sliding window approach.

    :param window_size: Number of previous prices to use for predicting the next price.
    :return: Trained LSTM model, scaler, and DataFrame of targets and takeouts.
    """
    successfully_added = 0
    total_skipped = 0
    X_samples = []
    y_samples = []
    centra_area_looback_takeouts = pd.DataFrame(columns=['central_area', 'look_back', 'takeouts', 'net'])

    for i in tqdm(range(window_size, len(this_df), window_size), desc='Training LSTM on NOOH_CENTRIC'):
        sub_df = this_df.iloc[i - window_size:i]
        current_set_of_prices = sub_df['close'].values
        currnet_set_of_minute_prices = minute_data[(minute_data['timestamp'] >= sub_df['timestamp'].iloc[0]) & (minute_data['timestamp'] <= sub_df['timestamp'].iloc[-1])]

        best_central_area, best_look_back, best_takeouts, net = find_best_params(currnet_set_of_minute_prices, how_many_targets=3)
        if net <= 0:
            total_skipped+=1
            continue
        successfully_added+=1
        X_samples.append(current_set_of_prices)
        y_samples.append([best_central_area, best_look_back] + best_takeouts + [net])  # Flatten the list and add net
        centra_area_looback_takeouts = uiui.append(centra_area_looback_takeouts, other={'central_area': best_central_area, 'look_back': best_look_back, 'takeouts': best_takeouts, 'net': net})

    scaler = MinMaxScaler(feature_range=(0, 1))
    features = np.array(this_df['close']).reshape(-1, 1)
    features_scaled = scaler.fit_transform(features)
    X_data = np.array(X_samples)
    y_data = np.array(y_samples)

    # Reshape for LSTM: (samples, timesteps, features)
    X_data = X_data.reshape((X_data.shape[0], X_data.shape[1], 1))

    # Define LSTM model
    model = Sequential([
        Input(shape=(window_size, 1)),
        LSTM(64, return_sequences=True),
        LSTM(32, return_sequences=False),
        Dense(16, activation='relu'),
        Dense(6, activation='linear')  # Predicting six values: 1 central area, 1 look back, 3 takeouts, 1 net
    ])
    model.compile(optimizer='adam', loss='mse')

    # Train model
    model.fit(X_data, y_data, epochs=10, batch_size=32, verbose=0)
    if total_skipped>0:
        printc(f'\tModel Training:\n\t--> Skipped {total_skipped} samples due to negative net', 'yellow')
    printc(f'\tModel Training:\n\t--> Successfully added {successfully_added} samples', 'green')
    total_complete = successfully_added / (successfully_added+ total_skipped) *100
    # printc(f'Different takeouts found in models memory : {centra_area_looback_takeouts["takeouts"].unique()}')
    printc(f'Different central areas found in models memory : {centra_area_looback_takeouts["central_area"].unique()} with frequency {centra_area_looback_takeouts["central_area"].value_counts()} out of {len(centra_area_looback_takeouts)}')
    printc(f'Different look backs found in models memory : {centra_area_looback_takeouts["look_back"].unique()} with frequency {centra_area_looback_takeouts["look_back"].value_counts()} out of {len(centra_area_looback_takeouts)}')
    return model, scaler, centra_area_looback_takeouts, total_complete


def predict(prices, model, scaler, centra_area_looback_takeouts_df, window_size=48, debug_statements=False):
    """
    Predicts future central area, look back, takeouts, and net for the given number of hours.

    :param prices: List or DataFrame of prices.
    :param model: Trained LSTM model.
    :param scaler: Scaler used for normalizing the prices.
    :param centra_area_looback_takeouts_df: DataFrame of previously seen central areas, look backs, takeouts, and nets.
    :param window_size: Number of previous prices used for prediction.
    :param debug_statements: Boolean to print debug statements.
    :return: Tuple containing best_central_area, best_look_back, best_takeouts, restrained_central_area, restrained_look_back, restrained_takeouts, and predicted_net.
    """
    if isinstance(prices, pd.DataFrame):
        features = prices[['open', 'high', 'low', 'close', 'volume']].values
        close_index = 3  # Assuming 'close' is at index 3
    else:
        features = np.array(prices).reshape(-1, 1)
        close_index = 0  # Only one feature

    features_scaled = scaler.transform(features)

    input_data = features_scaled[-window_size:].reshape((1, window_size, features_scaled.shape[1]))
    predictions_scaled = []

    if debug_statements:
        print(f'Using input: {input_data}')

    # Predict the next value
    prediction = model.predict(input_data, verbose=0)
    predictions_scaled.append(prediction.flatten())

    if debug_statements:
        print(f'Predicted (scaled): {prediction.flatten()}')

    # Extract predicted values
    central_area = predictions_scaled[-1][0]
    if central_area < 0:
        central_area = 0.25  # Set a small positive value
    elif central_area > 100:
        central_area = 100  # Cap at 100%
    look_back = int(predictions_scaled[-1][1])
    takeouts = predictions_scaled[-1][2:5]
    net = predictions_scaled[-1][5]

    # Normalize takeouts to sum up to 100
    takeouts = np.maximum(takeouts, 0)  # Ensure all positive
    takeouts = (takeouts / np.sum(takeouts)) * 100  # Normalize to sum up to 100

    # Find the most similar seen data
    def find_most_similar(prediction, df):
        prediction_values = prediction[:5]
        similarities = df.apply(lambda row: np.linalg.norm(np.array([row['central_area'], row['look_back']] + row['takeouts']) - prediction_values), axis=1)
        most_similar_index = similarities.idxmin()
        return df.iloc[most_similar_index]

    most_similar = find_most_similar(predictions_scaled[-1], centra_area_looback_takeouts_df)

    best_central_area = central_area
    best_look_back = look_back
    best_takeouts = takeouts.tolist()
    restrained_central_area = most_similar['central_area']
    restrained_look_back = most_similar['look_back']
    restrained_takeouts = most_similar['takeouts']
    predicted_net = net

    return best_central_area, best_look_back, best_takeouts, restrained_central_area, restrained_look_back, restrained_takeouts, predicted_net


def test_instance(df_after_train, model, scaler, targets_takeouts_df, train_range='rather not say', train_hours='unknown', model_status='not_used_due_to_not_cleared_model'):
    results = []
    # Configurational
    fuel_range_start_general, fuel_range_end_general = uiui.split_ranges(df_after_train['timestamp'].iloc[0], df_after_train['timestamp'].iloc[-1], 48, 'hour')[0]
    fuel_df = df_after_train[(df_after_train['timestamp'] >= fuel_range_start_general) & (df_after_train['timestamp'] <= fuel_range_end_general)]
    if len(df) <48:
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



    printc(
        f'Test range determined for: {test_range_start} - {test_range_end} with : {len(actual_df)} total candles',
        'blue')



    printc(f'\tFuel range determined for {48} hours: {fuel_range_start_general} - {fuel_range_end_general} with : {len(fuel_df)} total candles', 'blue')
    prices = fuel_df['close'].values

    best_central_area, best_look_back, best_takeouts, restrained_central_area, restrained_look_back, restrained_takeouts, predicted_net = predict(prices, model, scaler, targets_takeouts_df, debug_statements=False)
    #patch up for look back
    best_look_back = int(best_look_back)
    restrained_look_back = int(restrained_look_back)
    df_to_use_for_look_back = minute_data[(minute_data['timestamp'] >= fuel_range_start_general) & (minute_data['timestamp'] <= fuel_range_end_general)]
    #get 'look_back' last candles from df_to_use_for_look_back
    df_to_use_for_best_look_back = df_to_use_for_look_back.iloc[-best_look_back:]
    #add this df to the start of the actual_df
    actual_df_best_look_back = pd.concat([df_to_use_for_best_look_back, actual_df], ignore_index=True)

    df_to_use_for_restrained_look_back = df_to_use_for_look_back.iloc[-restrained_look_back:]
    # printc(f'DEBUG:\n\tRestrained look back is {restrained_look_back}, so we are gonna add {len(df_to_use_for_restrained_look_back)} candles to the actual df for testing!', 'yellow')
    # printc(f'DEVUG:\n\t actual dfs size before append = {len(actual_df)}, with ranges: {actual_df['timestamp'].iloc[0]}->{actual_df['timestamp'].iloc[-1]}', 'yellow')

    actual_df_restrained_look_back = pd.concat([df_to_use_for_restrained_look_back, actual_df], ignore_index=True)
    # printc(f'DEVUG:\n\t actual dfs size after append = {len(actual_df_restrained_look_back)}, with ranges: {actual_df_restrained_look_back['timestamp'].iloc[0]}->{actual_df_restrained_look_back['timestamp'].iloc[-1]}', 'yellow')
    pbar = tqdm(total=9, desc='Testing')
    #all free
    # result_free, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(df=actual_df_best_look_back,current_i=0,how_many_targets=3,takeouts=best_takeouts,look_back=best_look_back,central_area=best_central_area)
    # test_range_end = actual_df_best_look_back['timestamp'].iloc[end_index]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours': 24,
    #     'parameters_used': f'{best_central_area}% - {best_look_back} - {best_takeouts}',
    #     'pnl': result_free,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'free',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # all restrained
    result_restrained, end_index1 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(df=actual_df_restrained_look_back, current_i=0,
                                                                            how_many_targets=3, takeouts=restrained_takeouts,
                                                                            look_back=restrained_look_back,
                                                                            central_area=restrained_central_area)
    test_range_end = actual_df_restrained_look_back['timestamp'].iloc[end_index1]
    results.append({
        'train_hours': train_hours,
        'fuel_hours':48,
        'parameters_used': f'{restrained_central_area}% - {restrained_look_back} - {restrained_takeouts}',
        'pnl': result_restrained,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'restrained',
        'model_status': model_status
    })
    pbar.update(1)


    # central_area free, look_back free, takeouts restrained
    # result_central_area_free_look_back_free_takeouts_restrained, end_index2 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_best_look_back, current_i=0, how_many_targets=3, takeouts=restrained_takeouts,
    #     look_back=best_look_back, central_area=best_central_area)
    # test_range_end = actual_df_best_look_back['timestamp'].iloc[end_index2]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours':48,
    #     'parameters_used': f'{best_central_area}% - {best_look_back} - {restrained_takeouts}',
    #     'pnl': result_central_area_free_look_back_free_takeouts_restrained,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_free_look_back_free_takeouts_restrained',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # central_area free, look_back restrained, takeouts free
    # result_central_area_free_look_back_restrained_takeouts_free, end_index3 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_restrained_look_back, current_i=0, how_many_targets=3, takeouts=best_takeouts,
    #     look_back=restrained_look_back, central_area=best_central_area)
    # test_range_end = actual_df_restrained_look_back['timestamp'].iloc[end_index3]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours':48,
    #     'parameters_used': f'{best_central_area}% - {restrained_look_back} - {best_takeouts}',
    #     'pnl': result_central_area_free_look_back_restrained_takeouts_free,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_free_look_back_restrained_takeouts_free',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # central_area restrained, look_back free, takeouts free
    # result_central_area_restrained_look_back_free_takeouts_free, end_index4 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_best_look_back, current_i=0, how_many_targets=3, takeouts=best_takeouts,
    #     look_back=best_look_back, central_area=restrained_central_area)
    # test_range_end = actual_df_best_look_back['timestamp'].iloc[end_index4]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours':48,
    #     'parameters_used': f'{restrained_central_area}% - {best_look_back} - {best_takeouts}',
    #     'pnl': result_central_area_restrained_look_back_free_takeouts_free,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_restrained_look_back_free_takeouts_free',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # central_area restrained, look_back restrained, takeouts free
    result_central_area_restrained_look_back_restrained_takeouts_free, end_index5 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
        df=actual_df_restrained_look_back, current_i=0, how_many_targets=3, takeouts=best_takeouts,
        look_back=restrained_look_back, central_area=restrained_central_area)
    test_range_end = actual_df_restrained_look_back['timestamp'].iloc[end_index5]
    results.append({
        'train_hours': train_hours,
        'fuel_hours':48,
        'parameters_used': f'{restrained_central_area}% - {restrained_look_back} - {best_takeouts}',
        'pnl': result_central_area_restrained_look_back_restrained_takeouts_free,
        'predicted_pnl': predicted_net,
        'tested_on': f'[{test_range_start} -> {test_range_end}]',
        'trained_on': train_range,
        'mode': 'central_area_restrained_look_back_restrained_takeouts_free',
        'model_status': model_status
    })
    pbar.update(1)

    # central_area restrained, look_back free, takeouts restrained
    # result_central_area_restrained_look_back_free_takeouts_restrained, end_index6 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_best_look_back, current_i=0, how_many_targets=3, takeouts=restrained_takeouts,
    #     look_back=best_look_back, central_area=restrained_central_area)
    # test_range_end = actual_df_best_look_back['timestamp'].iloc[end_index6]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours':48,
    #     'parameters_used': f'{restrained_central_area}% - {best_look_back} - {restrained_takeouts}',
    #     'pnl': result_central_area_restrained_look_back_free_takeouts_restrained,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_restrained_look_back_free_takeouts_restrained',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # central_area free, look_back restrained, takeouts restrained
    # result_central_area_free_look_back_restrained_takeouts_restrained, end_index7 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_restrained_look_back, current_i=0, how_many_targets=3, takeouts=restrained_takeouts,
    #     look_back=restrained_look_back, central_area=best_central_area)
    # test_range_end = actual_df_restrained_look_back['timestamp'].iloc[end_index7]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours': 48,
    #     'parameters_used': f'{best_central_area}% - {restrained_look_back} - {restrained_takeouts}',
    #     'pnl': result_central_area_free_look_back_restrained_takeouts_restrained,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_free_look_back_restrained_takeouts_restrained',
    #     'model_status': model_status
    # })
    pbar.update(1)

    # central_area restrained, look_back restrained, takeouts restrained
    # result_central_area_restrained_look_back_restrained_takeouts_restrained, end_index8 = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(
    #     df=actual_df_restrained_look_back, current_i=0, how_many_targets=3, takeouts=restrained_takeouts,
    #     look_back=restrained_look_back, central_area=restrained_central_area)
    # test_range_end = actual_df_restrained_look_back['timestamp'].iloc[end_index8]
    # results.append({
    #     'train_hours': train_hours,
    #     'fuel_hours': 48,
    #     'parameters_used': f'{restrained_central_area}% - {restrained_look_back} - {restrained_takeouts}',
    #     'pnl': result_central_area_restrained_look_back_restrained_takeouts_restrained,
    #     'predicted_pnl': predicted_net,
    #     'tested_on': f'[{test_range_start} -> {test_range_end}]',
    #     'trained_on': train_range,
    #     'mode': 'central_area_restrained_look_back_restrained_takeouts_restrained',
    #     'model_status': model_status
    # })
    pbar.update(1)
    pbar.close()

    # test_end = max(end_index, end_index1, end_index2, end_index3, end_index4, end_index5, end_index6, end_index7, end_index8)
    test_end = max(end_index1, end_index5)
    test_end = actual_df['timestamp'].iloc[test_end]

    print(pd.DataFrame(results))
    return pd.DataFrame(results), True, test_end

if __name__ == "__main__":
    status_df = pd.DataFrame()
    large_df = pd.DataFrame()
    is_first = True
    train_hours = [2000,3000,5000]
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
            model, scaler, ttdf, status = train_lstm_model(df_for_initial_train)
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
                if iteration_count % 3 == 0:
                    print('saving')
                    large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_NOOH_CENTRIC_KRIS.csv', mode='a', header=False, index=False)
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

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_NOOH_CENTRIC_KRIS.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')
            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_NOOH_CENTRIC_KRIS.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

    printc(f'All done', 'green')
    status_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/ADA_NOOH_CENTRIC_KRIS_statuses_to_check.csv', mode='a')


#supposed to wait 50 hours to pass, get predictions using last 5,10, for all possible hours of fifty ahead and according to a depth allow trade. avg for eachs ession based on how many fuel predicted the next