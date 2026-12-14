

from darts import TimeSeries
from darts.models import TFTModel
import pandas as pd
import numpy as np
import warnings
from tqdm import tqdm

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import ModelAnalysis as ma
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutCallbacks.LossCallbacks import TrainLossLogger
from Futures_Statistics.Wrappers import printc


#TODO: make train core smaller functgions/ scaling techniques,nan counters
def train_core(X_data, Y_data, scaling_method='minmax', Meta_Features=None, use_Shap=False):
    X_data = (X_data)
    n_samples, seq_len, n_features = np.array(X_data).shape
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = 1# len(example_y) # - window_size
    print(f'output chunk length is : {output_chunk_length}')
    data_for_model_obj = DataPreparation.prepare_timeseries_for_darts_models(X_data, Y_data, scaling_method=scaling_method, Meta_Features=Meta_Features, avoid_scaling_y=False)
    past_covariates = data_for_model_obj['past_covariates']
    train_series = data_for_model_obj['train_series']
    train_loss_logger = TrainLossLogger()

    # Initialize and train model
    model = TFTModel(
        input_chunk_length=seq_len,
        output_chunk_length=output_chunk_length,
        n_epochs=200,
        hidden_size=96,
        dropout=0.1,
        random_state=42,
        optimizer_kwargs={"lr": 0.0005},
        batch_size=32,
        pl_trainer_kwargs={"callbacks": [train_loss_logger]},
        add_relative_index=True
    )

    model.fit(series=train_series, past_covariates=past_covariates)

    if use_Shap:
        ma.perform_shap_analysis()
    obj = {}
    obj['scaling_technique_used'] = scaling_method
    obj[
        'comment'] = f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = data_for_model_obj['meta_features_scalers']
    obj['X_scalers'] = data_for_model_obj['X_scalers']
    obj['Y_scalers'] = data_for_model_obj['Y_scalers']
    return model, obj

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

def predict_hedge(df, model, window_size, scaler_obj, used_meta_features, columns_to_drop, scaling_method, target_columns=['hedge_parameter1', 'hedge_parameter2'], debug_statements=False, meta_features_for_this_sample=None):
    if used_meta_features and meta_features_for_this_sample is None:
        raise ValueError("Meta features are used in the model, but no meta features provided for prediction.")
    """
    Predicts the next pct_change value using the trained TSMixer model.

    Parameters:
    - df: DataFrame with at least N rows (where N is the input_chunk_length used in training).
    - model: Trained TSMixerModel.
    - x_scaler: Fitted MinMaxScaler for X features.
    - y_scaler: Fitted MinMaxScaler for y (pct_change).
    - columns_to_drop: List of columns to drop from df before feeding to model (including 'pct_change').
    - debug_statements: Whether to print debug info.
    Note: gotta drop the pct_changes
    Returns:
    - Predicted next pct_change (float), inverse transformed.
    """
    try:

        x_scaler_list = scaler_obj['X_scalers']
        y_scaler_list = scaler_obj['Y_scalers']
        if used_meta_features:
            meta_scalers_list = scaler_obj['meta_features_scalers']
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)


        # Extract the last N rows
        # window_size = model.input_chunk_length
        df = df.iloc[-window_size:].copy()
        # print(f'Length of df: {len(df)}')

        # --- Fix this section ---
        all_y_parameters = []
        for target in target_columns:
            this__y__series = df[target].values.tolist()
            all_y_parameters.append(this__y__series)

        y_ext_sample = []
        for k in range(len(all_y_parameters[0])):  # Iterate over the length of the first target column.
            y_ext_sample.append([all_y_parameters[j][k] for j in range(len(all_y_parameters))])

        y_series = np.array(y_ext_sample)
        # print(f'y_series to compare with train: {y_series}')
        # Drop 'pct_change' and other unused columns from features
        features_df = df.drop(columns=columns_to_drop + target_columns, errors='ignore')
        print(f'final x sample stats: total rows and window size : [{len(features_df)} - {window_size}], names of columns: (total:{len(features_df.columns)}) {features_df.columns}')
        print(f'y_series for prediction:\n{y_series}')
        if features_df.isna().any().any() or features_df.isin([np.inf, -np.inf]).any().any():
            # print(features_df)
            warnings.warn("Input contains NaN or infinite values.")
            for _,row in features_df.iterrows():
                for column in features_df.columns:
                        if np.isnan(row[column]):
                            warnings.warn(f'nan value found in predict fuel df, column: {column}. heres a preview:\n{features_df}')
                            printc(f'nan value found in predict fuel df, column: {column}. heres a preview:\n{features_df}')
                            return None
                        if np.isinf(row[column]):
                            # Find the largest absolute value in the column, ignoring inf and NaN
                            largest_value = features_df[column][~features_df[column].isin([np.inf ,-np.inf, np.nan])].abs().max()
                            if np.isposinf(row[column]):
                                features_df.at[_, column] = 10 * largest_value
                            elif np.isneginf(row[column]):
                                features_df.at[_, column] = -10 * largest_value

        features = features_df.values



        if scaling_method == 'robust':

            features_scaled = x_scaler_list[0].transform(features)
            pct_changes_scaled = y_scaler_list[0].transform(y_series)
            dummy_padded = np.vstack([pct_changes_scaled, [[0, 0]]])
            scaled_sequence = dummy_padded
            if used_meta_features:
                if any(np.isnan(x) for x in meta_features_for_this_sample):
                    print(f'Found nan in meta features: {meta_features_for_this_sample}')
                Meta_Features_scaled = meta_scalers_list[0].fit_transform(meta_features_for_this_sample.reshape(1, -1))
        else:
            raise ValueError(f"Unsupported scaling method: {scaling_method}")


        # Prepare input for the model
        scaled_input = scaled_sequence[:-1]  # Exclude the dummy value
        target_series = TimeSeries.from_values(scaled_input)

        past_covariates = TimeSeries.from_values(features_scaled)

        # Add static covariates if meta features are used
        if used_meta_features:
            static_cov_df = pd.DataFrame(Meta_Features_scaled,
                                         columns=[f"meta_feat_{i}" for i in
                                                  range(Meta_Features_scaled.shape[1])])
            target_series = target_series.with_static_covariates(static_cov_df)

        # Predict the next value
        pred_scaled = model.predict(n=1, series=target_series, past_covariates=past_covariates, verbose=0)

        # Append prediction to input sequence for inverse transform
        pred_vals = pred_scaled.values()
        if pred_vals.ndim == 1:
            pred_vals = pred_vals.reshape(1, -1)  # reshape to (1, n_features)
        full_scaled = np.vstack([scaled_input, pred_vals])

        # Inverse transform the prediction
        if scaling_method == 'minmax_yeo_johnson':
            full_unscaled_mm = y_scaler_list[1].inverse_transform(full_scaled)
            full_unscaled = y_scaler_list[0].inverse_transform(full_unscaled_mm)
        elif scaling_method in ['minmax', 'robust']:
            full_unscaled = y_scaler_list[0].inverse_transform(full_scaled)
        elif scaling_method == 'yeo_johnson':
            full_unscaled = y_scaler_list[0].inverse_transform(full_scaled)
        elif scaling_method == 'raw':
            full_unscaled = full_scaled

        predicted_pct_change = full_unscaled[-1]

        if debug_statements:
            print(f"Predicted scaled: {pred_scaled.values().flatten()[0]}")
            print(f"Predicted (inverse transformed) pct_change: {predicted_pct_change}")

        return predicted_pct_change

    except Exception as e:
        print(f'Incoming features were: {df.columns} from which {columns_to_drop} were dropped')
        raise ValueError(e)


def predict_batch_hedge(
    dfs,  # list of input DataFrames (fuel dfs)
    model,
    window_size,
    scaler_obj,
    used_meta_features,
    columns_to_drop,
    scaling_method,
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
        for idx, df in enumerate(batch_dfs):
            # Prepare meta features for this sample if used
            meta_feat = batch_meta[idx] if used_meta_features else None

            # Call your single predict function (adjusted to accept df and meta_feat)
            pred = predict_hedge(
                df=df,
                model=model,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop,
                scaling_method=scaling_method,
                debug_statements=debug_statements,
                meta_features_for_this_sample=meta_feat,
            )
            batch_preds.append(pred)
        results.extend(batch_preds)
    return results