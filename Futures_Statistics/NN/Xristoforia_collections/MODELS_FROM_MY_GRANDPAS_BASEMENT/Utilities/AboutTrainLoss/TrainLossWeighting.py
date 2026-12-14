import numpy as np

def create_bins(Y_data, method='freedman_diaconis', step=None, min_val=None, max_val=None):
    """
    Create bins for Y_data using specified method.

    Parameters:
    - Y_data: array-like, target values
    - method: 'freedman_diaconis' or 'fixed_step'
    - step: float or None, step size for 'fixed_step' method. If None, computed automatically.
    - min_val, max_val: optional floats to override min and max of Y_data.

    Returns:
    - bins: np.ndarray of bin edges
    """
    Y_data = np.asarray(Y_data).reshape(-1)
    if min_val is None:
        min_val = np.min(Y_data)
    if max_val is None:
        max_val = np.max(Y_data)

    if method == 'freedman_diaconis':
        # Freedman-Diaconis bin width: 2*IQR / n^(1/3)
        q75, q25 = np.percentile(Y_data, [75 ,25])
        iqr = q75 - q25
        n = len(Y_data)
        bin_width = 2 * iqr / (n ** (1/3)) if iqr > 0 else (max_val - min_val) / 10
        if bin_width == 0:
            bin_width = (max_val - min_val) / 10  # fallback
        num_bins = int(np.ceil((max_val - min_val) / bin_width))
        bins = np.linspace(min_val, max_val, num_bins + 1)

    elif method == 'fixed_step':
        if step is None:
            # Default step: (max-min) / max(1, min_val) if min_val > 0 else (max-min)/10
            if min_val > 0:
                step = (max_val - min_val) / min_val
            else:
                step = (max_val - min_val) / 10
            if step == 0:
                step = 1.0
        bins = np.arange(min_val, max_val + step * 0.5, step)

    else:
        raise ValueError(f"Unsupported binning method: {method}")
    print(f'train loss bins created')
    return bins

def compute_sample_weights(Y_data, bins):
    """
    Compute per-sample weights so that total weight per bin is equalized.

    Parameters:
    - Y_data: array-like, shape (n_samples, ...) target values
    - bins: array-like, bin edges used to bin Y_data

    Returns:
    - sample_weights: np.ndarray, shape (n_samples,), weight for each sample
    """
    Y_data = np.asarray(Y_data)
    n_samples = Y_data.shape[0]

    # Flatten each sample's target values to assign bins, then average weights per sample
    sample_weights = np.zeros(n_samples)

    # Digitize all values in Y_data
    # If Y_data is multi-dimensional per sample, flatten per sample
    for i in range(n_samples):
        vals = Y_data[i].reshape(-1)
        bin_indices = np.digitize(vals, bins) - 1
        bin_indices = np.clip(bin_indices, 0, len(bins) - 2)

        # Count samples per bin globally (only once)
        # We'll compute global counts outside loop for efficiency
        # So here just store bin indices per sample
        sample_weights[i] = bin_indices.mean()  # placeholder

    # Compute global bin counts
    all_vals = Y_data.reshape(-1)
    all_bin_indices = np.digitize(all_vals, bins) - 1
    all_bin_indices = np.clip(all_bin_indices, 0, len(bins) - 2)
    counts = np.bincount(all_bin_indices, minlength=len(bins) - 1)
    counts = np.where(counts == 0, 1, counts)  # avoid div by zero

    # Compute weights per bin: total_samples / (num_bins * count_in_bin)
    total_samples = len(all_vals)
    num_bins = len(bins) - 1
    bin_weights = total_samples / (num_bins * counts)

    # Now assign sample weights based on bin weights averaged over sample's bin indices
    for i in range(n_samples):
        vals = Y_data[i].reshape(-1)
        bin_indices = np.digitize(vals, bins) - 1
        bin_indices = np.clip(bin_indices, 0, len(bins) - 2)
        sample_weights[i] = np.mean(bin_weights[bin_indices])

    print(f'train loss samples created:\n{sample_weights}')
    return sample_weights

