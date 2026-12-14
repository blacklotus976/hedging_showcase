from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import TiDE_custom, Custom_TSMixer, NKFSSM, LSTM_ATTENTIONED, GREM, features_function
import numpy as np
import pandas as pd
from tensorflow.keras.layers import LSTM, Dense, Input, Dropout, Bidirectional, Attention
from tensorflow.keras import Sequential, Model
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Wrappers import printc, show_framework_status
import tensorflow as tf
import xgboost as xgb
import torch

import torch.optim as optim
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import MinMaxScaler
from sklearn.utils import shuffle
from pytorch_forecasting.data import TimeSeriesDataSet, NaNLabelEncoder
from pytorch_forecasting import TemporalFusionTransformer, Baseline
from pytorch_lightning import Trainer

from pytorch_forecasting.metrics import CrossEntropy
import pytorch_lightning as pl

meta_features_to_use = []
normalizing_features = []
non_normalizing_features = []
class UNN():
    def __init__(self):
        self.window_sizes = [12,18,24,36,48]

    class TFTLightningModule(pl.LightningModule):
        def __init__(self, tft_model, learning_rate=0.00005):
            super().__init__()
            self.tft_model = tft_model
            self.learning_rate = learning_rate

        def forward(self, x):
            return self.tft_model(x)

        def training_step(self, batch, batch_idx):
            x, y = batch
            # Extract the tensor from the Output object
            output = self.tft_model(x)
            y_pred = output["prediction"]  # Extract predictions from the output dictionary
            loss = self.tft_model.loss(y_pred, y)
            self.log("train_loss", loss)
            return loss

        def configure_optimizers(self):
            return torch.optim.Adam(self.parameters(), lr=self.learning_rate)

    def train(self, train_dfs, original_dfs, window_size, window_sizes=[12,18,24,36,48],accepted_range=None, batch_size=128, epochs=25, lr=0.00005, use_also_xgb=False):
        target_coin_df = original_dfs[0]
        x_scaler = MinMaxScaler(feature_range=(0, 1))
        min_len = min([len(df) for df in train_dfs])
        for df in train_dfs:
            print(f"Length of {df['coin'].iloc[0]}: {len(df)}")
        active_training_len = min_len

        X_samples = []
        X_samples_of_normal_TiDE = []
        X_samples_of_normal_TiDE_XGB = []

        X_samples_of_multiframe_TiDE = []
        X_samples_of_multiframe_TiDE_XGB = []

        X_samples_of_TSMixer = []
        X_samples_of_TSMixer_XGB = []

        X_samples_of_LSTM_ATT = []
        X_samples_of_LSTM_ATT_XGB = []

        X_samples_of_NKFSSM = []
        # X_samples_of_NKFSSM_XGB = []

        y_samples = []
        group_ids = []
        time_indices = []
        accepted = 0
        denied = 0


        for df_id, df in enumerate(train_dfs):
            time_counter = 0
            for i in range(window_size + 1, min_len - 4, int(window_size / 2)):
                window_df = df.iloc[i - window_size - 1:i].copy()
                first_row = window_df.iloc[0]
                first_price = first_row['close']

                for column in window_df.columns:
                    if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                        window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

                window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

                if accepted_range is not None:
                    if any(x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
                        denied += 1
                        continue
                else:
                    accepted += 1

                window_df = window_df.drop(window_df.index[0])
                x_sample_df = window_df.drop(
                    columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close', 'pct_change'])
                X_samples.append(x_sample_df.values)

                current_point_in_time = window_df['timestamp'].iloc[0]
                train_start_for_supportive_models = uiui.subtract_time(current_point_in_time, n=active_training_len+1, mode='hours')


                ################GET multiframe TiDE PREDICTION AS META-FEATURES################
                special_dfs_for_multiframe_tide = list()
                for x in original_dfs:
                    temp = x[(x['timestamp'] >= train_start_for_supportive_models) & (
                                x['timestamp'] <= current_point_in_time)].copy()
                    special_dfs_for_multiframe_tide.append(temp)
                normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model = TiDE.train_tide_model_multiple_timeframes(
                    special_dfs_for_multiframe_tide, window_size=window_size, accepted_range=accepted_range,
                    window_sizes=window_sizes)
                normal_tide_prediction, normal_tide_xgb_prediction = TiDE.predict(x_sample_df, normal_tide_model, normal_tide_xgb_model, normal_tide_x_scaler,  normal_tide_y_scaler, window_size=window_size)
                X_samples_of_multiframe_TiDE.append(normal_tide_prediction)
                X_samples_of_multiframe_TiDE_XGB.append(normal_tide_xgb_prediction)
                ###########################################################################



                dfs_for_supportive_models = list()
                for x in original_dfs:
                    temp = x[(x['timestamp'] >= train_start_for_supportive_models) & (
                                x['timestamp'] <= current_point_in_time)].copy()
                    temp = temp[temp['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
                    dfs_for_supportive_models.append(temp)
                dfs_for_supportive_models = [features_function.add_features(x, normalizing_features) for x in dfs_for_supportive_models]



                ################GET normal TiDE PREDICTION AS META-FEATURES################
                normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model = TiDE.train_tide_model(dfs_for_supportive_models, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
                normal_tide_prediction, normal_tide_xgb_prediction = TiDE.predict(x_sample_df, normal_tide_model, normal_tide_xgb_model, normal_tide_x_scaler,  normal_tide_y_scaler, window_size=window_size)
                X_samples_of_normal_TiDE.append(normal_tide_prediction)
                X_samples_of_normal_TiDE_XGB.append(normal_tide_xgb_prediction)
                ###########################################################################



                ################GET TSMixer PREDICTION AS META-FEATURES################
                tsmixer_model, tsmixer_X_scaler, tsmixer_Y_scaler, tsmixer_xgb_model = TSMixer.train_tsmixer_model(dfs_for_supportive_models, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
                tsmixer_prediction, tsmixer_xgb_prediction = TSMixer.predict(df=x_sample_df, model=tsmixer_model, xgb_model=tsmixer_xgb_model, XSCALER=tsmixer_X_scaler, YSCALER=tsmixer_Y_scaler, window_size=window_size)
                X_samples_of_TSMixer.append(tsmixer_prediction)
                X_samples_of_TSMixer_XGB.append(tsmixer_xgb_prediction)
                ###########################################################################

                ################GET LSTM ATT PREDICTION AS META-FEATURES################
                lstmatt_model, lstmatt_x_scaler, lstmatt_y_scaler, lstmatt_xgb_model = LSTM_ATTENTIONED.train_lstm_model(dfs_for_supportive_models, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
                lstmatt_prediction, lstmatt_prediction_xgb = LSTM_ATTENTIONED.predict(df=x_sample_df, model=lstmatt_model, xgb_model=lstmatt_xgb_model, XSCALER=lstmatt_x_scaler, YSCALER=lstmatt_y_scaler, window_size=window_size)
                X_samples_of_LSTM_ATT.append(lstmatt_prediction)
                X_samples_of_LSTM_ATT_XGB.append(lstmatt_prediction_xgb)
                ###########################################################################

                ################GET NKFSSM ATT PREDICTION AS META-FEATURES################
                nkf_model, nkf_x_scaler, nkf_y_scaler = NKFSSM.train_nkfssm_model(dfs_for_supportive_models, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
                nkf_prediction = NKFSSM.predict(df=x_sample_df, model=nkf_model, x_scaler=nkf_x_scaler, y_scaler=nkf_y_scaler, window_size=window_size)
                X_samples_of_NKFSSM.append(nkf_prediction)
                ###########################################################################

                if window_size == window_sizes[0]:
                    y_value = (df['close'].iloc[i] - first_price) / first_price * 100
                elif window_size == window_sizes[1]:
                    y_value = (df['close'].iloc[i + 1] - first_price) / first_price * 100
                elif window_size == window_sizes[2]:
                    y_value = (df['close'].iloc[i + 2] - first_price) / first_price * 100
                elif window_size == window_sizes[3]:
                    y_value = (df['close'].iloc[i + 3] - first_price) / first_price * 100
                elif window_size == window_sizes[4]:
                    y_value = (df['close'].iloc[i + 4] - first_price) / first_price * 100

                if y_value > 1.5:
                    label = 0  # BUY
                elif y_value < -1.5:
                    label = 1  # SELL
                else:
                    label = 2  # HOLD

                y_samples.append(label)
                group_ids.append(df_id)
                time_indices.append(np.arange(time_counter, time_counter + window_size))
                time_counter += window_size

        X_data = np.array(X_samples)
        y_data = np.array(y_samples)
        X_data, y_data = shuffle(X_data, y_data, random_state=42)
        X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)

        flattened_data = []
        for i in range(len(X_data)):
            for t in range(window_size):
                flattened_data.append({
                    "group": group_ids[i],
                    "time_idx": time_indices[i][t],
                    "target": y_data[i],
                    **{f"feat_{j}": X_data[i, t, j] for j in range(X_data.shape[2])},
                    "meta_tide": X_samples_of_normal_TiDE[i],              # <-- New
                    "meta_tide_xgb": X_samples_of_normal_TiDE_XGB[i] if use_also_xgb else None,
                    "meta_tide_mf": X_samples_of_multiframe_TiDE[i],
                    "meta_tide_mf_xgb": X_samples_of_multiframe_TiDE_XGB[i] if use_also_xgb else None,
                    "meta_tsmixer": X_samples_of_TSMixer[i],
                    "meta_tsmixer_xgb": X_samples_of_TSMixer_XGB[i] if use_also_xgb else None,
                    "meta_lstmatt": X_samples_of_LSTM_ATT[i],
                    "meta_lstmatt_xgb": X_samples_of_LSTM_ATT_XGB[i] if use_also_xgb else None,
                    "meta_nkf": X_samples_of_NKFSSM[i]

                })

        df_train = pd.DataFrame(flattened_data)

        dataset = TimeSeriesDataSet(
            df_train,
            time_idx="time_idx",
            target="target",
            group_ids=["group"],
            max_encoder_length=window_size,
            max_prediction_length=1,
            static_categoricals=[],
            time_varying_known_reals=[f"feat_{j}" for j in range(X_data.shape[2])] + [
                "meta_tide", "meta_tide_xgb", "meta_tide_mf", "meta_tide_mf_xgb",
                "meta_tsmixer", "meta_tsmixer_xgb",
                "meta_lstmatt", "meta_lstmatt_xgb",
                "meta_nkf"
            ],
                        time_varying_unknown_reals=[],
            target_normalizer=NaNLabelEncoder(),
            allow_missing_timesteps=True
        )

        train_dataloader = dataset.to_dataloader(train=True, batch_size=batch_size)
        # Wrap in LightningModule manually
        tft_model = TemporalFusionTransformer.from_dataset(
            dataset,
            learning_rate=lr,
            hidden_size=16,
            attention_head_size=1,
            dropout=0.1,
            loss=CrossEntropy(),
            log_interval=5,
            log_val_interval=1
        )

        # Create lightning module wrapper (this is the actual model Trainer accepts)
        lightning_module = self.TFTLightningModule(tft_model, learning_rate=lr)

        trainer = pl.Trainer(
            max_epochs=epochs,
            enable_model_summary=True,
            gradient_clip_val=0.1,
            logger=False,
            enable_checkpointing=False
        )

        trainer.fit(lightning_module, train_dataloader)

        return tft_model, x_scaler

    def train_timesmart(self, train_dfs, original_dfs, window_size, window_sizes=[12,18,24,36,48], forward_windows=[0,1,2,3,4], accepted_range=None, batch_size=128, epochs=25, lr=0.00005, use_also_xgb=False, debug_statements=False):

        #initialize scaler
        x_scaler = MinMaxScaler(feature_range=(0, 1))
        min_len = min([len(df) for df in train_dfs])
        for df in train_dfs:
            print(f"Length of {df['coin'].iloc[0]}: {len(df)}")
        active_training_len = min_len

        #################################################################################################################
        example_df = train_dfs[0]
        all_timestamps = example_df['timestamp'].values.tolist()
        current_month = None
        is_first = True
        all_months = []

        if debug_statements: printc(f'Calculating total months to train the supportive models...', color='yellow')
        for x in all_timestamps:
            if is_first:
                current_month = x
                is_first = False
            else:
                current_month = x.split(' ')[0]
            if current_month not in all_months:
                all_months.append(current_month)
        if debug_statements: printc(f'Total months to train the supportive models: {len(all_months)}', color='yellow')
        all_months = [ [all_months[i], all_months[i+1]] for i in range(len(all_months)-1) ]
        if debug_statements: printc(f'All months to train the supportive models: {all_months}', color='yellow')
        #################################################################################################################

        all_TiDE_models = {}
        all_multiframe_TiDE_models = {}
        all_TSMixer_models = {}
        all_LSTM_ATT_models = {}
        all_NKFSSM_models = {}
        all_GREM_models = {}

        for month in all_months:
            if debug_statements: printc(f'Training supportive models for month {month[0]}->{month[1]}...', color='yellow')
            month_start = month[0]
            train_start = uiui.subtract_time(f'{month_start} 00:00:00', n=active_training_len+1, mode='hour')
            dfs_for_timesmart_train = list()
            for x in original_dfs:
                temp = x[(x['timestamp'] >= train_start) & (
                        x['timestamp'] <= f'{month_start} 00:00:00')].copy()
                temp = temp[temp['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]

                dfs_for_timesmart_train.append(temp)
            dfs_for_timesmart_train = [features_function.add_features(x, normalizing_features, add_meta_features=True) for x in dfs_for_timesmart_train]


            ##################PRE TRAIN THE SUPPORTIVE MODELS################
            #1) TiDE Normal
            if debug_statements: printc(f'Training normal TiDE model for month {month[0]}->{month[1]}...', color='yellow')
            normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model = TiDE.train_tide_model(dfs_for_timesmart_train, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
            all_TiDE_models[f'{month[0]}->{month[1]}'] = [normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model]
            #2) TSMixer
            if debug_statements: printc(f'Training TSMixer model for month {month[0]}->{month[1]}...', color='yellow')
            tsmixer_model, tsmixer_X_scaler, tsmixer_Y_scaler, tsmixer_xgb_model = TSMixer.train_tsmixer_model(dfs_for_timesmart_train, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
            all_TSMixer_models[f'{month[0]}->{month[1]}'] = [tsmixer_model, tsmixer_X_scaler, tsmixer_Y_scaler, tsmixer_xgb_model]
            #3) LSTM ATT
            if debug_statements: printc(f'Training LSTM ATT model for month {month[0]}->{month[1]}...', color='yellow')
            lstmatt_model, lstmatt_x_scaler, lstmatt_y_scaler, lstmatt_xgb_model = LSTM_ATTENTIONED.train_lstm_model(dfs_for_timesmart_train, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
            all_LSTM_ATT_models[f'{month[0]}->{month[1]}'] = [lstmatt_model, lstmatt_x_scaler, lstmatt_y_scaler, lstmatt_xgb_model]
            #4) NKFSSM
            if debug_statements: printc(f'Training NKFSSM model for month {month[0]}->{month[1]}...', color='yellow')
            nkf_model, nkf_x_scaler, nkf_y_scaler = NKFSSM.train_nkfssm_model(dfs_for_timesmart_train, window_size=window_size, accepted_range=accepted_range, window_sizes=window_sizes)
            all_NKFSSM_models[f'{month[0]}->{month[1]}'] = [nkf_model, nkf_x_scaler, nkf_y_scaler]

            #5) GREM
            if debug_statements: printc(f'Training GREM model for month {month[0]}->{month[1]}...', color='yellow')
            grem_model, grem_scaler = GREM.train_grem_model(dfs=dfs_for_timesmart_train, using_features=normalizing_features, window_size=window_size, window_sizes=window_sizes)
            all_GREM_models[f'{month[0]}->{month[1]}'] = [grem_model, grem_scaler]

            #6) multiframe TiDE
            if debug_statements: printc(f'Training multiframe TiDE model for month {month[0]}->{month[1]}...', color='yellow')
            dfs_for_timesmart_train_multiframe_TiDE = list()

            for x in original_dfs:
                dfs_for_timesmart_train_multiframe_TiDE.append(x)

            normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model = TiDE.train_tide_model_multiple_timeframes(
                dfs_for_timesmart_train_multiframe_TiDE, current_train_range=[train_start, f'{month_start} 00:00:00'], window_size=window_size, accepted_range=accepted_range,
                window_sizes=window_sizes)
            all_multiframe_TiDE_models[f'{month[0]}->{month[1]}'] = [normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model]



        #################################################################################################################













        if debug_statements: printc(f'Training the TFT model...', color='yellow')

        X_samples = []
        X_samples_of_normal_TiDE = []
        X_samples_of_normal_TiDE_XGB = []

        X_samples_of_multiframe_TiDE = []
        X_samples_of_multiframe_TiDE_XGB = []

        X_samples_of_TSMixer = []
        X_samples_of_TSMixer_XGB = []

        X_samples_of_LSTM_ATT = []
        X_samples_of_LSTM_ATT_XGB = []

        X_samples_of_NKFSSM = []
        # X_samples_of_NKFSSM_XGB = []

        X_samples_of_GREM = []
        X_avg_samples_of_GREM = []

        y_samples = []
        group_ids = []
        time_indices = []
        accepted = 0
        denied = 0

        for df_id, df in enumerate(train_dfs):
            time_counter = 0
            for i in range(window_size + 1, min_len - 4, int(window_size / 2)):
                window_df = df.iloc[i - window_size - 1:i].copy()
                first_row = window_df.iloc[0]
                first_price = first_row['close']

                for column in window_df.columns:
                    if column not in ['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close']:
                        window_df[column] = (window_df[column] - first_row[column]) / first_row[column] * 100

                window_df['pct_change'] = (window_df['close'] - first_price) / first_price * 100

                if accepted_range is not None:
                    if any(x > accepted_range[-1] or x < accepted_range[0] for x in window_df['pct_change'].values.tolist()):
                        denied += 1
                        continue
                else:
                    accepted += 1

                window_df = window_df.drop(window_df.index[0])
                x_sample_df = window_df.drop(
                    columns=['coin', 'open', 'high', 'low', 'volume', 'timestamp', 'close', 'pct_change'])
                X_samples.append(x_sample_df.values)

                current_point_in_time = window_df['timestamp'].iloc[0]



                #month which the x sample belongs:
                current_month = current_point_in_time.split(' ')[0]
                current_monthly_range = f'{current_month}->{uiui.add_time(f'{current_month} 00:00:00', n=1, mode="month").split(' ')[0]}'
                if debug_statements: printc(f'We are currently at month: {current_month} and the range is {current_monthly_range}. Starting to collect meta-features from other nn', color='yellow')
                ################GET multiframe TiDE PREDICTION AS META-FEATURES################
                this_TiDE_multiframe, this_TiDE_multiframe_x_scaler, this_TiDE_multiframe_y_scaler, this_TiDE_multiframe_xgb_model = all_multiframe_TiDE_models[current_monthly_range]
                normal_tide_prediction, normal_tide_xgb_prediction = TiDE.predict(x_sample_df, this_TiDE_multiframe, this_TiDE_multiframe_xgb_model, this_TiDE_multiframe_x_scaler,  this_TiDE_multiframe_y_scaler, window_size=window_size)
                X_samples_of_multiframe_TiDE.append(normal_tide_prediction)
                X_samples_of_multiframe_TiDE_XGB.append(normal_tide_xgb_prediction)
                ###########################################################################

                ################GET normal TiDE PREDICTION AS META-FEATURES################
                this_TiDE, this_TiDE_x_scaler, this_TiDE_y_scaler, this_TiDE_xgb_model = all_TiDE_models[current_monthly_range]
                normal_tide_prediction, normal_tide_xgb_prediction = TiDE.predict(x_sample_df, this_TiDE, this_TiDE_xgb_model, this_TiDE_x_scaler,  this_TiDE_y_scaler, window_size=window_size)
                X_samples_of_normal_TiDE.append(normal_tide_prediction)
                X_samples_of_normal_TiDE_XGB.append(normal_tide_xgb_prediction)
                ###########################################################################


                ################GET TSMixer PREDICTION AS META-FEATURES################
                this_TSMixer, this_TSMixer_X_scaler, this_TSMixer_Y_scaler, this_TSMixer_xgb_model = all_TSMixer_models[current_monthly_range]
                tsmixer_prediction, tsmixer_xgb_prediction = TSMixer.predict(df=x_sample_df, model=this_TSMixer, xgb_model=this_TSMixer_xgb_model, XSCALER=this_TSMixer_X_scaler, YSCALER=this_TSMixer_Y_scaler, window_size=window_size)
                X_samples_of_TSMixer.append(tsmixer_prediction)
                X_samples_of_TSMixer_XGB.append(tsmixer_xgb_prediction)
                ###########################################################################

                ################GET LSTM ATT PREDICTION AS META-FEATURES################
                this_lstmatt, this_lstmatt_x_scaler, this_lstmatt_y_scaler, this_lstmatt_xgb_model = all_LSTM_ATT_models[current_monthly_range]
                lstmatt_prediction, lstmatt_prediction_xgb = LSTM_ATTENTIONED.predict(df=x_sample_df, model=this_lstmatt, xgb_model=this_lstmatt_xgb_model, XSCALER=this_lstmatt_x_scaler, YSCALER=this_lstmatt_y_scaler, window_size=window_size)
                X_samples_of_LSTM_ATT.append(lstmatt_prediction)
                X_samples_of_LSTM_ATT_XGB.append(lstmatt_prediction_xgb)
                ###########################################################################

                ################GET NKFSSM ATT PREDICTION AS META-FEATURES################
                this_nkfssm, this_nkf_x_scaler, this_nkf_y_scaler = all_NKFSSM_models[current_monthly_range]
                nkf_prediction = NKFSSM.predict(df=x_sample_df, model=this_nkfssm, x_scaler=this_nkf_x_scaler, y_scaler=this_nkf_y_scaler, window_size=window_size)
                X_samples_of_NKFSSM.append(nkf_prediction)
                ###########################################################################

                ################GET GREM PREDICTION AS META-FEATURES################
                this_grem, this_grem_scaler = all_GREM_models[current_monthly_range]
                grem_prediction, avg_grem_prediction = GREM.predict(df=x_sample_df, model=this_grem, scaler=this_grem_scaler, window_size=window_size)
                X_samples_of_GREM.append(grem_prediction)
                X_avg_samples_of_GREM.append(np.mean(avg_grem_prediction))

                y_value = None
                for z in window_sizes:
                    if z == window_size:
                        y_value = (df['close'].iloc[i+forward_windows[window_sizes.index(z)]] - first_price) / first_price * 100
                        break

                # if window_size == window_sizes[0]:
                #     y_value = (df['close'].iloc[i+forward_windows[0]] - first_price) / first_price * 100
                # elif window_size == window_sizes[1]:
                #     y_value = (df['close'].iloc[i+forward_windows[1]] - first_price) / first_price * 100
                # elif window_size == window_sizes[2]:
                #     y_value = (df['close'].iloc[i+forward_windows[2]] - first_price) / first_price * 100
                # elif window_size == window_sizes[3]:
                #     y_value = (df['close'].iloc[i+forward_windows[3]] - first_price) / first_price * 100
                # elif window_size == window_sizes[4]:
                #     y_value = (df['close'].iloc[i+forward_windows[4]] - first_price) / first_price * 100


                if y_value is None: raise Exception(f'Y value is None. Window size: {window_size}, i: {i}, forward windows: {forward_windows}')
                if y_value > 2:
                    label = 0  # BUY
                elif y_value < -2:
                    label = 1  # SELL
                else:
                    label = 2  # HOLD

                y_samples.append(label)
                group_ids.append(df_id)
                time_indices.append(np.arange(time_counter, time_counter + window_size))
                time_counter += window_size

        X_data = np.array(X_samples)
        y_data = np.array(y_samples)
        X_data, y_data = shuffle(X_data, X_samples_of_normal_TiDE, X_samples_of_normal_TiDE_XGB, X_samples_of_multiframe_TiDE, X_samples_of_multiframe_TiDE_XGB, X_samples_of_TSMixer,  X_samples_of_TSMixer_XGB, X_samples_of_LSTM_ATT, X_samples_of_LSTM_ATT_XGB, X_samples_of_NKFSSM, X_samples_of_GREM, X_avg_samples_of_GREM, y_data, random_state=42)
        X_data = x_scaler.fit_transform(X_data.reshape(-1, X_data.shape[-1])).reshape(X_data.shape)

        flattened_data = []
        for i in range(len(X_data)):
            for t in range(window_size):
                flattened_data.append({
                    "group": group_ids[i],
                    "time_idx": time_indices[i][t],
                    "target": y_data[i],
                    **{f"feat_{j}": X_data[i, t, j] for j in range(X_data.shape[2])},
                    "meta_tide": X_samples_of_normal_TiDE[i],              # <-- New
                    "meta_tide_xgb": X_samples_of_normal_TiDE_XGB[i] if use_also_xgb else None,
                    "meta_tide_mf": X_samples_of_multiframe_TiDE[i],
                    "meta_tide_mf_xgb": X_samples_of_multiframe_TiDE_XGB[i] if use_also_xgb else None,
                    "meta_tsmixer": X_samples_of_TSMixer[i],
                    "meta_tsmixer_xgb": X_samples_of_TSMixer_XGB[i] if use_also_xgb else None,
                    "meta_lstmatt": X_samples_of_LSTM_ATT[i],
                    "meta_lstmatt_xgb": X_samples_of_LSTM_ATT_XGB[i] if use_also_xgb else None,
                    "meta_nkf": X_samples_of_NKFSSM[i],
                    "meta_grem": X_samples_of_GREM[i],
                    "meta_grem_avg": X_avg_samples_of_GREM[i]

                })

        df_train = pd.DataFrame(flattened_data)

        dataset = TimeSeriesDataSet(
            df_train,
            time_idx="time_idx",
            target="target",
            group_ids=["group"],
            max_encoder_length=window_size,
            max_prediction_length=1,
            static_categoricals=[],
            time_varying_known_reals=[f"feat_{j}" for j in range(X_data.shape[2])] + [
                "meta_tide", "meta_tide_xgb", "meta_tide_mf", "meta_tide_mf_xgb",
                "meta_tsmixer", "meta_tsmixer_xgb",
                "meta_lstmatt", "meta_lstmatt_xgb",
                "meta_nkf", "meta_grem", "meta_grem_avg"
            ],
                        time_varying_unknown_reals=[],
            target_normalizer=NaNLabelEncoder(),
            allow_missing_timesteps=True
        )

        train_dataloader = dataset.to_dataloader(train=True, batch_size=batch_size)
        # Wrap in LightningModule manually
        tft_model = TemporalFusionTransformer.from_dataset(
            dataset,
            learning_rate=lr,
            hidden_size=16,
            attention_head_size=1,
            dropout=0.1,
            loss=CrossEntropy(),
            log_interval=5,
            log_val_interval=1
        )

        # Create lightning module wrapper (this is the actual model Trainer accepts)
        lightning_module = self.TFTLightningModule(tft_model, learning_rate=lr)

        trainer = pl.Trainer(
            max_epochs=epochs,
            enable_model_summary=True,
            gradient_clip_val=0.1,
            logger=False,
            enable_checkpointing=False
        )

        trainer.fit(lightning_module, train_dataloader)

        return tft_model, x_scaler

    def predict_tft(self, this_df, model, x_scaler, window_size, dfs_used_in_training, original_dfs, accepted_range=None):

        ####################TRAIN ADDITIONAL MODELS TO GET THE FEATURES WE NEED#########################
        #1) TiDE Normal
        normal_tide_model, normal_tide_x_scaler, normal_tide_y_scaler, normal_tide_xgb_model = TiDE.train_tide_model(dfs_used_in_training, window_size=window_size, accepted_range=accepted_range)
        normal_tide_prediction, normal_tide_xgb_prediction = TiDE.predict(this_df, normal_tide_model, normal_tide_xgb_model, normal_tide_x_scaler,  normal_tide_y_scaler, window_size=window_size)

        #2) TiDE Multiframe
        example_df = dfs_used_in_training[0]
        start = example_df['timestamp'].iloc[0]
        end = example_df['timestamp'].iloc[-1]
        dfs_for_multitide = []
        for x in original_dfs:
            temp = x[(x['timestamp'] >= start) & (x['timestamp'] <= end)].copy()
            dfs_for_multitide.append(temp)
        normal_tide_model_mf, normal_tide_x_scaler_mf, normal_tide_y_scaler_mf, normal_tide_xgb_model_mf = TiDE.train_tide_model_multiple_timeframes(dfs_for_multitide, window_size=window_size, accepted_range=accepted_range, features_to_use=normalizing_features)
        multiframe_tide_prediction, multiframe_tide_xgb_prediction = TiDE.predict(this_df, normal_tide_model_mf, normal_tide_xgb_model_mf, normal_tide_x_scaler_mf,  normal_tide_y_scaler_mf, window_size=window_size)

        #3) TSMixer
        tsmixer_model, tsmixer_X_scaler, tsmixer_Y_scaler, tsmixer_xgb_model = TSMixer.train_tsmixer_model(dfs_used_in_training, window_size=window_size, accepted_range=accepted_range)
        tsmixer_prediction, tsmixer_xgb_prediction = TSMixer.predict(df=this_df, model=tsmixer_model, xgb_model=tsmixer_xgb_model, XSCALER=tsmixer_X_scaler, YSCALER=tsmixer_Y_scaler, window_size=window_size)

        #4) LSTM ATT
        lstmatt_model, lstmatt_x_scaler, lstmatt_y_scaler, lstmatt_xgb_model = LSTM_ATTENTIONED.train_lstm_model(dfs_used_in_training, window_size=window_size, accepted_range=accepted_range)
        lstmatt_prediction, lstmatt_prediction_xgb = LSTM_ATTENTIONED.predict(df=this_df, model=lstmatt_model, xgb_model=lstmatt_xgb_model, XSCALER=lstmatt_x_scaler, YSCALER=lstmatt_y_scaler, window_size=window_size)

        #5) NKFSSM
        nkf_model, nkf_x_scaler, nkf_y_scaler = NKFSSM.train_nkfssm_model(dfs_used_in_training, window_size=window_size, accepted_range=accepted_range)
        nkf_prediction = NKFSSM.predict(df=this_df, model=nkf_model, x_scaler=nkf_x_scaler, y_scaler=nkf_y_scaler, window_size=window_size)
        ###############################################################################################

        this_df = this_df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp', 'pct_change'],
                               errors='ignore')
        features_np = this_df.values[-window_size:]

        if features_np.shape[0] != window_size:
            raise ValueError(f"Expected {window_size} rows, got {features_np.shape[0]}")

        features_np = x_scaler.transform(features_np)

        # Create encoder part
        encoder_data = pd.DataFrame({
            "group": 0,
            "time_idx": list(range(window_size)),
            "target": 0,  # dummy
            **{f"feat_{j}": features_np[:, j] for j in range(features_np.shape[1])},
        })

        # Add a decoder row (just one step into the future)
        decoder_data = pd.DataFrame({
            "group": [0],
            "time_idx": [window_size],
            "target": [0],
            **{f"feat_{j}": [features_np[-1, j]] for j in range(features_np.shape[1])},  # reuse last value
            "meta_tide": normal_tide_prediction ,  # <-- New
            "meta_tide_xgb": normal_tide_xgb_prediction,
            "meta_tide_mf":multiframe_tide_prediction ,
            "meta_tide_mf_xgb": multiframe_tide_xgb_prediction ,
            "meta_tsmixer": tsmixer_prediction,
            "meta_tsmixer_xgb":tsmixer_xgb_prediction ,
            "meta_lstmatt": lstmatt_prediction,
            "meta_lstmatt_xgb": lstmatt_prediction_xgb,
            "meta_nkf": nkf_prediction
        })

        full_data = pd.concat([encoder_data, decoder_data], ignore_index=True)

        predict_dataset = TimeSeriesDataSet(
            full_data,
            time_idx="time_idx",
            target="target",
            group_ids=["group"],
            max_encoder_length=window_size,
            max_prediction_length=1,
            static_categoricals=[],
            time_varying_known_reals=[f"feat_{j}" for j in range(features_np.shape[1])]+ [
                    "meta_tide", "meta_tide_xgb", "meta_tide_mf", "meta_tide_mf_xgb",
                    "meta_tsmixer", "meta_tsmixer_xgb",
                    "meta_lstmatt", "meta_lstmatt_xgb",
                    "meta_nkf"
                ],
            time_varying_unknown_reals=[],
            target_normalizer=NaNLabelEncoder(),
            allow_missing_timesteps=True
        )

        predict_dataloader = predict_dataset.to_dataloader(train=False, batch_size=1)

        prediction_output = model.predict(predict_dataloader, mode="raw", return_x=True, return_index=True)

        # Access internal parts
        raw_pred = prediction_output.output.prediction
        x = prediction_output.x
        index = prediction_output.index

        # if hasattr(prediction_output, "output"):
        #     raw_pred = prediction_output.output.prediction
        # else:
        #     raw_pred = prediction_output[0]

        probs = raw_pred[0].softmax(dim=-1).squeeze().detach().numpy()
        prediction = np.argmax(probs)

        label_map = {0: 'BUY', 1: 'SELL', 2: 'HOLD'}
        result = {
            'predicted_class': label_map[prediction],
            'confidence': {
                'BUY': float(probs[0]),
                'SELL': float(probs[1]),
                'HOLD': float(probs[2]),
            }
        }

        return result




#TODO: in predicting one must also pass the predictions of the other d models
#TODO: add grem historical context, that requires GREM working first
