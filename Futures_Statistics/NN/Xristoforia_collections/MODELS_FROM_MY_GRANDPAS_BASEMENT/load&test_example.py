import pandas as pd
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.DataPreparation import make_meta_features
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.GeneralSupportiveFunctions import fill_nan_with_previous
import numpy as np
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff, TESTING_FUNCTIONS_COLLECTION, features_function
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.AlmostNormal import BasicFeatures
import os
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DMO

def TEST_TEST_MAIN():
    general_folder = "/root/delete_later/"
    general_sub_folder = "results/"

    def special_meta_features_function(window_df, first_row):
        try:
            this_meta_features = features_function.get_meta_features_hedge(
                window_df=window_df,
                first_price=first_row['close'])
            this_samples_quant_features = QuantFeatures.generate_quant_meta_features_hedge(
                window_df=window_df,
                mode='futures',
                return_list=True)
            all_meta_features = this_meta_features + this_samples_quant_features
            # all_meta_features += mdl.get_macro_features_flattened([this_range_start,this_range_end])
            all_meta_features += make_meta_features(df=window_df)
            return all_meta_features
        except Exception as e:
            return None

    complete_general_folder = os.path.join(general_folder, general_sub_folder)
    forward_sizes = ['15min', '30min', '45min', '1h', '90min', '2h', '3h', '4h']#2,]# 3,4, 5,6,7,8,9,10,11,12]
    coins_to_use = ['ADA/USDT','SOL/USDT', 'BNB/USDT', 'ETH/USDT', 'BTC/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT', 'DOT/USDT', 'LINK/USDT', 'BCH/USDT', 'TRX/USDT']

    thisDMO = DMO.DescriptiveModelObject.load_model_and_scalers(
        path='/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT', name='EXPORTFROMVM_FORSUMMER25_nooh_centric_last_effort')
    print(type(thisDMO.model))
    print(thisDMO.model)

    print("Scaler expects:", len(thisDMO.scaling_obj['X_scaler'].center_))
    print("Scaler center shape:", thisDMO.scaling_obj['X_scaler'].center_.shape)
    print("Scaler scale shape:", thisDMO.scaling_obj['X_scaler'].scale_.shape)

    if thisDMO.using_meta_features:
        print("Scaler expects:", len(thisDMO.scaling_obj['MF_scaler'].center_))
        print("Scaler center shape:", thisDMO.scaling_obj['MF_scaler'].center_.shape)
        print("Scaler scale shape:", thisDMO.scaling_obj['MF_scaler'].scale_.shape)

    print("Static covariates:", getattr(thisDMO.model, "static_covariates", None))
    print("Past covariates:", getattr(thisDMO.model, "past_covariates", None))
    print("Future covariates:", getattr(thisDMO.model, "future_covariates", None))

    print("input_dim:", getattr(thisDMO.model, "input_dim", None))
    print("output_dim:", getattr(thisDMO.model, "output_dim", None))
    print("input_chunk_length:", getattr(thisDMO.model, "input_chunk_length", None))
    print("output_chunk_length:", getattr(thisDMO.model, "output_chunk_length", None))
    print(thisDMO.model.model)

    temp_og_data_folder = os.path.join(complete_general_folder, "temp_original_data")
    os.makedirs(temp_og_data_folder, exist_ok=True)

    base_timeframe = 'min'
    ahead_timeframe = '4day'
    end_date = '2025-10-10 23:59:59'
    data_start = '2023-01-01 00:00:00'
    start_date = '2025-04-01 00:00:00'
    current_timestamp_test_start = start_date
    test_hours = 0.5* 30 * 24
    is_first=True

    dfs = {}
    original_dfs = {}
    for coin in coins_to_use:
        df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe=f'1{base_timeframe}')
        df['coin'] = ff.get_coins_index(coin)
        if df.isna().any().any():
            df = fill_nan_with_previous(df)
        df = BasicFeatures.get_features(df=df, feature_names=thisDMO.all_features, window_size=thisDMO.window_size, is_first=is_first)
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
            if isinstance(timeframe, str):
                print(f'resampling/aggregating with : {timeframe} for coin: {coin}')
                timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=timeframe,
                                                 aggregate_from_back=True, additional_aggs=extra_agg_dict)
            else:
                print(f'resampling/aggregating with : {f'{timeframe}{base_timeframe}'} for coin: {coin}')
                timed_df = mdfc.aggregate_df_agg(df, aggregate_timeframe=f'{timeframe}{base_timeframe}',
                                                 aggregate_from_back=True, additional_aggs=extra_agg_dict)
            for column in ['vwap', 'open', 'high', 'low', 'close']:
                timed_df[column].fillna(method='ffill', inplace=True)
            for column in timed_df.columns:
                if timed_df[column].isna().any():
                    printc(
                        f'Found NaN values in column {column} of df for coin: {coin} and timeframe: {timeframe}',
                        'red')

            timed_df['coin'] = ff.get_coins_index(coin)
            timed_df['timeframe'] = timeframe if isinstance(timeframe, (float, int)) else uiui.convert_timeframe(timeframe, 'm')
            is_first=False
            save_path = f"preprocessed_data/{coin.replace('/', '-')}_{timeframe}tf.csv" #./
            save_path = os.path.join(complete_general_folder, save_path)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            timed_df.to_csv(save_path, index=False)
            np.savez(save_path.replace('.csv', '.npz'),
                     data=timed_df.values,
                     columns=np.array(timed_df.columns, dtype=str))
            dfs[(coin, timeframe)] = save_path

    for coin in coins_to_use:
        temp_load = uiui.load_npz_to_df(original_dfs[coin])
        # print the columns with nan values, and how many ine ach column
        if temp_load.isna().any().any():
            printc(f'Found NaN values in original df for coin: {coin}', 'red')
            printc(f'Columns with NaN values:\n{temp_load.isna().sum()}', 'red')

    printc(f'burning {thisDMO.window_size*max(forward_sizes) if isinstance(forward_sizes[0], (list,tuple)) else f'{thisDMO.window_size}x{uiui.find_largest_timeframe(forward_sizes)}'} to have fuel in the future (not feed seen data)', 'blue')
    if isinstance(forward_sizes[0], (int,float)):
        test_start = uiui.add_time(timestamp=current_timestamp_test_start, n=thisDMO.window_size*max(forward_sizes), mode='hour' if base_timeframe == 'h' else 'minute')
    else:
        max_timeframe = uiui.find_largest_timeframe(forward_sizes)
        n,m = uiui.split_timeframe(max_timeframe)
        test_start = uiui.add_time(timestamp=current_timestamp_test_start, n=thisDMO.window_size * n,
                                   mode=m)

    test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
    if test_end>end_date:
        test_end = end_date
    print(f'Test start: {test_start} and test end: {test_end}')
    response = TESTING_FUNCTIONS_COLLECTION.basic_test(
        dmo_obj=thisDMO,
        original_dfs_of_default_timeframe=original_dfs,
        test_start=test_start,
        test_hours=test_hours,
        ahead_timeframe=ahead_timeframe,
        extra_agg_dict=extra_agg_dict,
        timeframes=forward_sizes,
        base_timeframe=base_timeframe,
        mf_function=special_meta_features_function
    )
    response.to_csv(f'{complete_general_folder}/summer25_noohcentric.csv', mode='a', index=False)

if  __name__ == '__main__':
    TEST_TEST_MAIN()