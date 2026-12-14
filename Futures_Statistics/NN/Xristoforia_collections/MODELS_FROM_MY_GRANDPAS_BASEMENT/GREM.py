from tqdm import tqdm
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from sklearn.preprocessing import MinMaxScaler
import pandas as pd

def scale_dataframe_with_minmax(df: pd.DataFrame, scaler: MinMaxScaler):
    scaled_values = scaler.fit_transform(df.values)  # Scale the values
    scaled_df = pd.DataFrame(scaled_values, columns=df.columns, index=df.index)  # Reconstruct the DataFrame
    return scaled_df

def train_grem_model(dfs, using_features, window_size, step=2, window_sizes=[12,18,24,36,48], forward_windows=[0,1,2,3,4], drop_columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'], not_normalize_columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close'], debug_statements=False):
    for x in dfs:
        if 'pct_change' in x.columns:
           raise ValueError('GREM:/train_grem_model:: pct_change already exists in the dataframe. check the incoming data. its supposed to be created here')
    example_df = dfs[0]
    # features_to_use = example_df.columns - ['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp']
    model = Grem.GremEditor()
    scaler = MinMaxScaler(feature_range=(0, 1))
    key_columns = using_features + ['pct_change']
    parameter_columns = ['horizon', 'pnl_change']
    reward_columns = ['dummy']
    model.create(key_columns=key_columns, parameter_columns=parameter_columns, reward_columns=reward_columns)
    min_len = min([len(df) for df in dfs])
    total_iterations = sum(
        max(0, (len(df) - window_size - len(window_sizes) - 1) // int(window_size / step))
        for df in dfs
    )

    # Initialize tqdm with the correct total
    pbar = tqdm(total=total_iterations, desc='Training GREM')
    for df in (dfs):
        for i in range(window_size + 1, min_len - len(window_sizes)-1, int(window_size / step)):
            pbar.update(1)
            window_df = df.iloc[i - window_size - 1:i]
            first_price = window_df['close'].iloc[0]
            first_row = window_df.iloc[0]
            # Normalize all features with the value of the first row
            for column in window_df.columns:
                if column not in not_normalize_columns:
                    window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100
            window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100


            window_df = window_df.drop(window_df.index[0])

            x_sample_df = window_df.drop(columns=drop_columns)
            y_value = None
            for x in window_sizes:
                if x == window_size:
                    y_value = (df['close'].iloc[i+forward_windows[window_sizes.index((x))]] - first_price) / first_price * 100
                    horizon = forward_windows[window_sizes.index((x))]+1
                    break
            if y_value is None:
                raise ValueError(f'GREM:/train_grem_model:: y_value is None. i: {i}, window_size: {window_size}, window_sizes: {window_sizes}, forward_windows: {forward_windows}')
            # if window_size == window_sizes[0]:
            #     y_value = (df['close'].iloc[i+forward_windows[0]] - first_price) / first_price * 100
            #     horizon = forward_windows[0]+1
            # elif window_size == window_sizes[1]:
            #     y_value = (df['close'].iloc[i+forward_windows[1]] - first_price) / first_price * 100
            #     horizon = forward_windows[1]+1
            # elif window_size == window_sizes[2]:
            #     y_value = (df['close'].iloc[i+forward_windows[2]] - first_price) / first_price * 100
            #     horizon = forward_windows[2]+1
            # elif window_size == window_sizes[3]:
            #     y_value = (df['close'].iloc[i+forward_windows[3]] - first_price) / first_price * 100
            #     horizon = forward_windows[3]+1
            # elif window_size == window_sizes[4]:
            #     y_value = (df['close'].iloc[i+forward_windows[4]] - first_price) / first_price * 100
            #     horizon = forward_windows[4]+1

            x_sample_df = scale_dataframe_with_minmax(x_sample_df, scaler)
            x_for_grem = uiui.flatten(x_sample_df)
            idx = model.add_features_row(x_for_grem.to_dict())
            model.add_params_row({'horizon': horizon, 'pnl_change': y_value, 'dummy':None}, feature_index=idx)

    return model, scaler

def predict(df, model, scaler, dropping_columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'],window_size=24, debug_statements=False):
    df = df.drop(columns=dropping_columns, errors='ignore')

    input_data = df.iloc[-window_size:]
    input_data = scale_dataframe_with_minmax(input_data, scaler)
    input_data['unique_id'] = -1

    similar_row, other_Examples = model.find_similar_features_for_advanced_memory(
        current_features=input_data.drop(columns=['unique_id']), method='min_feature_distance', debug_statements=False)
    if debug_statements: print(f'other examples (first should be the row):\n{other_Examples.head(10)}\n')
    if debug_statements: print(f'Comparison of incoming features and existing features:\n\t{input_data.drop(columns=["unique_id"])}\n\t{similar_row}')
    if similar_row is None:
        return None

    merged_s = []
    try:
        feature_index = similar_row['unique_id'].values[0]
    except Exception as e:
        feature_index = int(similar_row['unique_id'])
    param_rows = model.params_df[model.params_df["feature_index"] == feature_index]
    if debug_statements: print(f'prediction : {param_rows}')
    other_Examples = pd.DataFrame(other_Examples)
    # print(similar_row)
    # print(other_Examples)
    for _,row in other_Examples.iterrows():
        # print(row)
        try:
            f_idx = row['unique_id'].values[0]
        except Exception as e:
            f_idx = int(row['unique_id'])
        param_rows1 = model.params_df[model.params_df["feature_index"] == f_idx]
        # merged_preds = [float(x) for x in param_rows1['pnl_change'].values.tolist()]
        merged_s.append(float(param_rows1['pnl_change']))
    #find the index of window size in window sizes
    # index = window_sizes.index(window_size)
    # predictions = [float(x) for x in param_rows['pnl_change'].values.tolist()]
    # if debug_statements: print(f'Predictions are: {predictions}')
    # prediction = predictions[index]
    # if debug_statements: print(f'wanted prediction: {prediction} because index is {index}')
    prediction = float(param_rows['pnl_change'])
    total_sum = 0
    for value in merged_s:
        total_sum+=value
    total_sum=total_sum/len(merged_s)
    return prediction, total_sum


def GREM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    def test_instance(df_after_train, normal_models, multi_models, normal_x_scalers, multi_x_scalers,
                      train_range='rather not say', train_hours='unknown', window_sizes=[12, 18, 24, 36, 48]):
        results = []
        prediction_horizons = [1, 2, 3, 4, 5]

        # Use the first 48 hours as blank
        fuel_df = df_after_train.iloc[:49]
        actual_df = df_after_train.iloc[49:]

        pbar = tqdm(total=len(df_after_train)/5, desc='Testing Grem')

        while len(actual_df) >= 5:
            pbar.update(1)
            open_price = fuel_df['close'].iloc[-1]
            normal_predictions = []
            avg_normal_predictions = []
            multi_predictions = []
            avg_multi_predictions = []

            actual_prices = []
            actual_pnls = []

            for window_size in window_sizes:
                open_price = fuel_df['close'].iloc[-1]
                this_normal_model = normal_models[window_size]
                this_multi_model = multi_models[window_size]
                this_normal_xscaler = normal_x_scalers[window_size]
                this_multi_x_scaler = multi_x_scalers[window_size]
                df_for_predict = fuel_df.iloc[-window_size - 1:]

                first_row = df_for_predict.iloc[0]

                # Normalize all features with the value of the first row
                for column in df_for_predict.columns:
                    if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                        df_for_predict[column] = (df_for_predict[column] - first_row[column]) / first_row[column] * 100

                first_price = df_for_predict['close'].iloc[0]
                df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
                df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

                normal_prediction, avg_normal_prediction = predict(df=df_for_predict, model=this_normal_model,
                                                                   scaler=this_normal_xscaler, window_size=window_size,
                                                                   window_sizes=window_sizes)
                multi_prediction, avg_multi_prediction = predict(df=df_for_predict, model=this_multi_model,
                                                                 scaler=this_multi_x_scaler, window_size=window_size,
                                                                 window_sizes=window_sizes)

                normal_predicted_price = first_price * (1 + normal_prediction / 100)
                normal_avg_predicted_price = first_price * (1 + avg_normal_prediction / 100)

                multi_predicted_price = first_price * (1 + multi_prediction / 100)
                multi_avg_predicted_price = first_price * (1 + avg_multi_prediction / 100)

                normal_predicted_pnl = (normal_predicted_price - open_price) / open_price * 100
                normal_avg_predicted_pnl = (normal_avg_predicted_price - open_price) / open_price * 100
                multi_predicted_pnl = (multi_predicted_price - open_price) / open_price * 100
                multi_avg_predicted_pnl = (multi_avg_predicted_price - open_price) / open_price * 100

                normal_predictions.append(normal_predicted_pnl)
                avg_normal_predictions.append(normal_avg_predicted_pnl)
                multi_predictions.append(multi_predicted_pnl)
                avg_multi_predictions.append(multi_avg_predicted_pnl)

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
                'normal_predictions': normal_predictions,
                'avg_normal_predictions': avg_normal_predictions,
                'multi_predictions': multi_predictions,
                'avg_multi_predictions': avg_multi_predictions,
                'actual_pnls': [float(x) for x in actual_pnls],
                'trained_on': train_range,
                'tested_on': f'[{fuel_df["timestamp"].iloc[-1]} -> {actual_df["timestamp"].iloc[4]}]',
            })

            # Move the first price to the end
            fuel_df = pd.concat([fuel_df, actual_df.iloc[:5]])
            actual_df = actual_df.iloc[5:]

        pbar.close()
        print(pd.DataFrame(results))
        return pd.DataFrame(results), True


    features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    window_sizes = [12, 18, 24, 36, 48]
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT', 'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT']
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
    df_target = ff.add_features(df_target, colums=features_to_use)
    dfs_for_Train = {}
    for coin in coins_to_use:
        df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
        df = uiui.reverse_timestamp_conversion(df)
        # start_date, _ = uiui.check_and_update_start_date(df)
        df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
        df = ff.add_features(df, features_to_use)
        dfs_for_Train[coin] = df


    # plt.figure(figsize=(12, 8))
    # correlation_matrix = df[features_to_use].corr()
    # sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt='.2f')
    # plt.title('Correlation Matrix of Features')
    # plt.show()

    start_date = '2024-01-01 00:00:00'  # Start training from mid-2023 to ensure enough history
    start_date = uiui.subtract_time(start_date, train_hours[0], 'hour')

    x = ff.calculate_pct_change_and_anomalies(df_target)
    print(x)

    df_target = df_target[(df_target['timestamp'] >= start_date)]
    print(df_target.head(20))


    normal_models = {}
    normal_xscalers = {}

    multi_models = {}
    multi_xscalers = {}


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
            df_for_initial_train = df_target[(df_target['timestamp'] >= initial_train_start) & (df_target['timestamp'] <= initial_train_end)]
            # dfs_for_this_train.append(df_for_initial_train)
            # prices = df_for_initial_train['close'].values
            # printc(f'Initial train contains {len(df_for_initial_train)} rows', 'blue')

            for window_size in window_sizes:
                printc(f'Training model with window size {window_size}', 'green')
                normal_model,  normal_x_scaler = train_grem_model([df_for_initial_train], features_to_use, window_size, window_sizes=window_sizes)
                normal_models[window_size] = normal_model
                normal_xscalers[window_size] = normal_x_scaler

                multi_model, multi_xscaler = train_grem_model(dfs_for_this_train, features_to_use, window_size, window_sizes=window_sizes)
                multi_models[window_size] = multi_model
                multi_xscalers[window_size] = multi_xscaler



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
                        df_after_train=test_df, normal_models=normal_models, multi_models=multi_models, normal_x_scalers=normal_xscalers, multi_x_scalers=multi_xscalers,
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
                df_for_train = df_target[(df_target['timestamp'] >= new_train_start) & (df_target['timestamp'] <= new_train_end)]

                printc(f'New Train Start: {new_train_start} - New Train End: {new_train_end}', 'blue')

                for window_size in window_sizes:
                    printc(f'Training model with window size {window_size}', 'green')
                    normal_model, normal_x_scaler = train_grem_model([df_for_train], features_to_use, window_size,
                                                                     window_sizes=window_sizes)
                    normal_models[window_size] = normal_model
                    normal_xscalers[window_size] = normal_x_scaler

                    multi_model, multi_xscaler = train_grem_model(dfs_for_this_train, features_to_use, window_size,
                                                                  window_sizes=window_sizes)
                    multi_models[window_size] = multi_model
                    multi_xscalers[window_size] = multi_xscaler



                large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/Grem_allCoins_uncorrel.csv', mode='a', header=not is_first, index=False)
                large_df = pd.DataFrame()
                is_first = True

        except Exception as e:
            printc(f'Error occurred: {e}', 'red')

            large_df.to_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/collected_results/Grem_allCoins_uncorrel.csv', mode='a', header=not is_first, index=False)
            large_df = pd.DataFrame()
            is_first = True

# GREM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST()


