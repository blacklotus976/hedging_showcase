import numpy as np
import pandas as pd
from tqdm import tqdm
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DMO, features_function, DataPreparation
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.DataPreparation import \
    make_meta_features
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.Markov.Markov import  create_and_get_markov_features
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Wrappers import printc


#basic without storing max min avg last s. it just stores predictions per sample (timeframe)

'''
This is the basic testing function, suitable for just storing predictions, without aggregating results or reconverting transformed targets to original
'''
#TODO: make meta-features separate function
def basic_test(dmo_obj: DMO.DescriptiveModelObject,
                  original_dfs_of_default_timeframe, test_start, test_hours,
                  ahead_timeframe, extra_agg_dict, timeframes=[1, 2, 3, 4, 5],
                  train_range='rather not say', base_timeframe=None, mf_function=None,
                  store_for_safety=True
                  ):
    results = []



    mf_failed_once = True
    for idx, key in enumerate(original_dfs_of_default_timeframe.keys()):
        this_df = uiui.load_npz_to_df(original_dfs_of_default_timeframe[key])

        if base_timeframe is None and isinstance(timeframes[0], (float, int)): raise ValueError(f'When providing numerical values as timeframes, a common base timeframe is required')
        # if dmo_obj.using_meta_features:
        #     from Futures_Statistics.Clients.get_Extra_economic_values import MacroDataLoader
        #     mdl = MacroDataLoader('E:/special/ExtraEconomicData')
        this_from_end_of_training_counter = 0
        # if isinstance(timeframes[0], (float, int)):
        #     max_timeframe = max(timeframes)
        #     attempts = int(test_hours / max_timeframe)
        # else:
        #     max_timeframe = uiui.find_largest_timeframe(timeframes)
        #     attempts = int(test_hours / uiui.convert_timeframe(max_timeframe, target_unit='h'))


        attempts = int(test_hours / uiui.convert_timeframe(ahead_timeframe, target_unit='h'))


        last_markov = None
        for i in tqdm(range(attempts), desc="Testing"):
            this_from_end_of_training_counter += 1
            # if isinstance(timeframes[0], (float, int)):
            #     current_test_start = uiui.add_time(timestamp=test_start, n=i * max_timeframe, mode='hour')
            # else:
            #     current_test_start = uiui.add_time(timestamp=test_start, n=i * uiui.split_timeframe(max_timeframe)[0],
            #                                        mode=uiui.split_timeframe(max_timeframe)[1])

            n, mode = uiui.split_timeframe(ahead_timeframe)
            current_test_start = uiui.add_time(test_start, n=i * n, mode=mode)



            fuel_dfs = []
            meta_features_list = []
            test_metadata = []

            # Prepare fuel and actuals for all timeframes for this coin and test start
            for timeframe in timeframes:
                try:
                    # Prepare fuel df
                    # this_df = original_dfs_of_default_timeframe[coin].copy()
                    # this_df = load_npz_to_df(original_dfs_of_default_timeframe[coin])

                    this_df1 = this_df[this_df['timestamp'] <= current_test_start]
                    minute_df_for_hedge_parameters = this_df1.copy()
                    this_df1 = mdfc.aggregate_df_agg(this_df1,
                                                     aggregate_timeframe=f'{timeframe}{base_timeframe}' if isinstance(
                                                         timeframe, (float, int)) else timeframe,
                                                     aggregate_from_back=True, additional_aggs=extra_agg_dict)
                    this_df1['timeframe'] = timeframe if isinstance(timeframe,
                                                                    (float, int)) else uiui.convert_timeframe(timeframe,
                                                                                                              'm')
                    # this_df1 = ff.add_features(this_df1, dmo_obj.all_features, add_meta_features=False, show_progress=False,
                    #                            window=timeframes[-1])

                    fuel_df = this_df1.iloc[-dmo_obj.window_size - 1:].reset_index(drop=True)

                    if fuel_df.isna().any().any() or len(fuel_df) < dmo_obj.window_size:
                        raise ValueError(
                            f"NaN or insufficient length in fuel_df for {key} {timeframe} at {current_test_start}")

                    first_row = fuel_df.iloc[0]
                    first_price = fuel_df['close'].iloc[0]
                    this_range = [fuel_df['timestamp'].iloc[0], fuel_df['timestamp'].iloc[-1]]

                    # Meta features
                    if dmo_obj.using_meta_features:
                        # meta_feat_1 = features_function.get_meta_features_hedge(
                        #     first_price=first_price,
                        #     window_df=fuel_df.iloc[1:].copy(),
                        # )
                        # meta_feat_2 = QuantFeatures.generate_quant_meta_features_hedge(
                        #     fuel_df.iloc[1:].copy(), mode='futures', return_list=True
                        # )
                        # all_meta_features = meta_feat_1 + meta_feat_2
                        # all_meta_features += mdl.get_macro_features_flattened(this_range)
                        try:
                            all_meta_features = dmo_obj.meta_features_function(window_df=fuel_df.iloc[1:].copy(), first_row=first_row)
                        except Exception as e:
                            if mf_failed_once:
                                mf_failed_once = False
                                printc(f'Error in meta-features function for {key} {timeframe} at {current_test_start}: {e}. Subsequent errors will be suppressed.', 'red')
                            if mf_function is not None:
                                all_meta_features = mf_function(window_df=fuel_df.iloc[1:].copy(), first_row=first_row)

                    else:
                        all_meta_features = None
                    if len(dmo_obj.target_columns)>0:
                        if last_markov is None:
                            all_meta_features += [0, 0, 0]
                            last_markov = fuel_df.iloc[1:].copy()
                        else:
                            markov_metrics = create_and_get_markov_features(last_markov, fuel_df.iloc[1:].copy(),
                                                                            dmo_obj.target_columns)
                            last_markov = fuel_df.iloc[1:].copy()
                            all_meta_features += markov_metrics

                    for col in fuel_df.columns:
                        if col in dmo_obj.pct_normalizing_features:
                            fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'pct', first_row[col])
                            # print(f' pct norm col : {col}')
                        elif col in dmo_obj.log_normalizing_features:
                            fuel_df[col] = DataPreparation.normalize(fuel_df[col], 'log', first_row[col])
                            # print(f' log norm col : {col}')


                    # Store
                    fuel_dfs.append(fuel_df.drop(fuel_df.index[0]))
                    meta_features_list.append(all_meta_features)
                    test_metadata.append({
                        'coin': key,
                        'timeframe': timeframe,
                        'test_start': current_test_start
                    })

                except Exception as e:
                    print(
                        f"TestingLogs:\n\tSkipping sample due to error at {key} {timeframe} {current_test_start}: {e}")
                    fuel_dfs.append(None)
                    meta_features_list.append(None)
                    test_metadata.append({
                        'coin': key,
                        'timeframe': timeframe,
                        'test_start': current_test_start
                    })

            dmo_obj.store_predictions_samples_for_batch_predicting(x_samples=fuel_dfs, mf_samples=meta_features_list)
            # Batch predict for all timeframes for this coin and test start
            preds = dmo_obj.predict_batch()
            all_preds = []


            for idx, (pred, meta) in enumerate(zip(preds, test_metadata)):
                coin = meta['coin']
                if pred is not None:
                    # Convert prediction to np array if needed
                    pred = np.array(pred)
                    all_preds.append(pred)
                else:
                    all_preds.append(None)
            # Compose the main result object with separate stat lists
            obj = {
                'window_size': dmo_obj.window_size,
                'all_predictions': all_preds,
                'timeframes of fuels used for predictions': timeframes if not isinstance(timeframes[0], (float, int)) else [f'{tf}{base_timeframe}' for tf in timeframes],
                'trained_on': train_range,
                'fueled_on (biggest range that all timeframes used)': f'{uiui.subtract_time(current_test_start, n=max(timeframes)*dmo_obj.window_size if isinstance(timeframes[0], (float, int)) else uiui.split_timeframe(uiui.find_largest_timeframe(timeframes))[0]*dmo_obj.window_size, mode=base_timeframe if isinstance(timeframes[0], (float, int)) else uiui.split_timeframe(uiui.find_largest_timeframe(timeframes))[1])} --> {current_test_start} ',
                'tested_on': f'{current_test_start} --> {uiui.add_time(current_test_start, n=uiui.split_timeframe(ahead_timeframe)[0], mode=uiui.split_timeframe(ahead_timeframe)[1])}' if ahead_timeframe is not None else 'N/A',
                'for_coin': key,
                'scaling_method': dmo_obj.scaling_method,
                'test_start': current_test_start,
                'distance_from_train_ending': this_from_end_of_training_counter,
            }
            printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
            results.append(obj)
            if store_for_safety:
                    temp_df = pd.DataFrame([obj])
                    temp_df.to_csv(f'temp_testing_results_basic.csv', mode='a')
                    print(f'💾 Wrote temporary testing results for {key} at {current_test_start}')


    return pd.DataFrame(results)