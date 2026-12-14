import requests
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

import pandas as pd

# ====================================================
# CONFIG & CONSTANTS
# ====================================================
DERIBIT_BASE_URL = "https://www.deribit.com/api/v2"
INSTRUMENTS_ENDPOINT = f"{DERIBIT_BASE_URL}/public/get_instruments"
TRADES_ENDPOINT = f"{DERIBIT_BASE_URL}/public/get_last_trades_by_instrument_and_time"


# ====================================================
# GENERIC REQUEST WITH RETRIES
# ====================================================
def request_with_retries(
    url: str,
    params: Dict[str, Any],
    max_retries: int = 3,
    timeout: int = 15,
    backoff: float = 1.8,
    desc: str = "",
) -> Dict[str, Any]:
    """
    Perform an HTTP GET to `url` with `params`, retrying on network / 5xx / Deribit JSON-RPC errors.
    """
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code != 200:
                print(
                    f"[WARN] HTTP {resp.status_code} for {Path(url).name}, "
                    f"attempt {attempt}/{max_retries}: {resp.text[:200]}"
                )
            else:
                data = resp.json()
                if data.get("error"):
                    print(
                        f"[WARN] Deribit error for {Path(url).name}, "
                        f"attempt {attempt}/{max_retries}: {data['error']}"
                    )
                else:
                    return data
        except requests.RequestException as e:
            print(
                f"[WARN] RequestException for {Path(url).name}, "
                f"attempt {attempt}/{max_retries}: {e}"
            )

        if attempt < max_retries:
            sleep_sec = backoff ** attempt
            print(f"[INFO] Sleeping {sleep_sec:.2f}s before retrying {desc or Path(url).name}...")
            time.sleep(sleep_sec)

    raise RuntimeError(f"[ERROR] Failed request after {max_retries} retries")


# ====================================================
# FETCH OPTION INSTRUMENTS
# ====================================================
def fetch_deribit_option_instruments(currency: str) -> List[Dict[str, Any]]:
    """
    Fetch all *active* option instruments for a given currency (BTC, ETH, etc.)

    NOTE: This does NOT include already-expired options.
    """
    params = {
        "currency": currency,
        "kind": "option",
        "expired": False,  # only currently listed
    }
    data = request_with_retries(
        INSTRUMENTS_ENDPOINT,
        params,
        max_retries=3,
        timeout=15,
        backoff=1.8,
        desc=f"{currency} option instruments",
    )

    instruments = data.get("result", [])
    print(f"Total active instruments for {currency}: {len(instruments)}")
    return instruments


# ====================================================
# FETCH TRADES FOR ONE INSTRUMENT
# ====================================================
def fetch_trades_for_instrument(
    instrument_name: str,
    start_dt: datetime,
    end_dt: datetime,
    initial_batch_size: int = 1000,    # <= FIXED
    fallback_batch_size: int = 500,    # <= FIXED
    max_retries: int = 3,
) -> pd.DataFrame:

    start_dt = start_dt.astimezone(timezone.utc)
    end_dt = end_dt.astimezone(timezone.utc)

    start_ms = int(start_dt.timestamp() * 1000)
    end_ms = int(end_dt.timestamp() * 1000)

    all_trades: List[Dict[str, Any]] = []
    current_start = start_ms
    batch_idx = 0

    print(f"Trades {instrument_name}: 0batch", end="", flush=True)

    while current_start < end_ms:
        batch_idx += 1
        batch_size = initial_batch_size

        while True:
            params = {
                "instrument_name": instrument_name,
                "start_timestamp": current_start,
                "end_timestamp": end_ms,
                "count": batch_size,
                "sorting": "asc",
            }

            try:

                data = request_with_retries(
                    TRADES_ENDPOINT,
                    params=params,
                    max_retries=max_retries,
                    timeout=15,
                    backoff=1.8,
                    desc=f"{instrument_name} trades batch {batch_idx} (count={batch_size})",
                )
                print(data)
            except RuntimeError as e:
                # Retry smaller batch
                if batch_size == initial_batch_size:
                    print(
                        f"\n[WARN] {instrument_name} trades batch {batch_idx} failed with "
                        f"count={initial_batch_size}, retrying with {fallback_batch_size}..."
                    )
                    batch_size = fallback_batch_size
                    continue
                else:
                    print(f"\n[ERROR] {instrument_name} trades batch {batch_idx} hard-failed: {e}")
                    return pd.DataFrame()

            # --- successful response ---
            result = data.get("result", {})
            trades = result.get("trades", [])
            has_more = result.get("has_more", False)

            if not trades:
                current_start = end_ms
                break

            all_trades.extend(trades)
            last_ts = trades[-1]["timestamp"]
            current_start = last_ts + 1

            print(f"\rTrades {instrument_name}: {batch_idx}batch", end="", flush=True)

            if not has_more:
                current_start = end_ms
                break

    print("")

    if not all_trades:
        return pd.DataFrame()

    df = pd.DataFrame(all_trades)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


# ====================================================
# AGGREGATE TRADES → 1m CANDLES
# ====================================================
def trades_to_1m_candles(
    trades_df: pd.DataFrame,
    start_dt: datetime,
    end_dt: datetime,
) -> pd.DataFrame:
    """
    Aggregate raw trades into 1-minute OHLCV candles.

    Columns:
      - open, high, low, close   : option price (BTC)
      - volume                   : sum(amount) per minute
      - iv_last, iv_mean (if 'iv' present in trades)
      - premium_btc              : same as 'close' (1 contract = 1 BTC notionally)
      - greek_delta, greek_gamma, greek_vega, greek_theta, greek_rho : placeholders (NaN)
    """
    if trades_df.empty:
        return pd.DataFrame()

    trades_df = trades_df.copy()

    start_dt = start_dt.astimezone(timezone.utc)
    end_dt = end_dt.astimezone(timezone.utc)

    trades_df["timestamp"] = pd.to_datetime(trades_df["timestamp"], utc=True)
    trades_df = trades_df[(trades_df["timestamp"] >= start_dt) & (trades_df["timestamp"] <= end_dt)]

    if trades_df.empty:
        return pd.DataFrame()

    trades_df.set_index("timestamp", inplace=True)

    has_iv = "iv" in trades_df.columns

    def ohlc_agg(x: pd.Series) -> pd.Series:
        return pd.Series(
            {
                "open": x.iloc[0],
                "high": x.max(),
                "low": x.min(),
                "close": x.iloc[-1],
            }
        )

    price_ohlc = trades_df["price"].resample("1min").apply(ohlc_agg)
    volume = trades_df["amount"].resample("1min").sum(min_count=1)

    out = price_ohlc
    out["volume"] = volume

    if has_iv:
        out["iv_last"] = trades_df["iv"].resample("1min").last()
        out["iv_mean"] = trades_df["iv"].resample("1min").mean()

    # Full 1-minute grid
    full_index = pd.date_range(start=start_dt, end=end_dt, freq="1min")
    out = out.reindex(full_index)
    out.index.name = "timestamp"

    # Premium in BTC = close price
    out["premium_btc"] = out["close"]

    # Placeholder greeks (you can fill later)
    out["greek_delta"] = float("nan")
    out["greek_gamma"] = float("nan")
    out["greek_vega"] = float("nan")
    out["greek_theta"] = float("nan")
    out["greek_rho"] = float("nan")

    return out


# ====================================================
# MAIN DOWNLOADER
# ====================================================
def download_deribit_options_trades_history(
    currency: str,
    start_dt: datetime,
    end_dt: datetime,
    output_dir: str,
):
    """
    Main driver:
      - fetch active option instruments for `currency`
      - for each instrument:
          * compute effective window = [listing, expiry] ∩ [start_dt, end_dt]
          * fetch trades
          * aggregate to 1m candles
          * add premium_btc and (placeholder) greeks
          * save CSV with filename containing currency, listing, expiry, strike
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    start_dt = start_dt.astimezone(timezone.utc)
    end_dt = end_dt.astimezone(timezone.utc)

    print(f"\n=== DERIBIT OPTIONS TRADES {currency} ===")
    print(f"Requested window: {start_dt} → {end_dt}\n")

    instruments = fetch_deribit_option_instruments(currency)
    total = len(instruments)

    for idx, inst in enumerate(instruments, start=1):
        inst_name = inst["instrument_name"]
        strike = inst.get("strike")
        option_type = inst.get("option_type")  # "call" or "put"
        creation_ts = inst.get("creation_timestamp")      # ms
        expiry_ts = inst.get("expiration_timestamp")      # ms

        listing_dt = datetime.fromtimestamp(creation_ts / 1000, tz=timezone.utc)
        expiry_dt = datetime.fromtimestamp(expiry_ts / 1000, tz=timezone.utc)

        effective_start = max(start_dt, listing_dt)
        effective_end = min(end_dt, expiry_dt)

        print("========================================================")
        print(f"({idx}/{total}) Instrument: {inst_name}")
        print(f"Currency:   {currency}")
        print(f"Side:       {option_type}")
        print(f"Strike:     {strike}")
        print(f"Listing:    {listing_dt}")
        print(f"Expiry:     {expiry_dt}\n")
        print(
            f"Requested window: {start_dt} → {end_dt}\n"
            f"Effective window: {effective_start} → {effective_end}\n"
        )

        if effective_start >= effective_end:
            print("  [INFO] Effective window is empty. Skipping instrument.")
            print("========================================================\n")
            continue

        print("Result:")
        print("  ✔ Downloading trades...")
        trades_df = fetch_trades_for_instrument(
            instrument_name=inst_name,
            start_dt=effective_start,
            end_dt=effective_end,
        )

        if trades_df.empty:
            print(f"  [INFO] No trades for {inst_name} in that window.")
            print("  ✖ No candle data created.")
            print("========================================================\n")
            continue

        candles_df = trades_to_1m_candles(
            trades_df,
            start_dt=effective_start,
            end_dt=effective_end,
        )

        if candles_df.empty:
            print(f"  [INFO] No candles generated for {inst_name}.")
            print("  ✖ No candle data created.")
            print("========================================================\n")
            continue

        # Static metadata
        candles_df["instrument_name"] = inst_name
        candles_df["strike"] = strike
        candles_df["expiry"] = expiry_dt
        candles_df["listing"] = listing_dt
        candles_df["option_type"] = option_type

        # Filename with coin, listing, expiry, strike
        fname = (
            f"{currency}_"
            f"{listing_dt:%Y%m%dT%H%M%S}_"
            f"{expiry_dt:%Y%m%dT%H%M%S}_"
            f"{strike}_"
            f"{inst_name}.csv"
        )
        out_path = out_dir / fname
        candles_df.to_csv(out_path)
        print(f"  ✔ Saved 1m candles → {out_path}")
        print("========================================================\n")


# ====================================================
# ENTRY POINT
# ====================================================
if __name__ == "__main__":
    # --- EDIT THESE STRINGS TO CONTROL YOUR BACKTEST WINDOW ---
    START_STR = "2023-01-01 00:00:00"
    END_STR   = "2024-01-01 00:00:00"
    CURRENCY  = "BTC"
    OUTPUT_DIR = "./deribit_options_only_1m"

    start_dt = datetime.strptime(START_STR, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    end_dt = datetime.strptime(END_STR, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)

    download_deribit_options_trades_history(
        currency=CURRENCY,
        start_dt=start_dt,
        end_dt=end_dt,
        output_dir=OUTPUT_DIR,
    )
