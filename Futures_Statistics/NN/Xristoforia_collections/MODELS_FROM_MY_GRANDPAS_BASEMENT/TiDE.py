from darts.models import TiDEModel
from darts import TimeSeries
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import warnings
from tqdm import tqdm
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
warnings.filterwarnings("ignore")

def train_tide_model_darts(
    df: pd.DataFrame,
    non_normalizing_features: list,
    dropping_features: list,
    target_col="pct_change",
    window_size=75,
    max_prediction_length=1,
    volatility_bins=5,
    max_epochs=30,
    learning_rate=5e-4
):


    future_covariate_features = [
        'hour', 'is_weekend', 'day_of_week',
        'is_asia_session', 'is_eu_session', 'is_us_session'
    ]

    df = df.copy()
    df = df.sort_values(["coin", "timestamp"]).reset_index(drop=True)

    # Target
    df[target_col] = df.groupby("coin")["close"].pct_change().shift(-1) * 100
    df = df.dropna().reset_index(drop=True)

    # Volatility binning
    vol_scaled = (df["volatility"] - df["volatility"].min()) / (df["volatility"].max() - df["volatility"].min())
    df["volatility_class"] = pd.cut(vol_scaled, bins=volatility_bins, labels=False).astype(str)
    df.drop(columns=dropping_features, inplace=True, errors="ignore")

    # Normalize applicable features
    features_to_normalize = [
        col for col in df.columns
        if col not in non_normalizing_features + [target_col] + ['volatility_class']
    ]
    x_scaler = MinMaxScaler()
    df[features_to_normalize] = x_scaler.fit_transform(df[features_to_normalize])
    y_scaler = MinMaxScaler()
    df[target_col] = y_scaler.fit_transform(df[[target_col]])

    X_series, Y_series, future_cov_series = [], [], []

    for coin in df['coin'].unique():
        df_coin = df[df['coin'] == coin].reset_index(drop=True)

        target_ts = TimeSeries.from_dataframe(df_coin, value_cols=[target_col])
        past_cov_ts = TimeSeries.from_dataframe(df_coin, value_cols=[col for col in df.columns if
                                                                     col not in future_covariate_features + [
                                                                         target_col]])
        future_cov_ts = TimeSeries.from_dataframe(df_coin, value_cols=future_covariate_features)

        Y_series.append(target_ts)
        X_series.append(past_cov_ts)
        future_cov_series.append(future_cov_ts)

    print(f"Prepared {len(X_series)} samples for training.")
    model = TiDEModel(
        input_chunk_length=window_size,
        output_chunk_length=max_prediction_length,
        n_epochs=max_epochs,
        likelihood=None,
        random_state=42,
        optimizer_kwargs={"lr": learning_rate},
        batch_size=32,
        hidden_size=96,
        dropout=0.1
    )

    model.fit(
        series=Y_series,
        past_covariates=X_series,
        future_covariates=future_cov_series
    )

    return model, x_scaler, y_scaler

def tide_predict(
    model,
    df: pd.DataFrame,
    x_scaler,
    y_scaler,
    non_normalizing_features: list,
    dropping_columns: list,
    future_covariates: list = ['hour', 'is_weekend', 'day_of_week',
        'is_asia_session', 'is_eu_session', 'is_us_session'],
    target_col="pct_change",
    window_size=75,
    mode='hour',
    volatility_bins=5
):
    df = df.copy()
    df = df.sort_values(["coin", "timestamp"]).reset_index(drop=True)

    if df['coin'].nunique() != 1:
        raise ValueError("Only one coin supported at a time.")

    if len(df) < window_size:
        raise ValueError("Not enough data for prediction.")

    # Grab last window_size rows
    past_df = df.tail(window_size).copy()

    # Calculate next timestamp
    last_timestamp = df['timestamp'].iloc[-1]
    next_time_features = ff.calculate_next_time_features(last_timestamp, mode)
    next_cov_df = pd.DataFrame([next_time_features])

    # Preprocess volatility binning
    vol_scaled = (past_df["volatility"] - df["volatility"].min()) / (df["volatility"].max() - df["volatility"].min())
    past_df["volatility_class"] = pd.cut(vol_scaled, bins=volatility_bins, labels=False).astype(str)

    # Drop columns
    past_df.drop(columns=dropping_columns, inplace=True, errors='ignore')

    # Normalize features
    features_to_normalize = [
        col for col in past_df.columns
        if col not in non_normalizing_features + [target_col] + ['volatility_class']
    ]
    past_df[features_to_normalize] = x_scaler.transform(past_df[features_to_normalize])

    # Normalize future covariates (only if needed — assuming binary/categorical, no scaling needed)
    future_cov_vals = next_cov_df[future_covariates].values

    # Create TimeSeries
    past_cov_cols = [col for col in past_df.columns if col not in [target_col] + future_covariates]
    past_cov_series = TimeSeries.from_dataframe(past_df, value_cols=past_cov_cols)
    future_cov_series = TimeSeries.from_values(future_cov_vals)

    # Predict
    pred = model.predict(
        n=1,
        past_covariates=past_cov_series,
        future_covariates=future_cov_series
    )

    # Inverse transform
    pred_val = y_scaler.inverse_transform(pred.values())
    return pred_val.ravel()[0]


def TiDE_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    def test_instance(original_dfs_of_default_timeframe, test_start, test_hours, models, x_scalers, y_scalers, columns_to_NOT_normalize, columns_to_drop, coins_to_use, timeframes=[1,2,3,4,5], train_range='rather not say', train_hours=0, window_size=75):
        print(f'test start: {test_start} and test hours: {test_hours}')
        attempts = int(test_hours / max(timeframes))
        results = []
        pbar= tqdm(total=attempts, desc="Testing", unit="attempt")
        for i in range(1, attempts+1):
            pbar.update(1)
            current_test_start = uiui.add_time(timestamp=test_start, n=(i-1)*max(timeframes), mode='hour')
            predictions = {}
            actual_pnls = {}
            print(f'For attempt : {i}/{attempts} we have start: {current_test_start}')




            for timeframe in timeframes:
                this_model = models[timeframe]
                this_xscaler = x_scalers[timeframe]
                this_yscaler = y_scalers[timeframe]

                for coin in coins_to_use:
                    # print(f'for coin {coin} and timeframe {timeframe}')

                    #FOR FUEL
                    this_df = original_dfs_of_default_timeframe[coin].copy()
                    # print(f'Before reformating, this df is:\n{this_df.tail(5)}')
                    if timeframe !=1:
                        this_df = this_df.iloc[::timeframe]
                    else:
                        this_df = this_df.copy()
                    this_df = ff.add_features(this_df, all_features, add_meta_features=True, show_progress=False, window=timeframes[-1])
                    this_df = this_df[this_df['timestamp'] <= current_test_start]
                    # print(f'after reformating, this df is:\n{this_df.tail(5)}')

                    fuel_df=this_df.iloc[-window_size-1:].reset_index(drop=True)
                    printc(f'[DEBUG LOGS IN TESTING:]\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(fuel_df)}', 'blue')
                    # print(f'debug logs, fuel df [{window_size} last values] selected:\n{fuel_df}')
                    if fuel_df.isna().any().any():
                        printc(f'Fuel df contains nan values', 'red')
                        printc(f'Fuel df:\n{fuel_df}', 'red')



                    #FOR ACTUAL
                    this_df1 = original_dfs_of_default_timeframe[coin].copy()
                    this_df1 = this_df1[this_df1['timestamp'] > current_test_start]
                    actual_df=this_df1.iloc[:max(timeframes)].reset_index(drop=True)
                    print(f'[DEBUG LOGS IN TESTING:]\n\tactual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]} with timeframe: {timeframe} and len: {len(actual_df)}')
                    # print(f'debug logs, actual df selected:\n{actual_df}')

                    # printc(f'Test logs:\n\tFuel df determined for {fuel_df['timestamp'].iloc[0]} to {fuel_df['timestamp'].iloc[-1]}', 'blue')
                    # printc(f'Test logs:\n\tActual df determined for {actual_df['timestamp'].iloc[0]} to {actual_df['timestamp'].iloc[-1]}', 'blue')
                    open_price = fuel_df['close'].iloc[-1]
                    # printc(f'printing fuel df to detect nan or inf values left by accident [BEFORE NORMALIZING]:\n{fuel_df}')



                    prediction = tide_predict(this_model,  fuel_df, this_xscaler, this_yscaler, columns_to_NOT_normalize, columns_to_drop, window_size=window_size)
                    predictions[(coin, timeframe)] = prediction

                    # Calculate actual PnL
                    actual_price = actual_df['close'].iloc[timeframe-1]
                    actual_pnl = (actual_price - open_price) / open_price * 100
                    actual_pnls[(coin, timeframe)] = actual_pnl

                    # print(f'Debug logs: predicted vs actual :{predicted_pnl} vs {actual_pnl} for coin: {coin} and timeframe: {timeframe}')

            # After exiting the inner loops
            reshaped_predictions = {coin: [predictions[(coin, timeframe)] for timeframe in timeframes] for coin in
                                    coins_to_use}
            reshaped_actual_pnls = {coin: [actual_pnls[(coin, timeframe)] for timeframe in timeframes] for coin in
                                    coins_to_use}

            for coin in coins_to_use:
                obj = {
                    'train_hours': train_hours,
                    'window_size': window_size,
                    'fuel_hours': window_size,
                    'predictive_horizons': timeframes,
                    'predictions': reshaped_predictions[coin],
                    'actual_pnls': [float(x) for x in reshaped_actual_pnls[coin]],
                    'trained_on': train_range,
                    'fueled on': f'{fuel_df['timestamp'].iloc[0]} to {current_test_start} (max timeframe is : {max(timeframes)})',
                    'tested_on': f'{current_test_start} to {actual_df['timestamp'].iloc[-1]}',
                    'for_coin': coin,
                }
                printc(f'DEBUG LOGS IN TESTING:\n{obj}', 'blue')
                results.append(obj)

        pbar.close()
        return pd.DataFrame(results)

    all_features = ['open', 'high', 'low', 'close', 'volume', 'coin', 'timestamp', 'macd_hist', 'stoch_k',
                    'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi', 'hour', 'is_weekend', 'day_of_week',
                    'is_asia_session', 'is_eu_session', 'is_us_session','max_pct_change_up',
                    'max_pct_change_down', 'HH', 'HL', 'LH', 'LL', 'bullish_engulfing', 'bearish_engulfing', 'hammer',
                    'inverted_hammer', 'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross', 'shannon-entropy', 'tsallis-entropy', 'volatility', 'pct_change'] #'vwap',  'fgi_value',
    normalizing_features = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'adx', 'mfi', 'shannon-entropy', 'tsallis-entropy', 'volatility', 'vwap', 'pct_change']
    non_normalizing_features = ['coin', 'hour', 'is_weekend', 'day_of_week', 'is_asia_session', 'is_eu_session',
                               'is_us_session',  'max_pct_change_up', 'max_pct_change_down', 'HH', 'HL',
                               'LH', 'LL', 'bullish_engulfing', 'bearish_engulfing', 'hammer', 'inverted_hammer',
                               'shooting_star', 'hanging_man', 'doji', 'bullish_cross', 'bearish_cross'] #'fgi_value',
    dropping_features = ['timestamp']#['open', 'high', 'low', 'volume','close', 'timestamp', ]
    # features_to_use = ['macd_hist', 'stoch_k', 'atr', 'adx', 'mfi']
    window_sizes = [75,100]  # TODO FIGURE THIS OUT
    training_hours = [1000, None, 5000, 10000]
    forward_sizes = [1,2]#,3,4,5,6,7,8]
    from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
    from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function as ff
    from Futures_Statistics.Services import UiUiTheAnalyser as uiui
    large_df = pd.DataFrame()
    is_first = True
    coins_to_use = ['BTC/USDT']#, 'ETH/USDT', 'SOL/USDT']#, 'LTC/USDT', 'XRP/USDT', 'DOGE/USDT', 'ADA/USDT']
    start_date = '2021-01-01 00:00:00'
    end_date = '2025-04-27 23:59:59'

    #,5000,10000,15000] # [15000]  # Train for longer, not just 2500-4000
    test_hours = 30 * 24  # Test for ~2 months before retraining
    for window_size in window_sizes:
        for train_hours in training_hours:

            dfs = {}
            original_dfs = {}

            for coin in coins_to_use:
                df = mdfc.get_ohlcv_data(coin, start_date, end_date, get_from_foldr=True)
                df = uiui.reverse_timestamp_conversion(df)
                df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
                df['coin'] = ff.get_coins_index(coin)
                original_dfs[coin] = df.copy()
                for timeframe in forward_sizes:

                    if timeframe !=1:
                        timed_df = df.iloc[::timeframe].copy()
                    else:
                        timed_df = df.copy()
                    # printc(f'Showcasing end of df for coin : {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}', 'blue')
                    # start_date, _ = uiui.check_and_update_start_date(df)

                    for column in timed_df.columns:
                        if column in ['open', 'high', 'low', 'close', 'volume']:
                            timed_df[column] = timed_df[column].astype(float)
                    # printc(f'applying indicators', 'blue')
                    timed_df = ff.add_features(timed_df, all_features, add_meta_features=True, window=forward_sizes[-1])
                    timed_df['coin'] = ff.get_coins_index(coin)
                    # printc(f'Showcasing end of df with features for coin: {coin} and timeframe: {timeframe}\n{timed_df.tail(5)}', 'blue')
                    dfs[(coin, timeframe)] = timed_df
                    # printc(f'check for adding df with timeframe: {timeframe} and coin: {coin} with total values: {len(timed_df)} and values from {timed_df['timestamp'].iloc[0]} to {timed_df['timestamp'].iloc[-1]}\n{timed_df.tail(10)}', 'pink')


            example_df = original_dfs[coins_to_use[0]].copy()


            start_date = '2024-06-01 00:00:00'

            start_date_index = example_df[example_df['timestamp'] == start_date].index[0]
            current_timestamp=start_date
            printc(f'First possible timestamp to fit train: {start_date_index}-->{current_timestamp}', 'blue')

            iterator = start_date_index
            printc(f'Current timestamp: {current_timestamp} and iterator is : {iterator}', 'blue')
            printc(f'total values in example df: {len(example_df)}', 'blue')
            while current_timestamp<uiui.subtract_time(timestamp=end_date, n=test_hours, mode='hour'):


                #training part;
                models = {}
                xscalers = {}
                yscalers = {}

                for timeframe in forward_sizes:
                    dfs_for_this_train = []
                    for coin in coins_to_use:
                        this_df = dfs[(coin, timeframe)].copy()
                        this_df = this_df[this_df['timestamp'] <= current_timestamp]
                        this_df = this_df[-train_hours:] if train_hours is not None else this_df.copy()
                        #take last window size values of this df
                        # this_df = this_df.iloc[-window_size:]
                        printc(f'Appending df for coin: {coin} and timeframe: {timeframe} with total values: {len(this_df)} and values from {this_df['timestamp'].iloc[0]} to {this_df['timestamp'].iloc[-1]}', 'blue')
                        dfs_for_this_train.append(this_df)
                    printc(f'Training on {coins_to_use} for timeframe: {timeframe}', 'blue')
                    large_training_df = pd.DataFrame()
                    is_first=True
                    for df in dfs_for_this_train:
                        if is_first:
                            large_training_df = df
                            is_first=False
                        else:
                            large_training_df = uiui.append(large_training_df, df)
                    model, xscaler, yscaler = train_tide_model_darts(
                            large_training_df,
                            non_normalizing_features,
                            dropping_features,
                            target_col="pct_change",
                            window_size=window_size,
                            max_prediction_length=1,
                            volatility_bins=5,
                            max_epochs=30,
                            learning_rate=5e-4,
                        )
                    models[timeframe]= model
                    xscalers[timeframe] = xscaler
                    yscalers[timeframe] = yscaler


                #testing part
                print(f'Finished training..., moving test range...')
                # print(f'train end: {example_df['timestamp'].iloc[iterator]}')
                printc(f'burning {window_size*max(forward_sizes)} to have fuel in the future (not feed seen data)', 'blue')
                test_start = uiui.add_time(timestamp=current_timestamp, n=window_size*max(forward_sizes), mode='hour')
                test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
                print(f'Test start: {test_start} and test end: {test_end}')

                response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, models=models, x_scalers=xscalers, y_scalers=yscalers, columns_to_NOT_normalize=non_normalizing_features, columns_to_drop=dropping_features, coins_to_use=coins_to_use, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours)
                response.to_csv('TiDEBTCETHSOL.csv', mode='a', index=False)
                print(response)
                # if is_first:
                #     large_df = response
                #     is_first = False
                # else:
                #     large_df = uiui.append(large_df, response)
                printc(f'Finished testing..., moving train range...')
                #to update iterator we need to reverse index the test end in the example df
                iterator = example_df[example_df['timestamp'] == test_end].index[0]
                print(f'iterator: {iterator}')
                print(f'iterator is {iterator} out of {len(example_df)}')
                current_timestamp = test_end

    # large_df.to_csv('TSMixer.csv', index=False)


TiDE_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST()
