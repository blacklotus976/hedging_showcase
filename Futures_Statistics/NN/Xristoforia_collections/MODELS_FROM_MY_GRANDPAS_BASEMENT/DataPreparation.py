from __future__ import annotations
import os
from collections import Counter
import numpy as np
import pandas as pd
import gc
import numpy.testing as npt
import smogn
from darts import TimeSeries
# from imblearn.over_sampling import SMOTE
from sklearn.preprocessing import MinMaxScaler, RobustScaler
from sklearn.preprocessing import PowerTransformer
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.ScalersCollection.RobustScaler import \
    CustomRobustScaler

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from tqdm import tqdm
from sklearn.utils import shuffle
import warnings

from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import features_function, DMO
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import ModelAnalysis as ma
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import QuantFeatures
from sklearn.decomposition import PCA
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import SmOOOter

#TODO CHECK THE META FEATURES LOGS/PCTS


import numpy as np
import pandas as pd
from scipy.stats import skew, kurtosis, entropy


def make_meta_features(df: pd.DataFrame,
                       ref_market: pd.DataFrame | None = None,
                       ref_btc: pd.Series | None = None) -> np.ndarray:
    """
    Extract regime/meta features from a 1-sample DataFrame window (pre-normalization).
    Optionally include reference market or BTC data for cross-coin correlation features.

    Parameters
    ----------
    df : pd.DataFrame
        One sample window (~384 rows) for a single coin.
    ref_market : pd.DataFrame, optional
        DataFrame of same time range containing other coins' closes or returns (for correlations).
    ref_btc : pd.Series, optional
        Series of BTC closes or returns for correlation.

    Returns
    -------
    np.ndarray
        1D array of numeric meta features.
    """
    out = {}

    # --- basic derived series ---
    close = df["close"].astype(float)
    volume = df["volume"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)

    log_ret = np.log(close / close.shift(1)).dropna()
    abs_ret = log_ret.abs()
    hl_range = (high - low) / (close + 1e-9)

    # --- volatility & scale ---
    out["sigma_20"] = log_ret.rolling(20).std().iloc[-1]
    out["sigma_50"] = log_ret.rolling(50).std().iloc[-1]
    out["sigma_200"] = log_ret.rolling(200).std().iloc[-1]
    out["sigma_ratio"] = out["sigma_50"] / (out["sigma_200"] + 1e-9)
    out["volatility_clustering"] = abs_ret.autocorr(lag=1)

    # --- autocorrelations (returns) ---
    out["acf_1"] = log_ret.autocorr(lag=1)
    out["acf_5"] = log_ret.autocorr(lag=5)
    out["acf_10"] = log_ret.autocorr(lag=10)

    # --- higher moments ---
    out["skew"] = skew(log_ret)
    out["kurtosis"] = kurtosis(log_ret)
    out["entropy_ret"] = entropy(np.histogram(log_ret, bins=30, density=True)[0] + 1e-9)

    # --- trend strength (linear fit R² + slope) ---
    y = close.values
    t = np.arange(len(y))
    if np.std(y) > 0:
        m, c = np.polyfit(t, y, 1)
        y_hat = m * t + c
        r2 = 1 - np.sum((y - y_hat) ** 2) / (np.sum((y - y.mean()) ** 2) + 1e-9)
        out["trend_r2"] = r2
        out["trend_slope"] = m / (np.std(y) + 1e-9)
    else:
        out["trend_r2"] = 0.0
        out["trend_slope"] = 0.0

    # --- tail quantiles ---
    out["q01"] = np.quantile(log_ret, 0.01)
    out["q05"] = np.quantile(log_ret, 0.05)
    out["q95"] = np.quantile(log_ret, 0.95)
    out["q99"] = np.quantile(log_ret, 0.99)

    # --- price position ---
    out["price_norm_minmax"] = (close.iloc[-1] - close.min()) / (close.max() - close.min() + 1e-9)
    out["price_above_ma20"] = close.iloc[-1] / (close.rolling(20).mean().iloc[-1] + 1e-9)
    out["price_above_ma50"] = close.iloc[-1] / (close.rolling(50).mean().iloc[-1] + 1e-9)

    # --- volume dynamics ---
    vol_ma = volume.rolling(20).mean().iloc[-1]
    vol_std = volume.rolling(20).std().iloc[-1]
    out["vol_mean"] = vol_ma
    out["vol_std"] = vol_std
    out["vol_zscore"] = (volume.iloc[-1] - vol_ma) / (vol_std + 1e-9)

    # --- range & volatility ratio ---
    out["mean_range"] = hl_range.mean()
    out["range_vol_ratio"] = out["mean_range"] / (out["sigma_50"] + 1e-9)

    # --- regime change speed ---
    sigmas = log_ret.rolling(20).std().dropna()
    if len(sigmas) > 10:
        out["sigma_change"] = (sigmas.iloc[-1] - sigmas.iloc[-10]) / (sigmas.iloc[-10] + 1e-9)
    else:
        out["sigma_change"] = 0.0

    # --- feature variance / PCA energy proxy ---
    out["feature_std_mean"] = df.std(numeric_only=True).mean()
    out["feature_std_std"] = df.std(numeric_only=True).std()

    # --- cross-coin / market features ---
    if ref_market is not None and "close" in ref_market.columns:
        this_ref_market = ref_market[(ref_market['timestamp']>=df['timestamp'].iloc[0]  &ref_market['timestamp']<=df['timestamp'].iloc[-1]) ]
        market_ret = np.log(this_ref_market["close"] / this_ref_market["close"].shift(1)).dropna()
        out["corr_market"] = log_ret.corr(market_ret)
    else:
        out["corr_market"] = 0.0

    if ref_btc is not None:
        this_ref_btc = ref_btc[(ref_btc['timestamp']>=df['timestamp'].iloc[0]  &ref_btc['timestamp']<=df['timestamp'].iloc[-1]) ]
        btc_ret = np.log(this_ref_btc / this_ref_btc.shift(1)).dropna()
        out["corr_btc"] = log_ret.corr(btc_ret)
    else:
        out["corr_btc"] = 0.0

    # --- overall entropy of feature matrix (variability measure) ---
    feat_std = df.std(numeric_only=True)
    p = feat_std / (feat_std.sum() + 1e-9)
    out["feature_entropy"] = -np.sum(p * np.log(p + 1e-9))

    # --- normalise NaNs ---
    for k, v in out.items():
        if not np.isfinite(v):
            out[k] = 0.0

    return list(out.values())

def print_conditional(debug_statements, message, colour):
    if debug_statements:
        printc(text=f'DataPreparation Logs:\n\t{message}', color=colour)


def normalize(X, method, base):
    if isinstance(X, pd.DataFrame) or isinstance(X, pd.Series) or isinstance(X, float) or isinstance(X, int):
        if method == 'log':
            return np.log(X / base)
        elif method == 'pct':
            return (X - base) / base * 100
        else:
            return X
    elif isinstance(X, list):
        if method == 'log':
            return [np.log(x / base) for x in X]
        elif method == 'pct':
            return [(x - base) / base * 100 for x in X]
        else:
            return X


#TODO: FIX XVAL DATA COLELCTION



def is_valid_sample(df, y, mf, use_meta_features):
    # Check NaN/Inf in DataFrame
    arr = df.values
    if np.isnan(arr).any() or np.isinf(arr).any():
        return False
    # Check meta features
    if use_meta_features:
        if mf is None or any(v is None for v in mf) or np.isnan(mf).any() or np.isinf(mf).any():
            return False
    # Check y targets
    if y is None or any(v is None for v in y) or np.isnan(y).any() or np.isinf(y).any():
        return False
    return True

def process_samples(
    X_samples, y_samples, MF_samples,
    target_columns,
    use_meta_features=False,
    request_copy_with_extended_targets=False,
    show_data_analysis=False,
    debug_statements=False
):
    print(f'target columns are :{target_columns}')
    samples_with_nan_values = 0
    X_data, Y_data, Y_data_extended = [], [], []
    MF_final, X_data_for_zer_variance = [], []
    features_accuracy_list = []
    is_first1 = True

    # Step 1: Precompute validity mask for all samples
    valid_mask = []
    for i in tqdm(range(len(X_samples)), desc='Checking sample validity'):
        valid = is_valid_sample(X_samples[i], y_samples[i], MF_samples[i] if use_meta_features else None, use_meta_features)
        if not valid:
            samples_with_nan_values += 1
        valid_mask.append(valid)

    # Step 2: Process only valid samples
    for i in tqdm([i for i, v in enumerate(valid_mask) if v], desc='Processing valid samples'):
        df = X_samples[i]
        y = y_samples[i]
        mf = MF_samples[i] if use_meta_features else None

        # Extract X_sample dropping target columns efficiently
        try:
            X_sample = df.drop(columns=target_columns).values.tolist()
        except Exception as e:
            if debug_statements:
                print(f'DF columns are : {df.columns}')
                print(e)
            X_sample = df.values.tolist()
        X_data.append(X_sample)
        Y_data.append(y)

        # Extended targets
        if request_copy_with_extended_targets:
            # Extract target column values as a flat list of length 350
            target_values = df[target_columns[0]].values.tolist()  # length 350
            # Append the y list (length 60) to get total length 410
            y_ext_sample = target_values + y  # concatenate lists
            Y_data_extended.append(y_ext_sample)

        # Data for zero variance check
        try:
            X_data_for_zer_variance.append(df.drop(columns=target_columns))
        except Exception:
            X_data_for_zer_variance.append(df)

        # Meta features
        if use_meta_features:
            MF_final.append(mf)

        # Features accuracy DataFrame preparation
        if show_data_analysis:
            this_obj = {col: df[col].values.tolist() for col in df.columns if col not in ['timeframe', 'coin']}
            this_obj['actual'] = y
            features_accuracy_list.append(this_obj)

    # Build features_accuracy_df once after loop
    features_accuracy_df = pd.DataFrame(features_accuracy_list) if show_data_analysis else None

    return {
        'X_data': X_data,
        'Y_data': Y_data,
        'Y_data_extended': Y_data_extended if request_copy_with_extended_targets else None,
        'MF_final': MF_final if use_meta_features else None,
        'X_data_for_zer_variance': X_data_for_zer_variance,
        'features_accuracy_df': features_accuracy_df,
        'samples_with_nan_values': samples_with_nan_values
    }



def fast_extend_y(y_ext_sample, y_samples_chunk):
    y_ext_sample = np.array(y_ext_sample)
    y_samples_chunk = np.array(y_samples_chunk)
    # Squeeze singleton dimensions if possible
    if y_ext_sample.ndim == 2 and y_ext_sample.shape[1] == 1:
        y_ext_sample = y_ext_sample.squeeze(1)
    if y_samples_chunk.ndim == 2 and y_samples_chunk.shape[1] == 1:
        y_samples_chunk = y_samples_chunk.squeeze(1)
    # Concatenate
    y_ext_sample = np.concatenate([y_ext_sample, y_samples_chunk], axis=0)
    return y_ext_sample.tolist()

import inspect

def print_params_and_values():
    frame = inspect.currentframe().f_back  # caller's frame
    args, _, _, values = inspect.getargvalues(frame)
    print("Function parameters and their current values:")
    for arg in args:
        print(f"  {arg} = {values[arg]!r}")

def prepare_data_hedge(dfs, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', normalize_per_sample=True, use_meta_features=True, show_data_analysis=False, debug_statements=True, target_columns=['hedge_parameter1, hedge_parameter2'], output_chunk=1, request_features_names_in_order=True, request_extended_targets=False):
    '''
    Stricter approach, current implementation supports no normalization on target columns
    '''

    # normalizing lists check
    if not set(normalizing_features) == set(log_normalizing_features + pct_normalizing_features):
        missing_features = set(normalizing_features) - set(log_normalizing_features + pct_normalizing_features)
        if missing_features:
            raise ValueError(
                f'Normalizing features must be a combination of log and pct normalizing features. Missing features: {missing_features}')
    # check that dfs have values
    if not all([not df.empty for df in dfs]):
        raise ValueError('One or more DataFrames are empty. Please provide valid data.')
    # ====================================================================================
    get_once_features_names = request_features_names_in_order
    if show_data_analysis:
        meta_features_accuracy_df = pd.DataFrame()
        features_accuracy_df = pd.DataFrame()
    is_first = True
    is_first1 = True
    is_first_print = True
    if step == 'custom':
        step = max(5, window_size // 10)

    X_samples = []
    if request_extended_targets:
        Y_data_extended = []
    y_samples = []
    if use_meta_features:
        MF_samples = []

    # =====STATS FOR FINAL SAMPLES========
    accepted = 0
    denied = 0
    nan_denied = 0
    all_accepted = 0
    min_len = min([len(df) for df in dfs])
    total_potential_samples = 0
    example_df = dfs[0]
    print_conditional(debug_statements, f'gonna start preparing data for columns: {(example_df.columns)}', 'blue')
    pbar = tqdm(
        total=len(dfs) * len(range(window_size + 1, min_len - window_size - output_chunk, int(window_size / step))),
        desc='Iterating through possible samples')




    for df_id, df in enumerate(dfs):


        if not normalize_per_sample:
            # normalize whole df and pick windows
            whole_df_unnormalized = df.copy()

            for column in df.columns:
                if column in normalizing_features and column not in target_columns:
                    if column in log_normalizing_features:
                        df[column] = np.log(df[column] / df[column]).shift(1)
                    elif column in pct_normalizing_features:
                        df[column] = df[column].pct_change() * 100
                    else:
                        raise ValueError(
                            f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')
            print(f'normalized not per sample')

            # print(f'A preview of the normalized at once df [id: {df_id}]:\n{df.head(20)}\n{df.tail(20)}')

        for i in range(window_size + 1, min_len - window_size - output_chunk, int(window_size / step)):
            pbar.update(1)
            total_potential_samples += 1
            window_df = df.iloc[i - window_size - 1:i]
            first_row = window_df.iloc[0]

            if use_meta_features:
                this_meta_features = features_function.get_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                                                                               first_price=first_row['close'])
                this_samples_quant_features = QuantFeatures.generate_quant_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                                                                                               mode='futures',
                                                                                               return_list=True)
                all_meta_features = this_meta_features + this_samples_quant_features

            if normalize_per_sample:
                for column in window_df.columns:
                    # print(f'For column: {column}')
                    if column in normalizing_features and column not in target_columns:
                        if column in log_normalizing_features:
                            # print(f'\tNormalizing column: {column} with log techniques')
                            window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')
                        elif column in pct_normalizing_features:
                            # print(f'\tNormalizing column: {column} with pct techniques')
                            window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')
                        else:
                            raise ValueError(
                                f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')

            window_df = window_df.drop(window_df.index[0])
            x_sample_df = window_df.drop(columns=columns_to_drop)
            nan_mask = x_sample_df.isna()
            inf_mask = x_sample_df.isin([np.inf, -np.inf])
            ACCEPT = True

            if nan_mask.any().any():
                nan_denied += nan_mask.sum().sum()
                ACCEPT = False
                if debug_statements:
                    nan_columns = nan_mask.any(axis=0)[nan_mask.any(axis=0)].index.tolist()
                    if debug_statements:
                        for col in nan_columns:
                            print_conditional(debug_statements, f'\tTraining logs, found NaN in column: {col}', 'red')

            if inf_mask.any().any():
                inf_cols = inf_mask.any(axis=0)[inf_mask.any(axis=0)].index.tolist()
                for col in inf_cols:
                    col_vals = x_sample_df[col]
                    finite_vals = col_vals[~col_vals.isin([np.inf, -np.inf, np.nan])]
                    max_abs_val = finite_vals.abs().max() if not finite_vals.empty else 1.0
                    x_sample_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    x_sample_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val
                    window_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    window_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val

            if ACCEPT:
                y_target = []
                for yv in target_columns:
                    y_target.append(df[yv].iloc[i:i+output_chunk].values.tolist())

                if is_first_print:
                    print_conditional(debug_statements, f'X_sample:\n{x_sample_df}\nY_sample:\n{y_target}', 'pink')
                    is_first_print = False


                if get_once_features_names:
                    get_once_features_names = False
                    temp = window_df.copy()
                    temp.drop(columns=columns_to_drop, inplace=True)
                    features_names = [x for x in temp.columns]
                    for x in target_columns:
                        features_names.remove(x)
                    del temp
                    meta_features_names = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                    usefull_indices_quant_for_shap = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                        starts_from=len(meta_features_names))
                    meta_features_names.update(usefull_indices_quant_for_shap)

                if show_data_analysis:
                    if use_meta_features:
                        this_meta_features_accuracy_object = {}
                        usefull_indices = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                        usefull_indices_quant = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                            starts_from=len(this_meta_features))
                        usefull_indices.update(usefull_indices_quant)
                        if np.isnan(all_meta_features).any() or None in all_meta_features:
                            # nan_indices = [i for i, x in enumerate(all_meta_features) if np.isnan(x) or x is None]
                            # for j in nan_indices:
                            #     print_conditional(debug_statements, f'Meta feature {usefull_indices[j]} has NaN or None value, skipping sample...', 'red')
                            continue

                        for x in usefull_indices.keys():
                            this_meta_features_accuracy_object[f'{usefull_indices[x]}_prediction'] = all_meta_features[
                                x]

                        this_meta_features_accuracy_object['actual'] = y_target

                        if is_first:
                            meta_features_accuracy_df = pd.DataFrame([this_meta_features_accuracy_object])
                            is_first = False
                        else:
                            meta_features_accuracy_df = uiui.append(meta_features_accuracy_df,
                                                                    this_meta_features_accuracy_object)


                X_samples.append(x_sample_df)  # .values)
                y_samples.append(y_target)
                if use_meta_features:
                    MF_samples.append(all_meta_features)

                all_accepted += 1
            else:
                denied += 1

    pbar.close()
    yexample = y_samples[0]
    print(y_samples)
    exit()
    print(f'Example y is (before transformation) : {yexample}')
    if len(target_columns) > 1:
        print(f'many targets spotted, correcting samples')
        lists_saved_in_a_sample = len(target_columns)
        num_timesteps = len(yexample[0])
        print(f'there are {lists_saved_in_a_sample} sublists (targets) saved where each has :{num_timesteps} values')
        pbar = tqdm(total=len(y_samples), desc='Correcting y samples')
        y_samples_np = np.array(y_samples)
        y_samples_np = np.transpose(y_samples_np, (0, 2, 1))
        real_y_samples = y_samples_np.tolist()
        pbar.update(len(y_samples))
        pbar.close()
        y_samples = real_y_samples
    elif len(target_columns) == 1:
        print(f'using 1 target, {type(y_samples[0])}, {y_samples[0]}')
        y_samples_np = np.array(y_samples)
        if y_samples_np.ndim >= 2 and y_samples_np.shape[1] == 1:
            y_samples_np = np.squeeze(y_samples_np, axis=1)
            print(f'Squeezed y_samples shape: {y_samples_np.shape}')
            y_samples = y_samples_np.tolist()
        else:
            pass

    print(f'Example y is (after transformation) : {y_samples[0]}')
    print_conditional(debug_statements, 
        f'General INFO: window size (samples len) : {window_size}\n\tAccepted: {accepted}, Denied: {denied}, Acceptance success : {accepted / (total_potential_samples) * 100}',
        'blue')
    print_conditional(debug_statements, 
        f'General INFO: Denied due to NaN or Inf values: {nan_denied}, total nan acceptance: {(total_potential_samples - nan_denied) / (total_potential_samples) * 100}%',
        'blue')

    print_conditional(debug_statements, f'Total x samples : {len(X_samples)}, y: {len(y_samples)}, mf: {len(MF_samples) if use_meta_features else 'not used'}', 'blue')

    X_data, Y_data = [], []
    X_data_for_zer_variance = []
    if use_meta_features:
        MF_final = []

    column_category_map = {}
    for col in X_samples[0].columns:
        if col in log_normalizing_features:
            column_category_map[col] = 'log_normalizing_features'
        elif col in pct_normalizing_features:
            column_category_map[col] = 'pct_normalizing_features'
        elif col in normalizing_features:
            column_category_map[col] = 'normalizing_features'
        else:
            column_category_map[col] = 'non_normalzing_features'

    samples_with_nan_values = 0
    samples_with_inf_values = 0

    pbar = tqdm(desc='Rechecking for NaN and Inf values', total=len(X_samples))
    for i, df in enumerate(X_samples):
        if i % 100 == 0:
            gc.collect()
        pbar.update(1)
        # Check NaNs in df
        if df.isna().any().any():
            if debug_statements:
                nan_columns = df.columns[df.isna().any()].tolist()
                where_nan_columns_belong = [column_category_map[col] for col in nan_columns]
                print_conditional(debug_statements,
                                  f'Train df contains nan values in columns: {nan_columns} -> {where_nan_columns_belong}',
                                  'red')
            samples_with_nan_values += 1
            continue
        if use_meta_features:
            mf = MF_samples[i]
            if np.any(np.isnan(mf)) or np.any(np.isinf(mf)) or None in mf:
                print_conditional(debug_statements, f'Meta features for sample {i} have NaN/Inf, skipping...:{mf}',
                                  'red')
                samples_with_nan_values += 1
                continue

        # Check NaNs/Inf in y_samples
        try:
            y_sample_arr = np.array(y_samples[i])
            if np.any(np.isnan(y_sample_arr)) or np.any(np.isinf(y_sample_arr)) or None in y_samples[i]:
                print_conditional(debug_statements, f'Y targets for sample {i} have NaN/Inf, skipping...:{y_samples[i]}', 'red')
                samples_with_nan_values += 1
                continue
        except Exception as e:
            raise RuntimeError(f'Unexpected data format in y_samples[{i}]: {y_samples[i]}') from e

        # Extract features as NumPy array
        try:
            X_sample = df.drop(columns=target_columns).values
        except Exception:
            X_sample = df.values

        Y_data.append(y_samples[i])

        if request_extended_targets:
            collected_target_columns = [df[target].values for target in target_columns]
            y_ext_sample = np.column_stack(collected_target_columns)
            y_ext_sample = fast_extend_y(y_ext_sample, y_samples[i])
            # try:
            #     Y_data_extended.append(y_ext_sample.tolist())
            # except Exception:
            Y_data_extended.append(y_ext_sample)


        X_data.append(X_sample)
        try:
            X_data_for_zer_variance.append(df.drop(columns=[target_columns]))
        except Exception:
            X_data_for_zer_variance.append(df)
        if use_meta_features:
            MF_final.append(MF_samples[i])
        if show_data_analysis:
            this_obj = {}
            for column in df.columns:
                if column != 'timeframe' and column != 'coin':
                    this_obj[column] = df[column].values.tolist()
            this_obj['actual'] = y_samples[i]
            if is_first1:
                features_accuracy_df = pd.DataFrame([this_obj])
                is_first1 = False
            else:
                features_accuracy_df = uiui.append(features_accuracy_df, this_obj)

    if show_data_analysis:
        ma.evaluate_features_with_mi_dcor_model(features_accuracy_df)
        ma.calculate_and_print_correlations_extended(features_accuracy_df)
        stacked_df = pd.concat(X_data_for_zer_variance, axis=0, ignore_index=True)
        feature_variances = stacked_df.var(axis=0)
        # Find columns with zero variance
        zero_variance_columns = feature_variances[feature_variances == 0].index.tolist()
        print_conditional(debug_statements, f"Columns with zero variance across all samples and time steps: {zero_variance_columns}",
                          'blue')
        if use_meta_features:
            alignment_scores_df, correlations_df = ma.calculate_alignment_and_correlation(meta_features_accuracy_df)
            # Print results
            print_conditional(debug_statements, "Alignment Scores:", 'green')
            print_conditional(debug_statements, alignment_scores_df, 'green')

            print_conditional(debug_statements, "Correlations:", 'green')
            print_conditional(debug_statements, correlations_df, 'green')
    print_conditional(debug_statements, f'General Info: \n\tReturning {len(X_data)} samples out of which none are nan','blue')

    if wanted_validation is not None and wanted_validation > 0:
        X_val_collected = []
        y_val_collected = []
        if use_meta_features:
            MF_Val_collected = []
        val_start_index = int(len(X_data) * wanted_validation)
        print_conditional(debug_statements, f'Validation period is set for last {wanted_validation*100}% of samples, starting from index: {val_start_index}', 'yellow')
        for i in range(val_start_index, len(X_data)):
            X_val_collected.append(X_data[i])
            if request_extended_targets:
                y_val_collected.append(Y_data_extended[i])
            else:
                y_val_collected.append(Y_data[i])
            if use_meta_features:
                MF_Val_collected.append(MF_final[i])

        X_data = X_data[:val_start_index]
        Y_data = Y_data[:val_start_index]
        if request_extended_targets:
            Y_data_extended = Y_data_extended[:val_start_index]
        if use_meta_features:
            MF_final = MF_final[:val_start_index]


    return_obj = {}
    return_obj['X_DATA'] = X_data
    return_obj['Y_DATA'] = Y_data if not request_extended_targets else Y_data_extended
    if use_meta_features:
        return_obj['MF_DATA'] = MF_final
    if request_features_names_in_order:
        return_obj['features_names_ordered'] = features_names
        if use_meta_features:
            return_obj['meta_features_ordered'] = meta_features_names




    print(f'PARAMS:')
    print_params_and_values()
    print(f'Example X sample = :\n{X_data[-1]}')
    print(f'Example MF data = :\n{MF_final[-1]}')
    print(f'Example Y data = :\n{Y_data[-1]}')
    return return_obj

from Futures_Statistics.Clients.get_Extra_economic_values import MacroDataLoader
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.Markov.Markov import create_and_get_markov_features
def prepare_data(dfs, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', normalize_per_sample=True, use_meta_features=True, show_data_analysis=False, debug_statements=True, target_columns=['hedge_parameter1, hedge_parameter2'], output_chunk=1, request_features_names_in_order=True, request_copy_with_extended_targets=False, drop_zeroes=0.5, tiemframes=[1,2,3], return_copy_with_unique_targets_in_any_case=False,grouping_columns=['timeframe','coin'], custom_y_targets=False, custom_y_targets_func=None,special_forward_values_for_custom_targets=None, special_meta_features_function=None,
                custom_pre_normalize_mf_function=None):
    if custom_y_targets:
        if len(target_columns) >0:
            raise  ValueError(f'In this version, user can select either custom targets through custom function prameter or normal targets...')
        if custom_y_targets_func is None:
            raise ValueError(f'In this version, user must specify custom_y_targets_func when using custom targets...')
        if request_copy_with_extended_targets:
            raise ValueError(f'In this version, user can\'t request sequential targets when using custom targets. The X/MF->Y mapping happens with y as whatever the custom_y_targets_func returns')
    # if use_meta_features:
    #     mdl = MacroDataLoader('E:/special/ExtraEconomicData')
    # normalizing lists check
    if not set(normalizing_features) == set(log_normalizing_features + pct_normalizing_features):
        missing_features = set(normalizing_features) - set(log_normalizing_features + pct_normalizing_features)
        if missing_features:
            raise ValueError(
                f'Normalizing features must be a combination of log and pct normalizing features. Missing features: {missing_features}')
    # check that dfs have values
    if not all([not df.empty for df in dfs]):
        raise ValueError('One or more DataFrames are empty. Please provide valid data.')
    # ====================================================================================
    get_once_features_names = request_features_names_in_order
    if show_data_analysis:
        meta_features_accuracy_df = pd.DataFrame()
        features_accuracy_df = pd.DataFrame()
    is_first = True
    is_first1 = True
    is_first_print = True
    if step == 'custom':
        step = max(5, window_size // 10)
    print(f'DataPreparation:\n\tprepare_data:\n\tStep is {step}, that means we will be moving forward {window_size / step} out of {window_size} time steps each time')
    X_samples = []
    if request_copy_with_extended_targets:
        Y_data_extended = []
    y_samples = []
    if use_meta_features:
        MF_samples = []

    # =====STATS FOR FINAL SAMPLES========
    accepted = 0
    denied = 0
    nan_denied = 0
    all_accepted = 0
    min_len = min([len(df) for df in dfs])
    last_markov = None
    total_potential_samples = 0
    example_df = dfs[0]
    # Suppose grouping_columns = ['timeframe', 'coin', ...]
    set_col_indices_for_groupping=False

    print_conditional(debug_statements, f'gonna start preparing data for columns: {(example_df.columns)}', 'blue')
    pbar = tqdm(
        total=len(dfs) * len(range(window_size + 1, min_len - window_size - output_chunk, int(window_size / step))),
        desc='Iterating through possible samples')




    for df_id, df in enumerate(dfs):
        whole_df_unnormalized = df.copy()
        if not normalize_per_sample:
            print(f'golpsrjgiopsrjoigpjsriotophjdiopthikotjhipodtjhipodetjhiopetdjmhopirtmhiopkrtmjhpiortjihpdtjiophdmjtiophjeriophjetiophjiopthjiopethjopiethjkioperthjptoi[seiiiiiiiieieieieieieieieieieieieiei')
            # normalize whole df and pick windows

            all_close_prices = df['close']
            for column in df.columns:
                if column in normalizing_features:# and column not in target_columns:
                    if column in log_normalizing_features:
                        # Calculate log returns: log(current_price / previous_price)
                        df[column] = np.log(df[column] / df[column].shift(1))
                    elif column in pct_normalizing_features:
                        # Calculate percentage change
                        df[column] = df[column].pct_change() * 100
                    else:
                        raise ValueError(
                            f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')

            # print(f'A preview of the normalized at once df [id: {df_id}]:\n{df.head(20)}\n{df.tail(20)}')

        for i in range(window_size + 1, min_len - window_size - output_chunk, int(window_size / step)):
            ACCEPT = True
            pbar.update(1)
            total_potential_samples += 1
            window_df = df.iloc[i - window_size - 1:i]
            if custom_y_targets_func:
                window_df_copy_for_futures_func = window_df.copy()
            this_range_start = df['timestamp'].iloc[0]
            this_range_end = df['timestamp'].iloc[-1]
            first_row = window_df.iloc[0]
            last_row = window_df.iloc[-1]

            # print(f'window df of target before normalizing:\n{window_df[target_columns]}')

            if use_meta_features:
                if special_meta_features_function is not None:
                    all_meta_features = special_meta_features_function(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                                                                                   first_row=first_row)
                    if all_meta_features is None:
                        ACCEPT = False
                    # this_meta_features = features_function.get_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                    #                                                                first_price=first_row['close'])
                    # this_samples_quant_features = QuantFeatures.generate_quant_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                    #                                                                                mode='futures',
                    #                                                                                return_list=True)
                    # all_meta_features = this_meta_features + this_samples_quant_features
                    # # all_meta_features += mdl.get_macro_features_flattened([this_range_start,this_range_end])
                    # all_meta_features += make_meta_features(df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i])
                if len(target_columns)>0:
                    if last_markov is None:
                        all_meta_features+=[0,0,0]
                        last_markov = window_df.iloc[1:].copy()
                    else:
                        markov_metrics = create_and_get_markov_features(last_markov,window_df.iloc[1:].copy(), target_columns)
                        last_markov = window_df.iloc[1:].copy()
                        all_meta_features +=markov_metrics


            if normalize_per_sample:
                for column in window_df.columns:
                    # print(f'For column: {column}')
                    if column in normalizing_features:# and column not in target_columns:
                        if column in log_normalizing_features:
                            # print(f'\tNormalizing column: {column} with log techniques')
                            if column not in target_columns:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')
                            else:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')

                        elif column in pct_normalizing_features:
                            # print(f'\tNormalizing column: {column} with pct techniques')
                            if column not in target_columns:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')
                            else:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')

                        else:
                            raise ValueError(
                                f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')

            # print(f'window df of target before normalizing:\n{window_df[target_columns]}')

            window_df = window_df.drop(window_df.index[0])
            x_sample_df = window_df.drop(columns=columns_to_drop)
            nan_mask = x_sample_df.isna()
            inf_mask = x_sample_df.isin([np.inf, -np.inf])


            if nan_mask.any().any():
                nan_denied += nan_mask.sum().sum()
                ACCEPT = False
                if debug_statements:
                    nan_columns = nan_mask.any(axis=0)[nan_mask.any(axis=0)].index.tolist()
                    if debug_statements:
                        for col in nan_columns:
                            print_conditional(debug_statements, f'\tTraining logs, found NaN in column: {col}', 'red')

            if inf_mask.any().any():
                inf_cols = inf_mask.any(axis=0)[inf_mask.any(axis=0)].index.tolist()
                for col in inf_cols:
                    col_vals = x_sample_df[col]
                    finite_vals = col_vals[~col_vals.isin([np.inf, -np.inf, np.nan])]
                    max_abs_val = finite_vals.abs().max() if not finite_vals.empty else 1.0
                    x_sample_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    x_sample_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val
                    window_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    window_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val

            if ACCEPT:
                if custom_y_targets:
                    try:
                        if special_forward_values_for_custom_targets is None:
                            y_target = custom_y_targets_func(future_df=df.iloc[i:i + output_chunk], past_df=window_df_copy_for_futures_func)
                        else:
                            temp_df_for_targets = df.iloc[i:]
                            future_point = uiui.add_time(temp_df_for_targets['timestamp'].iloc[0], n=special_forward_values_for_custom_targets['n_ahead'], mode=special_forward_values_for_custom_targets['m_ahead'])
                            temp_df_for_targets = temp_df_for_targets[temp_df_for_targets['timestamp']<=future_point]
                            y_target = custom_y_targets_func(future_df=temp_df_for_targets,
                                                             )
                    except Exception as e:
                        raise ValueError(f'DataPreparation, with y coming from custom function {custom_y_targets_func}:\n\tSpotted Error: {e}\n\tPls review, fix your function and try again...')
                else:
                    y_target = []

                    for yv in target_columns:
                        this_target_column = df[yv].iloc[i:i + output_chunk].values.tolist()
                        if normalize_per_sample:
                            if yv in log_normalizing_features:
                                # print(f'{yv} in log norm:')
                                this_target_column = normalize(X=this_target_column, method='log', base=last_row[yv])
                            elif yv in pct_normalizing_features:
                                # print(f'{yv} in pc norm')
                                this_target_column = normalize(X=this_target_column, method='pct', base=last_row[yv])
                            else:
                                # print(f'{yv} in no norm')
                                pass
                            # print(f'normalized y ({yv}) sample is : {this_target_column}')
                        y_target.append(this_target_column)


                if is_first_print:
                    print_conditional(debug_statements, f'X_sample:\n{x_sample_df}\nY_sample:\n{y_target}\nMF_sample:\n{all_meta_features if use_meta_features else None}', 'pink')
                    is_first_print = False


                if get_once_features_names:
                    get_once_features_names = False
                    temp = window_df.copy()
                    temp.drop(columns=columns_to_drop, inplace=True)
                    features_names = [x for x in temp.columns]
                    for x in target_columns:
                        features_names.remove(x)
                    del temp
                    meta_features_names = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                    usefull_indices_quant_for_shap = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                        starts_from=len(meta_features_names))
                    meta_features_names.update(usefull_indices_quant_for_shap)

                if show_data_analysis:
                    if use_meta_features:
                        this_meta_features_accuracy_object = {}
                        usefull_indices = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                        usefull_indices_quant = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                            starts_from=len(all_meta_features))
                        usefull_indices.update(usefull_indices_quant)
                        if np.isnan(all_meta_features).any() or None in all_meta_features:
                            # nan_indices = [i for i, x in enumerate(all_meta_features) if np.isnan(x) or x is None]
                            # for j in nan_indices:
                            #     print_conditional(debug_statements, f'Meta feature {usefull_indices[j]} has NaN or None value, skipping sample...', 'red')
                            continue

                        for x in usefull_indices.keys():
                            this_meta_features_accuracy_object[f'{usefull_indices[x]}_prediction'] = all_meta_features[
                                x]

                        this_meta_features_accuracy_object['actual'] = y_target

                        if is_first:
                            meta_features_accuracy_df = pd.DataFrame([this_meta_features_accuracy_object])
                            is_first = False
                        else:
                            meta_features_accuracy_df = uiui.append(meta_features_accuracy_df,
                                                                    this_meta_features_accuracy_object)


                X_samples.append(x_sample_df)  # .values)
                y_samples.append(y_target)
                if use_meta_features:
                    MF_samples.append(all_meta_features)

                all_accepted += 1
            else:
                denied += 1

    pbar.close()
    if len(y_samples)==0:
        return {'NOT_EMPTY':False}

    yexample = y_samples[0]
    print(f'Example y is (before transformation) : {yexample}')
    if len(target_columns) > 1:
        print(f'many targets spotted, correcting samples')
        lists_saved_in_a_sample = len(target_columns)
        num_timesteps = len(yexample[0])
        print(f'there are {lists_saved_in_a_sample} sublists (targets) saved where each has :{num_timesteps} values')
        pbar = tqdm(total=len(y_samples), desc='Correcting y samples')
        y_samples_np = np.array(y_samples)
        y_samples_np = np.transpose(y_samples_np, (0, 2, 1))
        real_y_samples = y_samples_np.tolist()
        pbar.update(len(y_samples))
        pbar.close()
        y_samples = real_y_samples
    elif len(target_columns) == 1:
        print(f'using 1 target, {type(y_samples[0])}, {y_samples[0]}')
        y_samples_np = np.array(y_samples)
        if y_samples_np.ndim >= 2 and y_samples_np.shape[1] == 1:
            y_samples_np = np.squeeze(y_samples_np, axis=1)
            print(f'Squeezed y_samples shape: {y_samples_np.shape}')
            y_samples = y_samples_np.tolist()
        else:
            pass

    print(f'Example y is (after transformation) : {y_samples[0]}')
    print_conditional(debug_statements,
        f'General INFO: window size (samples len) : {window_size}\n\tAccepted: {accepted}, Denied: {denied}, Acceptance success : {accepted / (total_potential_samples) * 100}',
        'blue')
    print_conditional(debug_statements,
        f'General INFO: Denied due to NaN or Inf values: {nan_denied}, total nan acceptance: {(total_potential_samples - nan_denied) / (total_potential_samples) * 100}%',
        'blue')

    print_conditional(debug_statements, f'Total x samples : {len(X_samples)}, y: {len(y_samples)}, mf: {len(MF_samples) if use_meta_features else 'not used'}', 'blue')

    X_data, Y_data = [], []
    X_data_for_zer_variance = []
    if use_meta_features:
        MF_final = []

    column_category_map = {}
    for col in X_samples[0].columns:
        if col in log_normalizing_features:
            column_category_map[col] = 'log_normalizing_features'
        elif col in pct_normalizing_features:
            column_category_map[col] = 'pct_normalizing_features'
        elif col in normalizing_features:
            column_category_map[col] = 'normalizing_features'
        else:
            column_category_map[col] = 'non_normalzing_features'

    samples_with_nan_values = 0
    samples_with_inf_values = 0

    pbar = tqdm(desc='Rechecking for NaN and Inf values', total=len(X_samples))
    for i, df in enumerate(X_samples):
        if i % 100 == 0:
            gc.collect()
        pbar.update(1)
        # Check NaNs in df
        if df.isna().any().any():
            if debug_statements:
                nan_columns = df.columns[df.isna().any()].tolist()
                where_nan_columns_belong = [column_category_map[col] for col in nan_columns]
                print_conditional(debug_statements,
                                  f'Train df contains nan values in columns: {nan_columns} -> {where_nan_columns_belong}',
                                  'red')
            samples_with_nan_values += 1
            continue
        if use_meta_features:
            mf = MF_samples[i]
            if np.any(np.isnan(mf)) or np.any(np.isinf(mf)) or None in mf:
                print_conditional(debug_statements, f'Meta features for sample {i} have NaN/Inf, skipping...:{mf}',
                                  'red')
                samples_with_nan_values += 1
                continue

        # Check NaNs/Inf in y_samples
        try:
            y_sample_arr = np.array(y_samples[i])
            if np.any(np.isnan(y_sample_arr)) or np.any(np.isinf(y_sample_arr)) or None in y_samples[i]:
                print_conditional(debug_statements, f'Y targets for sample {i} have NaN/Inf, skipping...:{y_samples[i]}', 'red')
                samples_with_nan_values += 1
                continue
        except Exception as e:
            raise RuntimeError(f'Unexpected data format in y_samples[{i}]: {y_samples[i]}') from e

        # Extract features as NumPy array

        try:
            if not set_col_indices_for_groupping:
                temparaturomortigiovitammmm = df.drop(columns=target_columns)
                col_indices = {col: temparaturomortigiovitammmm.columns.get_loc(col) for col in grouping_columns}
                print(f'Column indices for grouping:\n\t{col_indices}\n\t{grouping_columns}')
                set_col_indices_for_groupping = True
            X_sample = df.drop(columns=target_columns).values if not custom_y_targets else df.values

        except Exception:
            X_sample = df.values




        Y_data.append(y_samples[i])

        if request_copy_with_extended_targets:
            collected_target_columns = [df[target].values for target in target_columns]
            # print(f'concatenating x :{collected_target_columns} with y sample: {y_samples[i]}')
            y_ext_sample = np.column_stack(collected_target_columns)
            y_ext_sample = fast_extend_y(y_ext_sample, y_samples[i])
            # try:
            #     Y_data_extended.append(y_ext_sample.tolist())
            # except Exception:
            Y_data_extended.append(y_ext_sample)


        X_data.append(X_sample)
        try:
            X_data_for_zer_variance.append(df.drop(columns=[target_columns]))
        except Exception:
            X_data_for_zer_variance.append(df)
        if use_meta_features:
            MF_final.append(MF_samples[i])
        if show_data_analysis:
            this_obj = {}
            for column in df.columns:
                if column != 'timeframe' and column != 'coin':
                    this_obj[column] = df[column].values.tolist()
            this_obj['actual'] = y_samples[i]
            if is_first1:
                features_accuracy_df = pd.DataFrame([this_obj])
                is_first1 = False
            else:
                features_accuracy_df = uiui.append(features_accuracy_df, this_obj)

    if show_data_analysis:
        ma.evaluate_features_with_mi_dcor_model(features_accuracy_df)
        ma.calculate_and_print_correlations_extended(features_accuracy_df)
        stacked_df = pd.concat(X_data_for_zer_variance, axis=0, ignore_index=True)
        feature_variances = stacked_df.var(axis=0)
        # Find columns with zero variance
        zero_variance_columns = feature_variances[feature_variances == 0].index.tolist()
        print_conditional(debug_statements, f"Columns with zero variance across all samples and time steps: {zero_variance_columns}",
                          'blue')
        if use_meta_features:
            alignment_scores_df, correlations_df = ma.calculate_alignment_and_correlation(meta_features_accuracy_df)
            # Print results
            print_conditional(debug_statements, "Alignment Scores:", 'green')
            print_conditional(debug_statements, alignment_scores_df, 'green')

            print_conditional(debug_statements, "Correlations:", 'green')
            print_conditional(debug_statements, correlations_df, 'green')
    print_conditional(debug_statements, f'General Info: \n\tReturning {len(X_data)} samples out of which none are nan','blue')

    if wanted_validation is not None and wanted_validation > 0:
        X_val_collected = []
        y_val_collected = []
        if use_meta_features:
            MF_Val_collected = []
        val_start_index = int(len(X_data) * wanted_validation)
        print_conditional(debug_statements, f'Validation period is set for last {wanted_validation*100}% of samples, starting from index: {val_start_index}', 'yellow')
        for i in range(val_start_index, len(X_data)):
            X_val_collected.append(X_data[i])
            if request_copy_with_extended_targets:
                y_val_collected.append(Y_data_extended[i])
            else:
                y_val_collected.append(Y_data[i])
            if use_meta_features:
                MF_Val_collected.append(MF_final[i])

        X_data = X_data[:val_start_index]
        Y_data = Y_data[:val_start_index]
        if request_copy_with_extended_targets:
            Y_data_extended = Y_data_extended[:val_start_index]
        if use_meta_features:
            MF_final = MF_final[:val_start_index]


    return_obj = {}
    if len(grouping_columns) != 0:
        grouped_data = {}
        for idx, x_sample in tqdm(enumerate(X_data), desc='Grouping data'):
            # For each grouping column, get its index and sample value
            key_parts = [f"{col}_{x_sample[0][col_indices[col]]}" for col in grouping_columns]
            key = "__".join(key_parts)
            if key not in grouped_data:
                grouped_data[key] = {'X_DATA': [], 'Y_DATA': [], 'MF_DATA': []}
            grouped_data[key]['X_DATA'].append(X_data[idx])
            grouped_data[key]['Y_DATA'].append(Y_data[idx] if not request_copy_with_extended_targets else Y_data_extended[idx])
            if use_meta_features:
                grouped_data[key]['MF_DATA'].append(MF_final[idx])
                return_obj['returning grouped data'] = True
        return_obj['grouped_data'] = grouped_data
    else:
        return_obj['returning grouped data'] = False
        return_obj['X_DATA'] = X_data
        return_obj['Y_DATA'] = Y_data if not request_copy_with_extended_targets else Y_data_extended
        if return_copy_with_unique_targets_in_any_case:
            return_obj['UNIQUE_Y_DATA'] = Y_data
        if use_meta_features:
            return_obj['MF_DATA'] = MF_final

    if request_features_names_in_order:
        return_obj['features_names_ordered'] = features_names
        if use_meta_features:
            return_obj['meta_features_ordered'] = meta_features_names
    maxvalue= 0
    minvalue = 0
    # for sample in return_obj['Y_DATA']:
    #     # print(np.unique(np.array(sample)))
    #     if max(sample) > maxvalue: maxvalue =  max(sample)
    #     if min(sample)<minvalue: minvalue = min(sample)
    # print(f'y range : {minvalue} -> {maxvalue}')

    # Your code continues here
    return_obj['X_STATIC_INDICES'] = col_indices
    return_obj['NOT_EMPTY'] = True



    return return_obj


def prepare_data_timeseries(df:pd.DataFrame,window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, target_columns=['hedge_parameter1, hedge_parameter2'], output_chunk=1, scalerX=None, ScalerY=None,):
    return NotImplementedError #Do_something
    #TODO: normalize before not per sample, scale also and return the timeseries for one df.
    #DOESNT SUPPORT METAFEATURES UNFORTUNATELY


def prepare_data_parallel(dfs, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', normalize_per_sample=True, use_meta_features=True, show_data_analysis=False, debug_statements=True, target_columns=['hedge_parameter1, hedge_parameter2'], output_chunk=1, request_features_names_in_order=True, request_copy_with_extended_targets=False, drop_zeroes=0.5, tiemframes=[1,2,3], return_copy_with_unique_targets_in_any_case=False,grouping_columns=['timeframe','coin']):
    example_len = min([len(df) for df in dfs])
    if not all([len(df) == example_len for df in dfs]):
        raise ValueError('All DataFrames must have the same length for parallel processing.')
    # normalizing lists check
    if not set(normalizing_features) == set(log_normalizing_features + pct_normalizing_features):
        missing_features = set(normalizing_features) - set(log_normalizing_features + pct_normalizing_features)
        if missing_features:
            raise ValueError(
                f'Normalizing features must be a combination of log and pct normalizing features. Missing features: {missing_features}')
    # check that dfs have values
    if not all([not df.empty for df in dfs]):
        raise ValueError('One or more DataFrames are empty. Please provide valid data.')
    # ====================================================================================
    get_once_features_names = request_features_names_in_order
    if show_data_analysis:
        meta_features_accuracy_df = pd.DataFrame()
        features_accuracy_df = pd.DataFrame()
    is_first = True
    is_first1 = True
    is_first_print = True
    if step == 'custom':
        step = max(5, window_size // 10)
    print(f'DataPreparation:\n\tprepare_data_parallel:\n\tStep is {step}, that means we will be moving forward {window_size / step} out of {window_size} time steps each time')
    X_samples = []
    if request_copy_with_extended_targets:
        Y_data_extended = []
    y_samples = []
    if use_meta_features:
        MF_samples = []

    # =====STATS FOR FINAL SAMPLES========
    accepted = 0
    denied = 0
    nan_denied = 0
    all_accepted = 0
    min_len = min([len(df) for df in dfs])
    total_potential_samples = 0
    example_df = dfs[0]
    # Suppose grouping_columns = ['timeframe', 'coin', ...]
    set_col_indices_for_groupping=False

    print_conditional(debug_statements, f'gonna start preparing data for columns: {(example_df.columns)}', 'blue')





    whole_df_unnormalizeds = [df.copy() for df in dfs]
    # if not normalize_per_sample:
    #     print(f'golpsrjgiopsrjoigpjsriotophjdiopthikotjhipodtjhipodetjhiopetdjmhopirtmhiopkrtmjhpiortjihpdtjiophdmjtiophjeriophjetiophjiopthjiopethjopiethjkioperthjptoi[seiiiiiiiieieieieieieieieieieieieiei')
    #     # normalize whole df and pick windows
    #
    #     all_close_prices = df['close']
    #     for column in df.columns:
    #         if column in normalizing_features:# and column not in target_columns:
    #             if column in log_normalizing_features:
    #                 # Calculate log returns: log(current_price / previous_price)
    #                 df[column] = np.log(df[column] / df[column].shift(1))
    #             elif column in pct_normalizing_features:
    #                 # Calculate percentage change
    #                 df[column] = df[column].pct_change() * 100
    #             else:
    #                 raise ValueError(
    #                     f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')
    #
    #     # print(f'A preview of the normalized at once df [id: {df_id}]:\n{df.head(20)}\n{df.tail(20)}')

    for i in tqdm(range(window_size + 1, min_len - window_size - output_chunk, int(window_size / step)), desc='Main loop for parallel dfs'):
        total_potential_samples += 1
        all_slices_x = []
        all_slices_y = []
        all_slices_mf = []
        for df_id, df in enumerate(dfs):
            window_df = df.iloc[i - window_size - 1:i]
            first_row = window_df.iloc[0]
            last_row = window_df.iloc[-1]
            # print(f'window df of target before normalizing:\n{window_df[target_columns]}')

            if use_meta_features:
                this_meta_features = features_function.get_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalizeds[df_id].iloc[i - window_size:i],
                                                                               first_price=first_row['close'])
                this_samples_quant_features = QuantFeatures.generate_quant_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalizeds[df_id].iloc[i - window_size:i],
                                                                                               mode='futures',
                                                                                               return_list=True)
                all_meta_features = this_meta_features + this_samples_quant_features

            if normalize_per_sample:
                for column in window_df.columns:
                    # print(f'For column: {column}')
                    if column in normalizing_features:# and column not in target_columns:
                        if column in log_normalizing_features:
                            # print(f'\tNormalizing column: {column} with log techniques')
                            if column not in target_columns:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')
                            else:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')

                        elif column in pct_normalizing_features:
                            # print(f'\tNormalizing column: {column} with pct techniques')
                            if column not in target_columns:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')
                            else:
                                window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')

                        else:
                            raise ValueError(
                                f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')

            # print(f'window df of target before normalizing:\n{window_df[target_columns]}')

            window_df = window_df.drop(window_df.index[0])
            x_sample_df = window_df.drop(columns=columns_to_drop)
            nan_mask = x_sample_df.isna()
            inf_mask = x_sample_df.isin([np.inf, -np.inf])
            ACCEPT = True





            y_target = []
            print(f'target columns are : {target_columns} (we are in df: {df_id})')
            for yv in target_columns:
                this_target_column = df[yv].iloc[i:i + output_chunk].values.tolist()
                print(f'this target col is : {this_target_column} for target {yv}')
                if normalize_per_sample:
                    if yv in log_normalizing_features:
                        # print(f'{yv} in log norm:')
                        this_target_column = normalize(X=this_target_column, method='log', base=last_row[yv])
                    elif yv in pct_normalizing_features:
                        # print(f'{yv} in pc norm')
                        this_target_column = normalize(X=this_target_column, method='pct', base=last_row[yv])
                    else:
                        # print(f'{yv} in no norm')
                        pass
                    # print(f'normalized y ({yv}) sample is : {this_target_column}')
                y_target.append(this_target_column)
                if is_first_print:
                    print_conditional(debug_statements, f'X_sample:\n{x_sample_df}\nY_sample:\n{y_target}', 'pink')
                    is_first_print = False


            if nan_mask.any().any():
                nan_denied += nan_mask.sum().sum()
                ACCEPT = False
                if debug_statements:
                    nan_columns = nan_mask.any(axis=0)[nan_mask.any(axis=0)].index.tolist()
                    if debug_statements:
                        for col in nan_columns:
                            print_conditional(debug_statements, f'\tTraining logs, found NaN in column: {col}', 'red')

            if inf_mask.any().any():
                inf_cols = inf_mask.any(axis=0)[inf_mask.any(axis=0)].index.tolist()
                for col in inf_cols:
                    col_vals = x_sample_df[col]
                    finite_vals = col_vals[~col_vals.isin([np.inf, -np.inf, np.nan])]
                    max_abs_val = finite_vals.abs().max() if not finite_vals.empty else 1.0
                    x_sample_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    x_sample_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val
                    window_df.loc[col_vals == np.inf, col] = 10 * max_abs_val
                    window_df.loc[col_vals == -np.inf, col] = -10 * max_abs_val

            if ACCEPT:
                all_accepted += 1
                all_slices_x.append(x_sample_df)
                all_slices_y.append(y_target)
                if use_meta_features:
                    all_slices_mf.append(all_meta_features)

            else:
                denied += 1


        if len(all_slices_x) != len(dfs):
            printc(f'Skipping sample at index {i} due to NaN/Inf in one of the DataFrames.\nGot {len(all_slices_x)} acceptable vs {len(dfs)}', 'red')
            continue
        else:
            base = all_slices_x[0] #.drop(columns=columns_to_drop)
            for sample_id, sample in enumerate(all_slices_x[1:]):
                current_cols = sample.columns
                new_cols = [f'{col}_{sample_id}' for col in current_cols if col not in grouping_columns]
                # Check grouping columns have identical values between base and sample
                for col in grouping_columns:
                    if not base[col].equals(sample[col]):
                        raise ValueError(f'Grouping column {col} has different values in parallel samples')

                # Drop grouping columns non-inplace to avoid modifying original
                sample = sample.drop(columns=grouping_columns)
                # Rename columns to avoid duplicates
                sample.columns = new_cols
                # Concatenate on axis=1 to join columns horizontally
                # base = pd.concat([base, sample], axis=1)
                base = base.merge(sample, left_index=True, right_index=True, suffixes=('', '_new'))
                print(f'Created a X sample of shape: {base.shape}')
            X_samples.append(base)
            y_samples.append(np.vstack([np.array(sample) for sample in all_slices_y]))
            print(f'Created a y sample of shape: {y_samples[-1].shape} using {len(all_slices_y)} slices of shape {[np.array(sample).shape for sample in all_slices_y]}')

            # Fix meta-features concatenation if used
            if use_meta_features and all_slices_mf:
                arrays = [np.array(sample) for sample in all_slices_mf]
                for idx, arr in enumerate(arrays):
                    print(f"Meta-feature array {idx} shape: {arr.shape}")
                # stack meta-features horizontally along axis=1 as well
                combined = np.hstack(arrays)
                del arrays
                MF_samples.append(combined)
                print(f'Added combined meta-features sample of shape: {combined.shape}: {combined}')

    print(f'EXAMPLE X SAMPLE :\n{X_samples[0]}')
    print(f'EXAMPLE Y SAMPLE :\n{y_samples[0]}')
    print(f'EXAMPLE MF SAMPLE :\n{MF_samples[0] if use_meta_features else "not used"}')


    yexample = y_samples[0]
    print(f'Example y is (before transformation) : {yexample}')
    # if len(target_columns) > 1 :
    print(f'many targets spotted, correcting samples')
    lists_saved_in_a_sample = len(target_columns)
    num_timesteps = len(yexample[0])
    print(f'there are {lists_saved_in_a_sample} sublists (targets) saved where each has :{num_timesteps} values')
    pbar = tqdm(total=len(y_samples), desc='Correcting y samples')
    y_samples_np = np.array(y_samples)
    y_samples_np = np.transpose(y_samples_np, (0, 2, 1))
    real_y_samples = y_samples_np.tolist()
    print(f'shape of y samples np : {y_samples_np.shape}')
    pbar.update(len(y_samples))
    pbar.close()
    y_samples = real_y_samples
    # elif len(target_columns) == 1:
    #     print(f'using 1 target, {type(y_samples[0])}, {y_samples[0]}')
    #     y_samples_np = np.array(y_samples)
    #     if y_samples_np.ndim >= 2 and y_samples_np.shape[1] == 1:
    #         y_samples_np = np.squeeze(y_samples_np, axis=1)
    #         print(f'Squeezed y_samples shape: {y_samples_np.shape}')
    #         y_samples = y_samples_np.tolist()
    #     else:
    #         pass

    print(f'Example y is (after transformation) : {y_samples[0]} ')
    print_conditional(debug_statements,
        f'General INFO: window size (samples len) : {window_size}\n\tAccepted: {accepted}, Denied: {denied}, Acceptance success : {accepted / (total_potential_samples) * 100}',
        'blue')
    print_conditional(debug_statements,
        f'General INFO: Denied due to NaN or Inf values: {nan_denied}, total nan acceptance: {(total_potential_samples - nan_denied) / (total_potential_samples) * 100}%',
        'blue')

    print_conditional(debug_statements, f'Total x samples : {len(X_samples)}, y: {len(y_samples)}, mf: {len(MF_samples) if use_meta_features else 'not used'}', 'blue')

    X_data, Y_data = [], []
    X_data_for_zer_variance = []
    if use_meta_features:
        MF_final = []

    samples_with_nan_values = 0
    samples_with_inf_values = 0

    pbar = tqdm(desc='Rechecking for NaN and Inf values', total=len(X_samples))
    for i, df in enumerate(X_samples):
        if i % 100 == 0:
            gc.collect()
        pbar.update(1)
        # Check NaNs in df
        if df.isna().any().any():
            samples_with_nan_values += 1
            continue
        if use_meta_features:
            mf = MF_samples[i]
            if np.any(np.isnan(mf)) or np.any(np.isinf(mf)) or None in mf:
                print_conditional(debug_statements, f'Meta features for sample {i} have NaN/Inf, skipping...:{mf}',
                                  'red')
                samples_with_nan_values += 1
                continue

        # Check NaNs/Inf in y_samples
        try:
            y_sample_arr = np.array(y_samples[i])
            if np.any(np.isnan(y_sample_arr)) or np.any(np.isinf(y_sample_arr)) or None in y_samples[i]:
                print_conditional(debug_statements, f'Y targets for sample {i} have NaN/Inf, skipping...:{y_samples[i]}', 'red')
                samples_with_nan_values += 1
                continue
        except Exception as e:
            raise RuntimeError(f'Unexpected data format in y_samples[{i}]: {y_samples[i]}') from e

        # Extract features as NumPy array
        target_colunms_to_drop = target_columns + [f'{col}_{df_id}' for df_id in range(len(dfs)-1) for col in
                                                   target_columns]
        print(target_colunms_to_drop)
        try:

            if not set_col_indices_for_groupping:
                temparaturomortigiovitammmm = df.drop(columns=target_colunms_to_drop)
                col_indices = {col: temparaturomortigiovitammmm.columns.get_loc(col) for col in grouping_columns}
                print(f'Column indices for grouping:\n\t{col_indices}\n\t{grouping_columns}')
                set_col_indices_for_groupping = True
            X_sample = df.drop(columns=target_colunms_to_drop).values

        except Exception:
            X_sample = df.values




        Y_data.append(y_samples[i])

        if request_copy_with_extended_targets:
            collected_target_columns = [df[target].values for target in target_colunms_to_drop]
            # print(f'concatenating x :{collected_target_columns} with y sample: {y_samples[i]}')
            y_ext_sample = np.column_stack(collected_target_columns)
            y_ext_sample = fast_extend_y(y_ext_sample, y_samples[i])
            # try:
            #     Y_data_extended.append(y_ext_sample.tolist())
            # except Exception:
            Y_data_extended.append(y_ext_sample)


        X_data.append(X_sample)
        try:
            X_data_for_zer_variance.append(df.drop(columns=target_colunms_to_drop))
        except Exception:
            X_data_for_zer_variance.append(df)
        if use_meta_features:
            MF_final.append(MF_samples[i])
        if show_data_analysis:
            this_obj = {}
            for column in df.columns:
                if column != 'timeframe' and column != 'coin':
                    this_obj[column] = df[column].values.tolist()
            this_obj['actual'] = y_samples[i]
            if is_first1:
                features_accuracy_df = pd.DataFrame([this_obj])
                is_first1 = False
            else:
                features_accuracy_df = uiui.append(features_accuracy_df, this_obj)

    if show_data_analysis:
        ma.evaluate_features_with_mi_dcor_model(features_accuracy_df)
        ma.calculate_and_print_correlations_extended(features_accuracy_df)
        stacked_df = pd.concat(X_data_for_zer_variance, axis=0, ignore_index=True)
        feature_variances = stacked_df.var(axis=0)
        # Find columns with zero variance
        zero_variance_columns = feature_variances[feature_variances == 0].index.tolist()
        print_conditional(debug_statements, f"Columns with zero variance across all samples and time steps: {zero_variance_columns}",
                          'blue')
        if use_meta_features:
            alignment_scores_df, correlations_df = ma.calculate_alignment_and_correlation(meta_features_accuracy_df)
            # Print results
            print_conditional(debug_statements, "Alignment Scores:", 'green')
            print_conditional(debug_statements, alignment_scores_df, 'green')

            print_conditional(debug_statements, "Correlations:", 'green')
            print_conditional(debug_statements, correlations_df, 'green')
    print_conditional(debug_statements, f'General Info: \n\tReturning {len(X_data)} samples out of which none are nan','blue')

    if wanted_validation is not None and wanted_validation > 0:
        X_val_collected = []
        y_val_collected = []
        if use_meta_features:
            MF_Val_collected = []
        val_start_index = int(len(X_data) * wanted_validation)
        print_conditional(debug_statements, f'Validation period is set for last {wanted_validation*100}% of samples, starting from index: {val_start_index}', 'yellow')
        for i in range(val_start_index, len(X_data)):
            X_val_collected.append(X_data[i])
            if request_copy_with_extended_targets:
                y_val_collected.append(Y_data_extended[i])
            else:
                y_val_collected.append(Y_data[i])
            if use_meta_features:
                MF_Val_collected.append(MF_final[i])

        X_data = X_data[:val_start_index]
        Y_data = Y_data[:val_start_index]
        if request_copy_with_extended_targets:
            Y_data_extended = Y_data_extended[:val_start_index]
        if use_meta_features:
            MF_final = MF_final[:val_start_index]


    return_obj = {}
    if len(grouping_columns) != 0:
        grouped_data = {}
        for idx, x_sample in tqdm(enumerate(X_data), desc='Grouping data'):
            # For each grouping column, get its index and sample value
            key_parts = [f"{col}_{x_sample[0][col_indices[col]]}" for col in grouping_columns]
            key = "__".join(key_parts)
            if key not in grouped_data:
                grouped_data[key] = {'X_DATA': [], 'Y_DATA': [], 'MF_DATA': []}
            grouped_data[key]['X_DATA'].append(X_data[idx])
            grouped_data[key]['Y_DATA'].append(Y_data[idx] if not request_copy_with_extended_targets else Y_data_extended[idx])
            if use_meta_features:
                grouped_data[key]['MF_DATA'].append(MF_final[idx])
                return_obj['returning grouped data'] = True
        return_obj['grouped_data'] = grouped_data
    else:
        return_obj['returning grouped data'] = False
        return_obj['X_DATA'] = X_data
        return_obj['Y_DATA'] = Y_data if not request_copy_with_extended_targets else Y_data_extended
        if return_copy_with_unique_targets_in_any_case:
            return_obj['UNIQUE_Y_DATA'] = Y_data
        if use_meta_features:
            return_obj['MF_DATA'] = MF_final

    maxvalue= 0
    minvalue = 0
    # for sample in return_obj['Y_DATA']:
    #     # print(np.unique(np.array(sample)))
    #     if max(sample) > maxvalue: maxvalue =  max(sample)
    #     if min(sample)<minvalue: minvalue = min(sample)
    # print(f'y range : {minvalue} -> {maxvalue}')

    # Your code continues here
    return_obj['GROUPPING_PARAMS'] = col_indices

    return return_obj

def simulateTSMIXERtimeseriesCREATION(
        x_paths=None,
        y_paths=None,
        mf_paths=None,
        getting_folders_from_outside=False,
        paths=None,
        scaling_method = 'robust',
        avoid_scaling_y = False,
        scale = True,
        grouping_params = [27, 26],):

    grouping_params = list(grouping_params) if not isinstance(grouping_params, (list, tuple)) else grouping_params
    x_scaler, y_scaler, mf_scaler = None, None, None

    if not getting_folders_from_outside:
        if scale:
            x_paths, x_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(x_paths,scaling_method=scaling_method)
            if not avoid_scaling_y:
                y_paths, y_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(y_paths,scaling_method=scaling_method)
            # --- MF scaling ---
            if mf_paths is not None:
                mf_paths, mf_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(mf_paths,scaling_method=scaling_method)
    else:
        if paths is not None:
            if scale:
                for folder in paths:
                    print(f"Scaling data in folder: {folder}")
                    all_x_paths = []
                    all_y_paths = []
                    all_mf_paths = []

                    # Collect all npy files by type
                    for filename in os.listdir(folder):
                        file_path = os.path.join(folder, filename)
                        if filename.startswith('x_') and filename.endswith('.npy'):
                            all_x_paths.append(file_path)
                        elif filename.startswith('y_') and filename.endswith('.npy'):
                            all_y_paths.append(file_path)
                        elif filename.startswith('mf_') and filename.endswith('.npy'):
                            all_mf_paths.append(file_path)

                    all_x_paths, x_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                        all_x_paths, scaling_method=scaling_method, scaler=x_scaler)
                    if not avoid_scaling_y:
                        all_y_paths, y_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                            all_y_paths, scaling_method=scaling_method, scaler=y_scaler)
                    # --- MF scaling ---
                    if all_mf_paths is not None:
                        all_mf_paths, mf_scaler = scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
                            all_mf_paths, scaling_method=scaling_method, scaler=mf_scaler)

        else:
            raise ValueError("If getting_folders_from_outside is True, paths must be provided.")

    if not getting_folders_from_outside:
        from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.NormalTrainingWithHeavyDataset import \
            convert_train_data_to_timeseries
        new_file_names_x, new_file_names_y, len_of_timeseries_objects = convert_train_data_to_timeseries(
            x_paths, y_paths, mf_paths, convert_to_32=True, save_to_new_folder=True, grouping_params=grouping_params)


    else:
        new_file_names_x = []
        new_file_names_y = []
        total_len = 0
        total_limiter = 0.75
        added_weight_till_now = 0
        # pbar_for_loading = TODO
        for folder in paths:
            print(f'for folder : {folder}')
            all_x_paths = []
            all_y_paths = []
            all_mf_paths = []

            # Collect all npy files by type
            for filename in os.listdir(folder):
                file_path = os.path.join(folder, filename)
                if filename.startswith('x_') and filename.endswith('.npy'):
                    all_x_paths.append(file_path)
                elif filename.startswith('y_') and filename.endswith('.npy'):
                    all_y_paths.append(file_path)
                elif filename.startswith('mf_') and filename.endswith('.npy'):
                    all_mf_paths.append(file_path)
            print(f'detected: {len(all_x_paths)} X, {len(all_y_paths)} Y, {len(all_mf_paths)} MF files')
            from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.NormalTrainingWithHeavyDataset import \
                convert_train_data_to_timeseries
            new_file_names_x_1, new_file_names_y_1, len_of_timeseries_objects = convert_train_data_to_timeseries(
                all_x_paths, all_y_paths, all_mf_paths, convert_to_32=True,
                save_to_new_folder=True, grouping_params=grouping_params)
            new_file_names_x.extend(new_file_names_x_1)
            new_file_names_y.extend(new_file_names_y_1)

    obj = {
        'scaling_technique_used': scaling_method,
        'comment': f"Batch-trained model, robust scaling",
        'X_scaler': x_scaler,
        'Y_scaler': y_scaler,
        'MF_scaler': mf_scaler
    } if scale else {}
    return new_file_names_x, new_file_names_y, obj

def prepare_data_hedge_free(dfs, window_size, ahead_size, target_calculation_function, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation_n=None, wanted_validation_mode='hour', step='custom', normalize_per_sample=True, use_meta_features=True, show_data_analysis=False, debug_statements=True, request_features_names_in_order=True):
    '''
    Stricter approach, current implementation supports no normalization on target columns
    '''

    # normalizing lists check
    if not set(normalizing_features) == set(log_normalizing_features + pct_normalizing_features):
        missing_features = set(normalizing_features) - set(log_normalizing_features + pct_normalizing_features)
        if missing_features:
            raise ValueError(
                f'Normalizing features must be a combination of log and pct normalizing features. Missing features: {missing_features}')
    # check that dfs have values
    if not all([not df.empty for df in dfs]):
        raise ValueError('One or more DataFrames are empty. Please provide valid data.')
    # ====================================================================================
    get_once_features_names = request_features_names_in_order
    if show_data_analysis:
        meta_features_accuracy_df = pd.DataFrame()
        features_accuracy_df = pd.DataFrame()
    is_first = True
    is_first1 = True
    is_first_print = True
    if step == 'custom':
        step = max(5, window_size // 10)
    end_timestamps = []
    for df in dfs:
        end_timestamps.append(df['timestamp'].iloc[-1])
    end_timestamp = max(end_timestamps)
    # if not all(end_timestamps)==end_timestamp:
    #     raise ValueError(f'Dfs not ending same, end timestamps: {end_timestamps}, max: {end_timestamp}')
    if wanted_validation_n is not None and wanted_validation_n == 0:
        val_start_timestamp, val_end_timestamp = uiui.subtract_time(timestamp=end_timestamp, n=wanted_validation_n,
                                                                    mode=wanted_validation_mode), end_timestamp
        print_conditional(debug_statements,
                          f'Validation period is set for [{val_start_timestamp} --> {val_end_timestamp}], according to parameters: [wanted_validation_n]: {wanted_validation_n}, [wanted_validation_mode]: {wanted_validation_mode}',
                          'yellow')
        X_val_collected = []
        y_val_collected = []
        if use_meta_features:
            MF_Val_collected = []

    X_samples = []
    y_samples = []
    if use_meta_features:
        MF_samples = []

    # =====STATS FOR FINAL SAMPLES========
    accepted = 0
    denied = 0
    nan_denied = 0
    all_accepted = 0
    min_len = min([len(df) for df in dfs])
    total_potential_samples = 0
    example_df = dfs[0]
    print_conditional(debug_statements, f'gonna start preparing data for columns: {(example_df.columns)}', 'blue')
    pbar = tqdm(
        total=len(dfs) * len(range(window_size + 1, min_len - window_size - ahead_size, int(window_size / step))),
        desc='Iterating through possible samples')





    for df_id, df in enumerate(dfs):
        if not normalize_per_sample:
            # normalize whole df and pick windows
            whole_df_unnormalized = df.copy()
            all_close_prices = df['close']
            for column in df.columns:
                if column in normalizing_features and column:
                    if column in log_normalizing_features:
                        df[column] = np.log(df[column] / df[column]).shift(1)
                    elif column in pct_normalizing_features:
                        df[column] = df[column].pct_change() * 100
                    else:
                        raise ValueError(
                            f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')


            # print(f'A preview of the normalized at once df [id: {df_id}]:\n{df.head(20)}\n{df.tail(20)}')

        for i in range(window_size + 1, min_len - window_size - ahead_size, int(window_size / step)):
            pbar.update(1)
            total_potential_samples += 1
            window_df = df.iloc[i - window_size - 1:i]
            df_for_y = df.iloc[i:i+ahead_size]
            first_row = window_df.iloc[0]

            if use_meta_features:
                this_meta_features = features_function.get_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                                                                               first_price=first_row['close'])
                this_samples_quant_features = QuantFeatures.generate_quant_meta_features_hedge(window_df=window_df.iloc[1:].copy() if normalize_per_sample else whole_df_unnormalized.iloc[i - window_size:i],
                                                                                               mode='futures',
                                                                                               return_list=True)
                all_meta_features = this_meta_features + this_samples_quant_features

            if normalize_per_sample:
                for column in window_df.columns:
                    # print(f'For column: {column}')
                    if column in normalizing_features and column:
                        if column in log_normalizing_features:
                            # print(f'\tNormalizing column: {column} with log techniques')
                            window_df[column] = normalize(X=window_df[column], base=first_row[column], method='log')
                        elif column in pct_normalizing_features:
                            # print(f'\tNormalizing column: {column} with pct techniques')
                            window_df[column] = normalize(X=window_df[column], base=first_row[column], method='pct')
                        else:
                            raise ValueError(
                                f'Column {column} is in normalizing_features but not in log_normalizing_features or pct_normalizing_features [DEV INFO: CHECKS FAILED]')

            window_df = window_df.drop(window_df.index[0])
            if wanted_validation_n is not None and wanted_validation_n != 0:
                val_sample = False
                if window_df['timestamp'].iloc[0] >= val_start_timestamp and window_df['timestamp'].iloc[-1] <= val_end_timestamp:
                    val_sample = True

            x_sample_df = window_df.drop(columns=columns_to_drop)
            # print(f'current x sample is : {x_sample_df}')
            ACCEPT = True
            if x_sample_df.isna().any().any() or x_sample_df.isin([np.inf, -np.inf]).any().any():
                for _, row in x_sample_df.iterrows():
                    for column in x_sample_df.columns:
                        if np.isnan(row[column]):
                            nan_denied += 1
                            ACCEPT = False
                            print_conditional(debug_statements, f'\tTraining logs, found Nan or Inf value in column: {column}', 'red')
                            break
                        if np.isinf(row[column]):
                            # Find the largest absolute value in the column, ignoring inf and NaN
                            largest_value = x_sample_df[column][
                                ~x_sample_df[column].isin([np.inf, -np.inf, np.nan])].abs().max()
                            if np.isposinf(row[column]):
                                x_sample_df.at[_, column] = 10 * largest_value
                                window_df.at[_, column] = 10 * largest_value
                            elif np.isneginf(row[column]):
                                x_sample_df.at[_, column] = -10 * largest_value
                                window_df.at[_, column] = 10 * largest_value

            if ACCEPT:
                # X_samples.append(x_sample_df)  # .values)
                y_target = target_calculation_function(ahead_size)

                if is_first_print:
                    print_conditional(debug_statements, f'X_sample:\n{x_sample_df}\nY_sample:\n{y_target}', 'pink')
                    is_first_print = False

                if get_once_features_names:
                    get_once_features_names = False
                    temp = window_df.copy()
                    temp.drop(columns=columns_to_drop, inplace=True)
                    features_names = [x for x in temp.columns]
                    del temp
                    meta_features_names = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                    usefull_indices_quant_for_shap = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                        starts_from=len(meta_features_names))
                    meta_features_names.update(usefull_indices_quant_for_shap)

                if show_data_analysis:
                    if use_meta_features:
                        this_meta_features_accuracy_object = {}
                        usefull_indices = features_function.get_manually_set_usefull_indices_to_names_dict_hedge()
                        usefull_indices_quant = QuantFeatures.get_manually_set_useful_indices_to_names_dict_hedge(
                            starts_from=len(this_meta_features))
                        usefull_indices.update(usefull_indices_quant)
                        if np.isnan(all_meta_features).any() or None in all_meta_features:
                            # nan_indices = [i for i, x in enumerate(all_meta_features) if np.isnan(x) or x is None]
                            # for j in nan_indices:
                            #     print_conditional(debug_statements, f'Meta feature {usefull_indices[j]} has NaN or None value, skipping sample...', 'red')
                            continue

                        for x in usefull_indices.keys():
                            this_meta_features_accuracy_object[f'{usefull_indices[x]}_prediction'] = all_meta_features[
                                x]

                        this_meta_features_accuracy_object['actual'] = y_target

                        if is_first:
                            meta_features_accuracy_df = pd.DataFrame([this_meta_features_accuracy_object])
                            is_first = False
                        else:
                            meta_features_accuracy_df = uiui.append(meta_features_accuracy_df,
                                                                    this_meta_features_accuracy_object)

                if wanted_validation_n is not None and wanted_validation_n > 0:
                    if val_sample:  # .values)

                        y_val_collected.append(y_target)
                        if use_meta_features:
                            MF_Val_collected.append(all_meta_features)

                    else:
                        X_samples.append(x_sample_df)  # .values)

                        y_samples.append(y_target)
                        if use_meta_features:
                            MF_samples.append(all_meta_features)
                else:
                    X_samples.append(x_sample_df)  # .values)
                    y_samples.append(y_target)
                    if use_meta_features:
                        MF_samples.append(all_meta_features)

                all_accepted += 1
            else:
                denied += 1

    pbar.close()


    if wanted_validation_n is not None and wanted_validation_n != 0:
        print_conditional(debug_statements,
                          f'Total X samples collected : {len(X_samples)} and total x samples for validation : {len(X_val_collected)}',
                          'blue')
        print_conditional(debug_statements,
                          f'Total Y samples collected : {len(y_samples)} and total y samples for validation : {len(y_val_collected)}',
                          'blue')
    print_conditional(debug_statements,
                      f'General INFO: window size (samples len) : {window_size}\n\tAccepted: {accepted}, Denied: {denied}, Acceptance success : {accepted / (total_potential_samples) * 100}',
                      'blue')
    print_conditional(debug_statements,
                      f'General INFO: Denied due to NaN or Inf values: {nan_denied}, total nan acceptance: {(total_potential_samples - nan_denied) / (total_potential_samples) * 100}%',
                      'blue')

    print_conditional(debug_statements, f'Total x samples : {len(X_samples)}, y: {len(y_samples)}, mf: {len(MF_samples)}', 'blue')

    X_data, Y_data = [], []
    X_data_for_zer_variance = []
    if wanted_validation_n is not None and wanted_validation_n != 0:
        XVAL_DATA, YVAL_DATA = [], []
        samples_with_nan_values_val = 0
        if use_meta_features:
            MF_Val_final = []
    if use_meta_features:
        MF_final = []

    samples_with_nan_values = 0
    samples_with_inf_values = 0

    pbar = tqdm(desc='Rechecking for NaN and Inf values', total=len(X_samples))
    for i, df in enumerate(X_samples):
        pbar.update(1)
        if df.isna().any().any():
            print_conditional(debug_statements, f'Train df contains nan values (slipped in despite the checks)', 'red')
            nan_columns = df.columns[df.isna().any()].tolist()
            where_nan_columns_belong = [
                'log_normalizing_features' if column in log_normalizing_features else 'pct_normalizing_features' if column in pct_normalizing_features else 'normalizing_features' if column in normalizing_features else 'non_normalzing_features'
                for column in nan_columns]
            print_conditional(debug_statements,
                              f'In this sample, nan values were found in the following columns:{nan_columns}->{where_nan_columns_belong}',
                              'red')
            samples_with_nan_values += 1
            continue
        # if df.isinf().values.any():
        #     print_conditional(debug_statements, f'Train df contains Inf values (slipped in despite the checks)', 'red')
        #     inf_columns = df.columns[df.isinf().any()].tolist()
        #     where_nan_columns_belong = ['log_normalizing_features' if column in log_normalizing_features else 'pct_normalizing_features' if column in pct_normalizing_features else 'normalizing_features' if column in normalizing_features else 'non_normalzing_features' for column in nan_columns]
        #     print_conditional(debug_statements, f'In this sample, inf values were found in the following columns:{inf_columns}->{where_nan_columns_belong}', 'red')
        #     samples_with_inf_values+=1
        #     continue
        if use_meta_features:
            if any(np.isnan(value) for value in MF_samples[i]) or any(
                    np.isinf(value) for value in MF_samples[i]) or None in MF_samples[i]:
                print_conditional(debug_statements, f'Meta features for sample {i} have NaN/Inf, skipping...:{MF_samples[i]}', 'red')
                samples_with_nan_values += 1
                continue
        if any(np.isnan(value) for value in y_samples[i]) or any(np.isinf(value) for value in y_samples[i]) or None in \
                y_samples[i]:
            print_conditional(debug_statements, f'Y targets for sample {i} have NaN/Inf, skipping...:{y_samples[i]}', 'red')
            samples_with_nan_values += 1
            continue

        X_sample = df.values.tolist()
        Y_data.append(y_samples[i])


        X_data.append(X_sample)

        X_data_for_zer_variance.append(df)
        if use_meta_features:
            MF_final.append(MF_samples[i])
        if show_data_analysis:
            this_obj = {}
            for column in df.columns:
                if column != 'timeframe' and column != 'coin':
                    this_obj[column] = df[column].values.tolist()
            this_obj['actual'] = y_samples[i]
            if is_first1:
                features_accuracy_df = pd.DataFrame([this_obj])
                is_first1 = False
            else:
                features_accuracy_df = uiui.append(features_accuracy_df, this_obj)

    if wanted_validation_n is not None and wanted_validation_n > 0:
        for i, df in enumerate(X_val_collected):
            if df.isna().any().any():
                print_conditional(debug_statements, f'Val df contains nan values, window_size: {window_size} (slipped in despite checks)',
                                  'red')
                samples_with_nan_values_val += 1
                continue
            # target_column_changes = df[target_name].values.tolist()

            YVAL_DATA.append(y_val_collected[i])
            X_val = df
            XVAL_DATA.append(X_val)
            if use_meta_features:
                MF_Val_final.append(MF_Val_collected[i])

    if show_data_analysis:
        ma.evaluate_features_with_mi_dcor_model(features_accuracy_df)
        ma.calculate_and_print_correlations_extended(features_accuracy_df)
        stacked_df = pd.concat(X_data_for_zer_variance, axis=0, ignore_index=True)
        feature_variances = stacked_df.var(axis=0)
        # Find columns with zero variance
        zero_variance_columns = feature_variances[feature_variances == 0].index.tolist()
        print_conditional(debug_statements, f"Columns with zero variance across all samples and time steps: {zero_variance_columns}",
                          'blue')
        if use_meta_features:
            alignment_scores_df, correlations_df = ma.calculate_alignment_and_correlation(meta_features_accuracy_df)
            # Print results
            print_conditional(debug_statements, "Alignment Scores:", 'green')
            print_conditional(debug_statements, alignment_scores_df, 'green')

            print_conditional(debug_statements, "Correlations:", 'green')
            print_conditional(debug_statements, correlations_df, 'green')
    print_conditional(debug_statements, f'General Info: \n\tReturning {len(X_data)} samples out of which none are nan','blue')

    return_obj = {}
    return_obj['X_DATA'] = X_data
    return_obj['Y_DATA'] = Y_data
    if use_meta_features:
        return_obj['MF_DATA'] = MF_final
    if request_features_names_in_order:
        return_obj['features_names_ordered'] = features_names
        if use_meta_features:
            return_obj['meta_features_ordered'] = meta_features_names
    if wanted_validation_n is not None and wanted_validation_n > 0:
        return_obj['X_VAL_DATA'] = XVAL_DATA
        return_obj['Y_VAL_DATA'] = YVAL_DATA
        if use_meta_features:
            return_obj['MF_VAL_DATA'] = MF_Val_final


    return return_obj

def temp_scale(X_data, Y_data, scaling_method='robust', Meta_Features=None, avoid=[]):
    x_scalers_list = []
    y_scalers_list = []
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    print(
        f'Each x sample has {window_size} timesteps, so for tsmixer output chunk len is  {output_chunk_length} [y len is {len(example_y)}]')
    # check for nans in the x,y,mf data
    x_nan_sample_counter = 0
    y_nan_sample_counter = 0
    if Meta_Features is not None:
        mf_nan_sample_counter = 0
    for sample in X_data:
        if np.isnan(sample).any() or np.isinf(sample).any():
            x_nan_sample_counter += 1
    for sample in Y_data:
        if np.isnan(sample).any() or np.isinf(sample).any():
            y_nan_sample_counter += 1
    if Meta_Features is not None:
        for sample in Meta_Features:
            if np.isnan(sample).any() or np.isinf(sample).any():
                mf_nan_sample_counter += 1
    if x_nan_sample_counter > 0:
        print(f'Found {x_nan_sample_counter} samples with NaN or Inf values in X_data. Please check your data.')
    if y_nan_sample_counter > 0:
        print(f'Found {y_nan_sample_counter} samples with NaN or Inf values in Y_data. Please check your data.')
    if Meta_Features is not None:
        if mf_nan_sample_counter > 0:
            print(
                f'Found {mf_nan_sample_counter} samples with NaN or Inf values in Meta_Features. Please check your data.')

    if Meta_Features:
        meta_scalers_list = []

    X_data = np.array(X_data)
    Y_data = np.array(Y_data)
    if Meta_Features:
        X_data, Y_data, Meta_Features = shuffle(X_data, Y_data, Meta_Features, random_state=42)
    else:
        X_data, Y_data = shuffle(X_data, Y_data, random_state=42)

    n_samples, seq_len, n_features = X_data.shape

    if scaling_method == 'yeo_johnson':
        X_reshaped = X_data.reshape(-1, n_features)
        Y_reshaped = Y_data.reshape(-1, 1)
        if 'X' not in avoid:
            scaler_X = PowerTransformer(method='yeo-johnson')
            X_transformed = scaler_X.fit_transform(X_reshaped)
            x_scalers_list.append(scaler_X)
        if 'Y' not in avoid:
            scaler_y = PowerTransformer(method='yeo-johnson')
            Y_transformed = scaler_y.fit_transform(Y_reshaped)
            y_scalers_list.append(scaler_y)

        if 'X' not in avoid:
            X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
        else:
            X_scaled = X_reshaped.reshape(n_samples, seq_len, n_features)

        if 'Y' not in avoid:
            Y_scaled = Y_transformed.reshape(Y_data.shape)
        else:
            Y_scaled = Y_reshaped.reshape(Y_data.shape)


        if Meta_Features:
            if 'MF' not in avoid:
                scaler_meta = PowerTransformer(method='yeo-johnson')
                Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
                meta_scalers_list.append(scaler_meta)




    # elif scaling_method == 'minmax':
    #     scaler_X = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X.fit_transform(X_data.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)
    #
    #     scaler_y = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y.fit_transform(Y_data)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    #     x_scalers_list.append(scaler_X)
    #     y_scalers_list.append(scaler_y)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    # elif scaling_method == 'minmax_yeo_johnson':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #
    #     scaler_X_yj = PowerTransformer(method='yeo-johnson')
    #     X_transformed = scaler_X_yj.fit_transform(X_reshaped)
    #
    #     scaler_y_yj = PowerTransformer(method='yeo-johnson')
    #     Y_transformed = scaler_y_yj.fit_transform(Y_reshaped)
    #
    #     X_transformed = X_transformed.reshape(n_samples, seq_len, n_features)
    #     Y_transformed = Y_transformed.reshape(Y_data.shape)
    #
    #     scaler_X_mm = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X_mm.fit_transform(X_transformed.reshape(-1, n_features)).reshape(n_samples, seq_len,
    #                                                                                         n_features)
    #
    #     scaler_y_mm = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y_mm.fit_transform(Y_transformed.reshape(-1, 1)).reshape(Y_data.shape)
    #
    #     if Meta_Features is not None:
    #         scaler_meta_yj = PowerTransformer(method='yeo-johnson')
    #         Meta_Features_yj = scaler_meta_yj.fit_transform(Meta_Features)
    #
    #         scaler_meta_mm = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta_mm.fit_transform(Meta_Features_yj)
    #
    #         meta_scalers_list.extend([scaler_meta_yj, scaler_meta_mm])
    #
    #     x_scalers_list.extend([scaler_X_yj, scaler_X_mm])
    #     y_scalers_list.extend([scaler_y_yj, scaler_y_mm])
    #
    #     warnings.warn(
    #         'Training used both Yeo-Johnson and MinMax scaling. Scalers lists contain Yeo-Johnson first, then MinMaxScaler.')
    #
    # elif scaling_method == 'raw':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #     X_scaled = X_reshaped
    #     Y_scaled = Y_reshaped
    #
    #     if Meta_Features is not None:
    #         Meta_Features_scaled = Meta_Features
    #         meta_scalers_list = []
    #     raise ValueError(f'No scale training is currently unsupported, please choose another...')


    elif scaling_method == 'robust':

        X_reshaped = X_data.reshape(-1, n_features)

        if 'X' not in avoid:
            scaler_X = RobustScaler()
            X_transformed = scaler_X.fit_transform(X_reshaped)
            X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
            x_scalers_list.append(scaler_X)
        else:
            X_scaled = X_reshaped.reshape(n_samples, seq_len, n_features)


        # Check the type and shape of Y_DATA and process accordingly

        print(f'Y_DATA shape: {Y_data.shape}')

        print(f'Y_DATA values type is: {type(Y_data[0])}')

        if len(Y_data.shape) == 3:  # Handle 3D Y_data

            print('Detected 3D structure in Y_DATA.')
            Y_flattened = Y_data.reshape(-1, Y_data.shape[-1])  # Flatten samples and sequence length, keep features
            if 'Y' not in avoid:
                scaler_y = RobustScaler()
                Y_transformed = scaler_y.fit_transform(Y_flattened)  # Scale the data
                y_scalers_list.append(scaler_y)

                # Y_scaled = Y_transformed.reshape(n_samples, seq_len, Y_data.shape[-1])  # Reshape back to original 3D shape
                # Correct reshaping of Y_transformed
                Y_scaled = Y_transformed.reshape(Y_data.shape)  # Reshape back to original shape
            else:
                Y_scaled = Y_flattened.reshape(Y_data.shape)



        elif len(Y_data.shape) == 2:  # Handle 2D Y_data

            print('Detected 2D structure in Y_DATA.')
            if 'Y' not in avoid:
                scaler_y = RobustScaler()

                Y_scaled = scaler_y.fit_transform(Y_data)  # Scale directly

                y_scalers_list.append(scaler_y)
            else:
                Y_scaled = Y_data


        else:  # Handle 1D or other unexpected cases

            print('Detected 1D or unexpected structure in Y_DATA.')
            if 'Y' not in avoid:
                scaler_y = RobustScaler()

                Y_scaled = scaler_y.fit_transform(np.array(Y_data).reshape(-1, 1)).flatten()  # Scale and flatten

                y_scalers_list.append(scaler_y)
            else:
                Y_scaled = Y_data

        if Meta_Features is not None:
            if 'MF' not in avoid:
                scaler_meta = RobustScaler()

                Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)

                meta_scalers_list.append(scaler_meta)
            else:
                Meta_Features_scaled = Meta_Features







    else:
        raise ValueError(
            f"scaling_method must be one of 'minmax_yeojohnson', 'minmax', or 'yeo_johnson'. Got {scaling_method}")

    obj = {}
    obj['scaling_technique_used'] = scaling_method
    obj[
        'comment'] = f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = meta_scalers_list if not 'MF' in avoid else None
        obj['MF_DATA_SCALED'] = Meta_Features_scaled
    obj['X_scalers'] = x_scalers_list if not 'X' in avoid else None
    obj['Y_scalers'] = y_scalers_list if not 'Y' in avoid else None
    obj['X_DATA_SCALED'] = X_scaled
    obj['Y_DATA_SCALED'] = Y_scaled

    return obj



def prepare_data_not_timeseries_for_pytorch_tft(X_data, Y_data, scaling_method='robust', Meta_Features=None, avoid_scaling_y=False):
    x_scalers_list = []
    y_scalers_list = []
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    print(
        f'Each x sample has {window_size} timesteps, so for tsmixer output chunk len is  {output_chunk_length} [y len is {len(example_y)}]')
    # check for nans in the x,y,mf data
    x_nan_sample_counter = 0
    y_nan_sample_counter = 0
    if Meta_Features is not None:
        mf_nan_sample_counter = 0
    for sample in X_data:
        if np.isnan(sample).any() or np.isinf(sample).any():
            x_nan_sample_counter += 1
    for sample in Y_data:
        try:
            if np.isnan(sample).any() or np.isinf(sample).any():
                y_nan_sample_counter += 1
        except Exception:
            try:
                if isinstance(sample[0], list) or isinstance(sample[0], tuple) or isinstance(sample[0], np.ndarray):
                    for value in sample:
                        if np.isnan(value).any() or np.isinf(value).any():
                            y_nan_sample_counter += 1
            except Exception as e:
                raise(f'Don\'t know whats inside the sample Y, got:\n{e}\n\n\nY sample was : {sample}')


    if Meta_Features is not None:
        for sample in Meta_Features:
            if np.isnan(sample).any() or np.isinf(sample).any():
                mf_nan_sample_counter += 1
    if x_nan_sample_counter > 0:
        print(f'Found {x_nan_sample_counter} samples with NaN or Inf values in X_data. Please check your data.')
    if y_nan_sample_counter > 0:
        print(f'Found {y_nan_sample_counter} samples with NaN or Inf values in Y_data. Please check your data.')
    if Meta_Features is not None:
        if mf_nan_sample_counter > 0:
            print(
                f'Found {mf_nan_sample_counter} samples with NaN or Inf values in Meta_Features. Please check your data.')

    if Meta_Features is not None:
        meta_scalers_list = []

    X_data = np.array(X_data)
    Y_data = np.array(Y_data)
    if Meta_Features is not None:
        X_data, Y_data, Meta_Features = shuffle(X_data, Y_data, Meta_Features, random_state=42)
    else:
        X_data, Y_data = shuffle(X_data, Y_data, random_state=42)

    n_samples, seq_len, n_features = X_data.shape

    # if scaling_method == 'yeo_johnson':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #
    #     scaler_X = PowerTransformer(method='yeo-johnson')
    #     X_transformed = scaler_X.fit_transform(X_reshaped)
    #
    #     scaler_y = PowerTransformer(method='yeo-johnson')
    #     Y_transformed = scaler_y.fit_transform(Y_reshaped)
    #
    #     X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
    #     Y_scaled = Y_transformed.reshape(Y_data.shape)
    #
    #     if Meta_Features:
    #         scaler_meta = PowerTransformer(method='yeo-johnson')
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    #     x_scalers_list.append(scaler_X)
    #     y_scalers_list.append(scaler_y)
    #
    # elif scaling_method == 'minmax':
    #     scaler_X = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X.fit_transform(X_data.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)
    #
    #     scaler_y = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y.fit_transform(Y_data)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    #     x_scalers_list.append(scaler_X)
    #     y_scalers_list.append(scaler_y)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    # elif scaling_method == 'minmax_yeo_johnson':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #
    #     scaler_X_yj = PowerTransformer(method='yeo-johnson')
    #     X_transformed = scaler_X_yj.fit_transform(X_reshaped)
    #
    #     scaler_y_yj = PowerTransformer(method='yeo-johnson')
    #     Y_transformed = scaler_y_yj.fit_transform(Y_reshaped)
    #
    #     X_transformed = X_transformed.reshape(n_samples, seq_len, n_features)
    #     Y_transformed = Y_transformed.reshape(Y_data.shape)
    #
    #     scaler_X_mm = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X_mm.fit_transform(X_transformed.reshape(-1, n_features)).reshape(n_samples, seq_len,
    #                                                                                         n_features)
    #
    #     scaler_y_mm = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y_mm.fit_transform(Y_transformed.reshape(-1, 1)).reshape(Y_data.shape)
    #
    #     if Meta_Features is not None:
    #         scaler_meta_yj = PowerTransformer(method='yeo-johnson')
    #         Meta_Features_yj = scaler_meta_yj.fit_transform(Meta_Features)
    #
    #         scaler_meta_mm = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta_mm.fit_transform(Meta_Features_yj)
    #
    #         meta_scalers_list.extend([scaler_meta_yj, scaler_meta_mm])
    #
    #     x_scalers_list.extend([scaler_X_yj, scaler_X_mm])
    #     y_scalers_list.extend([scaler_y_yj, scaler_y_mm])
    #
    #     warnings.warn(
    #         'Training used both Yeo-Johnson and MinMax scaling. Scalers lists contain Yeo-Johnson first, then MinMaxScaler.')
    #
    # elif scaling_method == 'raw':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #     X_scaled = X_reshaped
    #     Y_scaled = Y_reshaped
    #
    #     if Meta_Features is not None:
    #         Meta_Features_scaled = Meta_Features
    #         meta_scalers_list = []
    #     raise ValueError(f'No scale training is currently unsupported, please choose another...')

    if scaling_method == 'robust':

        X_reshaped = X_data.reshape(-1, n_features)

        scaler_X = RobustScaler()

        X_transformed = scaler_X.fit_transform(X_reshaped)

        X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)

        # Check the type and shape of Y_DATA and process accordingly

        print(f'Y_DATA shape: {Y_data.shape}')

        print(f'Y_DATA values type is: {type(Y_data[0])}')

        if len(Y_data.shape) == 3:  # Handle 3D Y_data

            print('Detected 3D structure in Y_DATA.')

            Y_flattened = Y_data.reshape(-1, Y_data.shape[-1])  # Flatten samples and sequence length, keep features

            scaler_y = RobustScaler()
            if not avoid_scaling_y:
                Y_transformed = scaler_y.fit_transform(Y_flattened)  # Scale the data
            else:
                Y_transformed = Y_flattened
            # Y_scaled = Y_transformed.reshape(n_samples, seq_len, Y_data.shape[-1])  # Reshape back to original 3D shape
            # Correct reshaping of Y_transformed
            Y_scaled = Y_transformed.reshape(Y_data.shape)  # Reshape back to original shape
            y_scalers_list.append(scaler_y if not avoid_scaling_y else None)

        elif len(Y_data.shape) == 2:  # Handle 2D Y_data

            print('Detected 2D structure in Y_DATA.')

            scaler_y = RobustScaler()
            if not avoid_scaling_y:
                Y_scaled = scaler_y.fit_transform(Y_data)  # Scale directly
            else:
                Y_scaled = Y_data
            y_scalers_list.append(scaler_y if not avoid_scaling_y else None)

        else:  # Handle 1D or other unexpected cases

            print('Detected 1D or unexpected structure in Y_DATA.')

            scaler_y = RobustScaler()
            if not avoid_scaling_y:
                Y_scaled = scaler_y.fit_transform(np.array(Y_data).reshape(-1, 1)).flatten()  # Scale and flatten
            else:
                Y_scaled = np.array(Y_data).reshape(-1, 1).flatten()
            y_scalers_list.append(scaler_y if not avoid_scaling_y else None)

        if Meta_Features is not None:
            scaler_meta = RobustScaler()

            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)

            meta_scalers_list.append(scaler_meta)

        x_scalers_list.append(scaler_X)

        y_scalers_list.append(scaler_y if not avoid_scaling_y else None)


    else:
        raise ValueError(
            f"scaling_method must be one of 'minmax_yeojohnson', 'minmax', or 'yeo_johnson'. Got {scaling_method}")

    obj = {}
    obj['scaling_technique_used'] = scaling_method
    obj[
        'comment'] = f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = meta_scalers_list
    obj['X_scalers'] = x_scalers_list
    obj['Y_scalers'] = y_scalers_list
    obj['X_scaled'] = X_scaled
    obj['Y_scaled'] = Y_scaled
    obj['MF_scaled'] = Meta_Features_scaled if Meta_Features is not None else None
    return obj




def scale_data_partially(
        batch_array,
        what='X',  # 'X', 'Y', or 'MF'
        scaler=None,  # Optionally pass existing RobustScaler to continue fitting/transforming
        scaling_method='robust',
        avoid_scaling_y=False
):
    """
    Scale a batch array according to 'what' using robust scaling logic as in your original code.

    Returns: scaled_array, scaler_used
    """
    if what == 'Y' and avoid_scaling_y:
        # Optionally skip scaling for Y
        return batch_array, None

    # ---- Only support 'robust' for now ----
    if scaling_method.lower() != 'robust':
        raise ValueError("Only 'robust' scaling_method supported in this version.")

    arr = batch_array
    # For X & MF: always treat as 3D or 2D
    # For Y, shape may be 1D, 2D, or 3D, so logic will branch as in your original code

    # === X or MF (assume [n_samples, seq_len, n_features] or [n_samples, n_meta_feats]) ===
    if what in ['X', 'MF']:
        if arr.ndim == 3:
            n_samples, seq_len, n_features = arr.shape
            arr_reshaped = arr.reshape(-1, n_features)
        elif arr.ndim == 2:
            # MF: [n_samples, n_meta_feats]
            arr_reshaped = arr
        else:
            raise ValueError(f"Unsupported {what} shape: {arr.shape}")

        if scaler is None:
            scaler = RobustScaler()
            arr_trans = scaler.fit_transform(arr_reshaped)
        else:
            scaler.partial_fit(arr_reshaped)
            arr_trans = scaler.transform(arr_reshaped)

        # Reshape back if needed
        if what == 'X' and arr.ndim == 3:
            arr_scaled = arr_trans.reshape(arr.shape)
        else:
            arr_scaled = arr_trans
        return arr_scaled, scaler

    # === Y (can be [n_samples, output_chunk, targets], [n_samples, targets], or [n_samples]) ===
    elif what == 'Y':
        # Print type info for debugging (as in your code, can remove in production)
        print(f'Y_DATA shape: {arr.shape}')
        print(f'Y_DATA values type is: {type(arr[0])}')

        if arr.ndim == 3:
            # Case: [n_samples, seq_len or output_chunk, n_targets]
            print('Detected 3D structure in Y_DATA.')
            n_samples, seq_len, n_targets = arr.shape
            arr_reshaped = arr.reshape(-1, n_targets)
            if scaler is None:
                scaler = RobustScaler()
                arr_trans = scaler.fit_transform(arr_reshaped)
            else:
                scaler.partial_fit(arr_reshaped)
                arr_trans = scaler.transform(arr_reshaped)
            arr_scaled = arr_trans.reshape(arr.shape)
            return arr_scaled, scaler

        elif arr.ndim == 2:
            # Case: [n_samples, n_targets]
            print('Detected 2D structure in Y_DATA.')
            if scaler is None:
                scaler = RobustScaler()
                arr_scaled = scaler.fit_transform(arr)
            else:
                scaler.partial_fit(arr)
                arr_scaled = scaler.transform(arr)
            return arr_scaled, scaler

        else:
            # 1D or other unexpected case ([n_samples])
            print('Detected 1D or unexpected structure in Y_DATA.')
            arr_reshaped = np.array(arr).reshape(-1, 1)
            if scaler is None:
                scaler = RobustScaler()
                arr_trans = scaler.fit_transform(arr_reshaped).flatten()
            else:
                scaler.partial_fit(arr_reshaped)
                arr_trans = scaler.transform(arr_reshaped).flatten()
            arr_scaled = arr_trans
            return arr_scaled, scaler

    else:
        raise ValueError(f"Unknown value of 'what': {what}")


def scale_data(DMO_OBJ: DMO.DescriptiveModelObject):
    x_scalers_list = []
    y_scalers_list = []
    X_data = DMO_OBJ.X_samples
    Y_data = DMO_OBJ.Y_samples
    if DMO_OBJ.data_preparation_object['using_meta_features']:
        Meta_Features = DMO_OBJ.MF_samples
    if len(X_data) == 0 or len(Y_data) == 0:
        raise ValueError("X_data and Y_data must not be empty.")
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    print(
        f'Each x sample has {window_size} timesteps, so for tsmixer output chunk len is  {output_chunk_length} [y len is {len(example_y)}]')
    # check for nans in the x,y,mf data
    x_nan_sample_counter = 0
    y_nan_sample_counter = 0
    if DMO_OBJ.data_preparation_object['using_meta_features']:
        mf_nan_sample_counter = 0
    for sample in X_data:
        if np.isnan(sample).any() or np.isinf(sample).any():
            x_nan_sample_counter += 1
    for sample in Y_data:
        try:
            if np.isnan(sample).any() or np.isinf(sample).any():
                y_nan_sample_counter += 1
        except Exception:
            try:
                if isinstance(sample[0], list) or isinstance(sample[0], tuple) or isinstance(sample[0], np.ndarray):
                    for value in sample:
                        if np.isnan(value).any() or np.isinf(value).any():
                            y_nan_sample_counter += 1
            except Exception as e:
                raise(f'Don\'t know whats inside the sample Y, got:\n{e}\n\n\nY sample was : {sample}')


    if DMO_OBJ.data_preparation_object['using_meta_features']:
        for sample in Meta_Features:
            if np.isnan(sample).any() or np.isinf(sample).any():
                mf_nan_sample_counter += 1
    if x_nan_sample_counter > 0:
        print(f'Found {x_nan_sample_counter} samples with NaN or Inf values in X_data. Please check your data.')
    if y_nan_sample_counter > 0:
        print(f'Found {y_nan_sample_counter} samples with NaN or Inf values in Y_data. Please check your data.')
    if DMO_OBJ.data_preparation_object['using_meta_features']:
        if mf_nan_sample_counter > 0:
            print(
                f'Found {mf_nan_sample_counter} samples with NaN or Inf values in Meta_Features. Please check your data.')

    if DMO_OBJ.data_preparation_object['using_meta_features']:
        meta_scalers_list = []

    X_data = np.array(X_data)
    Y_data = np.array(Y_data)
    if DMO_OBJ.data_preparation_object['using_meta_features']:
        X_data, Y_data, Meta_Features = shuffle(X_data, Y_data, Meta_Features, random_state=DMO_OBJ.train_parameters['random_state'])
    else:
        X_data, Y_data = shuffle(X_data, Y_data, random_state=DMO_OBJ.train_parameters['random_state'])

    n_samples, seq_len, n_features = X_data.shape

    # if scaling_method == 'yeo_johnson':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #
    #     scaler_X = PowerTransformer(method='yeo-johnson')
    #     X_transformed = scaler_X.fit_transform(X_reshaped)
    #
    #     scaler_y = PowerTransformer(method='yeo-johnson')
    #     Y_transformed = scaler_y.fit_transform(Y_reshaped)
    #
    #     X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
    #     Y_scaled = Y_transformed.reshape(Y_data.shape)
    #
    #     if Meta_Features:
    #         scaler_meta = PowerTransformer(method='yeo-johnson')
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    #     x_scalers_list.append(scaler_X)
    #     y_scalers_list.append(scaler_y)
    #
    # elif scaling_method == 'minmax':
    #     scaler_X = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X.fit_transform(X_data.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)
    #
    #     scaler_y = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y.fit_transform(Y_data)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    #     x_scalers_list.append(scaler_X)
    #     y_scalers_list.append(scaler_y)
    #
    #     if Meta_Features is not None:
    #         scaler_meta = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)
    #         meta_scalers_list.append(scaler_meta)
    #
    # elif scaling_method == 'minmax_yeo_johnson':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #
    #     scaler_X_yj = PowerTransformer(method='yeo-johnson')
    #     X_transformed = scaler_X_yj.fit_transform(X_reshaped)
    #
    #     scaler_y_yj = PowerTransformer(method='yeo-johnson')
    #     Y_transformed = scaler_y_yj.fit_transform(Y_reshaped)
    #
    #     X_transformed = X_transformed.reshape(n_samples, seq_len, n_features)
    #     Y_transformed = Y_transformed.reshape(Y_data.shape)
    #
    #     scaler_X_mm = MinMaxScaler(feature_range=(0, 1))
    #     X_scaled = scaler_X_mm.fit_transform(X_transformed.reshape(-1, n_features)).reshape(n_samples, seq_len,
    #                                                                                         n_features)
    #
    #     scaler_y_mm = MinMaxScaler(feature_range=(0, 1))
    #     Y_scaled = scaler_y_mm.fit_transform(Y_transformed.reshape(-1, 1)).reshape(Y_data.shape)
    #
    #     if Meta_Features is not None:
    #         scaler_meta_yj = PowerTransformer(method='yeo-johnson')
    #         Meta_Features_yj = scaler_meta_yj.fit_transform(Meta_Features)
    #
    #         scaler_meta_mm = MinMaxScaler(feature_range=(0, 1))
    #         Meta_Features_scaled = scaler_meta_mm.fit_transform(Meta_Features_yj)
    #
    #         meta_scalers_list.extend([scaler_meta_yj, scaler_meta_mm])
    #
    #     x_scalers_list.extend([scaler_X_yj, scaler_X_mm])
    #     y_scalers_list.extend([scaler_y_yj, scaler_y_mm])
    #
    #     warnings.warn(
    #         'Training used both Yeo-Johnson and MinMax scaling. Scalers lists contain Yeo-Johnson first, then MinMaxScaler.')
    #
    # elif scaling_method == 'raw':
    #     X_reshaped = X_data.reshape(-1, n_features)
    #     Y_reshaped = Y_data.reshape(-1, 1)
    #     X_scaled = X_reshaped
    #     Y_scaled = Y_reshaped
    #
    #     if Meta_Features is not None:
    #         Meta_Features_scaled = Meta_Features
    #         meta_scalers_list = []
    #     raise ValueError(f'No scale training is currently unsupported, please choose another...')

    if DMO_OBJ.data_preparation_object['scaling_method'] == 'robust':

        X_reshaped = X_data.reshape(-1, n_features)

        scaler_X = RobustScaler()

        X_transformed = scaler_X.fit_transform(X_reshaped)

        X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)

        # Check the type and shape of Y_DATA and process accordingly

        print(f'Y_DATA shape: {Y_data.shape}')

        print(f'Y_DATA values type is: {type(Y_data[0])}')

        if len(Y_data.shape) == 3:  # Handle 3D Y_data

            print('Detected 3D structure in Y_DATA.')

            Y_flattened = Y_data.reshape(-1, Y_data.shape[-1])  # Flatten samples and sequence length, keep features

            scaler_y = RobustScaler()
            if  DMO_OBJ.data_preparation_object['scale_y_data']:
                Y_transformed = scaler_y.fit_transform(Y_flattened)  # Scale the data
            else:
                Y_transformed = Y_flattened
            # Y_scaled = Y_transformed.reshape(n_samples, seq_len, Y_data.shape[-1])  # Reshape back to original 3D shape
            # Correct reshaping of Y_transformed
            Y_scaled = Y_transformed.reshape(Y_data.shape)  # Reshape back to original shape
            y_scalers_list.append(scaler_y if DMO_OBJ.data_preparation_object['scale_y_data'] else None)

        elif len(Y_data.shape) == 2:  # Handle 2D Y_data

            print('Detected 2D structure in Y_DATA.')

            scaler_y = RobustScaler()
            if DMO_OBJ.data_preparation_object['scale_y_data']:
                Y_scaled = scaler_y.fit_transform(Y_data)  # Scale directly
            else:
                Y_scaled = Y_data
            y_scalers_list.append(scaler_y if DMO_OBJ.data_preparation_object['scale_y_data'] else None)

        else:  # Handle 1D or other unexpected cases

            print('Detected 1D or unexpected structure in Y_DATA.')

            scaler_y = RobustScaler()
            if DMO_OBJ.data_preparation_object['scale_y_data']:
                Y_scaled = scaler_y.fit_transform(np.array(Y_data).reshape(-1, 1)).flatten()  # Scale and flatten
            else:
                Y_scaled = np.array(Y_data).reshape(-1, 1).flatten()
            y_scalers_list.append(scaler_y if DMO_OBJ.data_preparation_object['scale_y_data'] else None)

        if Meta_Features is not None:
            scaler_meta = RobustScaler()

            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features)

            meta_scalers_list.append(scaler_meta)

        x_scalers_list.append(scaler_X)

        y_scalers_list.append(scaler_y if DMO_OBJ.data_preparation_object['scale_y_data'] else None)


    else:
        raise ValueError(
            f"scaling_method must be one of 'minmax_yeojohnson', 'minmax', or 'yeo_johnson'. Got {DMO_OBJ.data_preparation_object['scaling_method']}")

    DMO_OBJ.add_scaled_samples(X_scaled, Y_scaled, Meta_Features_scaled if DMO_OBJ.data_preparation_object['using_meta_features'] else None,)
    obj = {}
    obj['scaling_technique_used'] = DMO_OBJ.data_preparation_object['scaling_method']
    obj[
        'comment'] = f'Nothing special' if DMO_OBJ.data_preparation_object['scaling_method'] != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = meta_scalers_list
    obj['X_scalers'] = x_scalers_list
    obj['Y_scalers'] = y_scalers_list
    obj['X_scaled'] = X_scaled
    obj['Y_scaled'] = Y_scaled
    obj['MF_scaled'] = Meta_Features_scaled if DMO_OBJ.data_preparation_object['using_meta_features']  else None
    return obj


def scale_data_train_tsmixert_core_memory_efficient_temp_till_its_moven_to_scaling_techniques(
        target_paths: list,
        scaling_method: str = 'robust',
        scaler=None,
        x_as_static: list = None
    ) -> (list, object):

    x_as_static = x_as_static or []
    if scaling_method.lower() == "robust":

        # -----------------------------
        # PARTIAL FIT (remove static cols)
        # -----------------------------
        x_scaler = CustomRobustScaler() if scaler is None else scaler
        x_scaler.partial_fit(
            target_paths,
            desc="Fitting robust scaler" + ("[continued fitting]" if scaler is not None else ""),
            x_as_static=x_as_static
        )

        # -----------------------------
        # TRANSFORM EACH FILE
        # -----------------------------
        pbar = tqdm(
            total=len(target_paths),
            desc='Scaling data batches (robust)' + ("[continued fitting]" if scaler is not None else "")
        )

        for i, xp in enumerate(target_paths):
            X = np.load(xp)
            print(f"X before scale: {X.shape}")

            if x_as_static is not None and len(x_as_static) > 0:
                # Determine dynamic + static columns
                dyn_cols = [c for c in range(X.shape[-1]) if c not in x_as_static]
                static_cols = x_as_static

                # Slice correctly (2D or 3D)
                X_dyn = X[..., dyn_cols]
                X_static = X[..., static_cols] if static_cols else None

                # Scale dynamic only
                X_dyn_scaled = x_scaler.transform(X_dyn)

                # Rebuild full matrix
                X_scaled = np.zeros_like(X, dtype=np.float32)
                X_scaled[..., dyn_cols] = X_dyn_scaled
                if static_cols:
                    X_scaled[..., static_cols] = X_static
            else:
                X_scaled = x_scaler.transform(X)

            print(f"X after scale: {X_scaled.shape}")

            # Save
            scaled_path = xp.replace('.npy', '_scaled.npy')
            np.save(scaled_path, X_scaled)
            os.remove(xp)
            target_paths[i] = scaled_path
            pbar.update(1)

        pbar.close()

    else:
        # other scaling
        if scaler is not None:
            raise ValueError(
                f"configured for robust scaling only, got scaler and scaling_method {scaling_method}"
            )
        # fallback logic unchanged
        x_scaler = None
        pbar = tqdm(total=len(target_paths), desc='Scaling data batches')

        for i, xp in enumerate(target_paths):
            X = np.load(xp)
            X_scaled, x_scaler = scale_data_partially(
                X, what='X', scaler=x_scaler, scaling_method=scaling_method
            )
            scaled_path = xp.replace('.npy', '_scaled.npy')
            np.save(scaled_path, X_scaled)
            os.remove(xp)
            target_paths[i] = scaled_path
            pbar.update(1)

        pbar.close()

    return target_paths, (x_scaler if scaler is None else scaler)




#TODO: from previous version leftovers: if something breaks use this in the train core memory efficient instead of calling the baove fucntion

# # --- X scaling ---
#     if scaling_method.lower() == "robust":
#         x_scaler = CustomRobustScaler()
#         x_scaler.partial_fit(x_paths, desc="Fitting robust scaler for X")
#         pbar = tqdm(total=len(x_paths), desc='Scaling X data batches (robust)')
#         for i, xp in enumerate(x_paths):
#             X = np.load(xp)
#             print(f'X before scale: {X.shape}')
#             X_scaled = x_scaler.transform(X)
#             print(f'X after scale: {X_scaled.shape}')
#             scaled_path = xp.replace('.npy', '_scaled.npy')
#             np.save(scaled_path, X_scaled)
#             os.remove(xp)
#             x_paths[i] = scaled_path
#             pbar.update(1)
#         pbar.close()
#     else:
#         x_scaler = None
#         pbar = tqdm(total=len(x_paths), desc='Scaling X data batches')
#         for i, xp in enumerate(x_paths):
#             X = np.load(xp)
#             X_scaled, x_scaler = DataPreparation.scale_data_partially(
#                 X, what='X', scaler=x_scaler, scaling_method=scaling_method
#             )
#             scaled_path = xp.replace('.npy', '_scaled.npy')
#             np.save(scaled_path, X_scaled)
#             os.remove(xp)
#             x_paths[i] = scaled_path
#             pbar.update(1)
#         pbar.close()
#
#     # --- Y scaling ---
#     if scaling_method.lower() == "robust" and not avoid_scaling_y:
#         y_scaler = CustomRobustScaler()
#         y_scaler.partial_fit(y_paths, desc="Fitting robust scaler for Y")
#         pbar = tqdm(total=len(y_paths), desc='Scaling Y data batches (robust)')
#         for i, yp in enumerate(y_paths):
#             Y = np.load(yp)
#             print(f'Y before scale: {Y.shape}')
#             Y_scaled = y_scaler.transform(Y)
#             print(f'Y after scale: {Y_scaled.shape}')
#             scaled_path = yp.replace('.npy', '_scaled.npy')
#             np.save(scaled_path, Y_scaled)
#             os.remove(yp)
#             y_paths[i] = scaled_path
#             pbar.update(1)
#         pbar.close()
#     elif not avoid_scaling_y:
#         y_scaler = None
#         pbar = tqdm(total=len(y_paths), desc='Scaling Y data batches')
#         for i, yp in enumerate(y_paths):
#             Y = np.load(yp)
#             Y_scaled, y_scaler = DataPreparation.scale_data_partially(
#                 Y, what='Y', scaler=y_scaler, scaling_method=scaling_method, avoid_scaling_y=avoid_scaling_y
#             )
#             scaled_path = yp.replace('.npy', '_scaled.npy')
#             np.save(scaled_path, Y_scaled)
#             os.remove(yp)
#             y_paths[i] = scaled_path
#             pbar.update(1)
#         pbar.close()
# if scaling_method.lower() == "robust":
#     mf_scaler = CustomRobustScaler()
#     mf_scaler.partial_fit(mf_paths, desc="Fitting robust scaler for MF")
#     pbar = tqdm(total=len(mf_paths), desc='Scaling MF data batches (robust)')
#     for i, mfp in enumerate(mf_paths):
#         MF = np.load(mfp)
#         print(f'MF before scale: {MF.shape}')
#         MF_scaled = mf_scaler.transform(MF)
#         print(f'MF after scale: {MF_scaled.shape}')
#         scaled_path = mfp.replace('.npy', '_scaled.npy')
#         np.save(scaled_path, MF_scaled)
#         os.remove(mfp)
#         mf_paths[i] = scaled_path
#         pbar.update(1)
#     pbar.close()
# else:
#     mf_scaler = None
#     pbar = tqdm(total=len(mf_paths), desc='Scaling MF data batches')
#     for i, mfp in enumerate(mf_paths):
#         MF = np.load(mfp)
#         MF_scaled, mf_scaler = DataPreparation.scale_data_partially(
#             MF, what='MF', scaler=mf_scaler, scaling_method=scaling_method
#         )
#         scaled_path = mfp.replace('.npy', '_scaled.npy')
#         np.save(scaled_path, MF_scaled)
#         os.remove(mfp)
#         mf_paths[i] = scaled_path
#         pbar.update(1)
#     pbar.close()




def prepare_timeseries_without_scaling(X_data, Y_data, Meta_Features=None):
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    n_samples, seq_len, n_features = X_data.shape
    # Create TimeSeries objects
    if Meta_Features is not None:
        train_series = []
        for i in range(n_samples):
            ts = TimeSeries.from_values(np.array(Y_data[i]))
            # Convert the static covariates for sample i to a DataFrame with one row
            static_cov_df = pd.DataFrame(Meta_Features[i].reshape(1, -1),
                                         columns=[f"meta_feat_{j}" for j in range(Meta_Features.shape[1])])

            # Attach static covariates to the TimeSeries
            ts = ts.with_static_covariates(static_cov_df)

            train_series.append(ts)
    else:
        train_series = [TimeSeries.from_values(Y_data[i]) for i in range(n_samples)]

    past_covariates = [TimeSeries.from_values(X_data[i]) for i in range(n_samples)]


    return past_covariates, train_series


def prepare_timeseries_without_scaling_with_groupping_params(
    X_data, Y_data, Meta_Features=None, groupping_params=[]
):


    if len(groupping_params) == 0:
        # Fallback to basic preparation if no grouping params specified
        return prepare_timeseries_without_scaling(X_data, Y_data, Meta_Features=Meta_Features)

    n_samples = len(X_data)
    train_series = []
    past_covariates = []

    for i in range(n_samples):
        x_sample = X_data[i]
        if x_sample.ndim == 3 and x_sample.shape[0] == 1:
            x_sample = x_sample.squeeze(0)  # shape -> (seq_len, features)

        seq_len = x_sample.shape[0]

        # List to hold constant values of grouping params for this sample
        groupping_seqs = []

        # Check each grouping param for constancy and extract the single value
        for idx in groupping_params:
            print(f'for sample {i} checking grouping param at index {idx}')

            temp = x_sample[:, idx]
            if not np.all(temp == temp[0]):
                raise ValueError(
                    f"Sample {i}: grouping param at index {idx} not constant over time"
                )
            else:
                groupping_seqs.append(temp[0])
                # print(f'\tGroup accepted for sample {i} param idx {idx} val {temp[0]}')

        # Remove grouping columns from features
        x_features = np.delete(x_sample, groupping_params, axis=1)

        # Add Meta_Features columns repeated for all time steps if given
        if Meta_Features is not None:
            meta_repeated = np.repeat(Meta_Features[i].reshape(1, -1), seq_len, axis=0)
            x_features = np.concatenate((x_features, meta_repeated), axis=1)

        # Build static covariates dict from grouping params and their extracted values
        static_cov_dict = {
            f"param_{idx}": [val] for idx, val in zip(groupping_params, groupping_seqs)
        }

        static_cov_df = pd.DataFrame(static_cov_dict) if static_cov_dict else None

        # Create TimeSeries for target with static covariates
        ts = TimeSeries.from_values(Y_data[i])
        if static_cov_df is not None:
            ts = ts.with_static_covariates(static_cov_df)

        train_series.append(ts)
        past_covariates.append(TimeSeries.from_values(x_features))

    return past_covariates, train_series

def prepare_timeseries_without_scaling_single_oh_im_single_f_couples(X_sample, Y_sample, MF_sample=None):
    window_size = len(X_sample)
    output_chunk_length = len(Y_sample) - window_size
    if X_sample.ndim == 3 :
        if X_sample.shape[0] > 1:
            raise ValueError(f'DataPreparation:\n\tprepare_timeseries_without_scaling_single_oh_im_single_f_couples:\n\texpects one sample at a time not many')
        if X_sample.shape[0] == 1:
            X_sample = X_sample.squeeze(0)  # shape -> (seq_len, features)

    seq_len, n_features = X_sample.shape
    # Create TimeSeries objects
    if MF_sample is not None:
        target_series = TimeSeries.from_values(np.array(Y_sample))
        # Convert the static covariates for sample i to a DataFrame with one row
        static_cov_df = pd.DataFrame(MF_sample.reshape(1, -1),
                                     columns=[f"meta_feat_{j}" for j in range(MF_sample.shape[1])])

        # Attach static covariates to the TimeSeries
        target_series = target_series.with_static_covariates(static_cov_df)

    else:
        target_series = TimeSeries.from_values(Y_sample)

    past_covariates = TimeSeries.from_values(X_sample)

    return past_covariates, target_series

def prepare_timeseries_without_scaling_with_groupping_params_single_oh_im_single_f_couples(X_sample, Y_sample, MF_sample=None, groupping_params=[]):

    if len(groupping_params) == 0:
        # Fallback to basic preparation if no grouping params specified
        return prepare_timeseries_without_scaling_single_oh_im_single_f_couples(X_sample, Y_sample, MF_sample=MF_sample)
    if not isinstance(groupping_params, tuple) or not isinstance(groupping_params, list):
        groupping_params = [x for x in list(groupping_params)]
    if X_sample.ndim == 3 :
        if X_sample.shape[0] > 1:
            raise ValueError(f'DataPreparation:\n\tprepare_timeseries_without_scaling_with_groupping_params_single:\n\texpects one sample at a time not many')
        if X_sample.shape[0] == 1:
            X_sample = X_sample.squeeze(0)  # shape -> (seq_len, features)


    seq_len = X_sample.shape[0]
    # List to hold constant values of grouping params for this sample
    groupping_seqs = []
    # Check each grouping param for constancy and extract the single value
    for idx in groupping_params:
        temp = X_sample[:, idx]
        if not np.all(temp == temp[0]):
            raise ValueError(
                f"DataPreparation:\n\tprepare_timeseries_without_scaling_with_groupping_params_single:\n\tgrouping param at index {idx} not constant over time"
            )
        else:
            groupping_seqs.append(temp[0])
            # print(f'\tGroup accepted for sample {i} param idx {idx} val {temp[0]}')

    # Remove grouping columns from features
    x_features = np.delete(X_sample, groupping_params, axis=1)
    # Add Meta_Features columns repeated for all time steps if given
    if MF_sample is not None:
        meta_repeated = np.repeat(MF_sample.reshape(1, -1), seq_len, axis=0)
        x_features = np.concatenate((x_features, meta_repeated), axis=1)

    # Build static covariates dict from grouping params and their extracted values
    static_cov_dict = {
        f"param_{idx}": [val] for idx, val in zip(groupping_params, groupping_seqs)
    }
    static_cov_df = pd.DataFrame(static_cov_dict) if static_cov_dict else None

    # Create TimeSeries for target with static covariates
    target_series = TimeSeries.from_values(Y_sample)
    if static_cov_df is not None:
        target_series = target_series.with_static_covariates(static_cov_df)
    past_covariates = TimeSeries.from_values(x_features)
    return past_covariates, target_series

def prepare_timeseries_for_darts_models(X_data, Y_data, scaling_method='robust', Meta_Features=None, avoid_scaling_y=False):
    example_x = X_data[0]
    window_size = len(example_x)
    example_y = Y_data[0]
    output_chunk_length = len(example_y) - window_size
    n_samples, seq_len, n_features = X_data.shape
    robj = prepare_data_not_timeseries_for_pytorch_tft(X_data, Y_data, scaling_method='robust', Meta_Features=Meta_Features, avoid_scaling_y=avoid_scaling_y)
    X_scaled = robj['X_scaled']
    Y_scaled = robj['Y_scaled']
    if Meta_Features is not None:
        Meta_Features_scaled = robj['MF_scaled']
    else:
        Meta_Features_scaled = None
    # Create TimeSeries objects
    if Meta_Features_scaled is not None:
        train_series = []
        for i in range(n_samples):
            ts = TimeSeries.from_values(np.array(Y_scaled[i]))
            # Convert the static covariates for sample i to a DataFrame with one row
            static_cov_df = pd.DataFrame(Meta_Features_scaled[i].reshape(1, -1),
                                         columns=[f"meta_feat_{j}" for j in range(Meta_Features_scaled.shape[1])])

            # Attach static covariates to the TimeSeries
            ts = ts.with_static_covariates(static_cov_df)
            train_series.append(ts)
    else:
        train_series = [TimeSeries.from_values(Y_scaled[i]) for i in range(n_samples)]

    past_covariates = [TimeSeries.from_values(X_scaled[i]) for i in range(n_samples)]

    print(f'SCALED X EXAMPLE: {X_scaled[0][0]}')
    print(f'SCALED Y EXAMPLE: {Y_scaled[0]}')
    if Meta_Features is not None:
        print(f'SCALED MF: {Meta_Features_scaled[0]}')
    obj = {}

    obj['scaling_technique_used'] = scaling_method
    obj['comment']= f'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm'
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = robj['meta_features_scalers']
    obj['X_scalers'] = robj['X_scalers']
    obj['Y_scalers'] = robj['Y_scalers']
    obj['past_covariates'] = past_covariates
    obj['train_series'] = train_series
    return obj


def prepare_data_final(dfs, DataPreparationObject: DMO.DescriptiveModelObject, debug_statements=True):
    log_normalizing_features = DataPreparationObject.data_preparation_object['features_normalization']['log']
    pct_normalizing_features = DataPreparationObject.data_preparation_object['features_normalization']['pct']
    normalizing_features = log_normalizing_features + pct_normalizing_features
    columns_to_drop = DataPreparationObject.data_preparation_object['features_normalization']['features_to_drop']
    request_features_names_in_order = DataPreparationObject.data_preparation_object['request_features_names_in_order']
    show_data_analysis = DataPreparationObject.data_preparation_object['show_data_analysis']
    step = DataPreparationObject.data_preparation_object['step']
    wanted_validation = DataPreparationObject.train_parameters['wanted_validation'] if DataPreparationObject.model_to_use not in ['BILSTMAT'] else None
    use_meta_features = DataPreparationObject.data_preparation_object['using_meta_features']
    request_copy_with_extended_targets = True if DataPreparationObject.sequential_output == 'sequential' else False
    window_size = DataPreparationObject.data_preparation_object['window_size']
    output_chunk = DataPreparationObject.data_preparation_object['output_chunk_size']
    normalize_per_sample = DataPreparationObject.data_preparation_object['normalize_per_sample']

    return prepare_data_hedge(dfs=dfs,
                              log_normalizing_features=log_normalizing_features,
                              pct_normalizing_features=pct_normalizing_features,
                              normalizing_features=normalizing_features,
                              request_features_names_in_order=request_features_names_in_order,
                              show_data_analysis=show_data_analysis,
                              step=step,
                              wanted_validation=wanted_validation,
                              use_meta_features=use_meta_features,
                              request_copy_with_extended_targets=request_copy_with_extended_targets,
                              window_size=window_size,
                              output_chunk=output_chunk,
                              normalize_per_sample=normalize_per_sample,
                              debug_statements=debug_statements,
                              columns_to_drop=columns_to_drop,
    )


def phi_custom(y):
    """
    Custom relevance function for smogn.
    y: numpy array of targets
    Returns an array of same length with relevance scores between 0 and 1.
    """
    relevance = np.zeros_like(y, dtype=float)
    # Your specific thresholds and relevance scores (example):
    relevance[y >= 2.0] = 1.0      # Highest relevance for 2.0+
    relevance[(y >= 1.5) & (y < 2.0)] = 0.9
    relevance[(y >= 1.0) & (y < 1.5)] = 0.7
    relevance[(y >= 0.75) & (y < 1.0)] = 0.5
    relevance[(y >= 0.5) & (y < 0.75)] = 0.3
    relevance[y == 0.0] = 0.0     # No relevance for zeros (or low)
    return relevance

def bin_targets(y_resampled_first_dim, key_targets):
    """
    Inputs:
    - y_resampled_first_dim: np.array, shape (n_samples,), continuous target values
    - key_targets: np.array of values to bin to

    Returns:
    - binned_targets: np.array of same shape, mapped to nearest key_targets
    """
    binned = np.array([key_targets[np.argmin(np.abs(target - key_targets))] for target in y_resampled_first_dim])
    return binned


def SmOtE(X_DATA, Y_DATA, MF_DATA=None):
    import numpy as np
    import pandas as pd
    import smogn

    n_samples, seq_len, n_features = np.array(X_DATA).shape
    _, y_seq_len, y_targets = np.array(Y_DATA).shape

    if MF_DATA is not None:
        n_meta_features = np.array(MF_DATA).shape[1]

    print(f"Original samples: {n_samples}")

    # Flatten sequence features for tabular format
    X_flat = np.array(X_DATA).reshape(n_samples, seq_len * n_features)
    Y_array = np.array(Y_DATA)
    # Extract first timestep, first target for oversampling target vector
    Y_flat = Y_array[:, 0, 0]

    # Combine with meta features if given
    if MF_DATA is not None:
        MF_arr = np.array(MF_DATA)
        X_combined = np.hstack([X_flat, MF_arr])
    else:
        X_combined = X_flat

    print(f"Feature set shape for SMOTE regression: {X_combined.shape}")
    print(f"Target shape for SMOTE regression: {Y_flat.shape}")

    df = pd.DataFrame(X_combined)
    df['target'] = Y_flat
    print(f"Unique targets before resampling: {np.unique(Y_flat)}")

    unique_targets, counts = np.unique(Y_flat, return_counts=True)
    freq_dict = dict(zip(unique_targets, counts))
    # Your unique original target values (key targets to bin to)
    key_targets = np.array(sorted(freq_dict.keys()))  # or define manually if you want

    print("Unique targets and counts:", freq_dict)
    max_count = max(counts)
    relevances = [1 - (cnt / max_count) for cnt in counts]
    # rel_ctrl_pts_rg = np.array([
    #     [0.0, 0.0, 0.0],
    #     [0.25, 0.1, 0.0],
    #     [0.5, 0.3, 0.0],
    #     [0.75, 0.6, 0.0],
    #     [1.0, 1.0, 0.0]
    # ])
    rel_ctrl_pts_rg = np.array(sorted(zip(unique_targets, relevances)))
    print("Relevance control points range:", rel_ctrl_pts_rg)
    # Add dummy zero column as third column if needed by smogn internals:
    if rel_ctrl_pts_rg.shape[1] == 2:
        rel_ctrl_pts_rg = np.hstack([rel_ctrl_pts_rg, np.zeros((rel_ctrl_pts_rg.shape[0], 1))])

    print("Shape of rel_ctrl_pts_rg:", rel_ctrl_pts_rg.shape)
    print("Shape of input df:", df.shape)

    # Apply smogn
    df_resampled = smogn.smoter(
        data=df,
        y='target',
        k=5,
        samp_method='extreme',
        rel_method='manual',
        rel_ctrl_pts_rg=rel_ctrl_pts_rg,
        rel_thres=0.6,
    )

    print(
        f"Resampled dataset size: {df_resampled.shape[0]} (added {df_resampled.shape[0] - n_samples} synthetic samples)")
    y_resampled = df_resampled['target'].values

    def bin_to_nearest(arr, bins):
        # For each element in arr, find nearest value in bins
        indices = np.abs(arr[:, None] - bins[None, :]).argmin(axis=1)
        return bins[indices]

    # Bin all resampled target values to nearest original unique target
    y_resampled = bin_to_nearest(y_resampled, key_targets)
    unique_targets, counts = np.unique(y_resampled, return_counts=True)
    freq_dict_resampled = dict(zip(unique_targets, counts))

    print("Unique targets and counts after resampling:", freq_dict_resampled)

    print(f"Unique targets after resampling: {np.unique(y_resampled)}")
    X_resampled = df_resampled.drop(columns=['target']).values

    # Slice features and meta features
    X_flat_resampled = X_resampled[:, :seq_len * n_features]
    if MF_DATA is not None:
        MF_resampled = X_resampled[:, seq_len * n_features:]

    # reshape X back to time series
    X_resampled = X_flat_resampled.reshape(-1, seq_len, n_features)

    # Prepare Y full sequences:
    Y_resampled = np.zeros((len(y_resampled), y_seq_len, y_targets), dtype=float)

    # For old samples, copy original Y sequences
    Y_resampled[:n_samples] = Y_array[:]

    # For synthetic samples (the added ones), assign default sequence, e.g., all ones for first target,
    # zeros for second target (or choose as you want)
    n_new_samples = len(y_resampled) - n_samples
    if n_new_samples > 0:
        default_sequence = np.ones((y_seq_len, y_targets))
        default_sequence[:, 1] = 0.0  # example: second target zeroed

        for i in range(n_samples, len(y_resampled)):
            Y_resampled[i] = default_sequence

    print(f"Resampled X shape: {X_resampled.shape}")
    if MF_DATA is not None:
        print(f"Resampled MF shape: {MF_resampled.shape}")
    print(f"Resampled Y shape: {Y_resampled.shape}")

    # Convert back to list of lists if your pipeline expects that
    X_DATA = X_resampled.tolist()
    Y_DATA = Y_resampled.tolist()
    if MF_DATA is not None:
        MF_DATA = MF_resampled.tolist()
        return X_DATA, Y_DATA, MF_DATA
    else:
        return X_DATA, Y_DATA


def SmOtE_with_PCA_augmentation(X_DATA, Y_DATA, MF_DATA=None, pca_variance=0.95, random_state=42):

    # Convert inputs to numpy arrays
    X_orig = np.array(X_DATA)
    Y_orig = np.array(Y_DATA)
    if MF_DATA is not None:
        MF_orig = np.array(MF_DATA)
    else:
        MF_orig = None

    n_samples, seq_len, n_features = X_orig.shape
    _, y_seq_len, y_targets = Y_orig.shape

    print(f"Original samples: {n_samples}")

    # Flatten sequence features for PCA
    X_flat = X_orig.reshape(n_samples, seq_len * n_features)
    if MF_orig is not None:
        X_combined = np.hstack([X_flat, MF_orig])
    else:
        X_combined = X_flat

    Y_flat = Y_orig[:, 0, 0]  # oversampling target vector

    print(f"Feature set shape before PCA: {X_combined.shape}")
    print(f"Target shape: {Y_flat.shape}")

    # PCA to retain variance
    pca = PCA(n_components=pca_variance, random_state=random_state)
    X_reduced = pca.fit_transform(X_combined)
    print(f"PCA reduced features to {pca.n_components_} components to retain {pca_variance*100}% variance")
    print(f"Feature set shape after PCA reduction: {X_reduced.shape}")

    # Prepare DataFrame for smote input
    df = pd.DataFrame(X_reduced)
    df['target'] = Y_flat
    print(f"Unique targets before resampling: {np.unique(Y_flat)}")

    unique_targets, counts = np.unique(Y_flat, return_counts=True)
    freq_dict = dict(zip(unique_targets, counts))
    key_targets = np.array(sorted(freq_dict.keys()))
    print("Unique targets and counts:", freq_dict)

    max_count = max(counts)
    relevances = [1 - (cnt / max_count) for cnt in counts]
    rel_ctrl_pts_rg = np.array(sorted(zip(unique_targets, relevances)))
    if rel_ctrl_pts_rg.shape[1] == 2:
        rel_ctrl_pts_rg = np.hstack(
            [rel_ctrl_pts_rg, np.zeros((rel_ctrl_pts_rg.shape[0], 1))]
        )
    print("Relevance control points range:", rel_ctrl_pts_rg)

    # Call your custom smoter that returns ONLY synthetic samples
    df_synth = SmOOOter.smoter(  # replace with your actual import/module name
        data=df,
        y='target',
        k=5,
        samp_method='extreme',
        rel_method='manual',
        rel_ctrl_pts_rg=rel_ctrl_pts_rg,
        rel_thres=0.6,
    )

    n_new_samples = df_synth.shape[0]
    print(f"Generated synthetic samples: {n_new_samples}")

    if n_new_samples == 0:
        # No synthetic samples, return originals
        print("No synthetic samples generated; returning original data.")
        if MF_orig is not None:
            return X_orig.tolist(), Y_orig.tolist(), MF_orig.tolist()
        else:
            return X_orig.tolist(), Y_orig.tolist()

    # Extract synthetic targets
    y_synth = df_synth['target'].values

    # Bin synthetic targets to nearest original
    def bin_to_nearest(arr, bins):
        indices = np.abs(arr[:, None] - bins[None, :]).argmin(axis=1)
        return bins[indices]

    y_synth_binned = bin_to_nearest(y_synth, key_targets)

    # Extract synthetic features (drop target column)
    X_synth_reduced = df_synth.drop(columns=['target']).values

    try:
        npt.assert_raises(
            AssertionError,
            np.testing.assert_array_equal,
            X_synth_reduced,
            X_reduced[:n_samples],
            err_msg="Synthetic samples appear identical to original samples in PCA space!"
        )
        print("Assertion passed: Synthetic samples differ from original samples")
    except AssertionError:
        raise AssertionError("Synthetic samples appear identical to original samples in PCA space!")

    # Inverse PCA transform to original feature space
    X_synth_orig_space = pca.inverse_transform(X_synth_reduced)

    if MF_orig is not None:
        X_synth_flat = X_synth_orig_space[:, : seq_len * n_features]
        MF_synth = X_synth_orig_space[:, seq_len * n_features :]
    else:
        X_synth_flat = X_synth_orig_space
        MF_synth = None

    X_synth = X_synth_flat.reshape(n_new_samples, seq_len, n_features)

    # Construct synthetic Y arrays
    Y_synth_full = np.zeros((n_new_samples, y_seq_len, y_targets))
    for i in range(n_new_samples):
        Y_synth_full[i, :, 0] = y_synth_binned[i]
        Y_synth_full[i, :, 1:] = 0  # or customize as needed

    # Append synth samples to original data
    X_final = np.concatenate([X_orig, X_synth], axis=0)
    Y_final = np.concatenate([Y_orig, Y_synth_full], axis=0)
    if MF_orig is not None:
        MF_final = np.concatenate([MF_orig, MF_synth], axis=0)
    else:
        MF_final = None

    print(
        f"Final dataset shapes - X: {X_final.shape}, Y: {Y_final.shape}"
        + (f", MF: {MF_final.shape}" if MF_final is not None else "")
    )

    if MF_final is not None:
        return X_final.tolist(), Y_final.tolist(), MF_final.tolist()
    else:
        return X_final.tolist(), Y_final.tolist()













if __name__ == '__main__':
    import argparse
    import shutil
    import time

    # ============================================================
    # Config
    # ============================================================
    parser = argparse.ArgumentParser(description='DataPreparation pipeline test / demo')
    parser.add_argument('--out-root', default='./dataprep_output',
                        help='Where to write CSVs and samples (default: ./dataprep_output)')
    parser.add_argument('--n-dfs', type=int, default=100,
                        help='Number of source DataFrames per dataset')
    parser.add_argument('--batch-size', type=int, default=10,
                        help='How many DataFrames to feed prepare_data per call')
    parser.add_argument('--window-size', type=int, default=256)
    parser.add_argument('--output-chunk', type=int, default=32)
    parser.add_argument('--keep-csvs', action='store_true',
                        help='Keep the raw CSVs after processing')
    args = parser.parse_args()

    # Two datasets — same size, different pipeline modes
    DATASETS = [
        {'name': 'ds_extended', 'mode': 'extended'},
        {'name': 'ds_custom',   'mode': 'custom'},
    ]

    # ============================================================
    # Feature / column config
    # ============================================================
    FEATURE_COLUMNS = [
        'open', 'high', 'low', 'close', 'volume', 'vwap',
        'rsi', 'macd', 'atr', 'obv', 'volatility', 'hl_range',
        'session_flag',
    ]
    ALL_COLUMNS = ['timestamp', 'coin', 'timeframe'] + FEATURE_COLUMNS

    log_norm = ['open', 'high', 'low', 'close', 'vwap']
    pct_norm = ['volume', 'rsi', 'macd', 'atr', 'obv', 'volatility', 'hl_range']
    normalizing = log_norm + pct_norm

    columns_to_drop = ['timestamp', 'coin', 'timeframe']

    # ============================================================
    # Synthetic DataFrame generator
    # ============================================================
    def generate_df(df_idx, rows, seed):
        rng = np.random.default_rng(seed)
        returns = rng.standard_normal(rows) * 0.002
        close = 100.0 * np.exp(np.cumsum(returns))
        high = close * (1.0 + np.abs(rng.standard_normal(rows)) * 0.001)
        low = close * (1.0 - np.abs(rng.standard_normal(rows)) * 0.001)
        open_ = close * (1.0 + rng.standard_normal(rows) * 0.0005)
        volume = np.abs(rng.standard_normal(rows)) * 1000.0 + 100.0
        vwap = (high + low + close) / 3.0
        rsi = 50.0 + rng.standard_normal(rows) * 15.0
        macd = rng.standard_normal(rows) * 0.5
        atr = np.abs(rng.standard_normal(rows)) * 0.5 + 0.1
        obv = np.cumsum(rng.standard_normal(rows) * 100.0)
        volatility = np.abs(rng.standard_normal(rows)) * 0.01 + 0.001
        hl_range = (high - low) / close
        session_flag = rng.integers(0, 4, rows).astype(np.float64)

        return pd.DataFrame({
            'timestamp': pd.date_range('2023-01-01', periods=rows, freq='1min'),
            'coin': f'COIN_{df_idx % 5:02d}',
            'timeframe': '1min',
            'open': open_, 'high': high, 'low': low, 'close': close,
            'volume': volume, 'vwap': vwap, 'rsi': rsi, 'macd': macd,
            'atr': atr, 'obv': obv, 'volatility': volatility,
            'hl_range': hl_range, 'session_flag': session_flag,
        })

    # ============================================================
    # Custom target function (used only in 'custom' mode)
    # ============================================================
    def custom_targets(future_df, past_df):
        high = future_df['high'].values
        low = future_df['low'].values
        future_high = float(np.max(high))
        future_low = float(np.min(low))
        mid = (future_high + future_low) / 2.0
        range_width = (future_high - future_low) / (mid + 1e-9)

        last_close = float(past_df['close'].iloc[-1])
        b_up = int(future_high > last_close * 1.02)
        b_dn = int(future_low < last_close * 0.98)
        breakout = 0 if (not b_up and not b_dn) else (1 if b_up else 2)

        # 3 regression + 1 classification target
        return [future_high, future_low, range_width, breakout]

    # ============================================================
    # Custom meta-feature function (wraps the built-in extractor)
    # ============================================================
    def custom_meta(window_df, first_row):
        try:
            return make_meta_features(window_df)
        except Exception as e:
            print(f'[custom_meta] failed: {e}')
            return None

    # ============================================================
    # Run one dataset end-to-end
    # ============================================================
    def run_dataset(cfg, root):
        name = cfg['name']
        mode = cfg['mode']
        n_dfs = args.n_dfs
        batch_size = args.batch_size
        rows_per_df = 3000

        csv_dir = os.path.join(root, name, 'raw_csvs')
        samples_dir = os.path.join(root, name, 'samples')
        os.makedirs(csv_dir, exist_ok=True)
        os.makedirs(samples_dir, exist_ok=True)

        print(f'\n{"=" * 78}')
        print(f'[dataset] {name}  (mode={mode}, n_dfs={n_dfs}, rows/df={rows_per_df})')
        print(f'[dataset] csv_dir     = {csv_dir}')
        print(f'[dataset] samples_dir = {samples_dir}')
        print(f'{"=" * 78}')

        # ---- 1. Generate CSVs ----
        print(f'[generate] writing {n_dfs} CSVs...')
        t_gen = time.time()
        csv_paths = []
        for i in range(n_dfs):
            df = generate_df(i, rows_per_df, seed=1000 + i)
            p = os.path.join(csv_dir, f'df_{i:04d}.csv')
            df.to_csv(p, index=False)
            csv_paths.append(p)
        print(f'[generate] done in {time.time() - t_gen:.2f}s '
              f'({n_dfs} files, {n_dfs * rows_per_df:,} rows total)')

        # ---- 2. Batch process through prepare_data ----
        x_shards, y_shards, mf_shards = [], [], []
        feature_names = None
        meta_names = None
        total_samples = 0
        t_start = time.time()
        per_batch_times = []

        for batch_idx, start in enumerate(range(0, n_dfs, batch_size)):
            end = min(start + batch_size, n_dfs)
            batch_paths = csv_paths[start:end]

            t_load = time.time()
            dfs_batch = [pd.read_csv(p) for p in batch_paths]
            for df in dfs_batch:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            load_t = time.time() - t_load

            # Mode-specific kwargs
            if mode == 'extended':
                kwargs = dict(
                    target_columns=['close'],
                    custom_y_targets=False,
                    custom_y_targets_func=None,
                    request_copy_with_extended_targets=True,
                )
            elif mode == 'custom':
                kwargs = dict(
                    target_columns=[],
                    custom_y_targets=True,
                    custom_y_targets_func=custom_targets,
                    request_copy_with_extended_targets=False,
                )
            else:
                raise ValueError(f'Unknown mode: {mode}')

            t_prep = time.time()
            result = prepare_data(
                dfs=dfs_batch,
                window_size=args.window_size,
                columns_to_drop=columns_to_drop,
                normalizing_features=normalizing,
                log_normalizing_features=log_norm,
                pct_normalizing_features=pct_norm,
                wanted_validation=None,
                step='custom',
                normalize_per_sample=True,
                use_meta_features=True,
                show_data_analysis=False,
                debug_statements=(batch_idx == 0),
                output_chunk=args.output_chunk,
                request_features_names_in_order=(batch_idx == 0),
                grouping_columns=[],
                special_meta_features_function=custom_meta,
                special_forward_values_for_custom_targets=None,
                **kwargs,
            )
            prep_t = time.time() - t_prep
            per_batch_times.append((load_t, prep_t))

            if not result.get('NOT_EMPTY'):
                print(f'[batch {batch_idx:02d}] empty result, skipping')
                continue

            X_batch = np.array(result['X_DATA'])
            Y_batch = np.array(result['Y_DATA'])
            MF_batch = np.array(result['MF_DATA']) if result.get('MF_DATA') else None

            xp = os.path.join(samples_dir, f'x_{batch_idx:04d}.npy')
            yp = os.path.join(samples_dir, f'y_{batch_idx:04d}.npy')
            np.save(xp, X_batch)
            np.save(yp, Y_batch)
            x_shards.append(xp)
            y_shards.append(yp)

            if MF_batch is not None:
                mp = os.path.join(samples_dir, f'mf_{batch_idx:04d}.npy')
                np.save(mp, MF_batch)
                mf_shards.append(mp)

            if feature_names is None and 'features_names_ordered' in result:
                feature_names = result['features_names_ordered']
            if meta_names is None and 'meta_features_ordered' in result:
                meta_names = result['meta_features_ordered']

            total_samples += X_batch.shape[0]
            print(f'[batch {batch_idx:02d}] dfs {start:03d}-{end-1:03d} | '
                  f'load={load_t:.2f}s prep={prep_t:.2f}s | '
                  f'X={X_batch.shape} Y={Y_batch.shape} '
                  f'MF={MF_batch.shape if MF_batch is not None else None}')

        elapsed = time.time() - t_start

        # ---- 3. Save feature names for reference ----
        if feature_names is not None:
            with open(os.path.join(samples_dir, 'feature_names.txt'), 'w') as f:
                f.write('\n'.join(feature_names))
        if meta_names is not None:
            with open(os.path.join(samples_dir, 'meta_feature_names.txt'), 'w') as f:
                f.write('\n'.join(str(k) + '=' + str(v) for k, v in meta_names.items()))

        # ---- 4. Delete raw CSVs ----
        if not args.keep_csvs:
            shutil.rmtree(csv_dir, ignore_errors=True)
            print(f'[cleanup] removed {csv_dir}')
        else:
            print(f'[cleanup] kept CSVs at {csv_dir}')

        # ---- 5. Report ----
        print(f'\n[summary:{name}]')
        print(f'  mode                 = {mode}')
        print(f'  DataFrames processed = {n_dfs}')
        print(f'  batches              = {len(per_batch_times)}')
        print(f'  total samples        = {total_samples:,}')
        print(f'  total wall time      = {elapsed:.2f}s')
        if elapsed > 0:
            print(f'  throughput           = {total_samples / elapsed:.1f} samples/s')
        if per_batch_times:
            avg_load = np.mean([t[0] for t in per_batch_times])
            avg_prep = np.mean([t[1] for t in per_batch_times])
            print(f'  avg load / batch     = {avg_load:.2f}s')
            print(f'  avg prep / batch     = {avg_prep:.2f}s')
        print(f'  X shards saved       = {len(x_shards)}')
        print(f'  Y shards saved       = {len(y_shards)}')
        print(f'  MF shards saved      = {len(mf_shards)}')
        print(f'  samples folder       = {samples_dir}')
        if feature_names is not None:
            print(f'  X feature count      = {len(feature_names)}')
        if x_shards:
            sample_x = np.load(x_shards[0])
            sample_y = np.load(y_shards[0])
            print(f'  example X shape      = {sample_x.shape}')
            print(f'  example Y shape      = {sample_y.shape}')
            if mf_shards:
                sample_mf = np.load(mf_shards[0])
                print(f'  example MF shape     = {sample_mf.shape}')

        return samples_dir

    # ============================================================
    # Main loop
    # ============================================================
    os.makedirs(args.out_root, exist_ok=True)
    print(f'[main] output root = {os.path.abspath(args.out_root)}')

    results = {}
    for cfg in DATASETS:
        try:
            samples_dir = run_dataset(cfg, args.out_root)
            results[cfg['name']] = samples_dir
        except Exception as e:
            print(f'\n[ERROR] dataset "{cfg["name"]}" failed: {e}')
            import traceback
            traceback.print_exc()

    print('\n' + '=' * 78)
    print('ALL DATASETS COMPLETE')
    print('=' * 78)
    for name, path in results.items():
        print(f'  {name:<14} -> {path}')
    print('\nNEXT: run the RobustScaler main on these folders:')
    for name, path in results.items():
        print(f'  python RobustScaler.py --samples-dir "{path}"')




