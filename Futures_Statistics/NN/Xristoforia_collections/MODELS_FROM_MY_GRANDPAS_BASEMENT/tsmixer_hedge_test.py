import tqdm
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function,     DataPreparation
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.TSMixer import \
    TSMixer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.SupportiveFunctions import \
    assign_hedge_params_fast
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.GeneralSupportiveFunctions import fill_nan_with_previous
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
import pandas as pd
from Futures_Statistics.Wrappers import printc

def TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE():
    def test_instance(
            original_dfs_of_default_timeframe, test_start, test_hours, model, scaler_obj,
            used_meta_features, pct_normalizing_columns, log_normalizing_columns, columns_to_drop,
            coins_to_use, scaling_method, base_timeframe, ahead_timeframe, timeframes=[1, 2, 3, 4, 5],
            train_range='rather not say',
            train_hours=0, window_size=75
    ):
        max_timeframe = max(timeframes)
        attempts = int(test_hours / max_timeframe)
        results = []

        for i in tqdm(range(attempts), desc="Testing"):
            current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')
            for coin in coins_to_use:
                fuel_dfs = []
                actuals = []
                meta_features_list = []
                open_prices = []
                test_metadata = []

                # Prepare fuel and actuals for all timeframes for this coin and test start
                for timeframe in timeframes:
                    try:
                        # Prepare fuel df
                        this_df = original_dfs_of_default_timeframe[coin].copy()
                        this_df1 = this_df[this_df['timestamp'] <= current_test_start]
                        minute_df_for_hedge_parameters = this_df1.copy()
                        this_df1 = mdfc.aggregate_df_agg(this_df1, aggregate_timeframe=f'{timeframe}min',
                                                         aggregate_from_back=True)
                        this_df1['timeframe'] = timeframe
                        this_df1 = ff.add_features(this_df1, all_features, add_meta_features=False, show_progress=False,
                                                   window=timeframes[-1])
                        fuel_df = this_df1.iloc[-window_size - 1:].reset_index(drop=True)
                        fuel_df = assign_hedge_params_fast(fuel_df, minute_df_for_hedge_parameters[
                            minute_df_for_hedge_parameters['timestamp'] >= fuel_df['timestamp'].iloc[0]].copy(),
                                                           df_timeframe_str=f'{timeframe}{base_timeframe}')

                        fuel_df['hedge_parameter1'] = fuel_df['practical_distance']
                        fuel_df['hedge_parameter2'] = fuel_df['practical_distance_freq']
                        fuel_df.drop(columns=['theoretical_distance', 'theoretical_distance_freq', 'practical_distance',
                                              'practical_distance_freq'], inplace=True)
                        if fuel_df.isna().any().any() or len(fuel_df) < window_size:
                            raise ValueError(
                                f"NaN or insufficient length in fuel_df for {coin} {timeframe} at {current_test_start}")

                        first_row = fuel_df.iloc[0]
                        first_price = fuel_df['close'].iloc[0]
                        open_price = fuel_df['close'].iloc[-1]
                        open_prices.append(open_price)

                        # Meta features
                        if used_meta_features:
                            meta_feat_1 = features_function.get_meta_features_hedge(
                                first_price=first_price,
                                window_df=fuel_df.iloc[1:].copy(),
                            )
                            meta_feat_2 = QuantFeatures.generate_quant_meta_features_hedge(
                                fuel_df.iloc[1:].copy(), mode='futures', return_list=True
                            )
                            all_meta_features = meta_feat_1 + meta_feat_2
                        else:
                            all_meta_features = None

                        for col in fuel_df.columns:
                            if col in pct_normalizing_columns:
                                fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'pct', first_row[col])
                            elif col in log_normalizing_columns:
                                fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'log', first_row[col])

                        # Prepare actual df
                        this_df2 = original_dfs_of_default_timeframe[coin].copy()
                        this_df2 = this_df2[((this_df2['timestamp'] > current_test_start) & (
                                    this_df2['timestamp'] <= uiui.add_time(timestamp=current_test_start,
                                                                           mode='hour' if ahead_timeframe == 'h' else 'minute',
                                                                           n=timeframe*output_chunk)))]
                        print(f'base for actual df has : {len(this_df2)} rows with timeframe: {timeframe} timeframe and expressed in {ahead_timeframe}')

                        actual_df = this_df2.reset_index(drop=True)

                        actual_df = mdfc.aggregate_df_agg(actual_df, aggregate_timeframe=f'{timeframe}{ahead_timeframe}')
                        print(f'agg actual df has : {len(actual_df)} rows with timeframe: {timeframe}{ahead_timeframe} timeframe')
                        actual_df = assign_hedge_params_fast(actual_df, this_df2, df_timeframe_str=f'{timeframe}{ahead_timeframe}')
                        print(f'hedge params assigned to actual df : \n{actual_df[['practical_distance', 'practical_distance_freq']].tail(5)}')
                        actual = actual_df[['practical_distance', 'practical_distance_freq']].iloc[-1].values.tolist() if not actual_df.empty else None

                        # Store
                        fuel_dfs.append(fuel_df.drop(fuel_df.index[0]))
                        actuals.append({
                            'actual_df': actual_df,
                            'actual': actual,
                            'timeframe': timeframe,
                            'open_price': open_price,
                            'first_price': first_price
                        })
                        meta_features_list.append(all_meta_features)
                        test_metadata.append({
                            'coin': coin,
                            'timeframe': timeframe,
                            'test_start': current_test_start
                        })

                    except Exception as e:
                        print(f"Skipping sample due to error at {coin} {timeframe} {current_test_start}: {e}")
                        fuel_dfs.append(None)
                        actuals.append(None)
                        meta_features_list.append(None)
                        test_metadata.append({
                            'coin': coin,
                            'timeframe': timeframe,
                            'test_start': current_test_start
                        })

                # Batch predict for all timeframes for this coin and test start
                preds = TSMixer.predict_hedge_batch(
                    dfs=fuel_dfs,
                    model=model,
                    window_size=window_size,
                    scaler_obj=scaler_obj,
                    used_meta_features=used_meta_features,
                    columns_to_drop=columns_to_drop,
                    debug_statements=False,
                    meta_features_for_this_sample=meta_features_list,
                    target_columns=['hedge_parameter1', 'hedge_parameter2'],
                    scaling_method=scaling_method,
                )

                # Collect results as lists of dicts for each timeframe
                predictions_per_timeframe = []
                actuals_per_timeframe = []
                for idx, (pred, actual_info, meta) in enumerate(zip(preds, actuals, test_metadata)):
                    tf = meta['timeframe']
                    coin = meta['coin']
                    this_test_start = meta['test_start']
                    if pred is None:
                        predictions_per_timeframe.append({'timeframe': tf, 'prediction': None})
                    else:
                        predictions_per_timeframe.append({'timeframe': tf, 'prediction': pred})

                    if actual_info is None:
                        actuals_per_timeframe.append({'timeframe': tf, 'actual': None})
                    else:
                        actuals_per_timeframe.append({'timeframe': tf, 'actual': actual_info['actual']})

                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'predictions': predictions_per_timeframe,
                    'actuals': actuals_per_timeframe,
                    'trained_on': train_range,
                    'fueled_on': f'{fuel_dfs[0]["timestamp"].iloc[-1] if fuel_dfs[0] is not None else None} to {current_test_start} (max timeframe is : {max_timeframe})',
                    'tested_on': f'{current_test_start} to {actuals[-1]["actual_df"]["timestamp"].iloc[-1] if actuals[0] and len(actuals[0]["actual_df"]) > 0 else None}',
                    'for_coin': coin,
                    'scaling_method': scaling_method,
                    'test_start': current_test_start
                }
                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)

        return pd.DataFrame(results)

    USE_META_FEATURES = True
    ohlcv_features = ['volume', 'timeframe', 'coin', 'timestamp', 'open', 'high', 'low', 'close', 'volume',
                      'trade_count', 'long_volume', 'short_volume', 'long_count', 'short_count', 'open_premium',
                      'high_premium', 'low_premium', 'close_premium', 'depth_mean_-5p', 'depth_mean_-4p',
                      'depth_mean_-3p', 'depth_mean_-2p', 'depth_mean_-1p', 'depth_mean_1p', 'depth_mean_2p',
                      'depth_mean_3p', 'depth_mean_4p', 'depth_mean_5p', 'trade_imbalance', 'vwap', 'depth_imbalance']
    # normal_features = ['day_of_week', 'hour', 'volatility', 'macd', 'stoch_k', 'bol_b_percent', 'Lyapunov', 'shannon-entropy']
    all_features = ohlcv_features  # + normal_features

    # normalizing_features = ['trade_count', 'long_count', 'short_count', 'vwap', 'open_premium', 'high_premium',
    #                         'low_premium', 'close_premium', 'long_volume',
    #                         'short_volume']  # , 'shannon-entropy', 'Lyapunov', 'volatility', 'macd', 'stoch_k', 'bol_b_percent']
    log_normalizing_features = ['close', 'open', 'high', 'low', 'trade_count', 'long_count', 'short_count', 'vwap', 'volume', 'long_volume',
                                'short_volume', ]
    pct_normalizing_features = ['open_premium', 'high_premium', 'low_premium',
                                'close_premium']  # , 'shannon-entropy']#, 'Lyapunov', 'volatility', 'macd', 'stoch_k', 'bol_b_percent']
    normalizing_features = log_normalizing_features +pct_normalizing_features
    non_normalizing_features = ['depth_imbalance', 'trade_imbalance', 'timeframe', 'coin', 'depth_mean_-5p',
                                'depth_mean_-4p', 'depth_mean_-3p', 'depth_mean_-2p', 'depth_mean_-1p', 'depth_mean_1p',
                                'depth_mean_2p', 'depth_mean_3p', 'depth_mean_4p',
                                'depth_mean_5p']  # 'day_of_week', 'hour',
    dropping_features = ['timestamp']#, 'theoretical_distance', 'theoretical_distance_freq']


    # features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    window_sizes = [350]# [25,50,75]  # TODO FIGURE THIS OUT
    forward_sizes = [1,2,3,4,5,6,7,8,9,10,11,12]
    scaling_methods = ['robust'] #['minmax', 'yeo_johnson', 'minmax_yeo_johnson', 'robust'] #

    large_df = pd.DataFrame()
    is_first = True
    # coins_to_use = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']
    # coint_to_test = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']
    coins_to_use = ['ADA/USDT']
    coint_to_test = ['ADA/USDT']

    base_timeframe = 'min'
    ahead_timeframe = 'min'
    output_chunk = 60



    end_date = '2025-04-27 23:59:59'
    data_start = '2023-01-01 00:00:00'
    start_date = '2024-06-01 00:00:00'


    training_hours =[6*30*24] #[None] #[6*30*24] #[None]#, 5000, 10000]#,5000,10000,15000] # [15000]  # Train for longer, not just 2500-4000
    test_hours = 30 * 24  # Test for ~2 months before retraining

    for NORMALIZING_METHOD in scaling_methods:
        for window_size in window_sizes:
            for train_hours in training_hours:
                dfs = {}
                original_dfs = {}
                for coin in coins_to_use:
                    df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe=f'1{base_timeframe}')
                    # df = uiui.reverse_timestamp_conversion(df)
                    df['coin'] = ff.get_coins_index(coin)
                    # Check for rows with NaN values
                    if df.isna().any().any():
                        df = fill_nan_with_previous(df)
                    original_dfs[coin] = df.copy()

                    for timeframe in forward_sizes:
                        if timeframe != 1:
                            print(f'resampling/aggregating with : {f'{timeframe}{base_timeframe}'} for coin: {coin}')
                            timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                                                             aggregate_from_back=True)
                        else:
                            timed_df = df.copy()

                        for column in ['vwap', 'open', 'high', 'low', 'close']:
                            timed_df[column].fillna(method='ffill', inplace=True)
                        for column in timed_df.columns:
                            if timed_df[column].isna().any():
                                printc(
                                    f'Found NaN values in column {column} of df for coin: {coin} and timeframe: {timeframe}',
                                    'red')

                        timed_df = ff.add_features(timed_df, all_features, add_meta_features=False,
                                                   window=forward_sizes[-1])
                        timed_df['coin'] = ff.get_coins_index(coin)
                        timed_df['timeframe'] = timeframe
                        printc(
                            f'Showcasing end of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}',
                            'blue')
                        dfs[(coin, timeframe)] = timed_df

                example_df = original_dfs[coins_to_use[0]].copy()
                for coin in coins_to_use:
                    # print the columns with nan values, and how many ine ach column
                    if original_dfs[coin].isna().any().any():
                        printc(f'Found NaN values in original df for coin: {coin}', 'red')
                        printc(f'Columns with NaN values:\n{original_dfs[coin].isna().sum()}', 'red')
                        # print the rows with nan values:
                        printc(f'Rows with NaN values:\n{original_dfs[coin][original_dfs[coin].isna().any(axis=1)]}',
                               'red')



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
                    dfs_for_this_train = []
                    for timeframe in forward_sizes:

                        for coin in coins_to_use:
                            this_df = dfs[(coin, timeframe)].copy()
                            this_df = this_df[this_df['timestamp'] <= current_timestamp]
                            this_df = this_df[this_df['timestamp'] <= current_timestamp]
                            this_df = this_df[-train_hours:] if train_hours is not None else this_df.copy()
                            #take last window size values of this df
                            # this_df = this_df.iloc[-window_size:]
                            printc(f'Appending df for coin: {coin} and timeframe: {timeframe} with total values: {len(this_df)} and values from {this_df['timestamp'].iloc[0]} to {this_df['timestamp'].iloc[-1]}', 'blue')
                            dfs_for_this_train.append(this_df)
                        # printc(f'Training on {coins_to_use} for timeframe: {timeframe}', 'blue')

                    for iterator, df in enumerate(dfs_for_this_train):
                        minute_df = mdfc.get_coin_data_advanced(
                            coin=features_function.get_coin_from_index(df['coin'].iloc[0]),
                            start_date=str(df['timestamp'].iloc[0]),
                            end_date=str(df['timestamp'].iloc[-1]),
                            aggregate_timeframe='1min'
                        )
                        print(
                            f'len of df is {len(df)}, covering range {df["timestamp"].iloc[0]} to {df["timestamp"].iloc[-1]}')
                        print(
                            f'len of minute df is {len(minute_df)}, covering range {minute_df["timestamp"].iloc[0]} to {minute_df["timestamp"].iloc[-1]}')
                        df = assign_hedge_params_fast(df, minute_df,
                                                      df_timeframe_str=f"{df['timeframe'].iloc[0]}{base_timeframe}")

                        df['hedge_parameter1'] = df['practical_distance']
                        df['hedge_parameter2'] = df['practical_distance_freq']


                        dfs_for_this_train[iterator] = df


                        df.drop(columns=['theoretical_distance', 'theoretical_distance_freq', 'practical_distance',
                                         'practical_distance_freq'], inplace=True)
                        print(df.head(20))

                    model, obj = TSMixer.train_tsmixer_hedge(dfs=dfs_for_this_train, target_columns=['hedge_parameter1', 'hedge_parameter2'], window_size=window_size, columns_to_drop=dropping_features,
                                                             normalizing_features=normalizing_features, pct_normalizing_features=pct_normalizing_features, log_normalizing_features=log_normalizing_features,
                                                             scaling_method=NORMALIZING_METHOD, use_meta_features=USE_META_FEATURES, show_data_analysis=False, output_chunk=output_chunk)

                    print(f'train returned obj:\n{obj}')
                    scaler_obj = obj
                    # exit()



                    #testing part
                    print(f'Finished training..., moving test range...')
                    # print(f'train end: {example_df['timestamp'].iloc[iterator]}')
                    printc(f'burning {window_size*max(forward_sizes)} to have fuel in the future (not feed seen data)', 'blue')
                    test_start = uiui.add_time(timestamp=current_timestamp, n=window_size*max(forward_sizes), mode='hour' if base_timeframe == 'h' else 'minute')
                    test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
                    print(f'Test start: {test_start} and test end: {test_end}')

                    # dfs_for_test = {}
                    # for coin in coins_to_use:
                    #     for timeframe in forward_sizes:
                    #         this_df = dfs[(coin, timeframe)].copy()
                    #         this_df = this_df[this_df['timestamp'] > this_df['timestamp'].iloc[iterator]]
                    #         dfs_for_test[(coin, timeframe)] = this_df
                    response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, model=model, scaler_obj=scaler_obj, used_meta_features=USE_META_FEATURES, log_normalizing_columns=log_normalizing_features, pct_normalizing_columns=pct_normalizing_features, columns_to_drop=dropping_features, coins_to_use=coint_to_test, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours, scaling_method=NORMALIZING_METHOD, ahead_timeframe=ahead_timeframe, base_timeframe=base_timeframe)
                    # exit()
                    response.to_csv(f'TSMIXER_HEDGE_NEW_DATA_ADA_350_60_REAL_TH2880_custom_lossSMOTE.csv', mode='a', index=False)
                    print(response)
                    # if is_first:
                    #     large_df = response
                    #     is_first = False
                    # else:
                    #     large_df = uiui.append(large_df, response)
                    printc(f'Finished testing..., moving train range... (in this test we just skip)')
                    # break

                    #to update iterator we need to reverse index the test end in the example df
                    iterator = example_df[example_df['timestamp'] == test_end].index[0]
                    print(f'iterator: {iterator}')
                    print(f'iterator is {iterator} out of {len(example_df)}')
                    current_timestamp = test_end


TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE()