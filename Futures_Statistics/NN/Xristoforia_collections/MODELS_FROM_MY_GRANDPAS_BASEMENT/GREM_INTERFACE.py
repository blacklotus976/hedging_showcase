import pandas as pd
from Futures_Statistics.random import G_R_E_M_editor as Grem
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation


def train_core(DataPreparationOBJ, scaling_method='robust'):
    model = Grem.GremEditor()
    try:
        MF_DATA = DataPreparationOBJ['MF_DATA']
        MF_DATA_NAMES = DataPreparationOBJ['meta_features_ordered']

    except Exception as e:
        MF_DATA = None
        MF_DATA_NAMES = None

    X_data =np.array(DataPreparationOBJ['X_DATA'])
    Y_data = np.array(DataPreparationOBJ['Y_DATA'])
    try:
        X_DATA_NAMES = DataPreparationOBJ['features_names_ordered']
    except Exception as e:
        X_DATA_NAMES = None


    if scaling_method is not None and scaling_method != '':
        scaled_obj = DataPreparation.temp_scale(X_data, Y_data, scaling_method, MF_DATA)
        print(f'sacling data')
        if MF_DATA is not None:
            MF_DATA = scaled_obj['MF_DATA_SCALED']
            mf_scalers = scaled_obj['meta_features_scalers']
        x_scalers = scaled_obj['X_scalers']
        y_scalers = scaled_obj['Y_scalers']
        X_data = scaled_obj['X_DATA_SCALED']
        print(X_data[0])
        Y_data = scaled_obj['Y_DATA_SCALED']
        print(Y_data[0])


    model.train(np.array(X_data), np.array(Y_data), X_data_names=X_DATA_NAMES)
    obj = {}
    obj['scaling_technique_used'] = scaling_method
    obj[
        'comment'] = f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if MF_DATA is not None:
        obj['meta_features_used'] = True
        if scaling_method is not None and scaling_method != '':
            obj['meta_features_scalers'] = mf_scalers
    if scaling_method is not None and scaling_method != '':
        obj['X_scalers'] = x_scalers
        obj['Y_scalers'] = y_scalers

    return model, obj

def train_grem_hedge(dfs, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation_n=None, wanted_validation_mode=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True):

    dataobj = DataPreparation.prepare_data_hedge(
        dfs=dfs, window_size=window_size,
        columns_to_drop=columns_to_drop,
        normalizing_features=normalizing_features,
        log_normalizing_features=log_normalizing_features,
        pct_normalizing_features=pct_normalizing_features,
        wanted_validation_n=wanted_validation_n,
        wanted_validation_mode=wanted_validation_mode,
        step=step,
        normalize_per_sample=True,
        use_meta_features=use_meta_features, show_data_analysis=show_data_analysis, #show_data_analysis,
        debug_statements=False,
        target_columns=target_columns,
        output_chunk=output_chunk, request_features_names_in_order=True,
        request_copy_with_extended_targets=False)

    X_DATA  = dataobj['X_DATA']
    random_sample_example_id = int(len(dataobj['X_DATA']) / 2)
    X_DATA_NAMES = dataobj['features_names_ordered']
    Y_DATA = dataobj['Y_DATA']
    if use_meta_features:
        MF_DATA = dataobj['MF_DATA']
        MF_DATA_NAMES = dataobj['meta_features_ordered']
    len_of_x_sample_is = len(X_DATA[random_sample_example_id][0])
    if use_meta_features:
        len_of_mf_sample_is = len(MF_DATA[random_sample_example_id])
    for i in range(len_of_x_sample_is):
        try:
            print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
        except IndexError:
            try:
                print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [OUT OF RANGE - MISSING - TRAIN MISMATCH]')
            except IndexError:
                print(f'X NAME: [OUT OF RANGE - MISSING - TRAIN MISMATCH], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
    if use_meta_features:
        for i in range(len_of_mf_sample_is):
            print(f'MF NAME: [{MF_DATA_NAMES[i]}], VALUE: [{MF_DATA[random_sample_example_id][i]}]')


    print(f'example is :\nX: {[random_sample_example_id][0]}\nY: {dataobj['Y_DATA'][random_sample_example_id]}')
    if use_meta_features:
        print(f'\nMF:  {dataobj['MF_DATA'][random_sample_example_id]}')
    print(f'feature anmes:  {dataobj['features_names_ordered']}')
    if use_meta_features:
        print(f'meta features anmes : {dataobj['meta_features_ordered']}')
    return train_core(dataobj, scaling_method=scaling_method)


def predict(model: Grem, x_sample: pd.DataFrame, window_size, scaler_obj, used_meta_features, columns_to_drop, debug_statements=False, meta_features_for_this_sample=None):
    x_sample = x_sample.iloc[:window_size]
    x_sample.drop(columns=columns_to_drop, inplace=True)
    features_df = x_sample
    if features_df.isna().any().any() or features_df.isin([np.inf, -np.inf]).any().any():
        # print(features_df)
        warnings.warn("Input contains NaN or infinite values.")
        for _, row in features_df.iterrows():
            for column in features_df.columns:
                if np.isnan(row[column]):
                    warnings.warn(
                        f'nan value found in predict fuel df, column: {column}. heres a preview:\n{features_df}')
                    # print(f'nan value found in predict fuel df, column: {column}. heres a preview:\n{features_df}')
                    return None
                if np.isinf(row[column]):
                    # Find the largest absolute value in the column, ignoring inf and NaN
                    largest_value = features_df[column][
                        ~features_df[column].isin([np.inf, -np.inf, np.nan])].abs().max()
                    if np.isposinf(row[column]):
                        features_df.at[_, column] = 10 * largest_value
                    elif np.isneginf(row[column]):
                        features_df.at[_, column] = -10 * largest_value

    features = features_df.values
    try:
        # print(f'scaling :  {scaler_obj['scaling_technique_used']}')
        if scaler_obj['scaling_technique_used'] is not None and scaler_obj['scaling_technique_used'] != '':
            x_scaler_list = scaler_obj['X_scalers']
            y_scaler_list = scaler_obj['Y_scalers']
            if used_meta_features:
                meta_scalers_list = scaler_obj['meta_features_scalers']
                meta_features_for_this_sample = np.array(meta_features_for_this_sample)

            if scaler_obj['scaling_technique_used'] == 'robust':
                features_scaled = x_scaler_list[0].transform(features)
                if used_meta_features:
                    if any(np.isnan(x) for x in meta_features_for_this_sample):
                        print(f'Found nan in meta features: {meta_features_for_this_sample}')
                    Meta_Features_scaled = meta_scalers_list[0].fit_transform(meta_features_for_this_sample.reshape(1, -1))
            else:
                raise ValueError(f"Unsupported scaling method: {scaler_obj['scaling_technique_used']}")

            prediction = model.make_prediction_advanced(current_features=features if (scaler_obj['scaling_technique_used'] is not None and scaler_obj['scaling_technique_used'] != '') else features_scaled, debug_mode=False)
            if debug_statements: print(prediction)
            return_list = []
            for column in prediction.columns:
                return_list.append(prediction[column].values.tolist()[0])
            #TODO: unscale
            return return_list
    except Exception as e:
        print(f'Incoming columns were {x_sample.columns}')
        raise(e)

def predict_batch(
    dfs,  # list of input DataFrames (fuel dfs)
    model,
    window_size,
    scaler_obj,
    used_meta_features,
    columns_to_drop,
    debug_statements=False,
    meta_features_for_this_sample=None,  # list of meta features arrays or None
    batch_size=32
):
    """
        Batch predict on multiple fuel dfs.

        Parameters:
        - dfs: list of pandas DataFrames, each input sample.
        - meta_features_for_this_sample: list of meta feature arrays corresponding to dfs, or None if not used.
        - batch_size: how many samples to process per batch.

        Returns:
        - list of predicted arrays (each of length output_chunk_length)
        """
    if used_meta_features and meta_features_for_this_sample is None:
        raise ValueError("Meta features are used but no meta features provided.")

    results = []

    total = len(dfs)
    for start_idx in tqdm(range(0, total, batch_size), desc="Batch Predicting"):
        end_idx = min(start_idx + batch_size, total)
        batch_dfs = dfs[start_idx:end_idx]
        batch_meta = None
        if used_meta_features:
            batch_meta = meta_features_for_this_sample[start_idx:end_idx]

        # Process each sample in batch
        batch_preds = []
        pbar = tqdm(total=len(batch_dfs), desc='inside predictions')
        for idx, df in enumerate(batch_dfs):
            # Prepare meta features for this sample if used
            meta_feat = batch_meta[idx] if used_meta_features else None

            # Call your single predict function (adjusted to accept df and meta_feat)
            pred = predict(
                x_sample=df,
                model=model,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop,
                debug_statements=debug_statements,
                meta_features_for_this_sample=meta_feat,
            )
            batch_preds.append(pred)
            pbar.update(1)

        pbar.close()
        results.extend(batch_preds)

    return results


from collections import Counter
import tqdm
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import numpy as np
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
import warnings
from Futures_Statistics.Wrappers import printc


from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.SupportiveFunctions import add_hedge_parameters_to_df, compute_wave_pattern_features_abstract
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.GeneralSupportiveFunctions import fill_nan_with_previous

#TRY FEATURES ONLY AND HEDGE CLASSIFICATION
def GREM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE():
    def test_instance(
            original_dfs_of_default_timeframe, test_start, test_hours, model, scaler_obj,
            used_meta_features, pct_normalizing_columns, log_normalizing_columns, columns_to_drop,
            coins_to_use, scaling_method, base_timeframe, ahead_timeframe, timeframes=[1, 2, 3, 4, 5],
            train_range='rather not say',
            train_hours=0, window_size=75
    ):
        max_timeframe = max(timeframes)

        def prepare_samples_and_actuals():
            attempts = int(test_hours / max_timeframe)
            fuel_dfs = []
            actuals = []
            meta_features_list = []
            metadata = []
            if base_timeframe == 'h':
                coin_minute_data = {}
                for coin in coins_to_use:
                    minute_df = mdfc.get_coin_data_advanced(coin=coin, start_date=test_start,
                                                            end_date=uiui.add_time(timestamp=test_start,
                                                                                   n=attempts * max_timeframe,
                                                                                   mode='hour'),
                                                            aggregate_timeframe='1min')
                    coin_minute_data[coin] = minute_df

            for i in tqdm(range(attempts), desc="Preparing samples"):
                current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')

                for timeframe in timeframes:
                    for coin in coins_to_use:
                        # try:
                        # Prepare fuel df
                        this_df = original_dfs_of_default_timeframe[coin].copy()
                        this_df1 = this_df[this_df['timestamp'] <= current_test_start]
                        this_df1 = mdfc.aggregate_df_agg(this_df1, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                                                         aggregate_from_back=True)

                        this_df1['timeframe'] = timeframe
                        this_df1 = ff.add_features(this_df1, all_features, add_meta_features=False,
                                                   show_progress=False, window=timeframes[-1])
                        fuel_df = this_df1.iloc[-window_size - 1:].reset_index(drop=True)

                        df_for_hedge_calculations = minute_df[(
                                    (minute_df['timestamp'] >= fuel_df['timestamp'].iloc[0]) & (
                                        minute_df['timestamp'] <= fuel_df['timestamp'].iloc[
                                    -1]))] if base_timeframe == 'h' else this_df1[(
                                    (this_df1['timestamp'] >= fuel_df['timestamp'].iloc[0]) & (
                                        this_df1['timestamp'] <= fuel_df['timestamp'].iloc[-1]))]
                        fuel_df = add_hedge_parameters_to_df(fuel_df, df_for_hedge_calculations,
                                                             timeframe=fuel_df['timeframe'].iloc[0])
                        fuel_df['hedge_parameter1'] = fuel_df['practical_distance']
                        fuel_df['hedge_parameter2'] = fuel_df['practical_distance_freq']
                        fuel_df.drop(columns=['theoretical_distance', 'theoretical_distance_freq', 'practical_distance',
                                              'practical_distance_freq'], inplace=True)
                        fuel_df.drop(fuel_df.index[0], inplace=True)
                        print(
                            f'Fuel df has {len(fuel_df)} rows, ranging from {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]}')
                        print(
                            f'df for hedge parameters df has {len(df_for_hedge_calculations)} rows, ranging from {df_for_hedge_calculations['timestamp'].iloc[0]} to {df_for_hedge_calculations['timestamp'].iloc[-1]}')

                        # Check for NaNs or insufficient length
                        if fuel_df.isna().any().any() or len(fuel_df) < window_size:
                            print(fuel_df)
                            raise ValueError(
                                f"NaN [{fuel_df.isna().any().any()}] or insufficient length [{len(fuel_df) < window_size}] in fuel_df for {coin} {timeframe} at {current_test_start}")

                        # Normalize columns
                        first_row = fuel_df.iloc[0]
                        first_price = fuel_df['close'].iloc[0]
                        open_price = fuel_df['close'].iloc[-1]
                        # Prepare meta features if used
                        if used_meta_features:
                            meta_feat_1 = features_function.get_meta_features_hedge(
                                first_price=first_price,
                                window_df=fuel_df.copy(),
                            )
                            meta_feat_2 = QuantFeatures.generate_quant_meta_features_hedge(
                                fuel_df.copy(), mode='futures', return_list=True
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
                                                                           mode='hour' if ahead_timeframe == 'h' else ahead_timeframe,
                                                                           n=timeframe)))]
                        actual_df = this_df2.reset_index(
                            drop=True)  # this_df2.iloc[:max_timeframe].reset_index(drop=True)
                        # actual range expressed in 1 minute values (base timeframe)
                        actual = compute_wave_pattern_features_abstract(actual_df['close'].values.tolist())
                        print(
                            f'actual configured for range :{actual_df['timestamp'].iloc[0]}->{actual_df['timestamp'].iloc[-1]}')
                        # Store sample and actual
                        fuel_dfs.append(fuel_df)  # drop first row as in original
                        actuals.append((actual_df, actual, timeframe, coin))
                        meta_features_list.append(all_meta_features)
                        metadata.append((coin, timeframe, current_test_start))

                        # except Exception as e:
                        #     print(f"Skipping sample due to error at {coin} {timeframe} {current_test_start}: {e}")
                        #     # Skip this sample, continue to next without returning

            return fuel_dfs, actuals, meta_features_list, metadata

        def evaluate_predictions(
                predictions_list, actuals, metadata, coins_to_use, timeframes,
                train_hours, window_size, train_range, scaling_method,
                fuel_dfs, current_test_start
        ):
            results = []

            for idx, (
                    pred, (actual_df, actual, timeframe, coin), (meta_coin, meta_timeframe, test_start)
            ) in enumerate(zip(predictions_list, actuals, metadata)):

                # Defensive check
                if coin != meta_coin or timeframe != meta_timeframe:
                    print(f"Warning: metadata mismatch for coin {coin} timeframe {timeframe}")

                # pred is expected to be a list or array of predictions for all horizons (e.g., length=len(timeframes))
                if pred is None or len(pred) == 0:
                    predictions = [None] * len(timeframes)
                else:
                    # Compute predicted pnl for each horizon
                    predictions = [p for p in pred]

                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'predictions': predictions,
                    'actual_pnls': actual,
                    'trained_on': train_range,
                    'fueled_on': f'{fuel_dfs[idx]["timestamp"].iloc[0]} to {test_start} (max timeframe is : {max(timeframes)})',
                    'tested_on': f'{test_start} to {actual_df["timestamp"].iloc[-1] if len(actual_df) > 0 else None}',
                    'for_coin': coin,
                    'scaling_method': scaling_method,
                    'test_start': test_start
                }

                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)

            return results

        # Prepare all samples and actuals first
        fuel_dfs, actuals, meta_features_list, metadata = prepare_samples_and_actuals()

        # Batch predict all fuel_dfs
        predictions_list = []
        batch_size = 32  # adjust as needed

        for i in tqdm(range(0, len(fuel_dfs), batch_size), desc="Predicting batches"):
            batch = fuel_dfs[i:i + batch_size]
            batch_meta = meta_features_list[i:i + batch_size] if used_meta_features else None

            preds = predict_batch(
                dfs=batch,
                model=model,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop+['hedge_parameter1', 'hedge_parameter2'],
                debug_statements=False,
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


    USE_META_FEATURES = False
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
    forward_sizes = [1]#,2,3,4,5,6,7,8,9,10,11,12]
    scaling_methods = ['robust'] #['minmax', 'yeo_johnson', 'minmax_yeo_johnson', 'robust'] #
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    large_df = pd.DataFrame()
    is_first = True
    # coins_to_use = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']
    # coint_to_test = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'BNB/USDT', 'LTC/USDT', 'SOL/USDT', 'XRP/USDT', 'YFI/USDT']
    coins_to_use = ['ADA/USDT']
    coint_to_test = ['ADA/USDT']


    start_date = '2023-01-01 00:00:00'
    end_date = '2025-04-27 23:59:59'
    data_start = '2024-05-01 00:00:00'
    start_date = '2024-06-01 00:00:00'
    base_timeframe = 'min'
    ahead_timeframe = 'h'
    output_chunk = 1


    training_hours =[None]#, 5000, 10000]#,5000,10000,15000] # [15000]  # Train for longer, not just 2500-4000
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
                            print(f'resampling/aggregating with : {f'{timeframe}{base_timeframe}'}}} for coin: {coin}')
                            timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=f'{timeframe}h',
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

                    for df in dfs_for_this_train:
                        # minute_df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe='1h')
                        minute_df = mdfc.get_coin_data_advanced(coin=features_function.get_coin_from_index(df['coin'].iloc[0]),
                                    start_date=str(df['timestamp'].iloc[0]), end_date=str(df['timestamp'].iloc[-1]), aggregate_timeframe='1min')
                        print(f'len of df is {len(df)}, covering range {df['timestamp'].iloc[0]} to {df['timestamp'].iloc[-1]}')
                        print(f'len of minute df is {len(minute_df)}, covering range {minute_df['timestamp'].iloc[0]} to {minute_df['timestamp'].iloc[-1]}')

                        df = add_hedge_parameters_to_df(df, minute_df, timeframe=df['timeframe'].iloc[0])
                        # df['hedge_parameter1'] = df['theoretical_distance']
                        # df['hedge_parameter2'] = df['theoretical_distance_freq']
                        df['hedge_parameter1'] = df['practical_distance']
                        df['hedge_parameter2'] = df['practical_distance_freq']
                        df.drop(columns=['theoretical_distance', 'theoretical_distance_freq', 'practical_distance', 'practical_distance_freq'], inplace=True)

                        # train_tsmixer_hedge(dfs, window_size, columns_to_drop, normalizing_features,
                        #                     log_normalizing_features, pct_normalizing_features,
                        #                     wanted_validation_n=None, wanted_validation_mode=None, step='custom',
                        #                     output_chunk=1, scaling_method='minmax', show_data_analysis=False,
                        #                     use_meta_features=True):

                    model, obj = train_grem_hedge(dfs=dfs_for_this_train, target_columns=['hedge_parameter1', 'hedge_parameter2'], window_size=window_size, columns_to_drop=dropping_features,
                                                             normalizing_features=normalizing_features, pct_normalizing_features=pct_normalizing_features, log_normalizing_features=log_normalizing_features,
                                                            scaling_method=NORMALIZING_METHOD, use_meta_features=USE_META_FEATURES, show_data_analysis=False)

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
                    response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, model=model, scaler_obj=scaler_obj, used_meta_features=USE_META_FEATURES, pct_normalizing_columns=pct_normalizing_features, log_normalizing_columns=log_normalizing_features, columns_to_drop=dropping_features, coins_to_use=coint_to_test, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours, scaling_method=NORMALIZING_METHOD, ahead_timeframe=ahead_timeframe, base_timeframe=base_timeframe)
                    # exit()
                    response.to_csv(f'TSMIXER_HEDGE_NEW_DATA_8_COINS_12AHEAD_W75_{coins_to_use[0]}.csv', mode='a', index=False)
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


GREM_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE()