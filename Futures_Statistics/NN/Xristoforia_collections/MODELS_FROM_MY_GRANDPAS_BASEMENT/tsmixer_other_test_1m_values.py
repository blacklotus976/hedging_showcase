
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.TSMixer import \
    TSMixer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import pandas as pd
from Futures_Statistics.Wrappers import printc


#TRY FEATURES ONLY AND HEDGE CLASSIFICATION
def fill_nan_with_previous(df):
    """
    Fills NaN values in the DataFrame using the value from the previous row.
    If the previous row also contains NaN, it uses the value from the row before that.
    Prints the total number of NaN values replaced.

    :param df: DataFrame to process.
    :return: DataFrame with NaN values filled.
    """
    total_replacements = 0

    for col in df.columns:
        # Count NaN values before filling
        nan_count_before = df[col].isna().sum()

        # Fill NaN values using the previous row
        df[col] = df[col].fillna(method='ffill')

        # Count NaN values after filling
        nan_count_after = df[col].isna().sum()

        # Calculate the number of replacements for this column
        total_replacements += nan_count_before - nan_count_after

    print(f"Total NaN values replaced: {total_replacements}")
    return df

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation
def TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_1model():
    def test_instance(
            original_dfs_of_default_timeframe, test_start, test_hours, model, scaler_obj,
            used_meta_features, pct_normalizing_columns, log_normalizing_columns, columns_to_drop,
            coins_to_use, scaling_method, timeframes=[1, 2, 3, 4, 5], train_range='rather not say',
            train_hours=0, window_size=75
    ):
        max_timeframe = max(timeframes)

        def prepare_samples_and_actuals():
            attempts = int(test_hours / max_timeframe)
            fuel_dfs = []
            actuals = []
            meta_features_list = []
            metadata = []

            for i in tqdm(range(attempts), desc="Preparing samples"):
                current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')

                for timeframe in timeframes:
                    for coin in coins_to_use:
                        try:
                            # Prepare fuel df
                            this_df = original_dfs_of_default_timeframe[coin].copy()
                            this_df = this_df[this_df['timestamp'] <= current_test_start]
                            this_df = mdfc.aggregate_df_agg(this_df, aggregate_timeframe=f'{timeframe}min',
                                                            aggregate_from_back=True)
                            this_df['timeframe'] = timeframe
                            this_df = ff.add_features(this_df, all_features, add_meta_features=False,
                                                      show_progress=False, window=timeframes[-1])
                            fuel_df = this_df.iloc[-window_size - 1:].reset_index(drop=True)

                            # Check for NaNs or insufficient length
                            if fuel_df.isna().any().any() or len(fuel_df) < window_size:
                                raise ValueError(
                                    f"NaN or insufficient length in fuel_df for {coin} {timeframe} at {current_test_start}")

                            # Normalize columns
                            first_row = fuel_df.iloc[0]
                            first_price = fuel_df['close'].iloc[0]
                            open_price = fuel_df['close'].iloc[-1]
                            fuel_df['log_change'] = np.log(fuel_df['close'] / first_price)

                            for col in fuel_df.columns:
                                if col in pct_normalizing_columns:
                                    fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'pct', first_row[col])
                                elif col in log_normalizing_columns:
                                    fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'log', first_row[col])

                            # Prepare meta features if used
                            if used_meta_features:
                                meta_feat_1 = features_function.get_meta_features(
                                    target='close', first_price=first_price,
                                    window_df=fuel_df.iloc[1:].copy(),
                                    features_to_drop_or_ignore=columns_to_drop,
                                    normalized_features=normalizing_features
                                )
                                meta_feat_2 = QuantFeatures.generate_quant_meta_features(
                                    fuel_df.iloc[1:].copy(), norm_price=open_price,
                                    timestamp=None, mode='futures', return_list=True
                                )
                                all_meta_features = meta_feat_1 + meta_feat_2
                            else:
                                all_meta_features = None

                            # Prepare actual df
                            this_df1 = original_dfs_of_default_timeframe[coin].copy()
                            this_df1 = this_df1[this_df1['timestamp'] > current_test_start]
                            actual_df = this_df1.iloc[:max_timeframe].reset_index(drop=True)

                            # Store sample and actual
                            fuel_dfs.append(fuel_df.drop(fuel_df.index[0]))  # drop first row as in original
                            actuals.append((actual_df, open_price, timeframe, coin))
                            meta_features_list.append(all_meta_features)
                            metadata.append((coin, timeframe, current_test_start))

                        except Exception as e:
                            print(f"Skipping sample due to error at {coin} {timeframe} {current_test_start}: {e}")
                            # Skip this sample, continue to next without returning

            return fuel_dfs, actuals, meta_features_list, metadata

        def evaluate_predictions(
                predictions_list, actuals, metadata, coins_to_use, timeframes,
                train_hours, window_size, train_range, scaling_method,
                fuel_dfs, current_test_start
        ):
            results = []

            for idx, (
                    pred, (actual_df, open_price, timeframe, coin), (meta_coin, meta_timeframe, test_start)
            ) in enumerate(zip(predictions_list, actuals, metadata)):

                # Defensive check
                if coin != meta_coin or timeframe != meta_timeframe:
                    print(f"Warning: metadata mismatch for coin {coin} timeframe {timeframe}")

                # pred is expected to be a list or array of predictions for all horizons (e.g., length=len(timeframes))
                if pred is None or len(pred) == 0:
                    predicted_last_pnl = [None] * len(timeframes)
                    predicted_avg_pnl = [None] * len(timeframes)
                else:
                    # Compute predicted pnl for each horizon
                    predicted_prices = [open_price * np.exp(p) for p in pred]
                    predicted_last_pnl = [(price - open_price) / open_price * 100 for price in predicted_prices]

                    # Average prediction is just the predicted value here (or you can define differently)
                    predicted_avg_pnl = predicted_last_pnl  # or compute differently if needed

                # Compute actual pnl list for all horizons
                actual_pnls = []
                for horizon in timeframes:
                    try:
                        actual_price = actual_df['close'].iloc[horizon - 1]
                        actual_pnl = (actual_price - open_price) / open_price * 100
                    except IndexError:
                        actual_pnl = None
                    actual_pnls.append(actual_pnl)

                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'last_predictions': predicted_last_pnl,
                    'avg_predictions': predicted_avg_pnl,
                    'actual_pnls': actual_pnls,
                    'trained_on': train_range,
                    'fueled_on': f'{fuel_dfs[idx]["timestamp"].iloc[0]} to {test_start} (max timeframe is : {max(timeframes)})',
                    'tested_on': f'{test_start} to {actual_df["timestamp"].iloc[-1] if len(actual_df) > 0 else None}',
                    'for_coin': coin,
                    'scaling_method': scaling_method,
                    'all_predictions': predicted_prices,
                    'test_start': test_start
                }

                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)

            return results

        # Prepare all samples and actuals first
        fuel_dfs, actuals, meta_features_list, metadata = prepare_samples_and_actuals()

        # Batch predict all fuel_dfs
        predictions_list = []
        batch_size = 64  # adjust as needed

        for i in tqdm(range(0, len(fuel_dfs), batch_size), desc="Predicting batches"):
            batch = fuel_dfs[i:i + batch_size]
            batch_meta = meta_features_list[i:i + batch_size] if used_meta_features else None

            preds = TSMixer.predict_batch(
                dfs=batch,
                model=model,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop,
                debug_statements=False,
                scaling_method=scaling_method,
                meta_features_for_this_sample=batch_meta
            )
            predictions_list.extend(preds)

        # Evaluate predictions and map to actuals
        results = evaluate_predictions(
            predictions_list, actuals, metadata, coins_to_use, timeframes,
            train_hours, window_size, train_range, scaling_method,
            fuel_dfs, metadata[-1][2] if metadata else None
        )

        return pd.DataFrame(results)

        # print(f'test start: {test_start} and test hours: {test_hours}')
        # attempts = int(test_hours / max(timeframes))
        # results = []
        # pbar= tqdm(total=attempts, desc="Testing", unit="attempt")
        # for i in range(1, attempts+1):
        #     pbar.update(1)
        #     current_test_start = uiui.add_time(timestamp=test_start, n=(i-1)*max(timeframes), mode='hour')
        #     avg_predictions = {}
        #     last_predictions = {}
        #     all_predictions = {}
        #     actual_pnls = {}
        #     print(f'For attempt : {i}/{attempts} we have start: {current_test_start}')
        #
        #
        #
        #
        #     for timeframe in timeframes:
        #         for coin in coins_to_use:
        #             # print(f'for coin {coin} and timeframe {timeframe}')
        #
        #             #FOR FUEL
        #             this_df = original_dfs_of_default_timeframe[coin].copy()
        #             this_df = this_df[this_df['timestamp'] <= current_test_start]
        #             # print(f'Before reformating, this df is:\n{this_df.tail(5)}')
        #             this_df = mdfc.aggregate_df_agg(this_df, aggregate_timeframe=f'{timeframe}min', aggregate_from_back=True)
        #             this_df['timeframe'] = timeframe
        #             # print(
        #             #     f'this df before taking last values spans from {this_df["timestamp"].iloc[0]} to {this_df["timestamp"].iloc[-1]} with len: {len(this_df)}')
        #             # print(f'nan values in columns high low close open are : {this_df[["high", "low", "close", "open"]].isna().any().any()}')
        #             this_df = ff.add_features(this_df, all_features, add_meta_features=False, show_progress=False, window=timeframes[-1])
        #             # print(f'after reformating, this df is:\n{this_df.tail(5)}')
        #             fuel_df=this_df.iloc[-window_size-1:].reset_index(drop=True)
        #             # printc(f'[DEBUG LOGS IN TESTING:]\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(fuel_df)}', 'blue')
        #             # print(f'debug logs, fuel df [{window_size} last values] selected:\n{fuel_df}')
        #             if fuel_df.isna().any().any():
        #                 printc(f'Fuel df contains nan values', 'red')
        #                 # printc(f'Fuel df:\n{fuel_df}', 'red')
        #
        #             #FOR ACTUAL
        #             this_df1 = original_dfs_of_default_timeframe[coin].copy()
        #             this_df1 = this_df1[this_df1['timestamp'] > current_test_start]
        #             actual_df=this_df1.iloc[:max(timeframes)].reset_index(drop=True)
        #             print(f'[DEBUG LOGS IN TESTING:]\n\tactual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(actual_df)}')
        #             # print(f'debug logs, actual df selected:\n{actual_df}')
        #
        #             printc(f'Test logs:\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]}', 'blue')
        #             printc(f'Test logs:\n\tActual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]}', 'blue')
        #             open_price = fuel_df['close'].iloc[-1]
        #             first_price = fuel_df['close'].iloc[0]
        #             if used_meta_features:
        #                 this_samples_meta_Features = features_function.get_meta_features(target='close',
        #                                                                                  first_price=first_price,
        #                                                                                  window_df=fuel_df.iloc[1:].copy(),
        #                                                                                  features_to_drop_or_ignore=columns_to_drop,
        #                                                                                  normalized_features=normalizing_features
        #                                                                                  )
        #                 this_samples_quant_features = QuantFeatures.generate_quant_meta_features(fuel_df.iloc[1:].copy(),
        #                                                                                          norm_price=open_price,
        #                                                                                          timestamp=None,
        #                                                                                          mode='futures',
        #                                                                                          return_list=True)
        #                 all_meta_features = this_samples_meta_Features + this_samples_quant_features
        #             else:
        #                 all_meta_features = None
        #
        #             first_row = fuel_df.iloc[0]
        #             # printc(f'printing fuel df to detect nan or inf values left by accident [BEFORE NORMALIZING]:\n{fuel_df}')
        #             fuel_df['log_change'] = np.log(fuel_df['close'] / first_price)
        #             for column in fuel_df.columns:
        #                 if column in pct_normalizing_columns:
        #                     fuel_df[column] = DataPreparation.normalize(fuel_df[column], 'pct', first_row[column])
        #                 elif column in log_normalizing_columns:
        #                     fuel_df[column] = DataPreparation.normalize(fuel_df[column], 'log', first_row[column])
        #
        #
        #
        #
        #             nan_found = False
        #             required_columns = fuel_df.columns.difference(columns_to_drop)
        #             if fuel_df.isna().any().any() or fuel_df.isin([np.inf, -np.inf]).any().any():
        #                 warnings.warn("Input contains NaN or infinite values.")
        #                 for _, row in fuel_df.iterrows():
        #                     for column in required_columns:
        #                         if np.isnan(row[column]):
        #                             nan_found = True
        #                         if np.isinf(row[column]):
        #                             largest_value = fuel_df[column][
        #                                 ~fuel_df[column].isin([np.inf, -np.inf, np.nan])].abs().max()
        #                             if np.isposinf(row[column]):
        #                                 fuel_df.at[_, column] = 10 * largest_value
        #                             elif np.isneginf(row[column]):
        #                                 fuel_df.at[_, column] = -10 * largest_value
        #
        #             if nan_found or len(fuel_df) < window_size:
        #                 # Skip prediction if NaN values are found or if the DataFrame is too small
        #                 warnings.warn(f'SKipped prediction because of len fuel df : {len((fuel_df))} or nan found : {nan_found}')
        #
        #                 predicted_pnl = None
        #                 all_predictions[(coin, timeframe)] = predicted_pnl
        #                 last_predictions[(coin, timeframe)] = predicted_pnl
        #                 avg_predictions[(coin, timeframe)] = predicted_pnl
        #             else:
        #
        #
        #                 fuel_df = fuel_df.drop(fuel_df.index[0])  # Drop the first row
        #                 predictions = TSMixer.predict(
        #                     df=fuel_df,
        #                     model=model,
        #                     window_size=window_size,
        #                     scaler_obj=scaler_obj,
        #                     used_meta_features=used_meta_features,
        #                     columns_to_drop=columns_to_drop,
        #                     debug_statements=False,
        #                     scaling_method=scaling_method,
        #                     meta_features_for_this_sample=all_meta_features,
        #                 )
        #                 prediction_last = predictions[-1]
        #                 prediction_avg = sum(predictions)/len(predictions)
        #                 if prediction_last is None:
        #                     predicted_last_pnl = None
        #                 else:
        #                     predicted_last_price = open_price * np.exp(prediction_last)
        #                     predicted_last_pnl = (predicted_last_price - open_price) / open_price * 100
        #                     all_predictions[(coin,timeframe)] = [open_price*np.exp(x) for x in predictions]
        #                 last_predictions[(coin, timeframe)] = predicted_last_pnl
        #
        #                 if prediction_avg is None:
        #                     predicted_avg_pnl = None
        #                 else:
        #                     predicted_avg_price = open_price * np.exp(prediction_avg)
        #                     predicted_avg_pnl = (predicted_avg_price - open_price) / open_price * 100
        #                 avg_predictions[(coin, timeframe)] = predicted_avg_pnl
        #
        #
        #             # Calculate actual PnL
        #
        #             actual_price = actual_df['close'].iloc[timeframe-1]
        #             actual_pnl = (actual_price - open_price) / open_price * 100
        #             actual_pnls[(coin, timeframe)] = actual_pnl
        #
        #             # print(f'Debug logs: predicted vs actual :{predicted_pnl} vs {actual_pnl} for coin: {coin} and timeframe: {timeframe}')
        #
        #     # After exiting the inner loops
        #     avg_reshaped_predictions = {coin: [avg_predictions[(coin, timeframe)] for timeframe in timeframes] for coin in
        #                             coins_to_use}
        #     last_reshaped_predictions = {coin: [last_predictions[(coin, timeframe)] for timeframe in timeframes] for coin in
        #                             coins_to_use}
        #     reshaped_actual_pnls = {coin: [actual_pnls[(coin, timeframe)] for timeframe in timeframes] for coin in
        #                             coins_to_use}
        #     reshaped_all_predictions = {coin: [all_predictions[(coin, timeframe)] for timeframe in timeframes] for coin in
        #                             coins_to_use}
        #
        #     for coin in coins_to_use:
        #         obj = {
        #             'train_hours': train_hours,
        #             'window_size': window_size,
        #             'fuel_hours': window_size,
        #             'predictive_horizons': timeframes,
        #             'last_predictions': last_reshaped_predictions[coin],
        #             'avg_predictions': avg_reshaped_predictions[coin],
        #             'actual_pnls': [float(x) for x in reshaped_actual_pnls[coin]],
        #             'trained_on': train_range,
        #             'fueled on': f'{fuel_df['timestamp'].iloc[0]} to {current_test_start} (max timeframe is : {max(timeframes)})',
        #             'tested_on': f'{current_test_start} to {actual_df['timestamp'].iloc[-1]}',
        #             'for_coin': coin,
        #             'scaling_method': scaling_method,
        #             'all_predictions': reshaped_all_predictions[coin]
        #         }
        #         printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
        #
        #         results.append(obj)
        #
        # pbar.close()
        # return pd.DataFrame(results)


    USE_META_FEATURES = False
    ohlcv_features = ['volume', 'timeframe', 'coin', 'timestamp','open', 'high', 'low', 'close', 'volume', 'trade_count', 'long_volume', 'short_volume',  'long_count', 'short_count', 'open_premium',  'high_premium',  'low_premium',  'close_premium',  'depth_mean_-5p',  'depth_mean_-4p',  'depth_mean_-3p',  'depth_mean_-2p',  'depth_mean_-1p',  'depth_mean_1p',  'depth_mean_2p',  'depth_mean_3p',  'depth_mean_4p',  'depth_mean_5p',  'trade_imbalance',  'vwap',  'depth_imbalance']
    # normal_features = ['day_of_week', 'hour', 'volatility', 'macd', 'stoch_k', 'bol_b_percent', 'Lyapunov', 'shannon-entropy']
    all_features = ohlcv_features# + normal_features


    normalizing_features = ['trade_count', 'long_count', 'short_count', 'vwap', 'open_premium',  'high_premium',  'low_premium',  'close_premium', 'long_volume', 'short_volume']#, 'shannon-entropy', 'Lyapunov', 'volatility', 'macd', 'stoch_k', 'bol_b_percent']
    log_normalizing_features = ['close', 'trade_count', 'long_count', 'short_count', 'vwap', 'volume', 'long_volume', 'short_volume','depth_mean_-5p',  'depth_mean_-4p',  'depth_mean_-3p',  'depth_mean_-2p',  'depth_mean_-1p',  'depth_mean_1p',  'depth_mean_2p',  'depth_mean_3p',  'depth_mean_4p',  'depth_mean_5p']
    pct_normalizing_features = ['open_premium',  'high_premium',  'low_premium',  'close_premium', 'open', 'high', 'low', 'close',]#, 'shannon-entropy']#, 'Lyapunov', 'volatility', 'macd', 'stoch_k', 'bol_b_percent']
    non_normalizing_features = [ 'depth_imbalance', 'trade_imbalance', 'timeframe', 'coin', ] #'day_of_week', 'hour',
    dropping_features = [ 'timestamp',]

    window_sizes = [350]# [25,50,75]  # TODO FIGURE THIS OUT
    forward_sizes = [1,2,3,4,5]#,6,7,8,9,10,11,12,]#13,14,15,16,17,18,19,20,21,22,23,24]#,6,7,8]
    scaling_methods = ['robust'] #['minmax', 'yeo_johnson', 'minmax_yeo_johnson', 'robust'] #
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']
    # coins_to_use = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']#, 'ETH/USDT', 'SOL/USDT', 'LTC/USDT', 'XRP/USDT', 'DOGE/USDT', 'ADA/USDT', 'YFI/USDT', 'BNB/USDT', 'DOT/USDT', 'LINK/USDT', 'MATIC/USDT', 'AVAX/USDT', 'UNI/USDT', 'FIL/USDT', 'ATOM/USDT', 'XLM/USDT', 'TRX/USDT', 'ALGO/USDT', 'SAND/USDT', 'MANA/USDT', 'CHZ/USDT', 'NEAR/USDT', 'HBAR/USDT', 'ZIL/USDT',]
    # coint_to_test = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT'] #['LTC/USDT', 'XRP/USDT', 'DOGE/USDT', 'ADA/USDT', 'YFI/USDT']
    coint_to_test = coins_to_use
    start_date = '2021-01-01 00:00:00'
    data_start = '2023-01-01 00:00:00'
    end_date = '2025-05-31 23:59:59'

    training_hours =[None]
    test_hours = 30 * 24
    for NORMALIZING_METHOD in scaling_methods:
        for window_size in window_sizes:
            for train_hours in training_hours:

                dfs = {}
                original_dfs = {}
                anomalies = []
                for coin in coins_to_use:
                    df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe='1min')
                    # df = uiui.reverse_timestamp_conversion(df)
                    df['coin'] = ff.get_coins_index(coin)
                    # Check for rows with NaN values
                    if df.isna().any().any():
                        df = fill_nan_with_previous(df)
                    original_dfs[coin] = df.copy()
                    anomalies.append(
                        ff.calculate_pct_change_and_anomalies_timeframes_logarithmic(df, timeframes=forward_sizes, window_size=window_size))
                    for timeframe in forward_sizes:
                        if timeframe !=1:
                            print(f'resampling/aggregating with : {f'{timeframe}min'} for coin: {coin}')
                            timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=f'{timeframe}min', aggregate_from_back=True)
                        else:
                            timed_df = df.copy()


                        for column in ['vwap', 'open', 'high', 'low', 'close']:
                            timed_df[column].fillna(method='ffill', inplace=True)
                        for column in timed_df.columns:
                            if timed_df[column].isna().any():
                                printc(
                                    f'Found NaN values in column {column} of df for coin: {coin} and timeframe: {timeframe}',
                                    'red')

                        timed_df = ff.add_features(timed_df, all_features, add_meta_features=False, window=forward_sizes[-1])
                        timed_df['coin'] = ff.get_coins_index(coin)
                        timed_df['timeframe'] = timeframe
                        printc(
                            f'Showcasing start of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.head(5)}',
                            'blue')

                        printc(f'Showcasing end of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}', 'blue')
                        dfs[(coin, timeframe)] = timed_df

                new_anomalies = {}
                for timeframe in forward_sizes:
                    new_anomalies[timeframe] = [min(x[timeframe][0] for x in anomalies),
                                                max(x[timeframe][1] for x in anomalies)]
                print(new_anomalies)
                example_df = original_dfs[coins_to_use[0]].copy()

                for coin in coins_to_use:
                    #print the columns with nan values, and how many ine ach column
                    if original_dfs[coin].isna().any().any():
                        printc(f'Found NaN values in original df for coin: {coin}', 'red')
                        printc(f'Columns with NaN values:\n{original_dfs[coin].isna().sum()}', 'red')
                        #print the rows with nan values:
                        printc(f'Rows with NaN values:\n{original_dfs[coin][original_dfs[coin].isna().any(axis=1)]}', 'red')
                start_date = '2024-06-01 00:00:00'
                # locate the index of startdate in the example df
                start_date_index = example_df[example_df['timestamp'] == start_date].index[0]
                current_timestamp=start_date
                printc(f'First possible timestamp to fit train: {start_date_index}-->{current_timestamp}', 'blue')
                iterator = start_date_index
                printc(f'Current timestamp: {current_timestamp} and iterator is : {iterator}', 'blue')
                printc(f'total values in example df: {len(example_df)}', 'blue')
                while current_timestamp<uiui.subtract_time(timestamp=end_date, n=test_hours, mode='hour'):
                    dfs_for_this_train = []
                    for timeframe in forward_sizes:

                        for coin in coins_to_use:
                            this_df = dfs[(coin, timeframe)].copy()
                            this_df = this_df[this_df['timestamp'] <= current_timestamp]
                            this_df = this_df[-train_hours:] if train_hours is not None else this_df.copy()
                            #take last window size values of this df
                            # this_df = this_df.iloc[-window_size:]
                            printc(f'Appending df for coin: {coin} and timeframe: {timeframe} with total values: {len(this_df)} and values from {this_df['timestamp'].iloc[0]} to {this_df['timestamp'].iloc[-1]}', 'blue')
                            dfs_for_this_train.append(this_df)
                        # printc(f'Training on {coins_to_use} for timeframe: {timeframe}', 'blue')


                    model, obj = TSMixer.train_tsmixer(dfs_for_this_train, window_size=window_size, columns_to_drop=dropping_features, normalizing_features=normalizing_features,
                                                       non_normalzing_features=non_normalizing_features, log_normalizing_features=log_normalizing_features, pct_normalizing_features=pct_normalizing_features,
                                                       accepted_range=new_anomalies, scaling_method=NORMALIZING_METHOD, use_meta_features=USE_META_FEATURES, output_chunk=60)

                    print(f'train returned obj:\n{obj}')
                    scaler_obj = obj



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
                    response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, model=model, scaler_obj=scaler_obj, used_meta_features=USE_META_FEATURES, columns_to_drop=dropping_features, coins_to_use=coint_to_test, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours, scaling_method=NORMALIZING_METHOD, log_normalizing_columns=log_normalizing_features, pct_normalizing_columns=pct_normalizing_features)
                    # exit()
                    response.to_csv('NEW_FEATURES_ONLY_TSMIXER_ADA_SOL_BNB_LTC_350min_12h_ahead.csv', mode='a', index=False)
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


TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_1model()