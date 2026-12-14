# import pandas as pd
# import os, glob
# from tqdm import tqdm
# import io
#
# INPUT_DIR = r"E:\options_data"
# OUTPUT_MIN_DIR = r"E:\options_parsed_min"
# CHUNK_SIZE = 500_000
#
# os.makedirs(OUTPUT_MIN_DIR, exist_ok=True)
#
# # ----- Estimate total chunks (one‑time scan) -----
# csv_files = sorted(glob.glob(os.path.join(INPUT_DIR, "options*.csv")))
# total_chunks_est = 0
#
# for fpath in csv_files:
#     # Read a small sample to estimate bytes per row
#     sample = pd.read_csv(fpath, nrows=1000)
#     buf = io.StringIO()
#     sample.to_csv(buf, index=False)
#     bytes_per_row = len(buf.getvalue()) / len(sample)
#     file_size = os.path.getsize(fpath)
#     file_rows_est = file_size / bytes_per_row
#     chunks_est = int(file_rows_est / CHUNK_SIZE) + 1
#     total_chunks_est += chunks_est
#
# # ----- Main processing with a single global bar -----
# coin_handles = {}
# global_pbar = tqdm(total=total_chunks_est, desc="Overall progress", unit="chunk")
#
# for fpath in csv_files:
#     reader = pd.read_csv(fpath, chunksize=CHUNK_SIZE, parse_dates=['timestamp'])
#     for chunk in reader:
#         for coin, grp in chunk.groupby('underlying'):
#             out_path = os.path.join(OUTPUT_MIN_DIR, f"{coin}.csv")
#             if coin not in coin_handles:
#                 grp.to_csv(out_path, index=False, mode='w', header=True)
#                 coin_handles[coin] = open(out_path, 'a', newline='')
#             else:
#                 grp.to_csv(coin_handles[coin], index=False, header=False)
#         global_pbar.update(1)
#
# global_pbar.close()
#
# # Close all open files
# for fh in coin_handles.values():
#     fh.close()
#
# print("✅ Step 1 complete – per-coin files saved in", OUTPUT_MIN_DIR)


import pandas as pd
import os, glob, io
from tqdm import tqdm

INPUT_MIN_DIR  = r"E:\options_parsed_min"     # One CSV per coin (minute data)
OUTPUT_1H_DIR   = r"E:\options_parsed_1h"      # One CSV per coin (hourly data, all contracts together)
CHUNK_SIZE      = 500_000

os.makedirs(OUTPUT_1H_DIR, exist_ok=True)

coin_files = sorted(glob.glob(os.path.join(INPUT_MIN_DIR, "*.csv")))

# ----- Process each coin -------------------------------------------------
for coin_path in tqdm(coin_files, desc="Aggregating coins to 1H"):
    coin = os.path.splitext(os.path.basename(coin_path))[0]   # e.g. "ETH"

    # Estimate total chunks for this coin (inner progress bar)
    file_size = os.path.getsize(coin_path)
    sample = pd.read_csv(coin_path, nrows=1000)
    buf = io.StringIO()
    sample.to_csv(buf, index=False)
    bytes_per_row = len(buf.getvalue()) / len(sample)
    est_rows = file_size / bytes_per_row
    total_chunks = int(est_rows / CHUNK_SIZE) + 1

    # Accumulator: (symbol, hour) -> partial aggregates
    accum = {}

    reader = pd.read_csv(coin_path, chunksize=CHUNK_SIZE, parse_dates=['timestamp'])

    for chunk in tqdm(reader, total=total_chunks, desc=f"  {coin}", leave=False):
        # Create the hour bucket
        chunk['hour'] = chunk['timestamp'].dt.floor('1h')

        # Group by contract and hour within this chunk
        for (symbol, hour), grp in chunk.groupby(['symbol', 'hour']):
            # --- Extract partial OHLC and last values for this chunk ---
            open_p  = grp['markPrice'].iloc[0]
            high_p  = grp['markPrice'].max()
            low_p   = grp['markPrice'].min()
            close_p = grp['markPrice'].iloc[-1]

            ts_first = grp['timestamp'].min()
            ts_last  = grp['timestamp'].max()

            last_row = grp.iloc[-1]
            last_vals = {
                'markIV': last_row['markIV'],
                'bidIV': last_row['bidIV'],
                'askIV': last_row['askIV'],
                'delta': last_row['delta'],
                'gamma': last_row['gamma'],
                'vega': last_row['vega'],
                'theta': last_row['theta'],
                'riskFreeInterest': last_row['riskFreeInterest']
            }

            key = (symbol, hour)

            if key not in accum:
                accum[key] = {
                    'open': open_p,
                    'high': high_p,
                    'low': low_p,
                    'close': close_p,
                    'ts_open': ts_first,
                    'ts_close': ts_last,
                    **last_vals
                }
            else:
                # Merge with existing: true open = earliest ts, true close = latest ts
                ex = accum[key]
                if ts_first < ex['ts_open']:
                    ex['open'] = open_p
                    ex['ts_open'] = ts_first
                if ts_last > ex['ts_close']:
                    ex['close'] = close_p
                    ex['ts_close'] = ts_last
                    # Use the last values from the chunk with the latest timestamp
                    ex.update(last_vals)
                ex['high'] = max(ex['high'], high_p)
                ex['low']  = min(ex['low'], low_p)

    # ----- After all chunks: build final DataFrame & save -----------------
    if not accum:
        print(f"  No data for {coin}, skipping.")
        continue

    rows = []
    for (symbol, hour), data in accum.items():
        rows.append({
            'hour': hour,
            'symbol': symbol,
            'open':  data['open'],
            'high':  data['high'],
            'low':   data['low'],
            'close': data['close'],
            'markIV': data['markIV'],
            'bidIV': data['bidIV'],
            'askIV': data['askIV'],
            'delta': data['delta'],
            'gamma': data['gamma'],
            'vega': data['vega'],
            'theta': data['theta'],
            'riskFreeInterest': data['riskFreeInterest']
        })

    df_hour = pd.DataFrame(rows)
    df_hour = df_hour.sort_values(['symbol', 'hour']).reset_index(drop=True)

    # Save one CSV per coin (all contracts together)
    out_path = os.path.join(OUTPUT_1H_DIR, f"{coin}.csv")
    df_hour.to_csv(out_path, index=False)

print("✅ Step 2 completed →", OUTPUT_1H_DIR)