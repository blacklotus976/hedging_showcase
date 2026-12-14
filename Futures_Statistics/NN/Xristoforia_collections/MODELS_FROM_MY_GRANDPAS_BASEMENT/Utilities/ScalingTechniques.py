import warnings

import numpy as np
from sklearn.preprocessing import MinMaxScaler, RobustScaler
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from sklearn.preprocessing import PowerTransformer

def help():
    print( 'still not configured (supposed to show docs)' )

def s():return NotImplemented

#TODO: break down to more files (each scaler should take his own file)
def scale_data(X_data, Y_data, n_features, n_samples, seq_len, Meta_Features_data=None, used_meta_Features=False, scaling_method='minmax', features_names=None, meta_features_names=None):
    x_scalers_list = []
    y_scalers_list = []
    if used_meta_Features:
        meta_scalers_list = []
    if scaling_method == 'yeo_johnson':
        X_reshaped = X_data.reshape(-1, n_features)
        if len(Y_data.shape) == 2:
            # Y_data shape: (n_samples, output_length)
            if Y_data.shape[1] > 1:
                # Multivariate target: keep shape as is for scaling
                Y_reshaped = Y_data.reshape(-1, Y_data.shape[1])  # flatten samples, keep features
            else:
                # Univariate target: reshape to (-1,1)
                Y_reshaped = Y_data.reshape(-1, 1)
        elif len(Y_data.shape) == 3:
            # Sequence of multivariate targets: flatten samples and sequence length, keep features
            Y_reshaped = Y_data.reshape(-1, Y_data.shape[2])
        else:
            raise ValueError(f"Unexpected Y_data shape: {Y_data.shape}")

        scaler_X = PowerTransformer(method='yeo-johnson')
        X_transformed = scaler_X.fit_transform(X_reshaped)

        scaler_y = PowerTransformer(method='yeo-johnson')
        Y_transformed = scaler_y.fit_transform(Y_reshaped)

        X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
        Y_scaled = Y_transformed.reshape(Y_data.shape)

        if used_meta_Features:
            scaler_meta = PowerTransformer(method='yeo-johnson')
            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features_data)
            meta_scalers_list.append(scaler_meta)

        x_scalers_list.append(scaler_X)
        y_scalers_list.append(scaler_y)

    elif scaling_method == 'minmax':
        scaler_X = MinMaxScaler(feature_range=(0, 1))
        X_scaled = scaler_X.fit_transform(X_data.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)

        scaler_y = MinMaxScaler(feature_range=(0, 1))
        Y_scaled = scaler_y.fit_transform(Y_data)

        if used_meta_Features:
            scaler_meta = MinMaxScaler(feature_range=(0, 1))
            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features_data)
            meta_scalers_list.append(scaler_meta)

        x_scalers_list.append(scaler_X)
        y_scalers_list.append(scaler_y)

        if used_meta_Features is not None:
            scaler_meta = MinMaxScaler(feature_range=(0, 1))
            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features_data)
            meta_scalers_list.append(scaler_meta)

    elif scaling_method == 'minmax_yeo_johnson':
        X_reshaped = X_data.reshape(-1, n_features)
        if len(Y_data.shape) == 2:
            # Y_data shape: (n_samples, output_length)
            if Y_data.shape[1] > 1:
                # Multivariate target: keep shape as is for scaling
                Y_reshaped = Y_data.reshape(-1, Y_data.shape[1])  # flatten samples, keep features
            else:
                # Univariate target: reshape to (-1,1)
                Y_reshaped = Y_data.reshape(-1, 1)
        elif len(Y_data.shape) == 3:
            # Sequence of multivariate targets: flatten samples and sequence length, keep features
            Y_reshaped = Y_data.reshape(-1, Y_data.shape[2])
        else:
            raise ValueError(f"Unexpected Y_data shape: {Y_data.shape}")

        scaler_X_yj = PowerTransformer(method='yeo-johnson')
        X_transformed = scaler_X_yj.fit_transform(X_reshaped)

        scaler_y_yj = PowerTransformer(method='yeo-johnson')
        Y_transformed = scaler_y_yj.fit_transform(Y_reshaped)

        X_transformed = X_transformed.reshape(n_samples, seq_len, n_features)
        Y_transformed = Y_transformed.reshape(Y_data.shape)

        scaler_X_mm = MinMaxScaler(feature_range=(0, 1))
        X_scaled = scaler_X_mm.fit_transform(X_transformed.reshape(-1, n_features)).reshape(n_samples, seq_len, n_features)

        scaler_y_mm = MinMaxScaler(feature_range=(0, 1))
        Y_scaled = scaler_y_mm.fit_transform(Y_transformed.reshape(-1, 1)).reshape(Y_data.shape)

        if used_meta_Features:
            scaler_meta_yj = PowerTransformer(method='yeo-johnson')
            Meta_Features_yj = scaler_meta_yj.fit_transform(Meta_Features_data)

            scaler_meta_mm = MinMaxScaler(feature_range=(0, 1))
            Meta_Features_scaled = scaler_meta_mm.fit_transform(Meta_Features_yj)

            meta_scalers_list.extend([scaler_meta_yj, scaler_meta_mm])

        x_scalers_list.extend([scaler_X_yj, scaler_X_mm])
        y_scalers_list.extend([scaler_y_yj, scaler_y_mm])

        warnings.warn(
            'Training used both Yeo-Johnson and MinMax scaling. Scalers lists contain Yeo-Johnson first, then MinMaxScaler.')

    elif scaling_method == 'raw':
        X_reshaped = X_data.reshape(-1, n_features)
        if len(Y_data.shape) == 2:
            # Y_data shape: (n_samples, output_length)
            if Y_data.shape[1] > 1:
                # Multivariate target: keep shape as is for scaling
                Y_reshaped = Y_data.reshape(-1, Y_data.shape[1])  # flatten samples, keep features
            else:
                # Univariate target: reshape to (-1,1)
                Y_reshaped = Y_data.reshape(-1, 1)
        elif len(Y_data.shape) == 3:
            # Sequence of multivariate targets: flatten samples and sequence length, keep features
            Y_reshaped = Y_data.reshape(-1, Y_data.shape[2])
        else:
            raise ValueError(f"Unexpected Y_data shape: {Y_data.shape}")
        X_scaled = X_reshaped
        Y_scaled = Y_reshaped

        if used_meta_Features:
            Meta_Features_scaled = Meta_Features_data
            meta_scalers_list = []
        raise ValueError(f'No scale training is currently unsupported, please choose another...')

    elif scaling_method == 'robust':
        X_reshaped = X_data.reshape(-1, n_features)
        print(Y_data.shape)
        if len(Y_data.shape) == 2:
            # Y_data shape: (n_samples, output_length)
            if Y_data.shape[1] > 1:
                # Multivariate target: keep shape as is for scaling
                print('Multivariate target detected, reshaping Y_data for scaling...')
                Y_reshaped = Y_data.reshape(-1, Y_data.shape[1])  # flatten samples, keep features
            else:
                # Univariate target: reshape to (-1,1)
                print('Univariate target detected, reshaping Y_data for scaling...')
                Y_reshaped = Y_data.reshape(-1, 1)
        elif len(Y_data.shape) == 3:
            # Sequence of multivariate targets: flatten samples and sequence length, keep features
            print('Squence of multivariate targets detected, reshaping Y_data for scaling...')
            Y_reshaped = Y_data.reshape(-1, Y_data.shape[2])
        else:
            raise ValueError(f"Unexpected Y_data shape: {Y_data.shape}")

        scaler_X = RobustScaler()
        X_transformed = scaler_X.fit_transform(X_reshaped)

        scaler_y = RobustScaler()
        print(f'shape of y before being scaled: {Y_reshaped.shape}')
        Y_transformed = scaler_y.fit_transform(Y_reshaped)

        X_scaled = X_transformed.reshape(n_samples, seq_len, n_features)
        Y_scaled = Y_transformed.reshape(Y_data.shape)
        print(f'shape of y after being scaled: {Y_scaled.shape}')
        if used_meta_Features:
            scaler_meta = RobustScaler()
            Meta_Features_scaled = scaler_meta.fit_transform(Meta_Features_data)
            meta_scalers_list.append(scaler_meta)

        x_scalers_list.append(scaler_X)
        y_scalers_list.append(scaler_y)


    else:
        raise ValueError(
            f"scaling_method must be one of 'minmax_yeojohnson', 'minmax', or 'yeo_johnson'. Got {scaling_method}")

    # Check feature variances after scaling

    if features_names is None:
        features_names = [f"Feature {i+1}" for i in range(n_features)]
    feature_variances = np.var(X_scaled.reshape(-1, n_features), axis=0)
    print("\n=== Feature Variances After Scaling ===")
    for idx, var in enumerate(feature_variances):
        print(f"{features_names[idx]}: variance={var:.4f}")
        if var == 0:
            print(f"ZERO VARIANCE DETECTED IN {features_names[idx]}")

    if used_meta_Features:
        if meta_features_names is None:
            meta_features_names = [f"Meta Feature {i+1}" for i in range(Meta_Features_data.shape[1])]
        meta_feature_variances = np.var(Meta_Features_scaled, axis=0)
        print("\n=== Meta Feature Variances After Scaling ===")
        for idx, var in enumerate(meta_feature_variances):
            print(f"{meta_features_names[idx]}: variance={var:.4f}")
            if var == 0:
                print(f"ZERO VARIANCE DETECTED IN {meta_features_names[idx]}")



    if used_meta_Features:
        return X_scaled, Y_scaled, Meta_Features_scaled, x_scalers_list, y_scalers_list, meta_scalers_list
    else:
        return X_scaled, Y_scaled, x_scalers_list, y_scalers_list


def apply_existing_scalers(X_data, Y_data, x_scalers_list, y_scalers_list, n_features, n_samples, seq_len,
                           Meta_Features_data=None, meta_scalers_list=None, used_meta_Features=False):
    """
    Scales the data using the provided scalers.

    Parameters:
    - X_data: Input features (numpy array of shape [n_samples, seq_len, n_features]).
    - Y_data: Target data (numpy array of shape [n_samples, output_length]).
    - x_scalers_list: List of scalers for X_data.
    - y_scalers_list: List of scalers for Y_data.
    - n_features: Number of features in X_data.
    - n_samples: Number of samples in X_data.
    - seq_len: Sequence length in X_data.
    - Meta_Features_data: Meta features data (optional, numpy array of shape [n_samples, n_meta_features]).
    - meta_scalers_list: List of scalers for Meta_Features_data (optional).
    - used_meta_Features: Boolean indicating if meta features are used.

    Returns:
    - X_scaled: Scaled X_data.
    - Y_scaled: Scaled Y_data.
    - Meta_Features_scaled: Scaled Meta_Features_data (if used_meta_Features is True).
    """
    try:
        # Reshape X_data for scaling
        X_reshaped = X_data.reshape(-1, n_features)
        X_scaled = x_scalers_list[0].transform(X_reshaped).reshape(n_samples, seq_len, n_features)

        # Reshape Y_data for scaling
        if len(Y_data.shape) == 2:
            Y_reshaped = Y_data.reshape(-1, 1)
        elif len(Y_data.shape) == 3:
            Y_reshaped = Y_data.reshape(-1, Y_data.shape[2])
        else:
            raise ValueError(f"Unexpected Y_data shape: {Y_data.shape}")
        #print shape of y
        print(f"Y_data shape after reshaping: {Y_reshaped.shape}")
        Y_scaled = y_scalers_list[0].transform(Y_reshaped).reshape(Y_data.shape)

        # Scale Meta_Features_data if used
        if used_meta_Features and Meta_Features_data is not None:
            Meta_Features_scaled = meta_scalers_list[0].transform(Meta_Features_data)
            return X_scaled, Y_scaled, Meta_Features_scaled

        return X_scaled, Y_scaled

    except Exception as e:
        raise ValueError(f"Error while applying existing scalers: {e}")