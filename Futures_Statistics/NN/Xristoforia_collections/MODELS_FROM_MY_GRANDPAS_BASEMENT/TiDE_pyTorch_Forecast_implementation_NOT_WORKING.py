import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from sklearn.preprocessing import MinMaxScaler
from pytorch_forecasting import TimeSeriesDataSet, NaNLabelEncoder
from pytorch_forecasting.models.tide import TiDEModel
from pytorch_forecasting.data import GroupNormalizer
from pytorch_lightning import Trainer
import torch
from tqdm import tqdm
from Futures_Statistics.Wrappers import printc
import pytorch_lightning as pl

class TiDELightningModule(pl.LightningModule):
    def __init__(self, tide_model, learning_rate=1e-3):
        super().__init__()
        self.tide_model = tide_model
        self.learning_rate = learning_rate

    def forward(self, x):
        print("\n🧪 [START] forward")
        print(f"[DEBUG] Input x type: {type(x)}")

        if isinstance(x, dict):
            for key, val in x.items():
                print(f"  {key}: {getattr(val, 'shape', type(val))}")
        elif isinstance(x, tuple):
            print("[WARNING] x is a tuple! This may be incorrect.")
            for i, val in enumerate(x):
                print(f"  x[{i}]: {getattr(val, 'shape', type(val))}")
            raise TypeError("Forward received a tuple instead of a dict.")

        return self.tide_model(x)

    def training_step(self, batch, batch_idx):
        print("\n🧪 [START] training_step")

        print(f"[DEBUG] Received batch type: {type(batch)}")
        if hasattr(batch, '__len__'):
            print(f"[DEBUG] Batch length: {len(batch)}")

        # Check structure of batch
        if isinstance(batch, dict):
            print("[WARNING] Batch is a dict, expected a tuple of (x, y)")
            x, y = batch, None
        elif isinstance(batch, tuple) and len(batch) == 2:
            x, y = batch
        else:
            raise TypeError(
                f"Expected batch to be a (x, y) tuple, got {type(batch)} with length "
                f"{len(batch) if hasattr(batch, '__len__') else 'N/A'}"
            )

        # Extra guard: log actual type of x
        print(f"[DEBUG] x type: {type(x)}")
        if isinstance(x, dict):
            print("[INFO] x is a dict. Logging keys:")
            for k, v in x.items():
                if isinstance(v, torch.Tensor):
                    print(f"  x['{k}']: {v.shape}")
                else:
                    print(f"  x['{k}']: type {type(v)}")
        elif isinstance(x, tuple):
            print("[WARNING] x is a tuple! Dumping contents:")
            for idx, item in enumerate(x):
                print(f"  x[{idx}] ({type(item)}): {getattr(item, 'shape', 'N/A')}")
        else:
            print(f"[ERROR] Unexpected x type: {type(x)}")
            raise TypeError("Input x is not of expected type dict")

        # y inspection
        print(f"[DEBUG] y type: {type(y)}")
        if isinstance(y, torch.Tensor):
            print(f"  y: {y.shape}")
        elif isinstance(y, tuple):
            for i, elem in enumerate(y):
                print(f"  y[{i}]: {getattr(elem, 'shape', type(elem))}")
        else:
            print(f"  y is of unexpected type: {type(y)}")

        # Forward pass
        try:
            output = self.tide_model(x)
        except Exception as e:
            print("[❌ ERROR] During forward pass!")
            print(e)
            raise

        # Inspect model output
        if isinstance(output, dict):
            print("[INFO] Output is a dict with keys:", list(output.keys()))
            for k, v in output.items():
                print(f"  output['{k}']: {getattr(v, 'shape', type(v))}")
            y_pred = output.get("prediction", None)
        else:
            print(f"[WARNING] Output is not dict, it's {type(output)}")
            y_pred = output

        if y_pred is None:
            raise ValueError("Model output does not contain 'prediction'")

        # Loss
        y_for_loss = y[0] if isinstance(y, tuple) else y
        try:
            loss = self.tide_model.loss(y_pred, y_for_loss)
            print(f"[DEBUG] Computed loss: {loss.item()}")
        except Exception as e:
            print("[❌ ERROR] During loss computation!")
            print(f"y_pred: {type(y_pred)}; y: {type(y_for_loss)}")
            raise

        self.log("train_loss", loss, prog_bar=True, logger=True)
        print("✅ [END] training_step\n")
        return loss

    def configure_optimizers(self):
        return torch.optim.Adam(self.parameters(), lr=self.learning_rate)



def train_tide_model(
    df: pd.DataFrame,
    non_normalizing_features: list,
    dropping_features: list,
    target_col="pct_change",
    window_size=75,
    max_prediction_length=1,
    volatility_bins=5,
    batch_size=96,
    max_epochs=30,
    learning_rate=5e-4
):
    df = df.copy()

    # Sort and create target
    df = df.sort_values(["coin", "timestamp"]).reset_index(drop=True)
    # Convert coin to string as required by Pytorch Forecasting
    df["coin"] = df["coin"].astype(str)
    df[target_col] = df.groupby("coin")["close"].pct_change().shift(-1) * 100

    # Fill and drop NaNs
    df.fillna(method="ffill", inplace=True)
    df.dropna(inplace=True)

    # Recalculate time_idx
    df["time_idx"] = df.groupby("coin").cumcount()

    # Volatility binning
    vol_scaled = (df["volatility"] - df["volatility"].min()) / (df["volatility"].max() - df["volatility"].min())
    df["volatility_class"] = pd.cut(vol_scaled, bins=volatility_bins, labels=False)

    # Drop unused features
    df.drop(columns=dropping_features, inplace=True, errors="ignore")

    # Normalize
    scaler = MinMaxScaler()
    features_to_normalize = [
        col for col in df.columns
        if col not in non_normalizing_features + ["volatility_class", target_col, "time_idx", "coin"]
    ]
    df[features_to_normalize] = scaler.fit_transform(df[features_to_normalize])
    categorical_cols = ["coin", "volatility_class", "is_weekend", "is_asia_session", "is_eu_session", "is_us_session", "day_of_week", "hour"]
    categorical_cols = ["coin", "volatility_class", "is_weekend", "is_asia_session", "is_eu_session", "is_us_session", "day_of_week", "hour"]
    df[categorical_cols] = df[categorical_cols].astype(str)

    # Filter short sequences
    min_series_length = window_size + max_prediction_length
    df = df.groupby("coin").filter(lambda x: len(x) >= min_series_length)

    # Build TimeSeriesDataSet
    training = TimeSeriesDataSet(
        data=df,
        time_idx="time_idx",
        target=target_col,
        group_ids=["coin"],
        max_encoder_length=window_size,
        max_prediction_length=max_prediction_length,

        static_categoricals=["coin"],

        time_varying_known_categoricals=[
            "volatility_class",
            "is_weekend", "is_asia_session", "is_eu_session", "is_us_session", "day_of_week", "hour"
        ],

        time_varying_known_reals=[],

        time_varying_unknown_reals=[
            "open", "high", "low", "close", "volume", target_col,
            "macd_hist", "stoch_k", "bol_b_percent", "atr", "vwap", "adx", "mfi",
            "max_pct_change_up", "max_pct_change_down",
            "HH", "HL", "LH", "LL",
            "bullish_engulfing", "bearish_engulfing", "hammer", "inverted_hammer",
            "shooting_star", "hanging_man", "doji",
            "bullish_cross", "bearish_cross",
            "shannon-entropy", "tsallis-entropy", "volatility"
        ],

        target_normalizer=GroupNormalizer(groups=["coin"]),
        allow_missing_timesteps=False,
    )


    train_dataloader = training.to_dataloader(train=True, batch_size=batch_size, num_workers=0)

    # One-time dimension check
    for batch in train_dataloader:
        x, y = batch
        print("\n📐 First batch shape summary:")
        for k, v in x.items():
            if isinstance(v, torch.Tensor):
                print(f"  x['{k}']: {v.shape}")
                if "future" in k or "known" in k:
                    print(f"    - Sanity check sum: {v.sum().item():.3f}")
            else:
                print(f"  x['{k}']: type {type(v)}")

        if isinstance(y, torch.Tensor):
            print(f"  y: {y.shape}")
        elif isinstance(y, tuple):
            print(f"  y is a tuple with {len(y)} elements:")
            for i, elem in enumerate(y):
                print(f"    y[{i}]: {elem.shape if isinstance(elem, torch.Tensor) else type(elem)}")
        else:
            print(f"  y: type {type(y)}")

    # Train
    model = TiDEModel.from_dataset(training, learning_rate=learning_rate, log_interval=10, log_val_interval=1)
    lightning_module = TiDELightningModule(model, learning_rate=learning_rate)
    trainer = pl.Trainer(max_epochs=max_epochs, log_every_n_steps=1)
    trainer.fit(lightning_module, train_dataloader)

    return lightning_module, training, scaler


def predict_tide(model, training, df_recent, non_normalizing_features, dropping_features, volatility_bins=5):
    df_recent = df_recent.copy()
    df_recent["coin"] = df_recent["coin"].astype(str)

    # --- Drop unnecessary features like in training ---
    df_recent.drop(columns=dropping_features, inplace=True, errors='ignore')

    # --- Sort and create time_idx per coin ---
    df_recent = df_recent.sort_values(["coin", "timestamp"]).reset_index(drop=True)
    df_recent["time_idx"] = df_recent.groupby("coin").cumcount()

    # --- Bin volatility into classes ---
    vol_scaled = (df_recent["volatility"] - df_recent["volatility"].min()) / (df_recent["volatility"].max() - df_recent["volatility"].min())
    df_recent["volatility_class"] = pd.cut(vol_scaled, bins=volatility_bins, labels=False)

    # --- Normalize features (same logic as training) ---
    features_to_normalize = [col for col in df_recent.columns if col not in non_normalizing_features + ["volatility_class", "time_idx", "coin"]]
    scaler = MinMaxScaler()
    df_recent[features_to_normalize] = scaler.fit_transform(df_recent[features_to_normalize])

    # --- Build prediction dataset ---
    predict_dataset = TimeSeriesDataSet.from_dataset(training, df_recent, predict=True, stop_randomization=True)
    pred_dataloader = predict_dataset.to_dataloader(train=False, batch_size=1)

    # --- Predict ---
    preds = model.predict(pred_dataloader)
    print(f'Predicted % change (next step): {preds}')
    return preds



def TiDE_MAIN_DONT_CALL_EXTERNALLY_JUST_TEST():
    def test_instance(original_dfs_of_default_timeframe, test_start, test_hours, models, x_scalers, trainings, columns_to_NOT_normalize, columns_to_drop, coins_to_use, timeframes=[1,2,3,4,5], train_range='rather not say', train_hours=0, window_size=75):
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
                this_traininng = trainings[timeframe]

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
                    first_price = fuel_df['close'].iloc[0]
                    first_row = fuel_df.iloc[0]
                    # printc(f'printing fuel df to detect nan or inf values left by accident [BEFORE NORMALIZING]:\n{fuel_df}')

                    for column in fuel_df.columns:
                        if column not in columns_to_NOT_normalize+columns_to_drop:
                            fuel_df[column] = (fuel_df[column] - first_row[column]) / first_row[column] * 100


                    fuel_df['pct_change'] = (fuel_df['close'] - first_price) / first_price * 100
                    fuel_df = fuel_df.drop(fuel_df.index[0])  # Drop the first row
                    prediction = predict_tide(model=this_model, training=this_traininng, df_recent=fuel_df, non_normalizing_features=columns_to_NOT_normalize, dropping_features=columns_to_drop)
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
    forward_sizes = [1,2,3,4,5,6,7,8]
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
                trainings = {}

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
                    model, training, xscaler = train_tide_model(df=large_training_df, non_normalizing_features=non_normalizing_features, dropping_features=dropping_features, window_size=window_size,)
                    models[timeframe] = model
                    xscalers[timeframe] = xscaler
                    trainings[timeframe] = training

                #testing part
                print(f'Finished training..., moving test range...')
                # print(f'train end: {example_df['timestamp'].iloc[iterator]}')
                printc(f'burning {window_size*max(forward_sizes)} to have fuel in the future (not feed seen data)', 'blue')
                test_start = uiui.add_time(timestamp=current_timestamp, n=window_size*max(forward_sizes), mode='hour')
                test_end = uiui.add_time(timestamp=test_start, n=test_hours, mode='hour')
                print(f'Test start: {test_start} and test end: {test_end}')

                response = test_instance(original_dfs_of_default_timeframe=original_dfs, test_start=test_start, test_hours=test_hours, models=models, x_scalers=xscalers, trainings=trainings, columns_to_NOT_normalize=non_normalizing_features, columns_to_drop=dropping_features, coins_to_use=coins_to_use, timeframes=forward_sizes, window_size=window_size, train_hours=train_hours)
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
