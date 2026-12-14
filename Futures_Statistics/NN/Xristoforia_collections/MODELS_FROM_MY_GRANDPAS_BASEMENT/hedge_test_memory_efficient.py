import tqdm
import pandas as pd

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.HedgeMasterLoss import \
    HedgeMaster, HedgeMasterStatisticsFN
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.LCL import \
    LinearCombinationofLosses

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from collections import Counter
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function, DataPreparation
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.GeneralSupportiveFunctions import fill_nan_with_previous
import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.AlmostNormal import BasicFeatures
import pandas as pd
import warnings
import shutil
import os
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DMO
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.LossCallbacks import TrainLossHistory
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.TradingTrainLoss import  TradingDirectionLoss
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutActivations import ActivationsCollection
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import SupportiveFunctions

def TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE():
    def load_npz_to_df(path):
        print(f'type:{type(path)} and path: {path}')
        if path.endswith('.csv'):
            df = pd.read_csv(path)
        elif path.endswith('.npz'):
            arr = np.load(path)
            df = pd.DataFrame(arr['data'], columns=arr['columns'])
        else:
            raise ValueError(f"Unknown file type: {path}")
        #nake timestmap calumn datetime object
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        else:
            warnings.warn(f"No 'timestamp' column found in {path}.")
        return df

    def print_unique_value_counts(df:pd.DataFrame, column_name:str):
        value_counts = df[column_name].value_counts()
        for val, count in value_counts.items():
            print(f"Value: {val} - Count: {count}")

    def test_instance(dmo_obj: DMO.DescriptiveModelObject,
            original_dfs_of_default_timeframe, test_start, test_hours, model, scaler_obj,
            used_meta_features, pct_normalizing_columns, log_normalizing_columns, columns_to_drop,
            coins_to_use, scaling_method, base_timeframe, ahead_timeframe, timeframes=[1, 2, 3, 4, 5],
            train_range='rather not say',
            train_hours=0, window_size=75, add_actuals=False
    ):
        this_from_end_of_training_counter = 0
        max_timeframe = max(timeframes)
        attempts = int(test_hours / max_timeframe)
        results = []


        ###################DF EDIT BECAUSE IT TAKES TOO LONG#############
        dictionary_for_preedited_dataframes = {}
        pbar_df = tqdm(total=len(coins_to_use)*len(timeframes), desc='Pre-fixing dataframes')
        for coin in coins_to_use:
            df = load_npz_to_df(original_dfs_of_default_timeframe[coin])
            this_df = df.copy()
            for timeframe in timeframes:
                extra_agg_dict = BasicFeatures.build_extra_features_agg_dict(df_columns=this_df.columns)
                if timeframe != 1:
                    this_df_timed = mdfc.aggregate_df_agg(this_df, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                                                 aggregate_from_back=True, additional_aggs=extra_agg_dict)
                else:
                    this_df_timed = this_df.copy()

                this_df_timed['coin'] = ff.get_coins_index(coin)
                this_df_timed['timeframe'] = timeframe

                # part where we add hedge params
                this_df_timed = SupportiveFunctions.assign_hedge_params_fast_real(df=this_df_timed, minute_df=this_df,
                                                                             range_for_hedge=thisDMO.output_chunk_size,
                                                                             df_timeframe_str=f"{this_df_timed['timeframe'].iloc[0]}{base_timeframe}")
                this_df_timed = this_df_timed.reindex(sorted(this_df_timed.columns), axis=1)

                save_path = f"testing_dfs/{coin.replace('/', '-')}_{timeframe}tf.csv"  # ./
                save_path = os.path.join(complete_folder_for_testing, save_path)
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                this_df_timed.to_csv(save_path, index=False)
                np.savez(save_path.replace('.csv', '.npz'),
                         data=this_df_timed.values,
                         columns=np.array(this_df_timed.columns, dtype=str))
                dictionary_for_preedited_dataframes[(coin, timeframe)] = save_path

                pbar_df.update(1)
        #################################################################


        for i in tqdm(range(attempts), desc="Testing"):
            this_from_end_of_training_counter += 1
            current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')
            for coin in coins_to_use:

                fuel_dfs = []
                actuals = []
                meta_features_list = []
                test_metadata = []

                # Prepare fuel and actuals for all timeframes for this coin and test start
                for timeframe in timeframes:
                    try:
                        this_df = load_npz_to_df(dictionary_for_preedited_dataframes[(coin, timeframe)])
                        # Prepare fuel df
                        # this_df = original_dfs_of_default_timeframe[coin].copy()
                        # this_df = load_npz_to_df(original_dfs_of_default_timeframe[coin])

                        this_df1 = this_df[this_df['timestamp'] <= current_test_start]
                        # minute_df_for_hedge_parameters = this_df1.copy()
                        # this_df1 = mdfc.aggregate_df_agg(this_df1, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                        #                                  aggregate_from_back=True, additional_aggs=extra_agg_dict)


                        # this_df1['timeframe'] = timeframe
                        # this_df1 = SupportiveFunctions.assign_hedge_params_fast_real(df=this_df1, minute_df=minute_df_for_hedge_parameters, range_for_hedge=thisDMO.output_chunk_size,
                        #                                                         df_timeframe_str=f"{this_df1['timeframe'].iloc[0]}{base_timeframe}")

                        # this_df1 = ff.add_features(this_df1, thisDMO.all_features, add_meta_features=False, show_progress=False,
                        #                            window=timeframes[-1])

                        fuel_df = this_df1.iloc[-window_size - 1:].reset_index(drop=True)
                        # fuel_df = fuel_df.reindex(sorted(fuel_df.columns), axis=1)

                        if fuel_df.isna().any().any() or len(fuel_df) < window_size:
                            raise ValueError(
                                f"NaN or insufficient length in fuel_df for {coin} {timeframe} at {current_test_start}")

                        first_row = fuel_df.iloc[0]
                        first_price = fuel_df['close'].iloc[0]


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
                                # print(f' pct norm col : {col}')
                            elif col in log_normalizing_columns:
                                fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'log', first_row[col])
                                # print(f' log norm col : {col}')

                        if add_actuals:
                            # Prepare actual df
                            # this_df2 = original_dfs_of_default_timeframe[coin].copy()

                            this_df2 = this_df[((this_df['timestamp'] > current_test_start) & (
                                        this_df['timestamp'] <= uiui.add_time(timestamp=current_test_start,
                                                                               mode='hour' if ahead_timeframe == 'h' else 'minute',
                                                                               n=timeframe*output_chunk)))]
                            # print(f'base for actual df has : {len(this_df2)} rows with timeframe: {timeframe} timeframe and expressed in {ahead_timeframe}')

                            actual_df = this_df2.reset_index(drop=True)
                            # actual_df_minute_wise = this_df2.copy()
                            # actual_df = mdfc.aggregate_df_agg(actual_df, aggregate_timeframe=f'{timeframe}{ahead_timeframe}', additional_aggs=extra_agg_dict)
                            # actual_df['timeframe'] = timeframe
                            # actual_df = SupportiveFunctions.assign_hedge_params_fast_real(df=actual_df, minute_df=actual_df_minute_wise, range_for_hedge=thisDMO.output_chunk_size,
                            #                                                         df_timeframe_str=f"{actual_df['timeframe'].iloc[0]}{base_timeframe}")

                            actuals.append({
                                'actual_df': actual_df,
                                'timeframe': timeframe,
                            })
                        else:
                            actuals.append({
                                'actual_df': None,
                                'timeframe': None,
                            })

                        # actual = actual_df[thisDMO.target_columns]
                        # print(f'agg actual df has : {len(actual_df)} rows with timeframe: {timeframe}{ahead_timeframe} timeframe')
                        # Store
                        fuel_dfs.append(fuel_df.drop(fuel_df.index[0]))

                        meta_features_list.append(all_meta_features)
                        test_metadata.append({
                            'coin': coin,
                            'timeframe': timeframe,
                            'test_start': current_test_start
                        })

                    except Exception as e:
                        print(f"TestingLogs:\n\tSkipping sample due to error at {coin} {timeframe} {current_test_start}: {e}")
                        fuel_dfs.append(None)
                        actuals.append(None)
                        meta_features_list.append(None)
                        test_metadata.append({
                            'coin': coin,
                            'timeframe': timeframe,
                            'test_start': current_test_start
                        })

                dmo_obj.store_predictions_samples_for_batch_predicting(x_samples=fuel_dfs, mf_samples=meta_features_list)
                # Batch predict for all timeframes for this coin and test start
                preds = dmo_obj.predict_batch()
                actuals_per_timeframe = []
                predictions_max = []
                predictions_min = []
                predictions_avg = []
                predictions_last = []
                predictions_mode = []
                all_preds = []

                actual_max = []
                actual_min = []
                actual_last = []
                actual_all = []

                for idx, (pred, actual_info, meta) in enumerate(zip(preds, actuals, test_metadata)):
                    # print(f"Prediction index {idx}, type: {type(pred)}")
                    # if pred is None:
                    #     print("Prediction is None")
                    # elif isinstance(pred, (list, np.ndarray)):
                    #     # print(f"Prediction shape: {np.shape(pred)}")
                    #     if isinstance(pred, list):
                    #         # print(f"    Length of list: {len(pred)}")
                    #     # Add additional checks if needed, e.g. shape[0]==60, etc.
                    # else:
                    #     print("Prediction is invalid type")

                    tf = meta['timeframe']
                    coin = meta['coin']

                    if pred is None:
                        # No prediction for this timeframe
                        predictions_max.append(None)
                        predictions_min.append(None)
                        predictions_avg.append(None)
                        predictions_last.append(None)
                        predictions_mode.append(None)
                    else:
                        # Convert prediction to np array if needed
                        pred = np.array(pred)
                        # print(f'got predictions : {pred}')
                        valid_predictions = [x[0] for x in pred if x[1] > 0]
                        if len(valid_predictions) == 0:
                            max_price = [0,-1]
                            min_price = [0,-1]
                            avg_price = [0,-1]
                            last_price = [0,-1]
                        else:
                        # if len(valid_predictions) == 0: valid_predictions = [[0, -1]]
                            max_price = [np.max(valid_predictions),1]
                            min_price = [np.min(valid_predictions), 1]
                            avg_price = [np.mean(valid_predictions), 1]
                            last_price = [valid_predictions[-1], 1]


                        # Append stats to corresponding lists
                        predictions_max.append(max_price)
                        predictions_min.append(min_price)
                        predictions_avg.append(avg_price)
                        predictions_last.append(last_price)
                        all_preds.append(pred)



                    # Prepare actuals
                    if actual_info is None:
                        actuals_per_timeframe.append({'timeframe': tf, 'actual': None})
                    else:
                        if add_actuals:
                            actual_prices = actual_info['actual_df'][thisDMO.target_columns].values
                            waves = [x[0] for x in actual_prices]
                            actual_max.append(max(waves))
                            actual_min.append(min(waves))
                            actual_last.append(waves[-1])
                            actual_all = actual_prices
                            actuals_per_timeframe.append({'timeframe': meta['timeframe'], 'actual_last': actual_last,
                                                          'actual_max':actual_max, 'actual_min':actual_min, 'actual_all':actual_all})
                        else:
                            actuals_per_timeframe.append({'timeframe': meta['timeframe'], 'actual_last': None,
                                                          'actual_max': None, 'actual_min': None,
                                                          'actual_all': None})


                # Compose the main result object with separate stat lists
                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'predictions_max': predictions_max,
                    'predictions_min': predictions_min,
                    'predictions_avg': predictions_avg,
                    'predictions_last': predictions_last,
                    'all_predictions': all_preds,
                    'actual_max': actual_max,
                    'actual_min': actual_min,
                    'actual_last': actual_last,
                    'type': 'pct_changes from open_price, same for actual',
                    'actuals': actuals_per_timeframe,
                    'trained_on': train_range,
                    'fueled_on': f'{fuel_dfs[0]["timestamp"].iloc[-1] if fuel_dfs[0] is not None else None} to {current_test_start} (max timeframe is : {max_timeframe})',
                    # 'tested_on': f'{current_test_start} to {actuals[-1]["actual_df"]["timestamp"].iloc[-1] if actuals[0] and len(actuals[0]["actual_df"]) > 0 else None}',
                    'for_coin': coin,
                    'scaling_method': scaling_method,
                    'test_start': current_test_start,
                    'distance_from_train_ending': this_from_end_of_training_counter,
                }

                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)

        return pd.DataFrame(results)

    def test_instance_data_parallelism(dmo_obj: DMO.DescriptiveModelObject,
            original_dfs_of_default_timeframe, test_start, test_hours, model, scaler_obj,
            used_meta_features, pct_normalizing_columns, log_normalizing_columns, columns_to_drop,
            coins_to_use, scaling_method, base_timeframe, ahead_timeframe, timeframes=[1, 2, 3, 4, 5],
            train_range='rather not say',
            train_hours=0, window_size=75
    ):
        this_from_end_of_training_counter = 0
        max_timeframe = max(timeframes)
        attempts = int(test_hours / max_timeframe)
        results = []

        for i in tqdm(range(attempts), desc="Testing"):
            this_from_end_of_training_counter += 1
            current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')

            these_dfs = {coin: load_npz_to_df(original_dfs_of_default_timeframe[coin]) for coin in coins_to_use}
            fuel_dfs = []
            actuals = []
            meta_features_list = []
            open_prices = []
            test_metadata = []

            # Prepare fuel and actuals for all timeframes for this coin and test start
            for timeframe in timeframes:
                all_x_samples = []
                all_mf_samples = []
                all_open_prices = {}
                all_first_prices = {}
                try:
                    # Prepare fuel df
                    for coin in coins_to_use:
                        this_df = these_dfs[coin]
                        this_df1 = this_df[this_df['timestamp'] <= current_test_start]
                        this_df1 = mdfc.aggregate_df_agg(this_df1, aggregate_timeframe=f'{timeframe}min',
                                                         aggregate_from_back=True, additional_aggs=extra_agg_dict)
                        this_df1['timeframe'] = timeframe
                        # this_df1 = ff.add_features(this_df1, thisDMO.all_features, add_meta_features=False, show_progress=False,
                        #                            window=timeframes[-1])

                        fuel_df = this_df1.iloc[-window_size - 1:].reset_index(drop=True)

                        if fuel_df.isna().any().any() or len(fuel_df) < window_size:
                            raise ValueError(
                                f"NaN or insufficient length in fuel_df for {coin} {timeframe} at {current_test_start}")

                        first_row = fuel_df.iloc[0]
                        first_price = fuel_df['close'].iloc[0]
                        open_price = fuel_df['close'].iloc[-1]
                        open_prices.append(open_price)
                        all_open_prices[coin, timeframe] = open_price
                        all_first_prices[coin, timeframe] = first_price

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
                                # print(f' pct norm col : {col}')
                            elif col in log_normalizing_columns:
                                fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'log', first_row[col])
                                # print(f' log norm col : {col}')

                        all_x_samples.append(fuel_df.drop(fuel_df.index[0]))
                        if used_meta_features:
                            all_mf_samples.append(all_meta_features)

                    #create giantic df
                    if len(all_x_samples) != len(coins_to_use):
                        printc(
                            f'Skipping sample at index {i} due to NaN/Inf in one of the DataFrames.\nGot {len(all_x_samples)} acceptable vs {len(coins_to_use)}',
                            'red')
                        continue
                    else:
                        base = all_x_samples[0]  # .drop(columns=columns_to_drop)
                        for sample_id, sample in enumerate(all_x_samples[1:]):
                            current_cols = sample.columns
                            new_cols = [f'{col}_{sample_id}' for col in current_cols if col not in dmo_obj.access_groupping_params()]
                            # Check grouping columns have identical values between base and sample
                            for col in dmo_obj.access_groupping_params():
                                if not base[col].equals(sample[col]):
                                    raise ValueError(f'Grouping column {col} has different values in parallel samples')

                            # Drop grouping columns non-inplace to avoid modifying original
                            sample = sample.drop(columns=dmo_obj.access_groupping_params())
                            # Rename columns to avoid duplicates
                            sample.columns = new_cols
                            # Concatenate on axis=1 to join columns horizontally
                            # base = pd.concat([base, sample], axis=1)
                            base = base.merge(sample, left_index=True, right_index=True, suffixes=('', '_new'))


                        # Fix meta-features concatenation if used
                        if used_meta_features and all_mf_samples:
                            arrays = [np.array(sample) for sample in all_mf_samples]
                            # stack meta-features horizontally along axis=1 as well
                            combined = np.hstack(arrays)





                    # Store
                    fuel_dfs.append(base.drop(base.index[0]))
                    meta_features_list.append(combined if used_meta_features else None)
                    test_metadata.append({
                        'coins': [coin for coin in coins_to_use],
                        'timeframe': timeframe,
                        'test_start': current_test_start,
                        'open_prices': [all_open_prices[coin, timeframe] for coin in coins_to_use],
                        'first_prices': [all_first_prices[coin, timeframe] for coin in coins_to_use]
                    })

                except Exception as e:
                    print(f"TestingLogs:\n\tSkipping sample due to error at {timeframe} {current_test_start}: {e}")
                    fuel_dfs.append(None)
                    actuals.append(None)
                    meta_features_list.append(None)
                    test_metadata.append({
                        'coins': coins_to_use,
                        'timeframe': timeframe,
                        'test_start': current_test_start,
                        'open_price': [None for coin in coins_to_use],
                        'first_price': [None for coin in coins_to_use]
                    })

            dmo_obj.store_predictions_samples_for_batch_predicting(x_samples=fuel_dfs, mf_samples=meta_features_list)
            # Batch predict for all timeframes for this coin and test start
            preds = dmo_obj.predict_batch(parallel=True, total_parallel=len(coins_to_use))
            actuals_per_timeframe = []
            predictions_max = []
            predictions_min = []
            predictions_avg = []
            predictions_last = []
            predictions_mode = []
            all_preds = []


            for idx, (pred, meta) in enumerate(zip(preds, test_metadata)):

                open_prices = meta['open_prices']
                tf = meta['timeframe']
                coin = meta['coin']
                this_test_start = meta['test_start']

                if pred is None:
                    # No prediction for this timeframe
                    predictions_max.append(None)
                    predictions_min.append(None)
                    predictions_avg.append(None)
                    predictions_last.append(None)
                    predictions_mode.append(None)
                else:
                    # Convert prediction to np array if needed
                    pred = np.array(pred)
                    # Compute prices from log returns: P_t = P_0 * exp(cumsum(log_returns))
                    prices = [open_price * np.exp(x) for x in pred]
                    # print(f'real prices are: {prices}')
                    pct_changes = [(price - open_price)/open_price * 100 for price in prices]
                    # print(f'pct changes prices are : {pct_changes}')
                    # Calculate price-based stats
                    max_price = np.max(pct_changes)
                    min_price = np.min(pct_changes)
                    avg_price = np.mean(pct_changes)
                    last_price = pct_changes[-1]

                    # Mode price calculation (rounded to 2 decimals)
                    rounded_prices = np.round(pct_changes, 2)
                    # print(rounded_prices)
                    mode_price = Counter(rounded_prices).most_common(1)[0][0]

                    # Append stats to corresponding lists
                    predictions_max.append(max_price)
                    predictions_min.append(min_price)
                    predictions_avg.append(avg_price)
                    predictions_last.append(last_price)
                    predictions_mode.append(mode_price)
                    all_preds.append(pct_changes)



            # Compose the main result object with separate stat lists
            obj = {
                'train_hours': train_hours,
                'window_size': window_size,
                'fuel_hours': window_size,
                'predictive_horizons': timeframes,
                'predictions_max': predictions_max,
                'predictions_min': predictions_min,
                'predictions_avg': predictions_avg,
                'predictions_last': predictions_last,
                'predictions_mode': predictions_mode,
                'all_predictions': all_preds,
                'type': 'pct_changes from open_price, same for actual',
                'actuals': actuals_per_timeframe,
                'trained_on': train_range,
                'fueled_on': f'{fuel_dfs[0]["timestamp"].iloc[-1] if fuel_dfs[0] is not None else None} to {current_test_start} (max timeframe is : {max_timeframe})',
                'tested_on': f'{current_test_start} to {actuals[-1]["actual_df"]["timestamp"].iloc[-1] if actuals[0] and len(actuals[0]["actual_df"]) > 0 else None}',
                'for_coin': coin,
                'scaling_method': scaling_method,
                'test_start': current_test_start,
                'distance_from_train_ending': this_from_end_of_training_counter,
            }

            printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
            results.append(obj)

        return pd.DataFrame(results)


    is_first=True
    general_folder = "/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/"
    general_sub_folder = "hedge_test_storage/"
    general_sub_folder_trains = "trains/"
    general_folder_for_testing = "tests/"
    #if general sub folder exists delete before creating
    if os.path.exists(os.path.join(general_folder, general_sub_folder, general_sub_folder_trains)):
        shutil.rmtree(os.path.join(general_folder, general_sub_folder, general_sub_folder_trains))
        print(f'Deleted existing folder: {os.path.join(general_folder, general_sub_folder, general_sub_folder_trains)}')


    complete_general_folder = os.path.join(general_folder, general_sub_folder)
    complete_folder_for_trainings = os.path.join(complete_general_folder, general_sub_folder_trains)
    os.makedirs(complete_folder_for_trainings, exist_ok=True)
    complete_folder_for_testing = os.path.join(complete_general_folder, general_folder_for_testing)
    where_to_store_models = "models/"
    complete_models_folder = os.path.join(complete_general_folder, where_to_store_models)
    os.makedirs(complete_models_folder, exist_ok=True)
    ohlcv_features = ['volume', 'timeframe', 'coin', 'timestamp', 'open', 'high', 'low', 'close', 'volume',
                      'trade_count', 'long_volume', 'short_volume', 'long_count', 'short_count', 'open_premium',
                      'high_premium', 'low_premium', 'close_premium', 'depth_mean_-5p', 'depth_mean_-4p',
                      'depth_mean_-3p', 'depth_mean_-2p', 'depth_mean_-1p', 'depth_mean_1p', 'depth_mean_2p',
                      'depth_mean_3p', 'depth_mean_4p', 'depth_mean_5p', 'trade_imbalance', 'vwap', 'depth_imbalance']
    extra_features = ['fibonacci', 'vibrations', 'frequency', 'rsi', 'macd', 'atr', 'volatility']

    train_loss_history = TrainLossHistory(False)
    params_ = {
        'phases': 3,  # ['warmup', 'medium', 'harsh']
        'percentage_of_all_epochs_for_each_phase': [0.3, 0.3, 0.4],  # 25% for warmup, 50% for medium, 25% for harsh
        # 'params_of_phases': [
        #     (1.0, 1, 1),  # warmup_params: (reward, mild_penalty, strong_penalty)
        #     (0.9, 1.1, 1.3),  # medium_params: (reward, mild_penalty, strong_penalty)
        #     (0.75, 1.5, 2.0)  # harsh_params: (reward, mild_penalty, strong_penalty)
        # ],
        'params_of_phases': [
            (1.0, 1, 1),  # warmup_params: (reward, mild_penalty, strong_penalty)
            (1, 1.1, 1.3),  # medium_params: (reward, mild_penalty, strong_penalty)
            (1, 1.5, 2.0)  # harsh_params: (reward, mild_penalty, strong_penalty)
        ],
    }
    # train_loss = HedgeMaster(dedicated_epochs=10000, params=params_, switch='auto',num_targets=2, debug_statements=True, direct_loss=True, instead_of_mse='RelativeSquaredErrorLoss')
    losses_to_use = ['HedgeMasterLoss', 'HedgeMasterLoss', 'HedgeMasterLoss', 'HedgeMasterLoss', 'HedgeMasterLoss', ]#'HedgeMasterLoss',]# 'HeiligerSpyridon', 'HeiligerSpyridon', 'HeiligerSpyridon']
    _loss_params = [{'dedicated_epochs':10000, 'params':params_, 'switch':'auto','num_targets':2, 'debug_statements':False, 'direct_loss':False},
                    {'dedicated_epochs': 10000, 'params': params_, 'switch': 'auto', 'num_targets': 2, 'debug_statements': False, 'direct_loss': False, 'instead_of_mse': 'HuberLoss'},
                    {'dedicated_epochs': 10000, 'params': params_, 'switch': 'auto', 'num_targets': 2, 'debug_statements': False, 'direct_loss': False, 'instead_of_mse': 'QuantileLoss'},
                    {'dedicated_epochs': 10000, 'params': params_, 'switch': 'auto', 'num_targets': 2, 'debug_statements': False, 'direct_loss': False, 'instead_of_mse': 'LogCoshLoss'},
                    {'dedicated_epochs': 10000, 'params': params_, 'switch': 'auto', 'num_targets': 2, 'debug_statements': False, 'direct_loss': False, 'instead_of_mse': 'CustomSmoothedRelativeLoss'},
                    # {'dedicated_epochs': 10000, 'params': params_, 'switch': 'auto', 'num_targets': 2, 'debug_statements': False, 'direct_loss': True, },
                    # {' mode':'raw'},
                    # {' mode': 'statistics'},
                    # {' mode': 'mix'}
                    ]
    train_loss_name = 'HeiligerSpyridon'
    train_loss = LinearCombinationofLosses(list_of_losses=[train_loss_name], params=params_, dedicated_epochs=40000, debug_statements=True, extra_debugger_functions=[HedgeMasterStatisticsFN])#,params_for_each_loss=_loss_params)


    chaos_variants = ["lorenz_multiplier",
                        "logistic_multiplier",
                        "henon_multiplier",]
                        # "adaptive_lorenz",
                        # "adaptive_logistic",
                        # "adaptive_henon",]
                        # "adaptive_mandelbrot",]
    activation_to_use = ActivationsCollection.LinearCombinationActivators(activators=['gelu', 'leakyrelu', 'mish', 'hardswish'], chaos_variants_to_add=[], use_only_chaos=False)
    # activation_to_use._add_activator(ActivationsCollection.AdaptiveMandelbrotActivation(adapt_to_features=False))
    # activation_to_use._add_activator(ActivationsCollection.AdaptiveMandelbrotActivation(adapt_to_features=True))
    # activation_to_use._add_activator(ActivationsCollection.AdaptiveHenonChaos())
    # activation_to_use._add_activator(ActivationsCollection.AdaptiveLorenzChaos())
    # activation_to_use._add_activator(ActivationsCollection.AdaptiveLogisticChaos())
    # activation_to_use._add_activator(ActivationsCollection.ProbabilisticFractalActivation())
    activation_to_use._add_activator('gelu')
    print(activation_to_use.name)
    print("Activation name:", activation_to_use.name)
    print("Activation weights (str):", activation_to_use.get_weights())
    print("Activation weights (dict):", activation_to_use.get_weights_dict())

    general_model_description = {
        'model_name': 'tsmixer',
        'memory_efficiency': True,
        'epochs': 350,
        'fallback_epochs': 5000,
        'dedicated_epochs': 10,
        'batch_size': 256, #64,
        'num_blocks': 4,
        'hidden_size': 64,#96,
        'dropout': 0.05,
        'random_state': 42,
        'learning_rate': 0.0005,
        'custom_loss': train_loss,
        'activation':activation_to_use,
        'use_classification': False,
        'verbose': False,
        'TrainLossLoggerToUse': train_loss_history,
        'classification_threshold': 0.5,
        'classification_mode': 'unique',
    }
    forward_sizes = [1, 2, 3,4, 5,6,7,8,9,10,11,12]
    # coins_to_use = ['ADA/USDT']#,  'BNB/USDT', 'ETH/USDT', 'BTC/USDT',]
    coins_to_use = ['ADA/USDT',]#
    coins = ['TRXUSDT', 'LINKUSDT', 'BCHUSDT', 'TRXUSDT'] #half data achutng
                    # 'SOL/USDT']  # ,  'BNB/USDT', 'ETH/USDT', 'BTC/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDST', 'TRX/USDT', 'LINK/USDT', 'BCH/USDT', ]
    coint_to_test = coins_to_use
    USE_PARALLELISM = False


    data_design = {
        'window_size': 350 ,
        'output_chunk_size': 60 ,
        'using_meta_features': True,
        'sequential_output': True,
        'scaling_method': 'robust',
        'scale_y_data': False,
        'step': 3,#'custom',
        'normalize_per_sample': True,
        'show_data_analysis': False,
        'target_columns': ['wave_length', 'ext_flag'],
        'request_features_names_in_order': True,
        'all_features':ohlcv_features+extra_features,
        'log_normalizing_features': ['close', 'open', 'high', 'low', 'trade_count', 'long_count', 'short_count', 'vwap',
                                     'volume', 'long_volume', 'short_volume', 'fibonacci', 'vibrations', 'atr'],
        'pct_normalizing_features': ['open_premium', 'high_premium', 'low_premium', 'close_premium', 'macd', 'macd_signal', 'macd_hist', 'volatility'],
        'features_to_drop': ['timestamp'],
    }
    thisDMO = DMO.DescriptiveModelObject(model_description=general_model_description, data_design=data_design)
    temp_og_data_folder = os.path.join(complete_general_folder, "temp_original_data") #"./temp_original_data/"
    os.makedirs(temp_og_data_folder, exist_ok=True)

    base_timeframe = 'min'
    ahead_timeframe = 'min'
    output_chunk = 60
    end_date = '2025-11-01 23:59:59'
    data_start = '2023-01-01 00:00:00'
    start_date = '2025-09-01 00:00:00'
    training_hours = 6*30*24
    test_hours = 30 * 24





    dfs = {}
    original_dfs = {}
    for coin in coins_to_use:
        df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe=f'1{base_timeframe}')
        # df = uiui.reverse_timestamp_conversion(df)
        df['coin'] = ff.get_coins_index(coin)
        # Check for rows with NaN values
        if df.isna().any().any():
            df = fill_nan_with_previous(df)

        #ADD HEDGE PARAMETERS
        df = BasicFeatures.get_features(df=df, feature_names=thisDMO.all_features, window_size=thisDMO.output_chunk_size, is_first=is_first)
        extra_agg_dict = BasicFeatures.build_extra_features_agg_dict(df_columns=df.columns)
        df = df.iloc[thisDMO.output_chunk_size:]
        is_first = False
        save_path =os.path.join(temp_og_data_folder, f"{coin.replace('/', '-')}_og.csv")
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        df.to_csv(save_path, index=False)
        np.savez(save_path.replace('.csv', '.npz'),
                 data=df.values,
                 columns=np.array(df.columns, dtype=str))
        original_dfs[coin] = save_path
        for timeframe in forward_sizes:
            if timeframe != 1:
                print(f'resampling/aggregating with : {f'{timeframe}{base_timeframe}'} for coin: {coin}')
                timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                                                 aggregate_from_back=True, additional_aggs=extra_agg_dict)
            else:
                timed_df = df.copy()
            for column in ['vwap', 'open', 'high', 'low', 'close']:
                timed_df[column].fillna(method='ffill', inplace=True)
            for column in timed_df.columns:
                if timed_df[column].isna().any():
                    printc(
                        f'Found NaN values in column {column} of df for coin: {coin} and timeframe: {timeframe}',
                        'red')

            # timed_df = ff.add_features(timed_df, thisDMO.all_features, add_meta_features=False,
            #                            window=forward_sizes[-1])

            timed_df['coin'] = ff.get_coins_index(coin)
            timed_df['timeframe'] = timeframe


            #part where we add hedge params
            timed_df = SupportiveFunctions.assign_hedge_params_fast_real(df=timed_df, minute_df=df, range_for_hedge=thisDMO.output_chunk_size,
                                                      df_timeframe_str=f"{timed_df['timeframe'].iloc[0]}{base_timeframe}")
            timed_df = timed_df.reindex(sorted(timed_df.columns), axis=1)

            is_first=False
            # printc(
            #     f'Showcasing end of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}',
            #     'blue')
            save_path = f"preprocessed_data/{coin.replace('/', '-')}_{timeframe}tf.csv" #./
            save_path = os.path.join(complete_folder_for_trainings, save_path)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            timed_df.to_csv(save_path, index=False)
            np.savez(save_path.replace('.csv', '.npz'),
                     data=timed_df.values,
                     columns=np.array(timed_df.columns, dtype=str))
            dfs[(coin, timeframe)] = save_path
            print(f'head of df for coin: {coin} and timeframe: {timeframe}:\n{timed_df.iloc[int(len(timed_df)/2):int(len(timed_df)/2)+5]}')
            print_unique_value_counts(timed_df, 'wave_length')
    example_df = load_npz_to_df(original_dfs[coins_to_use[0]])
    for coin in coins_to_use:
        temp_load = load_npz_to_df(original_dfs[coin])
        # print the columns with nan values, and how many ine ach column
        if temp_load.isna().any().any():
            printc(f'Found NaN values in original df for coin: {coin}', 'red')
            printc(f'Columns with NaN values:\n{temp_load.isna().sum()}', 'red')
            # print the rows with nan values:
            # printc(f'Rows with NaN values:\n{original_dfs[coin][original_dfs[coin].isna().any(axis=1)]}',
            #        'red')

    # start_date = uiui.subtract_time(start_date, train_hours, 'hour')
    # first_possible_timestamp_to_fit_train = window_size*max(forward_sizes)+1*max(training_hours) #train_hours
    # current_timestamp = example_df['timestamp'].iloc[first_possible_timestamp_to_fit_train]
    # locate the index of startdate in the example df
    start_date_index = example_df[example_df['timestamp'] == start_date].index[0]
    current_timestamp=start_date
    printc(f'First possible timestamp to fit train: {start_date_index}-->{current_timestamp}', 'blue')
    iterator = start_date_index
    printc(f'Current timestamp: {current_timestamp} and iterator is : {iterator}', 'blue')
    # printc(f'total values in example df: {len(example_df)}', 'blue')
    while current_timestamp<uiui.subtract_time(timestamp=end_date, n=test_hours, mode='hour'):
        #training part;
        train_batch_dir = f"train_batches/train_{current_timestamp.replace(':', '-').replace(' ', '_')}/" #./
        train_batch_dir = os.path.join(complete_folder_for_trainings, train_batch_dir)
        os.makedirs(train_batch_dir, exist_ok=True)
        dfs_for_this_train = []  # THIS IS NOW A LIST OF .csv FILE PATHS
        for timeframe in forward_sizes:
            for coin in coins_to_use:
                # Get the path to the full, preprocessed data for this coin/timeframe
                original_df_path = dfs[(coin, timeframe)]  # e.g. "./preprocessed_data/ADA-USDT_1tf.csv"
                # LOAD ONLY WHEN NEEDED
                this_df = pd.read_csv(original_df_path)
                # Slice the dataframe as before (twice? can remove the duplicate line)
                this_df = this_df[this_df['timestamp'] <= current_timestamp]
                if training_hours is not None:
                    this_df = this_df[this_df['timestamp'] >= uiui.subtract_time(timestamp=current_timestamp, n=training_hours, mode='hour')]
                else:
                    this_df = this_df.copy()
                # Assign hedge params as before
                # print(
                #     f'len of df is {len(this_df)} {base_timeframe}, covering range {this_df["timestamp"].iloc[0]} to {this_df["timestamp"].iloc[-1]}')
                # Save processed df for this train batch
                batch_path = os.path.join(
                    train_batch_dir,
                    f"{coin.replace('/', '-')}_{timeframe}tf_{str(current_timestamp).replace(':', '-').replace(' ', '_')}.csv"
                )
                this_df.to_csv(batch_path, index=False)
                # Optionally: save as .npz as well (for quick load, e.g. with batch index)
                np.savez(batch_path.replace('.csv', '.npz'),
                        data=this_df.values,
                        columns=np.array(this_df.columns, dtype=str))
                # Store file path for use later (not DataFrame in RAM!)
                dfs_for_this_train.append(batch_path)
                # Print info if needed
                # printc(
                #     f"Saved batch for coin: {coin}, timeframe: {timeframe} as {batch_path} with shape {this_df.shape}",
                #     "blue")
                # print(this_df.head(20))

        where_to_save_batches = 'processed_batches'
        complete_path_to_save_batches = os.path.join(complete_folder_for_trainings, where_to_save_batches)
        thisDMO.train(dfs_for_this_train, batch_dir=complete_path_to_save_batches, origina_folder_with_dfs_to_erase=train_batch_dir, data_parallelism=USE_PARALLELISM)
        model = thisDMO.model
        obj=thisDMO.scaling_obj
        scaler_obj = obj

        #testing part
        print(f'Finished training..., moving test range...')
        # print(f'train end: {example_df['timestamp'].iloc[iterator]}')
        printc(f'burning {thisDMO.window_size*max(forward_sizes)} to have fuel in the future (not feed seen data)', 'blue')
        test_start = uiui.add_time(timestamp=current_timestamp, n=thisDMO.window_size*max(forward_sizes), mode='hour' if base_timeframe == 'h' else 'minute')
        test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
        print(f'Test start: {test_start} and test end: {test_end}')


        # train_start = uiui.subtract_time(timestamp=current_timestamp, n=training_hours, mode='hour')
        # thisDMO.store_model_offline(complete_models_folder, name=f'{train_start.replace(":", "-").replace(" ", "_")}_to_{current_timestamp.replace(":", "-").replace(" ", "_")}_{train_loss_name}_model')
        # thisDMO.load_model_and_scalers(complete_models_folder, name=f'{train_start.replace(":", "-").replace(" ", "_")}_to_{current_timestamp.replace(":", "-").replace(" ", "_")}_{train_loss_name}_model')
        response = test_instance(thisDMO, original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, model=model, scaler_obj=scaler_obj, used_meta_features=thisDMO.using_meta_features, log_normalizing_columns=thisDMO.log_normalizing_features, pct_normalizing_columns=thisDMO.pct_normalizing_features, columns_to_drop=thisDMO.features_to_drop, coins_to_use=coint_to_test, timeframes=forward_sizes, window_size=thisDMO.window_size, train_hours=training_hours, scaling_method=thisDMO.scaling_method, ahead_timeframe=ahead_timeframe, base_timeframe=base_timeframe) if not USE_PARALLELISM else test_instance_data_parallelism(thisDMO, original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, model=model, scaler_obj=scaler_obj, used_meta_features=thisDMO.using_meta_features, log_normalizing_columns=thisDMO.log_normalizing_features, pct_normalizing_columns=thisDMO.pct_normalizing_features, columns_to_drop=thisDMO.features_to_drop, coins_to_use=coint_to_test, timeframes=forward_sizes, window_size=thisDMO.window_size, train_hours=training_hours, scaling_method=thisDMO.scaling_method, ahead_timeframe=ahead_timeframe, base_timeframe=base_timeframe)
        response.to_csv(f'{complete_general_folder}/HEDGE_EXPORT_ADA_DAF3_MONTHS6_SEP25.csv', mode='a', index=False)
        # if is_first:
        #     large_df = response
        #     is_first = False
        # else:
        #     large_df = uiui.append(large_df, response)
        printc(f'Finished testing..., moving train range... (in this test we just skip)')
        print(f'Gonna try to delete all saved batches in the {general_folder} ')
        # break
        #to update iterator we need to reverse index the test end in the example df
        iterator = example_df[example_df['timestamp'] == test_end].index[0]
        # print(f'iterator: {iterator}')
        # print(f'iterator is {iterator} out of {len(example_df)}')
        current_timestamp = test_end


    print(f"Cleaning up everything in: {complete_folder_for_trainings}")
    try:
        shutil.rmtree(complete_folder_for_trainings)
        print(f"{complete_folder_for_trainings} data folder cleaned successfully.")
    except Exception as e:
        print(f"Warning: Could not delete {complete_folder_for_trainings} data folder: {e}")


if  __name__ == '__main__':
    TSMIXER_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST_HEDGE()