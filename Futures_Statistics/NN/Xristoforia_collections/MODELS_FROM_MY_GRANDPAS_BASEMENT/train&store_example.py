import pandas as pd
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.DataPreparation import make_meta_features
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.LCL import LinearCombinationofLosses
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss.RangeGeometryLoss import RangeGeometryLoss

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
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff, features_function
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.AlmostNormal import BasicFeatures
import pandas as pd
import shutil
import os
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DMO
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.LossCallbacks import TrainLossHistory
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutActivations import ActivationsCollection



def TRAIN_TEST_MAIN():
    is_first=True
    general_folder = "/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/"
    general_sub_folder = "trading_test_mfe_storage/"
    general_sub_folder_trains = "trains/"
    #if general sub folder exists delete before creating
    if os.path.exists(os.path.join(general_folder, general_sub_folder, general_sub_folder_trains)):
        shutil.rmtree(os.path.join(general_folder, general_sub_folder, general_sub_folder_trains))
        print(f'Deleted existing folder: {os.path.join(general_folder, general_sub_folder, general_sub_folder_trains)}')


    complete_general_folder = os.path.join(general_folder, general_sub_folder)
    complete_folder_for_trainings = os.path.join(complete_general_folder, general_sub_folder_trains)
    os.makedirs(complete_folder_for_trainings, exist_ok=True)
    ohlcv_features = ['volume', 'timeframe', 'coin', 'timestamp', 'open', 'high', 'low', 'close', 'volume',
                      'trade_count', 'long_volume', 'short_volume', 'long_count', 'short_count', 'open_premium',
                      'high_premium', 'low_premium', 'close_premium', 'depth_mean_-5p', 'depth_mean_-4p',
                      'depth_mean_-3p', 'depth_mean_-2p', 'depth_mean_-1p', 'depth_mean_1p', 'depth_mean_2p',
                      'depth_mean_3p', 'depth_mean_4p', 'depth_mean_5p', 'trade_imbalance', 'vwap', 'depth_imbalance']
    extra_features = ['fibonacci', 'vibrations', 'frequency', 'rsi', 'macd', 'atr', 'volatility', 'session', 'bullbear', 'hourcycle', 'daycycle', 'stoch', 'bollinger', 'obv', 'adx', 'month']

    train_loss_history = TrainLossHistory(False)
    params_ = {
        'phases': 3,  # ['warmup', 'medium', 'harsh']
        'percentage_of_all_epochs_for_each_phase': [0.3, 0.3, 0.4],  # 25% for warmup, 50% for medium, 25% for harsh
        'params_of_phases': [
            (1.0, 1, 1),  # warmup_params: (reward, mild_penalty, strong_penalty)
            (0.9, 1.1, 1.3),  # medium_params: (reward, mild_penalty, strong_penalty)
            (0.75, 1.5, 2.0)  # harsh_params: (reward, mild_penalty, strong_penalty)
        ],
    }
    geometry_loss = RangeGeometryLoss(
    )
    TARGET_LAYOUT = [
        ("future_high", "reg"),
        ("future_low", "reg"),
        ("range_width", "reg"),
        ("skew", "reg"),
        ("time_in_inner", "reg"),
        ("vol_ratio", "reg"),

        ("mode_bucket", "ce"),
        ("vol_regime", "ce"),
        ("breakout", "ce"),
    ]
    ce_mask = [t[1] == "ce" for t in TARGET_LAYOUT]
    _loss_params = [
        {'ce_mask':ce_mask,'debug_statements':True, 'regression_loss': geometry_loss},
        ]
    train_loss = LinearCombinationofLosses(list_of_losses=['HybridCEREGLoss'], params=params_, dedicated_epochs=2500,
                                           debug_statements=False, params_for_each_loss=_loss_params)
    activation_to_use = ActivationsCollection.LinearCombinationActivators(activators=['gelu', 'leakyrelu', 'mish', 'hardswish'], chaos_variants_to_add=[], use_only_chaos=False)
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

    forward_sizes = ['15min', ]#'30min',]# '45min', '60min', '90min', '105min', '120min', '180min', '210min', '240min', '300min', '360min', '400min' '450min']#2,]# 3,4, 5,6,7,8,9,10,11,12]
    coins_to_use = ['ADA/USDT']#,'SOL/USDT', 'BNB/USDT', 'ETH/USDT', 'BTC/USDT', 'LTC/USDT', 'XRP/USDT', 'YFI/USDT', 'DOGE/USDT', 'DOT/USDT', 'LINK/USDT', 'BCH/USDT', 'TRX/USDT']
    USE_PARALLELISM = False

    def extract_future_range_targets(
            future_df: pd.DataFrame,
            past_df: pd.DataFrame,
            bucket_edges=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9),
            return_as_list=True
    ):
        """
        Returns regression + classification targets describing future price geometry.
        """
        close = future_df["close"].values
        high = future_df["high"].values
        low = future_df["low"].values

        # --- PRICE RANGE ---
        future_high = np.max(high)
        future_low = np.min(low)
        mid_price = (future_high + future_low) / 2

        range_width = (future_high - future_low) / mid_price

        # --- MODE / DENSITY ---
        bins = np.linspace(future_low, future_high, 21)
        hist, edges = np.histogram(close, bins=bins)
        mode_bin_idx = np.argmax(hist)

        mode_price = (edges[mode_bin_idx] + edges[mode_bin_idx + 1]) / 2

        # mode location %
        mode_frac = (mode_price - future_low) / (future_high - future_low)

        mode_bucket = np.digitize(mode_frac, bucket_edges)

        # --- TIME IN INNER RANGE (50%) ---
        inner_low = future_low + 0.25 * (future_high - future_low)
        inner_high = future_low + 0.75 * (future_high - future_low)

        time_in_inner = np.mean((close >= inner_low) & (close <= inner_high))

        # --- SKEW ---
        skew = (mode_price - mid_price) / (future_high - future_low)

        # --- VOLATILITY ---
        returns_future = np.diff(np.log(close))
        returns_past = np.diff(np.log(past_df["close"].values))

        future_vol = np.std(returns_future)
        past_vol = np.std(returns_past) + 1e-8

        vol_ratio = future_vol / past_vol

        # volatility regime
        if vol_ratio < 0.8:
            vol_regime = 0  # contraction
        elif vol_ratio < 1.2:
            vol_regime = 1  # neutral
        else:
            vol_regime = 2  # expansion

        # --- BREAKOUT ---

        # Calculate past volatility using log returns
        past_returns = np.diff(np.log(past_df["close"].values))
        past_volatility = np.std(past_returns)

        # Calculate future volatility using log returns
        future_returns = np.diff(np.log(future_df["close"].values))
        future_volatility = np.std(future_returns)

        # Define volatility regime
        if future_volatility > 1.5 * past_volatility:
            threshold = 0.10  # 10% for chaotic markets
        elif future_volatility > past_volatility:
            threshold = 0.05  # 5% for moderately volatile markets
        else:
            threshold = 0.02  # 2% for stable markets

        last_close = past_df["close"].iloc[-1]

        breakout_up = future_high > last_close * (1 + threshold)
        breakout_dn = future_low < last_close * (1 - threshold)

        if breakout_up and breakout_dn:
            breakout = 3  # chaotic
        elif breakout_up:
            breakout = 1
        elif breakout_dn:
            breakout = 2
        else:
            breakout = 0

        obj = {
            # regression
            "future_high": future_high,
            "future_low": future_low,
            "range_width": range_width,
            "time_in_inner": time_in_inner,
            "skew": skew,
            "vol_ratio": vol_ratio,
            # classification
            "mode_bucket": mode_bucket,
            "vol_regime": vol_regime,
            "breakout": breakout
        }
        return list(obj.values()) if return_as_list else obj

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
    data_design = {
        'window_size': 384 ,
        'output_chunk_size':  96,
         'using_meta_features': True,
        'sequential_output': False,
        'scaling_method': 'robust',
        'scale_y_data': True,
        'step': 1,#'custom',
        'normalize_per_sample': True,
        'show_data_analysis': False,
        'target_columns': [],#['close'],
        'request_features_names_in_order': True,
        'all_features':ohlcv_features+extra_features,
        "log_normalizing_features": [
            "open", "high", "low", "close", "vwap"
        ],
        "pct_normalizing_features": [
            # Volume-based
            "volume", "obv",

            # ATR + MACD
            "atr", "macd", "macd_signal", "macd_hist",

            # Bollinger levels (scale dependent)
            "bol_upper", "bol_middle", "bol_lower",

            # Fibonacci *levels* (scale dependent)
            "fib_236_level", "fib_382_level", "fib_500_level",
            "fib_618_level", "fib_786_level",
            "net_volume",
            "hl_range",
            "vol_logret_1h",
        ],
        'features_to_drop': ['timestamp'],
        'using_custom_targets': True,
        'custom_y_targets_func': extract_future_range_targets,
        # 'special_forward_values_for_custom_targets':{
        #     'n_ahead':4,
        #     'm_ahead':'day',
        # },
        'using_entropy':True,
        'ce_mask': ce_mask,
        'custom_pre_normalize_mf_function': None,
        'group_data_columns': ['coin', 'timeframe'],
        'meta_features_function':special_meta_features_function
    }
    thisDMO = DMO.DescriptiveModelObject(model_description=general_model_description, data_design=data_design)
    temp_og_data_folder = os.path.join(complete_general_folder, "temp_original_data") #"./temp_original_data/"
    os.makedirs(temp_og_data_folder, exist_ok=True)

    base_timeframe = 'min'
    end_date = '2025-10-10 23:59:59'
    data_start = '2023-01-01 00:00:00'
    start_date = '2025-04-01 00:00:00'
    training_hours = 3*30*24

    dfs = {}
    original_dfs = {}
    for coin in coins_to_use:
        df = mdfc.get_coin_data_advanced(coin, data_start, end_date, aggregate_timeframe=f'1{base_timeframe}')
        # df = uiui.reverse_timestamp_conversion(df)
        df['coin'] = ff.get_coins_index(coin)
        # Check for rows with NaN values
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
            save_path = os.path.join(complete_folder_for_trainings, save_path)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            timed_df.to_csv(save_path, index=False)
            np.savez(save_path.replace('.csv', '.npz'),
                     data=timed_df.values,
                     columns=np.array(timed_df.columns, dtype=str))
            dfs[(coin, timeframe)] = save_path

    example_df = uiui.load_npz_to_df(original_dfs[coins_to_use[0]])
    for coin in coins_to_use:
        temp_load = uiui.load_npz_to_df(original_dfs[coin])
        if temp_load.isna().any().any():
            printc(f'Found NaN values in original df for coin: {coin}', 'red')
            printc(f'Columns with NaN values:\n{temp_load.isna().sum()}', 'red')



    start_date_index = example_df[example_df['timestamp'] == start_date].index[0]
    current_timestamp=start_date
    printc(f'First possible timestamp to fit train: {start_date_index}-->{current_timestamp}', 'blue')
    iterator = start_date_index
    printc(f'Current timestamp: {current_timestamp} and iterator is : {iterator}', 'blue')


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


        where_to_save_batches = 'processed_batches'
        complete_path_to_save_batches = os.path.join(complete_folder_for_trainings, where_to_save_batches)
        thisDMO.train(dfs_for_this_train, batch_dir=complete_path_to_save_batches, origina_folder_with_dfs_to_erase=train_batch_dir, data_parallelism=USE_PARALLELISM)
        thisDMO.store_model_offline(path=general_folder, name='EXPORTFROMVM_FORSUMMER25_nooh_centric_final_effort')



    print(f"Cleaning up everything in: {complete_folder_for_trainings}")
    try:
        shutil.rmtree(complete_folder_for_trainings)
        print(f"{complete_folder_for_trainings} data folder cleaned successfully.")
    except Exception as e:
        print(f"Warning: Could not delete {complete_folder_for_trainings} data folder: {e}")


if  __name__ == '__main__':
    TRAIN_TEST_MAIN()