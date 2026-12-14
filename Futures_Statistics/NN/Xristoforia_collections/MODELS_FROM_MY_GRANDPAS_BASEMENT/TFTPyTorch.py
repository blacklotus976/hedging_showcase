import numpy as np
import pandas as pd
import pytorch_lightning as pl
import torch
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer, RMSE

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation
from pytorch_forecasting.data import MultiNormalizer, TorchNormalizer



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


def train_core(X_data, Y_data, scaling_method='minmax', Meta_Features=None, use_Shap=False):
    X_data = (X_data)
    n_samples, seq_len, n_features = np.array(X_data).shape
    print(f'n samples : {n_samples}, seq len/ window size: {seq_len}, n_Features : {n_features}')
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = 1# len(example_y) # - window_size
    print(f'output chunk length is : {output_chunk_length}')
    data_for_model_obj = DataPreparation.prepare_data_not_timeseries_for_pytorch_tft(X_data, Y_data, scaling_method=scaling_method, Meta_Features=Meta_Features, avoid_scaling_y=False)
    X_scaled = data_for_model_obj['X_scaled']
    Y_scaled = data_for_model_obj['Y_scaled']
    if Meta_Features is not None:
        MF_scaled = data_for_model_obj['MF_scaled']

    # Build DataFrame for TimeSeriesDataSet
    flattened_data = []
    for i in range(n_samples):
        for t in range(seq_len):
            row = {
                "group": i,
                "time_idx": t,
            }
            # Add features for this timestep
            for j in range(n_features):
                row[f"feat_{j}"] = X_scaled[i, t, j]

            # Target is only defined at the last timestep (predict next step)
            # For regression, target can be vector or scalar; here assuming scalar target for simplicity
            if t == seq_len - 1:
                if Y_scaled.ndim == 1 or Y_scaled.shape[1] == 1:
                    row["target"] = Y_scaled[i] if Y_scaled.ndim == 1 else Y_scaled[i, 0]
                else:
                    # For multivariate target, create multiple columns
                    for k in range(Y_scaled.shape[1]):
                        row[f"target_{k}"] = Y_scaled[i, k]
            else:
                # For other timesteps, target is NaN
                if Y_scaled.ndim == 1 or Y_scaled.shape[1] == 1:
                    row["target"] = np.nan
                else:
                    for k in range(Y_scaled.shape[1]):
                        row[f"target_{k}"] = np.nan

            flattened_data.append(row)

    df_train = pd.DataFrame(flattened_data)

    # Define target columns
    if Y_scaled.ndim == 1 or Y_scaled.shape[1] == 1:
        target_cols = "target"
    else:
        target_cols = [f"target_{k}" for k in range(Y_scaled.shape[1])]

    # Prepare static covariates if meta features exist
    static_categoricals = []
    static_reals = []
    if Meta_Features is not None:
        # Add meta features as static real covariates
        for m in range(MF_scaled.shape[1]):
            col_name = f"meta_feat_{m}"
            static_reals.append(col_name)
        # Add meta features to df_train (one row per group)
        meta_df = pd.DataFrame(MF_scaled, columns=static_reals)
        meta_df["group"] = meta_df.index
        df_train = df_train.merge(meta_df, on="group", how="left")

    # Suppose Y_scaled.shape[1] is the number of target columns
    num_targets = Y_scaled.shape[1]

    target_normalizer = MultiNormalizer(
        [TorchNormalizer(method="identity") for _ in range(num_targets)]
    ) if num_targets > 1 else TorchNormalizer(method="identity")

    print(f"df_train shape: {df_train.shape}")
    print(f"time_idx min/max: {df_train['time_idx'].min()} / {df_train['time_idx'].max()}")
    print(f"Groups and their sizes:\n{df_train.groupby('group').size()}")
    print(df_train[['group', 'time_idx']].groupby('group').agg(['min', 'max', 'nunique']))

    # Create TimeSeriesDataSet
    dataset = TimeSeriesDataSet(
        df_train,
        time_idx="time_idx",
        target=target_cols,
        group_ids=["group"],
        max_encoder_length=seq_len,
        max_prediction_length=1,
        static_categoricals=static_categoricals,
        static_reals=static_reals,
        time_varying_known_reals=[f"feat_{j}" for j in range(n_features)],
        time_varying_unknown_reals=[],
        target_normalizer=target_normalizer,
        allow_missing_timesteps=True,
    )

    train_dataloader = dataset.to_dataloader(train=True, batch_size=32)

    # Initialize TFT model with regression loss (e.g., RMSE)
    tft_model = TemporalFusionTransformer.from_dataset(
        dataset,
        learning_rate=0.0005,
        hidden_size=96,
        attention_head_size=1,
        dropout=0.1,
        loss=RMSE(),
        log_interval=5,
        log_val_interval=1,
    )

    # Wrap in your LightningModule
    lightning_module = TFTLightningModule(tft_model, learning_rate=0.0005)

    trainer = pl.Trainer(
        max_epochs=350,
        enable_model_summary=True,
        gradient_clip_val=0.1,
        logger=False,
        enable_checkpointing=False,
    )

    trainer.fit(lightning_module, train_dataloader)

    # Optionally perform SHAP analysis if you have implemented it
    if use_Shap:
        # ma.perform_shap_analysis()  # Uncomment if implemented
        pass

    obj = {
        'scaling_technique_used': scaling_method,
        'comment': 'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm',
        'X_scalers': data_for_model_obj['X_scalers'],
        'Y_scalers': data_for_model_obj['Y_scalers'],
    }
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = data_for_model_obj['meta_features_scalers']

    return tft_model, obj

def train_tft_hedge(dfs, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation_n=None, wanted_validation_mode=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True):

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
    MF_DATA = dataobj['MF_DATA']
    MF_DATA_NAMES = dataobj['meta_features_ordered']
    len_of_x_sample_is = len(X_DATA[random_sample_example_id][0])
    len_of_mf_sample_is = len(MF_DATA[random_sample_example_id])
    for i in range(len_of_x_sample_is):
        try:
            print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
        except IndexError:
            try:
                print(f'X NAME: [{X_DATA_NAMES[i]}], VALUE: [OUT OF RANGE - MISSING - TRAIN MISMATCH]')
            except IndexError:
                print(f'X NAME: [OUT OF RANGE - MISSING - TRAIN MISMATCH], VALUE: [{X_DATA[random_sample_example_id][0][i]}]')
    for i in range(len_of_mf_sample_is):
        print(f'MF NAME: [{MF_DATA_NAMES[i]}], VALUE: [{MF_DATA[random_sample_example_id][i]}]')


    print(f'example is :\nX: {[random_sample_example_id][0]}\nY: {dataobj['Y_DATA'][random_sample_example_id]}\nMF:  {dataobj['MF_DATA'][random_sample_example_id]}')
    print(f'feature names:  {dataobj['features_names_ordered']}')
    print(f'meta features names: {dataobj['meta_features_ordered']}')

    return train_core(X_DATA, Y_DATA, scaling_method=scaling_method, Meta_Features=MF_DATA, use_Shap=False)


def predict_hedge(
    X_data,  # numpy array: shape (window_size, n_features)
    model,   # trained TFTLightningModule model
    scaler_obj,  # dict with 'X_scalers', 'Y_scalers', optional 'meta_features_scalers'
    used_meta_features=False,
    meta_features_for_this_sample=None,  # numpy array shape (meta_feature_dim,)
    scaling_method='robust',
    debug_statements=False,
    num_targets = 2,
):
    """
    Predict next step output from input features X_data and optional meta features,
    without requiring any Y_data.

    Parameters:
    - X_data: numpy array of shape (window_size, n_features)
    - model: trained TFTLightningModule
    - scaler_obj: dict with scalers used in training
    - used_meta_features: bool, whether meta features are used
    - meta_features_for_this_sample: numpy array of meta features if used
    - scaling_method: string, scaling method used ('robust', 'minmax', etc.)
    - debug_statements: bool, print debug info

    Returns:
    - predicted next step output as numpy array (inverse scaled)
    """

    try:
        x_scaler_list = scaler_obj.get('X_scalers', None)
        y_scaler_list = scaler_obj.get('Y_scalers', None)
        if used_meta_features:
            meta_scalers_list = scaler_obj.get('meta_features_scalers', None)
            if meta_features_for_this_sample is None:
                raise ValueError("Meta features are used but no meta features provided for prediction.")
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)

        # Check input shape
        window_size, n_features = X_data.shape

        # Scale input features
        if scaling_method in ['robust', 'minmax']:
            if x_scaler_list and len(x_scaler_list) > 0:
                features_scaled = x_scaler_list[0].transform(X_data)
            else:
                features_scaled = X_data
        else:
            raise ValueError(f"Unsupported scaling method: {scaling_method}")

        # Build DataFrame for TimeSeriesDataSet input
        flattened_data = []
        for t in range(window_size):
            row = {
                "group": 0,
                "time_idx": t,
            }
            for j in range(n_features):
                row[f"feat_{j}"] = features_scaled[t, j]
            # No target column needed for prediction input, set NaN as placeholder
            row["target"] = np.nan
            flattened_data.append(row)

        df_pred = pd.DataFrame(flattened_data)

        # Add static covariates if meta features used
        static_categoricals = []
        static_reals = []
        if used_meta_features:
            for i in range(meta_features_for_this_sample.shape[0]):
                col_name = f"meta_feat_{i}"
                static_reals.append(col_name)
            if meta_scalers_list and len(meta_scalers_list) > 0:
                Meta_Features_scaled = meta_scalers_list[0].transform(meta_features_for_this_sample.reshape(1, -1))
            else:
                Meta_Features_scaled = meta_features_for_this_sample.reshape(1, -1)
            meta_df = pd.DataFrame(Meta_Features_scaled, columns=static_reals)
            meta_df["group"] = 0
            df_pred = df_pred.merge(meta_df, on="group", how="left")

        if num_targets > 1:
            target_normalizer = MultiNormalizer(
                [TorchNormalizer(method="identity") for _ in range(num_targets)]
            )
        else:
            # For single target, just use TorchNormalizer identity
            target_normalizer = TorchNormalizer(method="identity")


        # Create TimeSeriesDataSet for prediction
        dataset_pred = TimeSeriesDataSet(
            df_pred,
            time_idx="time_idx",
            target="target",
            group_ids=["group"],
            max_encoder_length=window_size,
            max_prediction_length=1,
            static_categoricals=static_categoricals,
            static_reals=static_reals,
            time_varying_known_reals=[f"feat_{j}" for j in range(n_features)],
            time_varying_unknown_reals=[],
            target_normalizer=target_normalizer,
            allow_missing_timesteps=True,
        )

        dataloader_pred = dataset_pred.to_dataloader(train=False, batch_size=1)

        # Predict next step output
        pred = model.predict(dataloader_pred)

        pred_values = pred.values()
        if pred_values.ndim == 1:
            pred_values = pred_values.reshape(1, -1)

        # Inverse scale prediction output
        if scaling_method in ['robust', 'minmax']:
            if y_scaler_list and len(y_scaler_list) > 0 and y_scaler_list[0] is not None:
                pred_unscaled = y_scaler_list[0].inverse_transform(pred_values)
            else:
                if debug_statements:
                    print("No Y scaler found; returning scaled prediction.")
                pred_unscaled = pred_values
        else:
            raise ValueError(f"Unsupported scaling method for inverse transform: {scaling_method}")

        # if debug_statements:
        print(f"Predicted scaled values: {pred_values.flatten()}")
        print(f"Predicted inverse scaled values: {pred_unscaled.flatten()}")

        return pred_unscaled.flatten()

    except Exception as e:
        print(f"Error during prediction: {e}")
        raise e