import numpy as np
import pandas as pd
import tqdm
from scipy.stats import linregress
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc


def ou_forecast(xt, theta, mu, sigma, tau, dt=1 / 24):
    """Predict using multivariate-trained parameters"""
    mean = xt * np.exp(-theta * tau * dt) + mu * (1 - np.exp(-theta * tau * dt))
    var = (sigma ** 2 / (2 * theta)) * (1 - np.exp(-2 * theta * tau * dt)) if theta > 0 else sigma ** 2 * tau * dt
    return mean, np.sqrt(var)


def fit_ou_params_multivariate(df_window, dt=1 / 24):
    """ROBUST: ALL 35 columns → Z-normalized → SMART merge → fit OU → predict close"""
    price_cols = [col for col in df_window.columns if col != 'timestamp']

    if len(price_cols) == 0 or 'close' not in price_cols:
        return 0, 0, 0, 0

    # STEP 1: ROBUST Z-NORMALIZATION
    normalized_cols = {}
    valid_cols = []

    for col in price_cols:
        data = df_window[col].fillna(method='ffill').dropna()
        if len(data) < 5:
            continue

        std_val = data.std()
        if (std_val > 1e-8 and
                np.isfinite(std_val) and
                np.isfinite(data.values).all()):  # FIXED: data.values
            mean_col = data.mean()
            normalized_cols[col] = (data - mean_col) / std_val
            valid_cols.append(col)

    if len(valid_cols) == 0:
        return 0, 0, 0, 0

    # STEP 2: SMART WEIGHTS for YOUR columns
    smart_weights = {}
    for col in valid_cols:
        col_lower = col.lower()
        if col == 'close':
            smart_weights[col] = 3.0
        elif col in ['open', 'high', 'low']:
            smart_weights[col] = 1.5
        elif 'vwap' in col_lower:
            smart_weights[col] = 1.8
        elif any(x in col_lower for x in ['vol', 'volume', 'amount']):
            smart_weights[col] = 0.8
        elif any(x in col_lower for x in ['cvd', 'net_volume', 'trade_imbalance', 'aggression_ratio']):
            smart_weights[col] = 1.3
        elif 'premium' in col_lower:
            smart_weights[col] = 1.1
        elif any(x in col_lower for x in ['depth', 'imbalance']):
            smart_weights[col] = 1.0
        elif col_lower in ['fundingrate', 'markprice']:
            smart_weights[col] = 0.9
        else:
            smart_weights[col] = 0.5

    # STEP 3: Correlation boost
    if 'close' in normalized_cols:
        close_corr = normalized_cols['close']
        for col in valid_cols:
            if col != 'close':
                corr = abs(normalized_cols[col].corr(close_corr))
                smart_weights[col] *= min(corr, 1.0)

    # STEP 4: Build multivariate signal
    multivariate_signal = pd.Series(0.0, index=df_window.index)
    total_weight = sum(smart_weights.values())

    if total_weight == 0:
        return 0, 0, 0, 0

    for col in valid_cols:
        col_data = df_window[col].fillna(method='ffill')
        norm_data = normalized_cols[col].reindex(col_data.index, method='ffill')
        multivariate_signal += smart_weights[col] * norm_data

    multivariate_signal /= total_weight

    # STEP 5: Safe OU fit
    prices = multivariate_signal.dropna()
    if len(prices) < 10:
        return 0, 0, 0, 0

    prices_safe = np.maximum(prices - prices.min() + 1e-6, 1e-6)
    log_prices = np.log(prices_safe)

    if np.any(~np.isfinite(log_prices)):
        return 0, 0, 0, 0

    X = log_prices[:-1]
    Y = np.diff(log_prices) / dt

    if len(X) < 3 or np.any(~np.isfinite(X)) or np.any(~np.isfinite(Y)):
        return 0, 0, 0, 0

    slope, intercept, r_value, _, _ = linregress(X, Y)
    theta = -slope

    if theta <= 0 or not np.isfinite(theta):
        return 0, 0, 0, 0

    mu = intercept / slope * dt if slope != 0 else 0
    residuals = Y - (intercept + slope * X)
    sigma = np.sqrt(np.var(residuals) / dt)

    # FIXED: Check each scalar individually
    if not (np.isfinite(mu) and np.isfinite(sigma)):
        return 0, 0, 0, 0

    return theta, mu, sigma, r_value ** 2



def ou_rolling_backtest(df, window_sizes, coin, dt=1 / 24, timeframe='1h'):
    all_results = []

    print(f"\n=== {coin} {timeframe} ===")
    print(f"   {len(df)} rows")

    pbar1 = tqdm.tqdm(total=len(window_sizes), desc='Windows')

    for window_size in window_sizes:
        # print(f"\n  Window {window_size}...")
        results = []
        i = 0
        skip_count = 0
        pred_count = 0

        while i + window_size <= len(df):
            fit_end = i + window_size  # CURRENT fit end (1000)

            # FIT on [i:fit_end]
            fit_data = df.iloc[i:fit_end]
            theta, mu, sigma, r2 = fit_ou_params_multivariate(fit_data, dt=dt)

            # print(f"Fit[{i}:{fit_end}]: theta={theta:.1f}, mu={mu:.6f}, r2={r2:.3f}")

            if (theta <= 0 or not np.isfinite(theta) or not np.isfinite(mu) or
                    not np.isfinite(sigma) or r2 < 0 or not np.isfinite(r2)):
                skip_step = max(10,int(window_size * 0.05))
                print(f"  ❌ BAD FIT → Skip {skip_step}")
                i += skip_count
                skip_count += 1
                continue

            # Calculate z-score + half-life
            close_now = df['close'].iloc[fit_end - 1]
            if not np.isfinite(close_now) or close_now <= 0:
                skip_step = max(10,int(window_size * 0.05))
                print(f"  ❌ BAD CLOSE → Skip {skip_step}")
                i += skip_step
                skip_count += 1
                continue

            close_log = np.log(close_now)
            z_score = (close_log - mu) / (sigma / np.sqrt(2 * theta))
            signal_strength = abs(z_score)  # **ADDED BACK**
            h = np.log(2) / theta * (24 / dt)

            # print(f"  z={z_score:.2f}, h={h:.1f}h")

            # **FIND MAX PREDICTION HORIZON**
            max_tau = 0
            max_pred_idx = fit_end  # At least next candle

            for mult in [0.25, 0.5, 1.0, 2.0]:
                target_h = mult * h
                tau = int(np.clip(target_h, 1, 48))
                pred_idx = fit_end + tau - 1  # 1000 + 48 = 1048

                if pred_idx >= len(df):
                    break

                pred_start = df['close'].iloc[fit_end]
                pred_end = df['close'].iloc[pred_idx]

                if np.isfinite(pred_start) and np.isfinite(pred_end):
                    max_tau = tau
                    max_pred_idx = pred_idx  # 1048

            if max_tau == 0:
                skip_step = max(10,int(window_size * 0.05))
                print(f"  ❌ NO PRED → Skip {skip_step}")
                i += skip_step
                skip_count += 1
                continue

            # **SAVE ALL PREDICTIONS** up to max_pred_idx
            suggested_dir = 'Long' if z_score < 0 else 'Short'
            for mult, horizon_name in zip([0.25, 0.5, 1.0, 2.0], ['h/4', 'h/2', 'h', '2h']):
                target_h = mult * h
                tau = int(np.clip(target_h, 1, 48))
                pred_idx = fit_end + tau - 1

                if pred_idx > max_pred_idx or pred_idx >= len(df):
                    continue

                pred_start_close = df['close'].iloc[fit_end]
                pred_end_close = df['close'].iloc[pred_idx]

                final_pnl = ((pred_end_close - pred_start_close) / pred_start_close * 100
                             if suggested_dir == 'Long' else
                             (pred_start_close - pred_end_close) / pred_start_close * 100)

                pred_log_close, _ = ou_forecast(close_log, theta, mu, sigma, tau=tau, dt=dt)
                pred_close = np.exp(pred_log_close)
                error_pct = (pred_close - pred_end_close) / pred_end_close * 100 if pred_end_close != 0 else 0
                results.append({
                    'coin': coin,
                    'timeframe': timeframe,
                    'window_size': window_size,
                    'fit_start_idx': i,
                    'fit_end_idx': fit_end - 1,
                    'fit_start_time': df['timestamp'].iloc[i],
                    'fit_end_time': df['timestamp'].iloc[fit_end - 1],
                    'pred_start_time': df['timestamp'].iloc[fit_end],
                    'pred_end_time': df['timestamp'].iloc[pred_idx],
                    'half_life_h': round(h, 2),
                    'horizon': horizon_name,
                    'tau_hours': tau,
                    'theta': round(theta, 4),
                    'mu': round(mu, 6),
                    'sigma': round(sigma, 4),
                    'r2': round(r2, 4),
                    'z_score': round(z_score, 3),
                    'signal_strength': round(signal_strength, 3),  # **ADDED BACK**
                    'suggested_dir': suggested_dir,
                    'pred_start_close': round(pred_start_close, 4),
                    'pred_end_close': round(pred_end_close, 4),
                    'pred_close': round(pred_close, 4),
                    'final_pnl': round(final_pnl, 4),
                    'error_pct': round(error_pct, 2)
                })

            # **NEXT FIT ENDS at max_pred_idx** → **fit_start = max_pred_idx - window_size**
            next_fit_end = max_pred_idx  # 1048
            next_fit_start = next_fit_end - window_size  # 1048 - 1000 = 48
            skip_step = max(10,int(window_size * 0.05))
            i = max(i + skip_step, next_fit_start)  # Move to 48 (or +50 if smaller)
            # print(f'Currently: {i} / {len(df)}')
            # print(f"  ✅ max_pred={max_pred_idx} → Next fit[{i}:{next_fit_end}] (jump {i - fit_end})")

        # print(f"  🎯 Window {window_size}: {pred_count} predictions, {skip_count} skips")
        if results:
            all_results.append(pd.DataFrame(results))

    pbar1.close()
    return pd.concat(all_results, ignore_index=True) if all_results else pd.DataFrame()
# CONFIG + USAGE (unchanged)
timeframe_configs = {
    '1min': {'window_sizes': [1000, 2000, 3000, 5000, 7500, 10000], 'dt': 1 / 1440},
    '15min': {'window_sizes': [100, 250, 350, 500, 700, 1000], 'dt': 1 / 96},
    '30min': {'window_sizes': [100, 150, 200, 250, 300, 350, 500], 'dt': 1 / 48},
    '1h': {'window_sizes': [48, 72, 96, 120, 168, 500], 'dt': 1 / 24},
    '2h': {'window_sizes': [24, 36, 48, 60, 84, 150 ], 'dt': 1 / 12},
    '4h': {'window_sizes': [12, 18, 24, 30, 42, 75, 100], 'dt': 1 / 6}
}


if __name__ == "__main__":
    coins = ['BTC/USDT', 'SOL/USDT', 'ETH/USDT']
    all_timeframe_results = []

    for coin in coins:
        raw_df = mdfc.get_coin_data_advanced(coin, '2024-01-01 00:00:00', '2025-10-01 00:00:00', '1min')
        print(f'using cols: {raw_df.columns}')

        for tf_name, config in timeframe_configs.items():
            print(f"\n{'=' * 60}")
            print(f"TESTING {tf_name.upper()}")
            print(f"{'=' * 60}")

            df_agg = mdfc.aggregate_df_agg(raw_df, tf_name, aggregate_from_back=True)
            results_df = ou_rolling_backtest(df_agg, config['window_sizes'], coin, config['dt'], tf_name)

            if not results_df.empty:
                all_timeframe_results.append(results_df)

    final_results = pd.concat(all_timeframe_results, ignore_index=True)

    # DUAL SUMMARY: |z| > 1.0 vs ALL signals
    print("\n" + "=" * 120)
    print("Z-SCORE |1.0| FILTERED SIGNALS")
    print("=" * 120)

    z1_signals = final_results[final_results['signal_strength'] >= 1.0]
    grouped_z1 = z1_signals.groupby(['coin', 'timeframe', 'window_size', 'horizon'])

    for name, group in grouped_z1:
        if len(group) >= 10:
            coin, tf, window, horizon = name
            total_pnl = group['final_pnl'].sum()
            total_cases = len(group)
            avg_pnl = total_pnl / total_cases

            win_rate = (group['final_pnl'] > 0).mean() * 100
            long_trades = group[group['suggested_dir'] == 'Long']
            short_trades = group[group['suggested_dir'] == 'Short']

            print(f"\n📈 |z|>1.0 | {coin} | {tf} | {window} | {horizon}")
            print(f"   PnL: {total_pnl:.1f}% | Avg: {avg_pnl:.3f}% | Cases: {total_cases}")
            print(f"   Win: {win_rate:.1f}% | Long: {len(long_trades)} | Short: {len(short_trades)}")

    print("\n" + "=" * 120)
    print("ALL SIGNALS (No Z-Score Filter)")
    print("=" * 120)

    grouped_all = final_results.groupby(['coin', 'timeframe', 'window_size', 'horizon'])
    for name, group in grouped_all:
        if len(group) >= 10:
            coin, tf, window, horizon = name
            total_pnl = group['final_pnl'].sum()
            total_cases = len(group)
            avg_pnl = total_pnl / total_cases

            win_rate = (group['final_pnl'] > 0).mean() * 100
            long_trades = group[group['suggested_dir'] == 'Long']
            short_trades = group[group['suggested_dir'] == 'Short']

            print(f"\n📈 ALL | {coin} | {tf} | {window} | {horizon}")
            print(f"   PnL: {total_pnl:.1f}% | Avg: {avg_pnl:.3f}% | Cases: {total_cases}")
            print(f"   Win: {win_rate:.1f}% | Long: {len(long_trades)} | Short: {len(short_trades)}")

    # BEST COMBOs
    if not z1_signals.empty:
        best_z1 = z1_signals.groupby(['coin', 'timeframe', 'window_size', 'horizon'])['final_pnl'].sum().idxmax()
        best_z1_pnl = z1_signals.groupby(['coin', 'timeframe', 'window_size', 'horizon'])['final_pnl'].sum().max()
        print(f"\n🏆 BEST |z|>1.0: {best_z1} (PnL: {best_z1_pnl:.1f}%)")

    best_all = final_results.groupby(['coin', 'timeframe', 'window_size', 'horizon'])['final_pnl'].sum().idxmax()
    best_all_pnl = final_results.groupby(['coin', 'timeframe', 'window_size', 'horizon'])['final_pnl'].sum().max()
    print(f"🏆 BEST ALL: {best_all} (PnL: {best_all_pnl:.1f}%)")

    # Save
    final_results.to_csv('ou_backtest_all_signals_extra_year.csv', index=False)
    z1_signals.to_csv('ou_z1_signals.csv', index=False)

    print(f"\nSaved {len(final_results)} ALL predictions")
    print(f"Saved {len(z1_signals)} |z|>1.0 signals")

