import warnings
import shap
import numpy as np
import pandas as pd
from darts import TimeSeries
from tqdm import tqdm

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from sklearn.utils import shuffle
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import RandomForestRegressor
from scipy.stats import pearsonr, spearmanr, kendalltau
import dcor
from sklearn.feature_selection import mutual_info_regression




def calculate_validation_samples(validation_hours, window_size, stride, total_hours):
    """
    Calculate how many last samples (windows) overlap with the last validation_hours.

    Parameters:
    - validation_hours: int, number of hours reserved for validation (e.g., 150)
    - window_size: int, length of each sample window in hours (e.g., 100)
    - stride: int, step size between samples in hours (e.g., 5)
    - total_hours: int, total length of the time series in hours

    Returns:
    - n_validation_samples: int, number of last samples overlapping validation period
    """

    # Total number of samples created from the time series
    n_samples = (total_hours - window_size) // stride + 1

    # Calculate the start time of the validation period
    validation_start_time = total_hours - validation_hours

    # Calculate the start time of each sample window (0-based)
    sample_start_times = [i * stride for i in range(n_samples)]

    # Count how many samples have any overlap with validation period
    n_validation_samples = 0
    for start_time in sample_start_times:
        end_time = start_time + window_size
        # Overlap if sample window end is after validation start
        if end_time > validation_start_time:
            n_validation_samples += 1

    return n_validation_samples

def evaluate_features_with_mi_dcor_model(features_accuracy_df):
    print(features_accuracy_df.tail(10))

    feature_columns = [col for col in features_accuracy_df.columns if col != 'actual']

    mi_scores = {}
    dcor_scores = {}
    model_importances = {}

    # Build flattened_targets by repeating actual values according to length of feature lists per row
    repeated_actuals_list = []
    for idx, row in features_accuracy_df.iterrows():
        actual_val = row['actual']
        # Pick one feature to get list length (assuming all features have same length lists)
        # If not, you may want to check or handle differently
        sample_feat = feature_columns[0]
        val_list = row[sample_feat]
        if isinstance(val_list, list) and len(val_list) > 0:
            repeated_actuals_list.extend([actual_val] * len(val_list))
        else:
            # If no list or empty, just add one actual value
            repeated_actuals_list.append(actual_val)
    flattened_targets = np.array(repeated_actuals_list)

    # Flatten each feature independently
    flattened_features = {}
    for feat in feature_columns:
        flattened_vals = []
        for val in features_accuracy_df[feat]:
            if isinstance(val, list):
                flattened_vals.extend(val)
            else:
                flattened_vals.append(val)
        flattened_features[feat] = np.array(flattened_vals)

    # Convert flattened_features dict to DataFrame for model and MI
    X_flat = pd.DataFrame(flattened_features)

    # Check lengths match for MI and model
    if len(flattened_targets) != len(X_flat):
        print(f"Warning: length mismatch between features ({len(X_flat)}) and targets ({len(flattened_targets)})")
        # To avoid errors, truncate to shortest length
        min_len = min(len(flattened_targets), len(X_flat))
        flattened_targets = flattened_targets[:min_len]
        X_flat = X_flat.iloc[:min_len]

    # Compute Mutual Information per feature
    try:
        mi_vals = mutual_info_regression(X_flat, flattened_targets, random_state=42)
        for feat, mi in zip(feature_columns, mi_vals):
            mi_scores[feat] = mi
    except Exception as e:
        print(f"Error computing mutual information: {e}")
        for feat in feature_columns:
            mi_scores[feat] = np.nan

    # Compute distance correlation per feature
    for feat in feature_columns:
        x_vals = flattened_features[feat]
        y_vals = flattened_targets
        if np.std(x_vals) == 0 or np.std(y_vals) == 0:
            dcor_scores[feat] = 0
            continue
        try:
            dcor_scores[feat] = dcor.distance_correlation(x_vals, y_vals)
        except Exception as e:
            print(f"Error computing distance correlation for {feat}: {e}")
            dcor_scores[feat] = np.nan

    # Compute model-based feature importance using RandomForest
    try:
        model = RandomForestRegressor(random_state=42, n_estimators=100)
        model.fit(X_flat, flattened_targets)
        importances = model.feature_importances_
        for feat, imp in zip(feature_columns, importances):
            model_importances[feat] = imp
    except Exception as e:
        print(f"Error computing model importances: {e}")
        for feat in feature_columns:
            model_importances[feat] = np.nan

    # Print results in DataFrame format like your original function
    results_df = pd.DataFrame({
        'Feature': feature_columns,
        'Mutual Information': [mi_scores.get(f, np.nan) for f in feature_columns],
        'Distance Correlation': [dcor_scores.get(f, np.nan) for f in feature_columns],
        'Model Importance': [model_importances.get(f, np.nan) for f in feature_columns]
    })

    print("\nFeature Evaluation Results:")
    print(results_df)

def calculate_and_print_correlations_extended(features_accuracy_df):
    print(features_accuracy_df.tail(10))

    feature_columns = [col for col in features_accuracy_df.columns if col != 'actual']
    results = []

    for feature in feature_columns:
        valid_rows = features_accuracy_df[[feature, 'actual']].dropna()

        if valid_rows.empty:
            alignment_score = np.nan
            corr = np.nan
            pearson_corr = np.nan
            spearman_corr = np.nan
            kendall_corr = np.nan
            dist_corr = np.nan
            mi = np.nan
        else:
            avg_feature_values = valid_rows[feature].apply(lambda x: np.mean(x) if isinstance(x, list) else x)
            alignment_score = ((avg_feature_values * valid_rows['actual']) > 0).mean() * 100

            try:
                flattened_feature_values = np.concatenate(valid_rows[feature].values)
                repeated_actual_values = np.repeat(valid_rows['actual'].values,
                                                   [len(x) for x in valid_rows[feature].values])

                if np.std(flattened_feature_values) == 0 or np.std(repeated_actual_values) == 0:
                    corr = pearson_corr = spearman_corr = kendall_corr = dist_corr = mi = np.nan
                else:
                    corr = np.corrcoef(flattened_feature_values, repeated_actual_values)[0, 1]
                    pearson_corr, _ = pearsonr(flattened_feature_values, repeated_actual_values)
                    spearman_corr, _ = spearmanr(flattened_feature_values, repeated_actual_values)
                    kendall_corr, _ = kendalltau(flattened_feature_values, repeated_actual_values)
                    dist_corr = dcor.distance_correlation(flattened_feature_values, repeated_actual_values)

                    # Mutual Information estimation (regression type)
                    # Reshape for sklearn
                    X_feat = flattened_feature_values.reshape(-1, 1)
                    y_target = repeated_actual_values
                    mi = mutual_info_regression(X_feat, y_target, random_state=42)[0]

            except Exception as e:
                print(f"Error computing correlations for feature {feature}: {e}")
                corr = pearson_corr = spearman_corr = kendall_corr = dist_corr = mi = np.nan

        results.append([feature, alignment_score, corr, pearson_corr, spearman_corr, kendall_corr, dist_corr, mi])

    columns = ['Feature', 'Alignment Score', 'Correlation', 'Pearson Correlation',
               'Spearman Correlation', 'Kendall Tau', 'Distance Correlation', 'Mutual Information']

    results_df = pd.DataFrame(results, columns=columns)
    print("\nExtended Feature Evaluation Results:")
    print(results_df)

def calculate_alignment_and_correlation_with_lists_hedge(features_accuracy_df):
    import numpy as np
    import pandas as pd

    # print(features_accuracy_df.tail(10))
    # Initialize dictionaries to store alignment scores and correlations
    alignment_scores = {}
    correlations = {}

    # Identify feature columns (excluding 'actual')
    feature_columns = [col for col in features_accuracy_df.columns if col != 'actual']

    # Determine the number of values in 'actual' (assumes all rows have the same structure)
    first_valid_actual = features_accuracy_df['actual'].dropna().iloc[0]
    num_actual_values = len(first_valid_actual) if isinstance(first_valid_actual, list) else 1

    for feature in feature_columns:
        # Drop rows with NaN values in the current feature or 'actual'
        valid_rows = features_accuracy_df[[feature, 'actual']].dropna()

        # Skip calculation if no valid rows remain
        if valid_rows.empty:
            alignment_scores[feature] = [None] * num_actual_values
            correlations[feature] = [None] * num_actual_values
            continue

        # Initialize lists to store alignment scores and correlations for each actual value
        feature_alignment_scores = []
        feature_correlations = []

        for i in range(num_actual_values):
            # Extract the i-th value from 'actual'
            actual_values = valid_rows['actual'].apply(lambda x: x[i] if isinstance(x, list) else x)

            # Calculate alignment score using the average of each list
            avg_feature_values = valid_rows[feature].apply(lambda x: np.mean(x) if isinstance(x, list) else x)
            alignment_score = sum(avg_feature_values * actual_values > 0) / len(valid_rows) * 100
            feature_alignment_scores.append(alignment_score)

            # Flatten the feature values for correlation calculation
            flattened_feature_values = np.concatenate(valid_rows[feature].values)
            repeated_actual_values = np.repeat(actual_values.values, [len(x) for x in valid_rows[feature].values])

            # Calculate correlation
            correlation = np.corrcoef(flattened_feature_values, repeated_actual_values)[0, 1]
            feature_correlations.append(correlation)

        # Store the results for the current feature
        alignment_scores[feature] = feature_alignment_scores
        correlations[feature] = feature_correlations

    # Convert results to DataFrames for better readability
    alignment_scores_df = pd.DataFrame.from_dict(alignment_scores, orient='index',
                                                 columns=[f'Alignment Score on Actual {i+1}' for i in range(num_actual_values)])
    correlations_df = pd.DataFrame.from_dict(correlations, orient='index',
                                             columns=[f'Correlation with Actual {i+1}' for i in range(num_actual_values)])

    # Reset index to include feature names as a column
    alignment_scores_df.reset_index(inplace=True)
    correlations_df.reset_index(inplace=True)
    alignment_scores_df.rename(columns={'index': 'Feature'}, inplace=True)
    correlations_df.rename(columns={'index': 'Feature'}, inplace=True)

    # print("Alignment Scores:")
    # print(alignment_scores_df)
    #
    # print("\nCorrelations:")
    # print(correlations_df)

    return alignment_scores_df, correlations_df

def calculate_alignment_and_correlation(meta_features_accuracy_df):
    # Initialize dictionaries to store alignment scores and correlations
    alignment_scores = {}
    correlations = {}
    # Save the DataFrame to a CSV file for debugging
    meta_features_accuracy_df.to_csv('meta_features_and_actuals.csv')
    # Identify feature columns (excluding 'actual')
    feature_columns = [col for col in meta_features_accuracy_df.columns if col != 'actual']
    actual_values = meta_features_accuracy_df['actual']

    for feature in feature_columns:
        # Drop rows with NaN values in the current feature or 'actual'
        valid_rows = meta_features_accuracy_df[[feature, 'actual']].dropna()

        # Skip calculation if no valid rows remain
        if valid_rows.empty:
            alignment_scores[feature] = None
            correlations[feature] = None
            continue

        # Calculate alignment score: Count where feature_prediction * actual > 0
        alignment_score = sum(valid_rows[feature] * valid_rows['actual'] > 0) / len(valid_rows) * 100
        alignment_scores[feature] = alignment_score

        # Calculate correlation between feature predictions and actual values
        correlation = valid_rows[feature].corr(valid_rows['actual'])
        correlations[feature] = correlation

    # Convert results to DataFrames for better readability
    alignment_scores_df = pd.DataFrame(list(alignment_scores.items()), columns=['Feature', 'Alignment Score'])
    correlations_df = pd.DataFrame(list(correlations.items()), columns=['Feature', 'Correlation'])

    return alignment_scores_df, correlations_df

def calculate_alignment_and_correlation_hedge(meta_features_accuracy_df):
    for _,row in meta_features_accuracy_df.iterrows():
        for column in meta_features_accuracy_df.columns:
            if np.isnan(row[column]).any() or np.isinf(row[column]).any():
                warnings.warn(f'NaN or Inf value found in the meta features, this is gonna cause problems to training: {column}')
    # Initialize dictionaries to store alignment scores and correlations
    alignment_scores = {}
    correlations = {}

    # Save the DataFrame to a CSV file for debugging
    # meta_features_accuracy_df.to_csv('meta_features_and_actuals.csv')

    # Identify feature columns (excluding 'actual')
    feature_columns = [col for col in meta_features_accuracy_df.columns if col != 'actual']

    # Determine the number of values in 'actual' (assumes all rows have the same structure)
    first_valid_actual = meta_features_accuracy_df['actual'].dropna().iloc[0]
    num_actual_values = len(first_valid_actual) if isinstance(first_valid_actual, list) else 1

    for feature in feature_columns:
        # Drop rows with NaN values in the current feature or 'actual'
        valid_rows = meta_features_accuracy_df[[feature, 'actual']].dropna()

        # Skip calculation if no valid rows remain
        if valid_rows.empty:
            alignment_scores[feature] = [None] * num_actual_values
            correlations[feature] = [None] * num_actual_values
            continue

        # Initialize lists to store alignment scores and correlations for each actual value
        feature_alignment_scores = []
        feature_correlations = []

        for i in range(num_actual_values):
            # Extract the i-th value from 'actual'
            actual_values = valid_rows['actual'].apply(lambda x: x[i] if isinstance(x, list) else x)

            # Calculate alignment score: Count where feature_prediction * actual > 0
            alignment_score = sum(valid_rows[feature] * actual_values > 0) / len(valid_rows) * 100
            feature_alignment_scores.append(alignment_score)

            # Calculate correlation between feature predictions and actual values
            correlation = valid_rows[feature].corr(actual_values)
            feature_correlations.append(correlation)

        # Store the results for the current feature
        alignment_scores[feature] = feature_alignment_scores
        correlations[feature] = feature_correlations

    # Convert results to DataFrames for better readability
    alignment_scores_df = pd.DataFrame.from_dict(alignment_scores, orient='index',
                                                 columns=[f'Alignment Score on Actual {i+1}' for i in range(num_actual_values)])
    correlations_df = pd.DataFrame.from_dict(correlations, orient='index',
                                             columns=[f'Correlation with Actual {i+1}' for i in range(num_actual_values)])

    # Reset index to include feature names as a column
    alignment_scores_df.reset_index(inplace=True)
    correlations_df.reset_index(inplace=True)
    alignment_scores_df.rename(columns={'index': 'Feature'}, inplace=True)
    correlations_df.rename(columns={'index': 'Feature'}, inplace=True)

    return alignment_scores_df, correlations_df

def perform_shap_analysis(model, seq_len, n_features, n_samples, X_scaled, features_names=None, MetaFeatures_scaled=None, used_meta_features=False,meta_features_names=None):
    # ============================================
    # SHAP Analysis with random subset, progress bar, and aggregated results
    # ============================================

    # Define number of meta features
    if used_meta_features:
        n_meta_features = MetaFeatures_scaled.shape[1]
    else:
        n_meta_features = 0


    if features_names is None:
        features_names = [f"feature_{i}" for i in range(n_features)]

    # Provide or fallback meta feature names
    if used_meta_features:
        if meta_features_names is None:
            meta_features_names = [f"meta_feat_{i}" for i in range(n_meta_features)]
    else:
        meta_features_names = []

    # Parameters
    shap_sample_size = 50  # number of samples to explain
    background_size = 100  # background dataset size for KernelExplainer
    nsamples = 200  # number of perturbations per sample (reduce from default for speed)

    # Select random subset of samples to explain
    if n_samples > shap_sample_size:
        explain_indices = np.random.choice(n_samples, shap_sample_size, replace=False)
    else:
        explain_indices = np.arange(n_samples)

    if used_meta_features:
        X_main_reshaped = X_scaled[explain_indices].reshape(len(explain_indices), -1)
        Meta_Features_scaled_reshaped = MetaFeatures_scaled[explain_indices].reshape(len(explain_indices), -1)
        X_shap = np.hstack([X_main_reshaped, Meta_Features_scaled_reshaped])
    else:
        X_shap = X_scaled[explain_indices].reshape(len(explain_indices), -1)

    # Prepare background dataset similarly (random sample from training data)
    if used_meta_features:
        bg_indices = np.random.choice(n_samples, background_size, replace=False)
        bg_main_reshaped = X_scaled[bg_indices].reshape(background_size, -1)
        bg_meta_reshaped = MetaFeatures_scaled[bg_indices].reshape(background_size, -1)
        background = np.hstack([bg_main_reshaped, bg_meta_reshaped])
    else:
        bg_indices = np.random.choice(n_samples, background_size, replace=False)
        background = X_scaled[bg_indices].reshape(background_size, -1)

    # After creating X_shap and background but before SHAP explainer
    print("\n=== SHAP Input Checks ===")
    print(f"X_shap shape: {X_shap.shape}")
    print(f"Background shape: {background.shape}")
    print(f"Meta features names: {meta_features_names}")

    # Check aligned dimensions
    expected_total_features = (seq_len * len(features_names)) + len(meta_features_names)
    print(f"Expected total features: {expected_total_features}")
    print(f"Actual X_shap features: {X_shap.shape[1]}")


    def check_nan_inf(arr, name):
        if np.isnan(arr).any():
            print(f"NaN found in {name}")
        if np.isinf(arr).any():
            print(f"Inf found in {name}")

    check_nan_inf(X_shap, "X_shap")
    check_nan_inf(background, "background")

    def clean_nans(X, name):
        nan_mask = np.isnan(X)
        total_nans = nan_mask.sum()
        print(f"Total NaNs found in {name}: {total_nans}")

        # Replace NaNs with zero (or another value or imputation method)
        X_clean = np.nan_to_num(X, nan=0.0, posinf=1e10, neginf=-1e10)

        return X_clean, total_nans

    X_shap, nans_in_X_shap = clean_nans(X_shap, "X_shap")
    background, nans_in_background = clean_nans(background, "background")

    print(f"After cleaning, NaNs removed from X_shap: {nans_in_X_shap}")
    print(f"After cleaning, NaNs removed from background: {nans_in_background}")

    def check_extremes(arr, name, threshold=1e8):
        if np.any(arr > threshold):
            print(f"Large values found in {name}")
        if np.any(arr < -threshold):
            print(f"Small values found in {name}")

    check_extremes(X_shap, "X_shap")
    check_extremes(background, "background")

    def check_zero_variance(arr, name):
        variances = np.var(arr, axis=0)
        zero_var_cols = np.where(variances == 0)[0]
        if len(zero_var_cols) > 0:
            print(f"Zero variance columns in {name}: {zero_var_cols}")

    check_zero_variance(X_shap, "X_shap")
    check_zero_variance(background, "background")


    # X_shap = np.nan_to_num(X_shap, nan=0.0, posinf=1e10, neginf=-1e10)
    # background = np.nan_to_num(background, nan=0.0, posinf=1e10, neginf=-1e10)

    def check_nan_inf(arr, name):
        n_nan = np.isnan(arr).sum()
        n_inf = np.isinf(arr).sum()
        print(f"{name}: NaNs={n_nan}, Infs={n_inf}")

    check_nan_inf(X_shap, "X_shap")
    check_nan_inf(background, "background")



    check_nan_inf(X_shap, "X_shap after zero var removal")
    check_nan_inf(background, "background after zero var removal")

    # Total expected model calls for progress bar
    total_calls = nsamples * X_shap.shape[0]
    pbar = tqdm(total=total_calls, desc="SHAP total progress")

    def combined_predict_fn_with_progress(X_combined):
        preds = []
        n_samples_local = X_combined.shape[0]
        print(f"\n=== SHAP Prediction Input Shape ===")  # <-- ADD THIS
        print(f"Input shape to prediction function: {X_combined.shape}")

        inner_pbar = tqdm(total=n_samples_local, desc="SHAP sample progress")
        for i in range(n_samples_local):
            inner_pbar.update(1)
            x_sample = X_combined[i, :seq_len * n_features]
            meta_sample = X_combined[i, seq_len * n_features:]

            print(f"\nSample {i}:")
            print(f"Main features sample shape: {x_sample.shape}")
            print(f"Meta features sample shape: {meta_sample.shape}")

            # Check for NaNs/Infs in raw input
            if np.isnan(x_sample).any() or np.isinf(x_sample).any():
                print(f"NaN or Inf detected in x_sample at index {i}")
            if np.isnan(meta_sample).any() or np.isinf(meta_sample).any():
                print(f"NaN or Inf detected in meta_sample at index {i}")

            try:
                features_scaled = x_sample.reshape(seq_len, n_features)
            except Exception as e:
                print(f"Reshape error at index {i}: {e}")
                raise

            # Check features_scaled for NaNs/Infs
            if np.isnan(features_scaled).any() or np.isinf(features_scaled).any():
                print(f"NaN or Inf detected in features_scaled at index {i}")

            # Construct dummy_padded and scaled_input
            try:
                dummy_padded = np.vstack([features_scaled[:, 0].reshape(-1, 1), [[0.0]]])
                scaled_input = dummy_padded[:-1]
            except Exception as e:
                print(f"Error constructing dummy_padded at index {i}: {e}")
                raise

            # Check scaled_input
            if np.isnan(scaled_input).any() or np.isinf(scaled_input).any():
                print(f"NaN or Inf detected in scaled_input at index {i}")

            target_series = TimeSeries.from_values(scaled_input)

            if n_meta_features > 0:
                # Use updated meta feature names
                meta_df = pd.DataFrame(meta_sample.reshape(1, -1), columns=meta_features_names)
                ts_with_meta = target_series.with_static_covariates(meta_df)
            else:
                ts_with_meta = target_series

            past_covariates = TimeSeries.from_values(features_scaled)

            # Predict
            pred = model.predict(n=1, series=ts_with_meta, past_covariates=past_covariates, verbose=0)
            preds.append(pred.values()[0][0])

            pbar.update(1)
        inner_pbar.close()
        return np.array(preds)

    # Create SHAP explainer
    explainer = shap.KernelExplainer(combined_predict_fn_with_progress, background)

    # Compute SHAP values with limited nsamples for speed
    shap_values = explainer.shap_values(X_shap, nsamples=nsamples, silent=False)

    pbar.close()

    print("shap_values type:", type(shap_values))
    if isinstance(shap_values, list):
        print("Number of outputs:", len(shap_values))
        print("Shape of first output:", shap_values[0].shape)
        shap_values = shap_values[0]  # assuming single output for simplicity
    else:
        print("shap_values shape:", shap_values.shape)

    print("X_shap shape:", X_shap.shape)
    print("Number of features in X_shap:", X_shap.shape[1])
    print("Number of base features:", n_features)
    print("Sequence length:", seq_len)

    # Prepare expanded feature names for flattened time series features
    expanded_feature_names = []
    for t in range(seq_len):
        for feat in features_names if features_names is not None else [f"feature_{i}" for i in range(n_features)]:
            expanded_feature_names.append(f"{feat}_t{t}")

    # Append meta feature names if any
    if used_meta_features:
        expanded_feature_names.extend(meta_features_names)

    # Check lengths match
    assert len(expanded_feature_names) == X_shap.shape[1], \
        f"Feature names length {len(expanded_feature_names)} does not match X_shap features {X_shap.shape[1]}"

    # Plot SHAP summary on full flattened features
    shap.summary_plot(shap_values, X_shap, feature_names=expanded_feature_names)

    # --- Aggregate SHAP values over time dimension to get per-base-feature importance ---

    num_samples = shap_values.shape[0]
    num_total_features = shap_values.shape[1]
    num_meta = n_meta_features
    num_flat_features = seq_len * n_features  # main features count

    # Separate main and meta SHAP values if meta exists
    if num_meta > 0:
        shap_main = shap_values[:, :num_flat_features]
        shap_meta = shap_values[:, num_flat_features:]
    else:
        shap_main = shap_values
        shap_meta = None

    # Reshape main SHAP values to (samples, seq_len, n_features)
    shap_main_reshaped = shap_main.reshape(num_samples, seq_len, n_features)

    # Aggregate over time axis (e.g., sum or mean)
    shap_main_agg = np.sum(shap_main_reshaped, axis=1)  # shape: (samples, n_features)

    # Prepare aggregated feature names (base features only)
    base_feature_names = features_names if features_names is not None else [f"feature_{i}" for i in range(n_features)]

    # If meta features exist, append their SHAP values and names
    if shap_meta is not None:
        # Aggregate meta features SHAP values as is (no reshape needed)
        shap_agg = np.hstack([shap_main_agg, shap_meta])
        agg_feature_names = base_feature_names + meta_features_names
    else:
        shap_agg = shap_main_agg
        agg_feature_names = base_feature_names

    # Plot aggregated SHAP summary for base features (+ meta)
    shap.summary_plot(shap_agg, np.hstack([
        # For plotting, aggregate input features similarly (mean over time)
        X_shap[:, :num_flat_features].reshape(num_samples, seq_len, n_features).mean(axis=1),
        X_shap[:, num_flat_features:] if num_meta > 0 else np.empty((num_samples, 0))
    ]), feature_names=agg_feature_names)

    # Assuming shap_agg is your aggregated SHAP values of shape (num_samples, num_features)
    mean_abs_shap = np.mean(np.abs(shap_agg), axis=0)

    print("Feature importance (mean absolute SHAP values):")
    for name, val in zip(agg_feature_names, mean_abs_shap):
        print(f"{name}: {val:.6f}")
    exit(f'shap end')
    # ============================================
    # End of SHAP analysis
    # ============================================