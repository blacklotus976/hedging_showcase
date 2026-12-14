import warnings
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DMO
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.layers import (
    LSTM, Dense, Input, Dropout, Bidirectional, Concatenate, LayerNormalization
)
from tensorflow.keras import Model
from tqdm import tqdm
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities import GeneralSupportiveFunctions
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.AboutTrainLoss import \
    TrainLossWeighting
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT import DataPreparation
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Utilities.ScalersCollection import \
    InstantScale


class ScaledDotProductAttention(tf.keras.layers.Layer):
    def __init__(self, **kwargs):
        super(ScaledDotProductAttention, self).__init__(**kwargs)

    def call(self, query, key, value):
        matmul_qk = tf.matmul(query, key, transpose_b=True)
        dk = tf.cast(tf.shape(key)[-1], tf.float32)
        scaled_attention_logits = matmul_qk / tf.math.sqrt(dk)
        attention_weights = tf.nn.softmax(scaled_attention_logits, axis=-1)
        output = tf.matmul(attention_weights, value)
        return output

def build_model(window_size, n_features, output_shape, meta_feature_dim=None):
    """
    Build a Bidirectional LSTM + Attention model with optional meta features.

    Parameters:
    - window_size: input sequence length (timesteps)
    - n_features: number of features per timestep
    - output_shape: tuple, shape of the model output per sample (excluding batch dimension)
      Examples:
        () or (1,) for scalar output
        (2,) for fixed vector output
        (seq_len,) for sequence output (single feature)
        (seq_len, dim) for sequence output with multiple features
    - meta_feature_dim: int or None, number of meta features

    Returns:
    - compiled Keras model
    """
    # Sequence input
    seq_input = Input(shape=(window_size, n_features), name="sequence_input")

    # Bidirectional LSTM with return_sequences=True for attention
    x = Bidirectional(LSTM(64, return_sequences=True))(seq_input)

    # Attention layer
    attention_layer = ScaledDotProductAttention()
    attn_output = attention_layer(x, x, x)
    attn_output = LayerNormalization()(attn_output)

    # Depending on output shape, decide if last LSTM returns sequences or not
    # If output is sequence (len > 1), return sequences; else, return last output only
    if len(output_shape) == 0 or (len(output_shape) == 1 and output_shape[0] == 1):
        # Scalar or single value output -> reduce sequence to vector
        x = LSTM(32, return_sequences=False)(attn_output)
    else:
        # Sequence output -> keep sequences
        x = LSTM(32, return_sequences=True)(attn_output)

    x = Dropout(0.2)(x)

    # Meta features input and processing
    if meta_feature_dim is not None:
        meta_input = Input(shape=(meta_feature_dim,), name="meta_input")
        meta_x = Dense(32, activation="relu")(meta_input)
        meta_x = Dropout(0.1)(meta_x)
        # If x is sequence, flatten or pool before concatenation
        if len(output_shape) > 1 or (len(output_shape) == 1 and output_shape[0] > 1):
            # For sequence output, apply global average pooling to x before concat
            x_pooled = tf.keras.layers.GlobalAveragePooling1D()(x)
            x = Concatenate()([x_pooled, meta_x])
        else:
            x = Concatenate()([x, meta_x])

        # Final dense layers after concatenation
        x = Dense(32, activation="relu")(x)

        # Output layer
        output_units = 1
        if len(output_shape) == 0:
            output_units = 1
        else:
            output_units = tf.math.reduce_prod(output_shape).numpy() if hasattr(output_shape, 'numpy') else int(tf.experimental.numpy.prod(output_shape))

        output = Dense(output_units, activation="linear")(x)

        # If output is sequence or vector, reshape accordingly
        if len(output_shape) > 1:
            output = tf.keras.layers.Reshape(output_shape)(output)

        model = Model(inputs=[seq_input, meta_input], outputs=output)

    else:
        # No meta features
        output_units = 1
        if len(output_shape) == 0:
            output_units = 1
        else:
            output_units = tf.math.reduce_prod(output_shape).numpy() if hasattr(output_shape, 'numpy') else int(tf.experimental.numpy.prod(output_shape))

        output = Dense(output_units, activation="linear")(x)

        if len(output_shape) > 1:
            output = tf.keras.layers.Reshape(output_shape)(output)

        model = Model(inputs=seq_input, outputs=output)

    model.compile(optimizer='adam', loss='mse', metrics=['mae'])
    return model

def build_model_classification(window_size, n_features, num_bins, meta_feature_dim=None):
    seq_input = tf.keras.Input(shape=(window_size, n_features), name="sequence_input")
    x = tf.keras.layers.Bidirectional(tf.keras.layers.LSTM(64, return_sequences=True))(seq_input)
    attention_layer = ScaledDotProductAttention()
    attn_output = attention_layer(x, x, x)
    attn_output = tf.keras.layers.LayerNormalization()(attn_output)

    # For classification, output probabilities per timestep or per sample
    # Here assume scalar output per sample (no sequence output)
    x = tf.keras.layers.LSTM(32, return_sequences=False)(attn_output)
    x = tf.keras.layers.Dropout(0.2)(x)

    if meta_feature_dim is not None:
        meta_input = tf.keras.Input(shape=(meta_feature_dim,), name="meta_input")
        meta_x = tf.keras.layers.Dense(32, activation="relu")(meta_input)
        meta_x = tf.keras.layers.Dropout(0.1)(meta_x)
        x = tf.keras.layers.Concatenate()([x, meta_x])
        x = tf.keras.layers.Dense(32, activation="relu")(x)
        output = tf.keras.layers.Dense(num_bins, activation="softmax")(x)
        model = tf.keras.Model(inputs=[seq_input, meta_input], outputs=output)
    else:
        output = tf.keras.layers.Dense(num_bins, activation="softmax")(x)
        model = tf.keras.Model(inputs=seq_input, outputs=output)

    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
    return model

def train_biatlstm_hedge(dfs, target_columns, window_size, columns_to_drop, normalizing_features, log_normalizing_features, pct_normalizing_features, wanted_validation=None, step='custom', output_chunk=1, scaling_method='minmax',show_data_analysis=False, use_meta_features=True, mode='normal'):

    dataobj = DataPreparation.prepare_data_hedge(
        dfs=dfs, window_size=window_size,
        columns_to_drop=columns_to_drop,
        normalizing_features=normalizing_features,
        log_normalizing_features=log_normalizing_features,
        pct_normalizing_features=pct_normalizing_features,
        wanted_validation=wanted_validation,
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



    n_samples, seq_len, n_features = np.array(X_DATA).shape
    print(f'X shape is: \nn_samples: {n_samples}\nwindow_size: {seq_len}\nfeatures in each row: {n_features}')
    print(f'So x samples can be described as : {n_samples} * [{seq_len}x{n_features}]')
    ny_samples, yseq_len, y_targets = len(Y_DATA), len(Y_DATA[0]), len(Y_DATA[0][0]) if (
                isinstance(Y_DATA[0][0], list) or isinstance(Y_DATA[0][0], tuple) or isinstance(Y_DATA[0][0], np.ndarray)) else 1
    print(f'Y shape is: \nn_samples: {ny_samples}\nwindow_size: {yseq_len}\ntargets in each row: {y_targets}')
    print(f'So y samples can be described as : {ny_samples} * [{yseq_len}x{y_targets}]')

    if mode=='normal':
        return train_core(X_DATA, Y_DATA, scaling_method=scaling_method, Meta_Features=MF_DATA)
    elif mode == 'classification':
        return train_core_classification(X_DATA, Y_DATA, scaling_method=scaling_method, Meta_Features=MF_DATA)
    else:
        raise ValueError(f"Unsupported mode: {mode}. Use 'normal' or 'classification'.")

def train_core(X_data, Y_data, Meta_Features=None,  scaling_method='minmax', epochs=350, batch_size=64):
    X_data = np.array(X_data)
    Y_data = np.array(Y_data)
    if Meta_Features is not None:
        Meta_Features = np.array(Meta_Features)
    """
    Train the model on (X_data, Y_data) with optional Meta_Features.

    Parameters:
    - X_data: np.array, shape (n_samples, seq_len, n_features)
    - Y_data: np.array, shape (n_samples, ...) flexible output shape
    - Meta_Features: np.array or None, shape (n_samples, meta_feature_dim)
    - epochs: int
    - batch_size: int

    Returns:
    - trained Keras model and training history
    """
    n_samples, seq_len, n_features = X_data.shape
    print(f"Samples: {n_samples}, Seq length: {seq_len}, Features: {n_features}")

    # Determine output shape excluding batch dimension
    output_shape = Y_data.shape[1:]  # e.g. () for scalar, (2,), (seq_len,), etc.
    data_for_model_obj = DataPreparation.prepare_data_not_timeseries_for_pytorch_tft(X_data, Y_data,
                                                                                     scaling_method=scaling_method,
                                                                                     Meta_Features=Meta_Features,
                                                                                     avoid_scaling_y=True)
    X_scaled = data_for_model_obj['X_scaled']
    Y_scaled = data_for_model_obj['Y_scaled']
    if Meta_Features is not None:
        MF_scaled = data_for_model_obj['MF_scaled']


    if Meta_Features is not None:
        meta_feature_dim = Meta_Features.shape[1]
    else:
        meta_feature_dim = None

    model = build_model(seq_len, n_features, output_shape, meta_feature_dim=meta_feature_dim)

    if meta_feature_dim is not None:
        history = model.fit(
            [X_scaled, MF_scaled], Y_scaled,
            epochs=epochs,
            batch_size=batch_size,
            verbose=1,
            validation_split=0.1
        )
    else:
        history = model.fit(
            X_scaled, Y_scaled,
            epochs=epochs,
            batch_size=batch_size,
            verbose=1,
            validation_split=0.1
        )

    obj = {
        'scaling_method': scaling_method,
        'comment': 'Nothing special' if scaling_method != 'minmax_yeo_johnson' else 'Yeo-Johnson and MinMax scalers were used, first Yeo-Johnson then MinMax. In scalers\' list first yj then mm',
        'X_scalers': data_for_model_obj['X_scalers'],
        'Y_scalers': data_for_model_obj['Y_scalers'],
        'HISTORY': history
    }
    if Meta_Features is not None:
        obj['meta_features_used'] = True
        obj['meta_features_scalers'] = data_for_model_obj['meta_features_scalers']

    return model, obj




def train_core_classification(X_data, Y_data, Meta_Features=None, scaling_method='minmax', epochs=350, batch_size=64,weighted_train_loss=False):
    """
    Train the model to predict discrete bins of Y_data as classification.
    Y_data is NOT scaled here.

    Returns:
    - model: trained Keras model
    - obj: dict with scalers, history, bins info
    - bins: np.array of unique bins used for classification
    """
    X_data = np.array(X_data)
    Y_data = np.array(Y_data)
    if Meta_Features is not None:
        Meta_Features = np.array(Meta_Features)

    n_samples, seq_len, n_features = X_data.shape
    print(f"Samples: {n_samples}, Seq length: {seq_len}, Features: {n_features}")

    # 1. Extract unique bins from Y_data (flatten all targets)
    unique_bins = np.unique(Y_data)
    unique_bins = np.sort(unique_bins)
    print(f"Unique bins (wave values) found: {unique_bins}")

    # 2. Map Y_data to bin indices for classification
    Y_bins = GeneralSupportiveFunctions.map_to_bin_indices(Y_data, unique_bins)

    # 3. Prepare data (scale X and Meta features, avoid scaling Y)
    data_for_model_obj = DataPreparation.prepare_data_not_timeseries_for_pytorch_tft(
        X_data, Y_data, scaling_method=scaling_method, Meta_Features=Meta_Features, avoid_scaling_y=True
    )
    X_scaled = data_for_model_obj['X_scaled']
    if Meta_Features is not None:
        MF_scaled = data_for_model_obj['MF_scaled']

    # 4. Determine output shape (now number of bins for classification)
    output_shape = (len(unique_bins),)  # output is probability distribution over bins

    # 5. Build model with classification output
    # Modify build_model to have softmax activation and output units = number of bins
    def build_model_classification(window_size, n_features, num_bins, meta_feature_dim=None):
        seq_input = tf.keras.Input(shape=(window_size, n_features), name="sequence_input")
        x = tf.keras.layers.Bidirectional(tf.keras.layers.LSTM(64, return_sequences=True))(seq_input)
        attention_layer = ScaledDotProductAttention()
        attn_output = attention_layer(x, x, x)
        attn_output = tf.keras.layers.LayerNormalization()(attn_output)

        # For classification, output probabilities per timestep or per sample
        # Here assume scalar output per sample (no sequence output)
        x = tf.keras.layers.LSTM(32, return_sequences=False)(attn_output)
        x = tf.keras.layers.Dropout(0.2)(x)

        if meta_feature_dim is not None:
            meta_input = tf.keras.Input(shape=(meta_feature_dim,), name="meta_input")
            meta_x = tf.keras.layers.Dense(32, activation="relu")(meta_input)
            meta_x = tf.keras.layers.Dropout(0.1)(meta_x)
            x = tf.keras.layers.Concatenate()([x, meta_x])
            x = tf.keras.layers.Dense(32, activation="relu")(x)
            output = tf.keras.layers.Dense(num_bins, activation="softmax")(x)
            model = tf.keras.Model(inputs=[seq_input, meta_input], outputs=output)
        else:
            output = tf.keras.layers.Dense(num_bins, activation="softmax")(x)
            model = tf.keras.Model(inputs=seq_input, outputs=output)

        model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
        return model

    meta_feature_dim = Meta_Features.shape[1] if Meta_Features is not None else None
    model = build_model_classification(seq_len, n_features, len(unique_bins), meta_feature_dim=meta_feature_dim)

    if weighted_train_loss:
        # Create bins dynamically based on chosen method
        bins = TrainLossWeighting.create_bins(Y_data=Y_bins)
        # Compute sample weights
        sample_weights = TrainLossWeighting.compute_sample_weights(Y_bins, bins)
    # 6. Train model on bin indices
    if Meta_Features is not None:
        if weighted_train_loss:
            history = model.fit(
                [X_scaled, MF_scaled], Y_bins,
                epochs=epochs,
                batch_size=batch_size,
                verbose=1,
                validation_split=0.1,
                sample_weight=sample_weights
            )
        else:
            history = model.fit(
                [X_scaled, MF_scaled], Y_bins,
                epochs=epochs,
                batch_size=batch_size,
                verbose=1,
                validation_split=0.1
            )
    else:
        if weighted_train_loss:
            history = model.fit(
                X_scaled, Y_bins,
                epochs=epochs,
                batch_size=batch_size,
                verbose=1,
                validation_split=0.1,
                sample_weight=sample_weights
            )
        else:
            history = model.fit(
                X_scaled, Y_bins,
                epochs=epochs,
                batch_size=batch_size,
                verbose=1,
                validation_split=0.1
            )

    obj = {
        'scaling_method': scaling_method,
        'comment': 'Classification on discrete wave bins',
        'X_scalers': data_for_model_obj['X_scalers'],
        'Y_scalers': None,  # no Y scaling
        'HISTORY': history,
        'meta_features_used': Meta_Features is not None,
        'meta_features_scalers': data_for_model_obj.get('meta_features_scalers', None)
    }

    return model, obj, unique_bins

def train_core_advanced(DMO_OBJECT: DMO.DescriptiveModelObject):

    X_data = DMO_OBJECT.X_samples
    Y_data = DMO_OBJECT.Y_samples
    n_samples, seq_len, n_features = X_data.shape
    print(f"Samples: {n_samples}, Seq length: {seq_len}, Features: {n_features}")
    data_for_model_obj = DataPreparation.scale_data(DMO_OBJ=DMO_OBJECT)
    if DMO_OBJECT.using_classification:
        if DMO_OBJECT.train_parameters['classification_mode'] == 'unique':
            bins = np.unique(Y_data)
            bins = np.sort(bins)
            print(f"Unique bins found: {bins}")
        elif DMO_OBJECT.train_parameters['classification_mode'] == 'ranged':
            classification_threshold = DMO_OBJECT.train_parameters['classification_threshold']
            bins = GeneralSupportiveFunctions.create_bins_with_step(Y_data=Y_data, step_size=classification_threshold)
            print(f"Generated bins with threshold {classification_threshold}: {bins}")
        else:
            raise ValueError(f"Unsupported classification mode: {DMO_OBJECT.train_parameters['classification_mode']}")

        Y_bins = GeneralSupportiveFunctions.map_to_bin_indices(Y_data, bins)

        X_scaled = DMO_OBJECT.X_scaled_samples
        if DMO_OBJECT.data_preparation_object['using_meta_features']:
            MF_scaled = DMO_OBJECT.MF_scaled_samples

        meta_feature_dim = DMO_OBJECT.MF_samples.shape[1] if DMO_OBJECT.data_preparation_object['using_meta_features'] else None
        model = build_model_classification(seq_len, n_features, len(bins), meta_feature_dim=meta_feature_dim)

        # 6. Train model on bin indices
        if DMO_OBJECT.data_preparation_object['using_meta_features']:
            history = model.fit(
                [X_scaled, MF_scaled], Y_bins,
                epochs=DMO_OBJECT.train_parameters['epochs'],
                batch_size=DMO_OBJECT.train_parameters['batch_size'],
                verbose=1 if DMO_OBJECT.train_parameters['verbose'] else 0,
                validation_split=DMO_OBJECT.train_parameters['wanted_validation_n'] if DMO_OBJECT.train_parameters['wanted_validation_n'] is not None else 0.1
            )
        else:
            history = model.fit(
                X_scaled, Y_bins,
                epochs=DMO_OBJECT.train_parameters['epochs'],
                batch_size=DMO_OBJECT.train_parameters['batch_size'],
                verbose=1 if DMO_OBJECT.train_parameters['verbose'] else 0,
                validation_split=DMO_OBJECT.train_parameters['wanted_validation_n'] if DMO_OBJECT.train_parameters['wanted_validation_n'] is not None else 0.1
            )

    else :
        X_scaled = data_for_model_obj['X_scaled']
        Y_scaled = data_for_model_obj['Y_scaled']
        if DMO_OBJECT.data_preparation_object['using_meta_features']:
            MF_scaled = data_for_model_obj['MF_scaled']

        if DMO_OBJECT.data_preparation_object['using_meta_features']:
            meta_feature_dim = DMO_OBJECT.MF_samples.shape[1]
        else:
            meta_feature_dim = None

        output_shape = Y_data.shape[1:]
        model = build_model(seq_len, n_features, output_shape, meta_feature_dim=meta_feature_dim)

        if meta_feature_dim is not None:
            history = model.fit(
                [X_scaled, MF_scaled], Y_scaled,
                epochs=DMO_OBJECT.train_parameters['epochs'],
                batch_size=DMO_OBJECT.train_parameters['batch_size'],
                verbose=1 if DMO_OBJECT.train_parameters['verbose'] else 0,
                validation_split=DMO_OBJECT.train_parameters['wanted_validation_n'] if DMO_OBJECT.train_parameters['wanted_validation_n'] is not None else 0.1
            )
        else:
            history = model.fit(
                X_scaled, Y_scaled,
                epochs=DMO_OBJECT.train_parameters['epochs'],
                batch_size=DMO_OBJECT.train_parameters['batch_size'],
                verbose=1 if DMO_OBJECT.train_parameters['verbose'] else 0,
                validation_split=DMO_OBJECT.train_parameters['wanted_validation_n'] if DMO_OBJECT.train_parameters['wanted_validation_n'] is not None else 0.1
            )

    DMO_OBJECT.add_model(model)
    if DMO_OBJECT.using_classification:
        DMO_OBJECT.set_bins(bins)
    obj = {
        'scaling_method': DMO_OBJECT.data_preparation_object['scaling_method'],
        'comment': 'Classification on discrete wave bins',
        'X_scalers': data_for_model_obj['X_scalers'], #TODO replace with DMO_OBJECT.X_scalers_list
        'Y_scalers': data_for_model_obj['y_scalers_list'] if DMO_OBJECT.data_preparation_object['scale_y_data'] else None, # TODO replace with DMO_OBJECT.Y_scalers_list
        'HISTORY': history,
        'meta_features_used': DMO_OBJECT.data_preparation_object['using_meta_features'] is not None,
        'meta_features_scalers': data_for_model_obj.get('meta_features_scalers', None),
        'bins_found': bins if DMO_OBJECT.using_classification else None,
    }
    return model, obj

def predict_advanced(DMO_obj: DMO.DescriptiveModelObject):
    try:
        scaling_obj = DMO_obj.scaling_object
    except Exception:
        raise ValueError("DMO object does not contain a scaling object. Means you need to train the model first, or provide a scaling object.")


    #===================================X_DATA PREPARATION PART===================================
    try:
        X_sample = DMO_obj.X_pred_sample
    except Exception:
        raise ValueError("X_sample must be provided for prediction.")
    X_sample = X_sample.iloc[-DMO_obj.data_preparation_object['window_size']:].copy()  # Ensure we only use the last window_size rows
    X_sample = X_sample.drop(columns=DMO_obj.data_preparation_object['features_normalization']['features_to_drop'] + DMO_obj.data_preparation_object['target_columns'], errors='ignore')
    X_sample, integrity_check = GeneralSupportiveFunctions.check_X_fuel_integrity(X_sample)
    if not integrity_check:
        warnings.warn("X Input features contain NaN or infinite values after integrity check. Please clean your data before prediction.\nNot gonna interrupt workflow, this predict call will result to None prediction")
        return None
    X_sample = X_sample.values
    X_sample = InstantScale.transform(X=X_sample, scaling_method=scaling_obj['scaling_method'], scaler_list=DMO_obj.X_scalers_list)
    # ===================================X_DATA PREPARATION PART===================================

    # ===================================Y_DATA PREPARATION PART===================================
    if DMO_obj.sequential_output == 'sequential':
        raise(f'BI-At-LSTM model does not support sequential output. Please use a model that supports sequential output or change the DMO object settings.')
     # ===================================Y_DATA PREPARATION PART===================================


    # ===================================MF_DATA PREPARATION PART===================================
    if DMO_obj.data_preparation_object['using_meta_features']:
        try:
            MF_sample = DMO_obj.MF_pred_sample
            MF_sample = np.array(MF_sample)
        except Exception:
            raise ValueError("MF_sample must be provided when using meta features.")
        if any(np.isnan(x) for x in MF_sample):
            warnings.warn("MF Input features contain NaN or infinite values after integrity check. Please clean your data before prediction.\nNot gonna interrupt workflow, this predict call will result to None prediction")
            return None
        MF_sample = InstantScale.fit_transform_mf(X=MF_sample, scaling_method=scaling_obj['scaling_method'], scaler_list=DMO_obj.MF_scalers_list)
    # ===================================MF_DATA PREPARATION PART===================================


    # ===================================PREDICTION PART===================================
    # Prepare model input
    if DMO_obj.data_preparation_object['using_meta_features']:
        model_input = [X_sample[np.newaxis, :, :], MF_sample]
    else:
        model_input = X_sample[np.newaxis, :, :]
    prediction = DMO_obj.active_model.predict(model_input)
    # ===================================PREDICTION PART===================================

    # ===================================INVERSE TRANSFORM PART===================================
    if DMO_obj.using_classification:
        if prediction.ndim == 3:
            # If output is sequence (batch, seq_len, num_bins), take last timestep
            prediction_probs = prediction[0, -1, :]
        else:
            prediction_probs = prediction[0]
        # Sanity check: probabilities sum to 1
        prediction_probs = prediction_probs / np.sum(prediction_probs)
        # Map bins to probabilities as dictionary
        full_unscaled = {float(bin_val): float(prob) for bin_val, prob in zip(DMO_obj.bins, prediction_probs)}

    else:
        if DMO_obj.data_preparation_object['scale_y_data']:
            pred_reshaped = prediction.reshape(-1,prediction.shape[-1]) if prediction.ndim > 2 else prediction.reshape(-1, 1)
            full_unscaled = InstantScale.inverse_transform(X=pred_reshaped, scaling_method=scaling_obj['scaling_method'], scaler_list=DMO_obj.Y_scalers_list)
            full_unscaled = full_unscaled.reshape(prediction.shape)
        else:
            full_unscaled = prediction

        # # Extract last prediction step if sequence output
        # if full_unscaled.ndim > 1 and full_unscaled.shape[1] > 1:
        #     full_unscaled = full_unscaled[0, -1]
        # else:
        #     full_unscaled = full_unscaled.flatten()
    # ===================================INVERSE TRANSFORM PART===================================

    # ===================================RETURN PART===================================
    return full_unscaled




def predict_hedge(
    x_sample: pd.DataFrame,
    model,
    window_size: int,
    scaler_obj: dict,
    used_meta_features: bool,
    columns_to_drop,
    output_chunk=1,
    target_columns=['hedge_parameter1', 'hedge_parameter2'],
    debug_statements: bool = False,
    meta_features_for_this_sample=None
):
    if used_meta_features and meta_features_for_this_sample is None:
        raise ValueError("Meta features are used in the model, but no meta features provided for prediction.")

    try:
        x_scaler_list = scaler_obj['X_scalers']
        y_scaler_list = scaler_obj['Y_scalers']
        if used_meta_features:
            meta_scalers_list = scaler_obj['meta_features_scalers']
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)

        # Extract last window_size rows
        df = x_sample.iloc[-window_size:].copy()

        # Drop unwanted columns including targets
        features_df = df.drop(columns=columns_to_drop + target_columns, errors='ignore')

        # Check for NaN or infinite values and handle them
        if features_df.isna().any().any() or features_df.isin([np.inf, -np.inf]).any().any():
            warnings.warn("Input contains NaN or infinite values.")
            for idx, row in features_df.iterrows():
                for col in features_df.columns:
                    val = row[col]
                    if np.isnan(val):
                        warnings.warn(f'NaN found in column {col} at row {idx}')
                        return None
                    if np.isposinf(val):
                        largest_val = features_df[col][~features_df[col].isin([np.inf, -np.inf, np.nan])].abs().max()
                        features_df.at[idx, col] = 10 * largest_val
                    elif np.isneginf(val):
                        largest_val = features_df[col][~features_df[col].isin([np.inf, -np.inf, np.nan])].abs().max()
                        features_df.at[idx, col] = -10 * largest_val

        # Convert features to numpy array
        features = features_df.to_numpy()

        # Scale features using existing scaler (do NOT fit!)
        if scaler_obj['scaling_method'] in ['robust', 'minmax']:
            features_scaled = x_scaler_list[0].transform(features)
            if used_meta_features:
                if np.isnan(meta_features_for_this_sample).any():
                    warnings.warn(f'NaN found in meta features: {meta_features_for_this_sample}')
                    return None
                Meta_Features_scaled = meta_scalers_list[0].transform(meta_features_for_this_sample.reshape(1, -1))
        else:
            raise ValueError(f"Unsupported scaling method: {scaler_obj['scaling_method']}")

        # Prepare model input
        if used_meta_features:
            model_input = [features_scaled[np.newaxis, :, :], Meta_Features_scaled]
        else:
            model_input = features_scaled[np.newaxis, :, :]

        # Predict scaled output
        prediction = model.predict(model_input)

        # Inverse scale prediction if scaler exists
        if scaler_obj['scaling_method'] in ['minmax', 'robust']:
            if y_scaler_list[0] is not None:
                # Reshape prediction if needed
                pred_reshaped = prediction.reshape(-1, prediction.shape[-1]) if prediction.ndim > 2 else prediction.reshape(-1, 1)
                full_unscaled = y_scaler_list[0].inverse_transform(pred_reshaped)
                # Reshape back to original prediction shape
                full_unscaled = full_unscaled.reshape(prediction.shape)
            else:
                if debug_statements:
                    print('No Y scaler found; returning scaled prediction.')
                full_unscaled = prediction
        else:
            raise ValueError(f"Unsupported scaling method for inverse transform: {scaler_obj['scaling_method']}")

        # Extract last prediction step if sequence output
        if full_unscaled.ndim > 1 and full_unscaled.shape[1] > 1:
            unscaled_prediction = full_unscaled[0, -1]
        else:
            unscaled_prediction = full_unscaled.flatten()

        # if debug_statements:
        print(f"Predicted scaled output: {prediction.flatten()}")
        print(f"Predicted inverse scaled output: {unscaled_prediction}")

        return unscaled_prediction

    except Exception as e:
        print(f'Error during prediction. Incoming features were: {x_sample.columns}, dropped columns: {columns_to_drop}')
        raise e



def predict_hedge_classification(
    x_sample: pd.DataFrame,
    model,
    bins: np.ndarray,
    window_size: int,
    scaler_obj: dict,
    used_meta_features: bool,
    columns_to_drop,
    debug_statements: bool = False,
    meta_features_for_this_sample=None
):
    """
    Predict probability distribution over discrete bins for hedge parameter.

    Returns:
    - dict {bin_value: probability}
    """
    if used_meta_features and meta_features_for_this_sample is None:
        raise ValueError("Meta features are used in the model, but no meta features provided for prediction.")

    try:
        x_scaler_list = scaler_obj['X_scalers']
        y_scaler_list = scaler_obj.get('Y_scalers', [None])  # usually None for classification
        if used_meta_features:
            meta_scalers_list = scaler_obj['meta_features_scalers']
            meta_features_for_this_sample = np.array(meta_features_for_this_sample)

        # Extract last window_size rows
        df = x_sample.iloc[-window_size:].copy()

        # Drop unwanted columns including targets
        features_df = df.drop(columns=columns_to_drop, errors='ignore')

        # Check for NaN or infinite values and handle them
        if features_df.isna().any().any() or features_df.isin([np.inf, -np.inf]).any().any():
            warnings.warn("Input contains NaN or infinite values.")
            for idx, row in features_df.iterrows():
                for col in features_df.columns:
                    val = row[col]
                    if np.isnan(val):
                        warnings.warn(f'NaN found in column {col} at row {idx}')
                        return None
                    if np.isposinf(val):
                        largest_val = features_df[col][~features_df[col].isin([np.inf, -np.inf, np.nan])].abs().max()
                        features_df.at[idx, col] = 10 * largest_val
                    elif np.isneginf(val):
                        largest_val = features_df[col][~features_df[col].isin([np.inf, -np.inf, np.nan])].abs().max()
                        features_df.at[idx, col] = -10 * largest_val

        # Convert features to numpy array
        features = features_df.to_numpy()

        # Scale features using existing scaler (do NOT fit!)
        if scaler_obj['scaling_method'] in ['robust', 'minmax']:
            features_scaled = x_scaler_list[0].transform(features)
            if used_meta_features:
                if np.isnan(meta_features_for_this_sample).any():
                    warnings.warn(f'NaN found in meta features: {meta_features_for_this_sample}')
                    return None
                Meta_Features_scaled = meta_scalers_list[0].transform(meta_features_for_this_sample.reshape(1, -1))
        else:
            raise ValueError(f"Unsupported scaling method: {scaler_obj['scaling_method']}")

        # Prepare model input
        if used_meta_features:
            model_input = [features_scaled[np.newaxis, :, :], Meta_Features_scaled]
        else:
            model_input = features_scaled[np.newaxis, :, :]

        # Predict probability distribution over bins (softmax output)
        prediction_probs = model.predict(model_input)  # shape: (1, num_bins)

        if prediction_probs.ndim == 3:
            # If output is sequence (batch, seq_len, num_bins), take last timestep
            prediction_probs = prediction_probs[0, -1, :]
        else:
            prediction_probs = prediction_probs[0]

        # Sanity check: probabilities sum to 1
        prediction_probs = prediction_probs / np.sum(prediction_probs)

        # Map bins to probabilities as dictionary
        bin_prob_dict = {float(bin_val): float(prob) for bin_val, prob in zip(bins, prediction_probs)}

        if debug_statements:
            print(f"Predicted bin probabilities: {bin_prob_dict}")
        # expected_value = sum(bin_val * prob for bin_val, prob in bin_prob_dict.items())
        # most_probable_bin = max(bin_prob_dict, key=bin_prob_dict.get)
        return bin_prob_dict#, expected_value, most_probable_bin

    except Exception as e:
        print(f'Error during prediction. Incoming features were: {x_sample.columns}, dropped columns: {columns_to_drop}')
        raise e




def predict_hedge_batch(
    dfs,  # list of input DataFrames (fuel dfs)
    model,
    window_size,
    scaler_obj,
    used_meta_features,
    columns_to_drop,
    debug_statements=False,
    meta_features_for_this_sample=None,  # list of meta features arrays or None
    output_chunk_length=60,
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
                x_sample=df,
                model=model,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop,
                debug_statements=debug_statements,
                meta_features_for_this_sample=meta_feat,
                output_chunk=output_chunk_length
            )
            batch_preds.append(pred)

        results.extend(batch_preds)

    return results


def predict_hedge_classification_batch(
    dfs,  # list of input DataFrames (fuel dfs)
    model,
    bins,
    window_size,
    scaler_obj,
    used_meta_features,
    columns_to_drop,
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
            pred = predict_hedge_classification(
                x_sample=df,
                model=model,
                bins=bins,
                window_size=window_size,
                scaler_obj=scaler_obj,
                used_meta_features=used_meta_features,
                columns_to_drop=columns_to_drop,
                debug_statements=debug_statements,
                meta_features_for_this_sample=meta_feat,
            )
            batch_preds.append(pred)

        results.extend(batch_preds)

    return results