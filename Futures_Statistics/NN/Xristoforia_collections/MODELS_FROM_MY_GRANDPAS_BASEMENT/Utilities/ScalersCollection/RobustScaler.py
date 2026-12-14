from sklearn.preprocessing import RobustScaler
import numpy as np
from tqdm import tqdm

class CustomRobustScaler(RobustScaler):
    _parameter_constraints: dict = {
        "with_centering": ["boolean"],
        "with_scaling": ["boolean"],
        "quantile_range": [tuple],
        "copy": ["boolean"],
        "unit_variance": ["boolean"],
    }

    def __init__(
            self,
            *,
            with_centering=True,
            with_scaling=True,
            quantile_range=(25.0, 75.0),
            copy=True,
            unit_variance=False,
    ):
        self.with_centering = with_centering
        self.with_scaling = with_scaling
        self.quantile_range = quantile_range
        self.copy = copy
        self.unit_variance = unit_variance

        # Call the parent class __init__ with the same parameters
        super().__init__(
            with_centering=with_centering,
            with_scaling=with_scaling,
            quantile_range=quantile_range,
            copy=copy,
            unit_variance=unit_variance,
        )

        # Your additional initialization (if any)
        self._batch_quantiles = []

    def __getattribute__(self, name):
        # Intercept calls to transform and inverse_transform
        if name in ('transform', 'inverse_transform'):
            orig_method = super().__getattribute__(name)

            def hooked_method(X, *args, **kwargs):
                # Preprocess input with _intercept
                self_ref = super(CustomRobustScaler, self)
                X_intercepted = self._intercept(X)
                # Call original method on intercepted input
                result = orig_method(X_intercepted, *args, **kwargs)
                # Reshape result to original shape if input was 3D or 1D
                if hasattr(X, 'shape'):
                    if len(X.shape) == 3:
                        n_samples, seq_len, n_features = X.shape
                        result = result.reshape(n_samples, seq_len, n_features)
                    elif len(X.shape) == 1:
                        result = result.flatten()
                    # 2D inputs usually no reshape necessary
                return result

            return hooked_method
        else:
            # default behavior
            return super().__getattribute__(name)

    def _intercept(self, arr: np.ndarray):
        if arr.ndim == 3:
            n_samples, seq_len, n_features = arr.shape
            arr_reshaped = arr.reshape(-1, n_features)
        elif arr.ndim == 2:
            # MF: [n_samples, n_meta_feats]
            arr_reshaped = arr
        # elif arr.ndim==1:
        #     arr_reshaped = np.array(arr).reshape(-1, 1)
        elif arr.ndim == 1:
            arr_reshaped = np.array(arr).reshape(1, -1)  # reshape to (1, 110)

        else:
            raise ValueError(f"Unsupported shape: {arr.shape}")
        print(f'\tScalerLogs: intercepted array with shape: {arr.shape}, converted to ---> : {arr_reshaped.shape}')
        return arr_reshaped
    def partial_fit(self, filepaths, desc="Partial fit RobustScaler", x_as_static:list=None):
        """
        Incrementally fit using batches of data from npy file paths.
        Accumulates batch quantiles and updates center_ and scale_.
        """
        q_min, q_max = self.quantile_range
        batch_q_list = []
        is_first=True
        for fp in tqdm(filepaths, desc=desc):
            arr = np.load(fp)

            # -----------------------------
            # Remove static columns BEFORE intercept
            # -----------------------------
            # if x_as_static is not None and len(x_as_static) > 0:
            #     # assume arr is 2D [T, F] or 3D [B, T, F]
            #     if arr.ndim == 3:
            #         # reshape to 2D first
            #         orig_shape = arr.shape  # (B,T,F)
            #         arr2 = arr.reshape(-1, orig_shape[-1])
            #         arr2 = np.delete(arr2, x_as_static, axis=1)
            #         arr = arr2
            #     elif arr.ndim == 2:
            #         arr = np.delete(arr, x_as_static, axis=1)
            #     else:
            #         raise ValueError("Unexpected array shape in partial_fit")
            # 1. remove static columns
            if x_as_static:
                dyn_cols = [i for i in range(arr.shape[-1]) if i not in x_as_static]
                arr = arr[..., dyn_cols]
            arr = self._intercept(arr)
            if is_first:
                print(f'Incoming data shape: {arr.shape}')
                is_first = False
            pcts = np.nanpercentile(arr, [q_min, 50, q_max], axis=0)
            batch_q_list.append(pcts)

        batch_qs_array = np.stack(batch_q_list, axis=0)
        self._batch_quantiles.append(batch_qs_array)

        all_quantiles = np.concatenate(self._batch_quantiles, axis=0)  # Concatenate all batches

        self.center_ = np.median(all_quantiles[:, 1, :], axis=0)
        q_min_vals = np.median(all_quantiles[:, 0, :], axis=0)
        q_max_vals = np.median(all_quantiles[:, 2, :], axis=0)
        scale = q_max_vals - q_min_vals
        scale[scale == 0] = 1.0
        self.scale_ = scale

        return self











if __name__ == '__main__':
    import argparse
    import contextlib
    import io
    import os
    import time

    # ----------------------------------------------------------------
    # Config
    # ----------------------------------------------------------------
    parser = argparse.ArgumentParser(
        description='CustomRobustScaler — focused drift + invertibility test'
    )
    parser.add_argument('--samples-dir', required=True,
                        help='Folder containing x_*.npy and y_*.npy')
    parser.add_argument('--x-static', type=int, nargs='*', default=[],
                        help='X column indices to exclude from fitting '
                             '(categoricals / IDs). Pass nothing for none.')
    parser.add_argument('--include-y', action='store_true',
                        help='Also fit/transform Y')
    parser.add_argument('--y-static', type=int, nargs='*', default=[],
                        help='Y column indices to exclude from fitting')
    parser.add_argument('--verify-shards', type=int, default=None,
                        help='Number of shards for the drift check '
                             '(default: all shards)')
    args = parser.parse_args()

    samples_dir = args.samples_dir
    x_static = list(args.x_static)
    y_static = list(args.y_static)

    print(f'[main] samples-dir  = {os.path.abspath(samples_dir)}')
    print(f'[main] x-static     = {x_static if x_static else "(none)"}')
    print(f'[main] include-y    = {args.include_y}')
    print(f'[main] y-static     = {y_static if y_static else "(none)"}')
    print(f'[main] verify-shards= '
          f'{args.verify_shards if args.verify_shards else "all"}')

    # ----------------------------------------------------------------
    # Discover shards
    # ----------------------------------------------------------------
    files = os.listdir(samples_dir)
    x_shards = sorted([os.path.join(samples_dir, f) for f in files
                       if f.startswith('x_') and f.endswith('.npy')
                       and not f.endswith('_scaled.npy')])
    y_shards = sorted([os.path.join(samples_dir, f) for f in files
                       if f.startswith('y_') and f.endswith('.npy')
                       and not f.endswith('_scaled.npy')])

    if not x_shards:
        raise SystemExit('No X shards found.')

    n_verify = args.verify_shards or len(x_shards)
    n_verify = min(n_verify, len(x_shards))

    print()
    print(f'[main] X shards = {len(x_shards)}  '
          f'| verifying on first {n_verify}')
    print(f'[main] Y shards = {len(y_shards)}')
    print(f'[main] example X shape = {np.load(x_shards[0]).shape}')
    if y_shards:
        print(f'[main] example Y shape = {np.load(y_shards[0]).shape}')
    print()

    # ----------------------------------------------------------------
    # Helpers
    # ----------------------------------------------------------------
    def quiet(fn, *a, **kw):
        """Run fn while suppressing its stdout (ScalerLogs spam)."""
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*a, **kw)

    def load_stack(shards, static_idx):
        """Concatenate the first N shards into a 2D array of dynamic columns."""
        dyn = [c for c in range(np.load(shards[0]).shape[-1])
               if c not in static_idx]
        chunks = []
        for p in shards:
            X = np.load(p)
            X2 = X.reshape(-1, X.shape[-1]) if X.ndim == 3 else X
            chunks.append(X2[..., dyn])
        return np.concatenate(chunks, axis=0)

    def transform_dyn(scaler, X, static_idx):
        """Transform only dynamic columns, pass static columns through."""
        if not static_idx:
            return scaler.transform(X)
        dyn = [c for c in range(X.shape[-1]) if c not in static_idx]
        stat = list(static_idx)
        Xs = np.zeros_like(X, dtype=np.float32)
        Xs[..., dyn] = scaler.transform(X[..., dyn])
        Xs[..., stat] = X[..., stat]
        return Xs

    def verdict_from_metric(value, thresholds):
        """thresholds = [excellent_max, good_max, acceptable_max, questionable_max]"""
        a, b, c, d = thresholds
        v = abs(value)
        if v <= a: return 'EXCELLENT'
        if v <= b: return 'GOOD'
        if v <= c: return 'ACCEPTABLE'
        if v <= d: return 'QUESTIONABLE'
        return 'BAD'

    # ----------------------------------------------------------------
    # FIT X
    # ----------------------------------------------------------------
    print('=' * 72)
    print('FIT + TRANSFORM X')
    print('=' * 72)

    x_scaler = CustomRobustScaler()

    t0 = time.time()
    quiet(x_scaler.partial_fit, x_shards,
          desc='Fitting X', x_as_static=x_static)
    t_fit_x = time.time() - t0

    print(f'[fit X]  {t_fit_x:.2f}s  '
          f'center_ shape={x_scaler.center_.shape}  '
          f'scale_ shape={x_scaler.scale_.shape}')

    t0 = time.time()
    for xp in x_shards:
        X = np.load(xp)
        Xs = transform_dyn(x_scaler, X, x_static)
        np.save(xp.replace('.npy', '_scaled.npy'), Xs)
    t_tx_x = time.time() - t0

    print(f'[tx  X]  {t_tx_x:.2f}s  ({len(x_shards)} shards → _scaled.npy)')
    print()

    # ----------------------------------------------------------------
    # VERIFY X
    # ----------------------------------------------------------------
    print('=' * 72)
    print('VERIFY X')
    print('=' * 72)

    # --- Load first N shards, dynamic columns only ---
    X_true = load_stack(x_shards[:n_verify], x_static)
    n_dyn_x = X_true.shape[1]

    # --- Compute true global median and IQR per dynamic column ---
    true_med = np.median(X_true, axis=0)
    q25 = np.percentile(X_true, 25, axis=0)
    q75 = np.percentile(X_true, 75, axis=0)
    true_iqr = q75 - q25

    # --- Estimated values from the scaler ---
    est_med = np.asarray(x_scaler.center_, dtype=np.float64)
    est_scale = np.asarray(x_scaler.scale_, dtype=np.float64)

    # --- Drift metrics ---
    # abs drift in original units
    drift_abs = np.abs(est_med - true_med)
    # residual median in scaled units = (true_med - est_med) / est_scale
    # this is the metric that actually matters
    residual_median = (true_med - est_med) / est_scale

    # --- Test 1: residual median ---
    print('Test 1 — residual median after scaling  (target: |x| ≤ 0.05)')
    print(f'  dynamic columns evaluated: {n_dyn_x}')
    print(f'  |residual median| mean : {np.abs(residual_median).mean():.4f}')
    print(f'  |residual median| max  : {np.abs(residual_median).max():.4f}')
    worst = np.argsort(np.abs(residual_median))[::-1][:3]
    print(f'  worst columns (idx, value): '
          f'{[(int(i), round(float(residual_median[i]), 4)) for i in worst]}')
    v1 = verdict_from_metric(np.abs(residual_median).max(),
                             [0.05, 0.15, 0.30, 0.50])
    print(f'  verdict: {v1}')
    print()

    # --- Test 2: IQR after scaling ---
    iqr_scaled = est_scale  # post-scaling IQR is exactly est_scale since IQR est / scale = 1
    # But actually what we want is: (true_IQR / est_scale). If est_scale == true_IQR, result is 1.
    iqr_after_scaling = true_iqr / est_scale

    print('Test 2 — IQR after scaling  (target: ≈ 1.0)')
    print(f'  IQR after scaling mean : {iqr_after_scaling.mean():.4f}')
    print(f'  IQR after scaling min  : {iqr_after_scaling.min():.4f}')
    print(f'  IQR after scaling max  : {iqr_after_scaling.max():.4f}')
    v2 = verdict_from_metric(np.abs(iqr_after_scaling - 1.0).max(),
                             [0.05, 0.15, 0.30, 0.50])
    print(f'  verdict: {v2}')
    print()

    # --- Test 3: streaming drift vs true global median ---
    print('Test 3 — streaming drift (|est_median − true_global_median| / est_scale)')
    print('  interpretation: how far off the estimator is, in units of IQR')
    print(f'  drift (IQR units) mean : {np.abs(residual_median).mean():.4f}')
    print(f'  drift (IQR units) max  : {np.abs(residual_median).max():.4f}')
    v3 = verdict_from_metric(np.abs(residual_median).max(),
                             [0.05, 0.15, 0.30, 0.50])
    print(f'  verdict: {v3}')
    print()

    # --- Test 4: static columns unchanged ---
    if x_static:
        print(f'Test 4 — static columns passed through unchanged  {x_static}')
        X_raw = np.load(x_shards[0])
        X_scl = np.load(x_shards[0].replace('.npy', '_scaled.npy'))
        diffs = [np.abs(X_raw[..., c] - X_scl[..., c]).max() for c in x_static]
        print(f'  max |raw − scaled| across static cols: {max(diffs):.3e}')
        print(f'  verdict: {"EXACT" if max(diffs) == 0 else "CHANGED"}')
        print()

    # --- Test 5: round-trip ---
    X_raw = np.load(x_shards[0])
    X_scl = transform_dyn(x_scaler, X_raw, x_static)
    if x_static:
        dyn = [c for c in range(X_raw.shape[-1]) if c not in x_static]
        stat = list(x_static)
        X_back = np.zeros_like(X_raw, dtype=np.float32)
        X_back[..., dyn] = x_scaler.inverse_transform(X_scl[..., dyn])
        X_back[..., stat] = X_scl[..., stat]
    else:
        X_back = x_scaler.inverse_transform(X_scl)

    rt_err = np.abs(X_raw - X_back).max()

    print('Test 5 — invertibility  (inverse(transform(X)) == X)')
    print(f'  max |error| : {rt_err:.3e}')
    print(f'  verdict: {"EXACT" if rt_err < 1e-5 else "ERROR"}')
    print()

    # --- Overall X verdict ---
    overall_x = max(v1, v2, v3, key=lambda s: ['EXCELLENT', 'GOOD',
                                               'ACCEPTABLE', 'QUESTIONABLE',
                                               'BAD'].index(s))
    print('=' * 72)
    print(f'X OVERALL: {overall_x}')
    print('=' * 72)
    print()

    # ----------------------------------------------------------------
    # Y (optional)
    # ----------------------------------------------------------------
    if args.include_y and y_shards:
        print('=' * 72)
        print('FIT + TRANSFORM Y')
        print('=' * 72)

        y_scaler = CustomRobustScaler()

        t0 = time.time()
        quiet(y_scaler.partial_fit, y_shards,
              desc='Fitting Y', x_as_static=y_static)
        t_fit_y = time.time() - t0

        print(f'[fit Y]  {t_fit_y:.2f}s  '
              f'center_ shape={y_scaler.center_.shape}  '
              f'scale_ shape={y_scaler.scale_.shape}')

        t0 = time.time()
        for yp in y_shards:
            Y = np.load(yp)
            Ys = transform_dyn(y_scaler, Y, y_static)
            np.save(yp.replace('.npy', '_scaled.npy'), Ys)
        t_tx_y = time.time() - t0

        print(f'[tx  Y]  {t_tx_y:.2f}s  '
              f'({len(y_shards)} shards → _scaled.npy)')
        print()

        # --- Verify Y with same battery ---
        print('=' * 72)
        print('VERIFY Y')
        print('=' * 72)

        Y_true = load_stack(y_shards[:n_verify], y_static)
        n_dyn_y = Y_true.shape[1]

        true_med_y = np.median(Y_true, axis=0)
        q25_y = np.percentile(Y_true, 25, axis=0)
        q75_y = np.percentile(Y_true, 75, axis=0)
        true_iqr_y = q75_y - q25_y

        est_med_y = np.asarray(y_scaler.center_, dtype=np.float64)
        est_scale_y = np.asarray(y_scaler.scale_, dtype=np.float64)

        residual_median_y = (true_med_y - est_med_y) / est_scale_y
        iqr_after_scaling_y = true_iqr_y / est_scale_y

        print('Test 1 — residual median after scaling')
        print(f'  dynamic columns: {n_dyn_y}')
        print(f'  |residual median| mean: '
              f'{np.abs(residual_median_y).mean():.4f}')
        print(f'  |residual median| max : '
              f'{np.abs(residual_median_y).max():.4f}')
        v1y = verdict_from_metric(np.abs(residual_median_y).max(),
                                  [0.05, 0.15, 0.30, 0.50])
        print(f'  verdict: {v1y}')
        print()

        print('Test 2 — IQR after scaling')
        print(f'  IQR mean: {iqr_after_scaling_y.mean():.4f}  '
              f'min: {iqr_after_scaling_y.min():.4f}  '
              f'max: {iqr_after_scaling_y.max():.4f}')
        v2y = verdict_from_metric(np.abs(iqr_after_scaling_y - 1.0).max(),
                                  [0.05, 0.15, 0.30, 0.50])
        print(f'  verdict: {v2y}')
        print()

        print('Test 3 — streaming drift in IQR units')
        print(f'  mean: {np.abs(residual_median_y).mean():.4f}  '
              f'max: {np.abs(residual_median_y).max():.4f}')
        v3y = verdict_from_metric(np.abs(residual_median_y).max(),
                                  [0.05, 0.15, 0.30, 0.50])
        print(f'  verdict: {v3y}')
        print()

        if y_static:
            print(f'Test 4 — static columns passed through  {y_static}')
            Y_raw = np.load(y_shards[0])
            Y_scl = np.load(y_shards[0].replace('.npy', '_scaled.npy'))
            diffs = [np.abs(Y_raw[..., c] - Y_scl[..., c]).max()
                     for c in y_static]
            print(f'  max |raw − scaled|: {max(diffs):.3e}')
            print(f'  verdict: '
                  f'{"EXACT" if max(diffs) == 0 else "CHANGED"}')
            print()

        # Round-trip Y
        Y_raw = np.load(y_shards[0])
        Y_scl = transform_dyn(y_scaler, Y_raw, y_static)
        if y_static:
            dyn = [c for c in range(Y_raw.shape[-1]) if c not in y_static]
            stat = list(y_static)
            Y_back = np.zeros_like(Y_raw, dtype=np.float32)
            Y_back[..., dyn] = y_scaler.inverse_transform(Y_scl[..., dyn])
            Y_back[..., stat] = Y_scl[..., stat]
        else:
            Y_back = y_scaler.inverse_transform(Y_scl)

        rt_err_y = np.abs(Y_raw - Y_back).max()

        print('Test 5 — invertibility')
        print(f'  max |error| : {rt_err_y:.3e}')
        print(f'  verdict: {"EXACT" if rt_err_y < 1e-5 else "ERROR"}')
        print()

        overall_y = max(v1y, v2y, v3y, key=lambda s:
                        ['EXCELLENT', 'GOOD', 'ACCEPTABLE', 'QUESTIONABLE',
                         'BAD'].index(s))
        print('=' * 72)
        print(f'Y OVERALL: {overall_y}')
        print('=' * 72)
        print()

    # ----------------------------------------------------------------
    # Timing summary
    # ----------------------------------------------------------------
    print('=' * 72)
    print('TIMING')
    print('=' * 72)
    print(f'  Fit X    : {t_fit_x:.2f}s')
    print(f'  Transform X: {t_tx_x:.2f}s')
    if args.include_y and y_shards:
        print(f'  Fit Y    : {t_fit_y:.2f}s')
        print(f'  Transform Y: {t_tx_y:.2f}s')
    print()
    print(f'  Scaled shards written to: {os.path.abspath(samples_dir)}')