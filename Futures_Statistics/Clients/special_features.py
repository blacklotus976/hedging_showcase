import os
import time
import math
import requests
import pandas as pd
from tqdm import tqdm


def report_nan_stats_before_fill(df, name):
    """
    Count NaNs before forward/backward fill.
    """
    total_rows = len(df)
    total_cells = total_rows * len(df.columns)
    total_nans = df.isna().sum().sum()

    pct = (total_nans / total_cells * 100) if total_cells else 0
    print(f"[{name}] BEFORE FILL: {total_nans} NaNs ({pct:.5f}%) over {total_rows} rows")


def report_nan_stats_after_fill(df, name):
    """
    Count NaNs after fill.
    """
    total_rows = len(df)
    total_cells = total_rows * len(df.columns)
    total_nans = df.isna().sum().sum()

    pct = (total_nans / total_cells * 100) if total_cells else 0
    print(f"[{name}] AFTER  FILL: {total_nans} NaNs ({pct:.5f}%) over {total_rows} rows\n")


def clean_numeric(df, cols, name=""):
    """
    Convert given columns to numeric (coerce errors to NaN),
    then forward-fill, and finally backfill any leading NaNs.
    """
    if name == '': name = f'{"-".join(cols)}'
    report_nan_stats_before_fill(df[cols], name)

    for c in cols:
        if c not in df.columns:
            continue

        # Replace blank strings with NaN manually
        df[c] = df[c].replace(["", " ", "null", "None"], pd.NA)

        # Convert to numeric
        df[c] = pd.to_numeric(df[c], errors="coerce")

        # If entire column NaN → do NOT fill
        if df[c].isna().all():
            print(f"WARNING: Column {c} in {name} is entirely NaN after conversion.")
            continue

        # Normal forward + backward fill
        df[c] = df[c].ffill()
        df[c] = df[c].bfill()

    report_nan_stats_after_fill(df[cols], name)
    return df


# ============================================================
# Helper: convert dates to ms timestamps
# ============================================================
def to_ms(ts: str) -> int:
    return int(pd.Timestamp(ts).timestamp() * 1000)


# ============================================================
# 1 — BINANCE KLINES (1m OHLCV + trade info)
# ============================================================
def download_binance_klines(symbol: str, interval: str, start: str, end: str) -> pd.DataFrame:
    """
    Download futures klines from Binance and return a DataFrame with
    derived features (no raw OHLCV in the final saved CSV).
    """
    url = "https://fapi.binance.com/fapi/v1/klines"
    start_ms = to_ms(start)
    end_ms = to_ms(end)

    all_rows = []
    limit = 1500  # Binance max per request

    # Approx batch count for tqdm
    if interval == "1m":
        interval_ms = 60_000
    else:
        # fallback
        interval_ms = 60_000

    est_batches = max(1, math.ceil((end_ms - start_ms) / (interval_ms * limit)))
    pbar = tqdm(total=est_batches, desc=f"Klines {symbol}", unit="batch")

    while True:
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": start_ms,
            "endTime": end_ms,
            "limit": limit,
        }
        r = requests.get(url, params=params)
        if r.status_code != 200:
            print("Binance Klines Error:", r.text)
            break

        data = r.json()
        if not data:
            break

        all_rows.extend(data)

        last_end = data[-1][6]  # closeTime
        if last_end >= end_ms:
            pbar.update(1)
            break

        start_ms = last_end + 1
        pbar.update(1)
        time.sleep(0.3)

    pbar.close()

    if not all_rows:
        return pd.DataFrame()

    cols = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "trades",
        "buy_base", "buy_quote", "ignored"
    ]
    df = pd.DataFrame(all_rows, columns=cols)

    # Convert time
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms")

    # Convert numeric cols with NaN handling
    num_cols = ["open", "high", "low", "close",
                "volume", "quote_volume", "buy_base", "buy_quote"]
    df = clean_numeric(df, num_cols)

    # --------------------------------------------------------
    # Derived features
    # --------------------------------------------------------

    # VWAP = quote_volume / volume (fallback to close when volume=0)
    vwap_raw = df["quote_volume"] / df["volume"].replace(0, pd.NA)
    df["vwap"] = vwap_raw.fillna(df["close"])
    # clean vwap as well
    df = clean_numeric(df, ["vwap"])

    # Per-bar buy/sell + net volume
    df["sell_base"] = df["volume"] - df["buy_base"]
    df["net_volume"] = df["buy_base"] - df["sell_base"]
    df = clean_numeric(df, ["sell_base", "net_volume"])

    # CVD = cumulative sum of net volume
    df["cvd"] = df["net_volume"].cumsum()
    df = clean_numeric(df, ["cvd"])

    # Aggression ratio = buy_quote / quote_volume
    agg_raw = df["buy_quote"] / df["quote_volume"].replace(0, pd.NA)
    df["aggression_ratio"] = agg_raw
    # numeric + fill
    df = clean_numeric(df, ["aggression_ratio"])
    # Clip to [0,1]
    df["aggression_ratio"] = df["aggression_ratio"].clip(0.0, 1.0)

    # Volatility metrics
    # log returns
    close = df["close"]
    # avoid division by 0, close is already cleaned
    ratio = close / close.shift(1)
    df["log_ret"] = ratio.apply(
        lambda x: math.log(x) if pd.notna(x) and x > 0 else 0.0
    )
    # HL range
    df["hl_range"] = (df["high"] - df["low"]) / df["close"].replace(0, pd.NA)
    df["hl_range"] = df["hl_range"].fillna(0.0)

    # Realized vol over 60 minutes (1h) of log returns
    df["vol_logret_1h"] = df["log_ret"].rolling(60, min_periods=2).std()
    df["vol_logret_1h"] = df["vol_logret_1h"].fillna(0.0)

    # Clean numeric for these as well
    df = clean_numeric(df, ["log_ret", "hl_range", "vol_logret_1h"])

    # --------------------------------------------------------
    # Drop raw OHLCV etc – keep only features + timestamp
    # --------------------------------------------------------
    feature_cols = [
        "open_time",
        "vwap",
        "cvd",
        "net_volume",
        "aggression_ratio",
        "log_ret",
        "hl_range",
        "vol_logret_1h",
    ]
    df_features = df[feature_cols].copy()
    df_features = df_features.rename(columns={"open_time": "timestamp"})

    return df_features


# ============================================================
# 2 — BINANCE FUNDING (8h)
# ============================================================
def download_binance_funding(symbol: str, start: str, end: str) -> pd.DataFrame:
    url = "https://fapi.binance.com/fapi/v1/fundingRate"
    start_ms = to_ms(start)
    end_ms = to_ms(end)

    all_rows = []
    limit = 1000

    # Funding every 8h → very few batches
    est_batches = max(1, math.ceil((end_ms - start_ms) / (8 * 60 * 60 * 1000 * limit)))
    pbar = tqdm(total=est_batches, desc=f"Funding {symbol}", unit="batch")

    while True:
        params = {
            "symbol": symbol,
            "startTime": start_ms,
            "endTime": end_ms,
            "limit": limit,
        }
        r = requests.get(url, params=params)
        if r.status_code != 200:
            print("Binance Funding Error:", r.text)
            break

        data = r.json()
        if not data:
            break

        all_rows.extend(data)

        last_ts = data[-1]["fundingTime"]
        if last_ts >= end_ms:
            pbar.update(1)
            break
        start_ms = last_ts + 1
        pbar.update(1)
        time.sleep(0.5)

    pbar.close()

    if not all_rows:
        return pd.DataFrame()

    df = pd.DataFrame(all_rows)
    df["fundingTime"] = pd.to_datetime(df["fundingTime"], unit="ms")

    # fundingRate + markPrice may contain '', etc. → clean_numeric
    df = clean_numeric(df, ["fundingRate", "markPrice"])
    return df


# ============================================================
# 5 — GLASSNODE DATA (daily, optional)
# ============================================================
def download_glassnode(metric: str, asset: str = "BTC") -> pd.DataFrame | None:
    """
    Glassnode free metrics usually return JSON objects like:
      [{"t": 1609459200, "v": 123.45}, ...]
    where:
      t = Unix timestamp (seconds)
      v = metric value (volume, etc.)
    """
    url = f"https://api.glassnode.com/v1/metrics/transactions/{metric}?a={asset}"
    r = requests.get(url)
    if r.status_code != 200:
        return None

    df = pd.DataFrame(r.json())
    if df.empty:
        return None

    # t: Unix seconds to datetime
    if "t" in df.columns:
        df["t"] = pd.to_datetime(df["t"], unit="s")

    # v: value column, ensure numeric & filled
    if "v" in df.columns:
        df = clean_numeric(df, ["v"])

    return df


# ============================================================
# MASTER DOWNLOAD FUNCTION
# ============================================================
def download_all(symbol: str, start: str, end: str, save_dir: str = "/tpm_data_Get_to_Stored_data"):
    """
    Main entry: downloads and stores:
      - kline-derived features (1m)
      - raw funding (8h)
      - Glassnode inflow/outflow (daily)
    """
    os.makedirs(save_dir, exist_ok=True)
    print(f"\n=== DOWNLOADING FOR {symbol} ===")

    # 1m kline features (no OHLCV)
    print("Downloading klines + computing features...")
    klines_feat = download_binance_klines(symbol, "1m", start, end)


    if not klines_feat.empty:
        klines_path = os.path.join(save_dir, f"{symbol}_klines_features_1m.csv")
        klines_feat.to_csv(klines_path, index=False)
        print(f"Saved kline features → {klines_path}")
    else:
        print("No kline data returned.")

    # Funding (raw)
    print("Downloading funding...")
    funding = download_binance_funding(symbol, start, end)


    if not funding.empty:
        funding_path = os.path.join(save_dir, f"{symbol}_funding_8h.csv")
        funding.to_csv(funding_path, index=False)
        print(f"Saved funding → {funding_path}")
    else:
        print("No funding data returned.")

    print("DONE.\n")


# ============================================================
# USAGE EXAMPLE
# ============================================================
if __name__ == "__main__":
    coins = [
        'ADA/USDT', 'SOL/USDT', 'ETH/USDT', 'BTC/USDT', 'LTC/USDT',
        'XRP/USDT', 'YFI/USDT', 'DOGE/USDT', 'DOT/USDT', 'LINK/USDT',
        'TRX/USDT', 'BCH/USDT', 'BNB/USDT'
    ]
    for coin in tqdm(coins):
        download_all(
            symbol=coin.replace("/", ""),
            start="2023-01-01 00:00:00",
            end="2025-11-20 00:00:00",
        )
