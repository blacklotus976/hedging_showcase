import glob
import os
import dask.dataframe as dd
import warnings
import shutil
import requests
import time
import zipfile
import pandas as pd
from datetime import datetime, timedelta
from tqdm import tqdm
import re
def get_date_from_filename(filename):
    # Extract date like '2023-01-01' from filename using regex
    match = re.search(r'(\d{4}-\d{2}-\d{2})', filename)
    if match:
        return pd.to_datetime(match.group(1))
    else:
        raise ValueError(f"Date not found in filename: {filename}")

#notes: trades daily and monthly (but daily to avoid too large files. orderbook depth only daily
def daterange(start_date, end_date):
    """Yield each day between start_date and end_date inclusive."""
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)

def month_year_iter(start_month, start_year, end_month, end_year):
    """Yield (year, month) tuples from start to end inclusive."""
    ym_start = 12 * start_year + start_month - 1
    ym_end = 12 * end_year + end_month - 1
    for ym in range(ym_start, ym_end + 1):
        y, m = divmod(ym, 12)
        yield y, m + 1

def aggregate_premium_indices_hourly(df, agg_timeframe='1h'):
    # Convert timestamp
    if 'open_time' in df.columns:
        df['timestamp'] = pd.to_datetime(df['open_time'], unit='ms', errors='coerce')
    elif 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    else:
        raise ValueError("No 'open_time' or 'timestamp' column found.")

    df = df.dropna(subset=['timestamp'])

    # Floor timestamps
    df['agg_time'] = df['timestamp'].dt.floor(agg_timeframe)

    # Define aggregation functions
    agg_funcs = {
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum',
        'quote_volume': 'sum',
        'count': 'sum',
        'taker_buy_volume': 'sum',
        'taker_buy_quote_volume': 'sum'
    }

    # Filter columns to aggregate based on what exists in df
    agg_cols = {col: func for col, func in agg_funcs.items() if col in df.columns}

    # Aggregate
    agg = df.groupby('agg_time').agg(agg_cols).reset_index()

    # Rename agg_time to timestamp
    agg = agg.rename(columns={'agg_time': 'timestamp'})

    return agg





def download_file(url, dest_path, retries=3, sleep_sec=1):
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, stream=True, timeout=30)
            if response.status_code == 200:
                total_length = response.headers.get('content-length')
                if total_length is None:
                    # No content length header, download without progress bar
                    with open(dest_path, 'wb') as f:
                        f.write(response.content)
                else:
                    total_length = int(total_length)
                    chunk_size = 8192
                    with open(dest_path, 'wb') as f, tqdm(
                        total=total_length, unit='B', unit_scale=True, desc=os.path.basename(dest_path), ncols=80
                    ) as pbar:
                        for chunk in response.iter_content(chunk_size=chunk_size):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                # Verify file exists and has size > 0
                if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
                    return True
                else:
                    print(f"Attempt {attempt}: Downloaded file not found or empty after download.")
            else:
                print(f"Attempt {attempt}: Failed to download {url} (status {response.status_code})")
        except Exception as e:
            print(f"Attempt {attempt}: Exception downloading {url}: {e}")
        time.sleep(sleep_sec)
    return False

def calculate_steps(start_date, end_date, use_monthly, download_dir, coin, request_time_frame='1m'):
    start_date = datetime.strptime(start_date, '%Y-%m-%d')
    end_date = datetime.strptime(end_date, '%Y-%m-%d')

    # Prepare steps list: (step_type, identifier, url, local_zip_path)
    steps = []

    if use_monthly:
        # Check if monthly steps fit fully inside range
        total_days = (end_date - start_date).days + 1
        if total_days >= 28:  # If range is at least ~1 month, use monthly steps
            for year, month in month_year_iter(start_date.month, start_date.year, end_date.month, end_date.year):
                # Month start and end
                month_start = datetime(year, month, 1)
                if month == 12:
                    month_end = datetime(year + 1, 1, 1) - timedelta(days=1)
                else:
                    month_end = datetime(year, month + 1, 1) - timedelta(days=1)

                # Only add month if fully inside requested range
                if month_start >= start_date and month_end <= end_date:
                    month_str = f"{year}-{month:02d}"
                    #      https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-2025-06-07.zip
                    url= f'https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/{coin}/{request_time_frame}/{coin}-{request_time_frame}-{month_str}.zip'
                    local_zip = os.path.join(download_dir, f"{coin}-{request_time_frame}-{month_str}.zip")
                    steps.append(('month', month_str, url, local_zip))

            # Remove months that don't fit fully and will be handled daily
            # We'll handle partial months separately below
            # Now handle partial start and end days outside full months
            partial_start = start_date
            partial_end = end_date
            if steps:
                first_month_start = datetime.strptime(steps[0][1] + "-01", '%Y-%m-%d')
                last_month_end = datetime.strptime(steps[-1][1] + "-01", '%Y-%m-%d')
                if last_month_end.month == 12:
                    last_month_end = datetime(last_month_end.year + 1, 1, 1) - timedelta(days=1)
                else:
                    last_month_end = datetime(last_month_end.year, last_month_end.month + 1, 1) - timedelta(days=1)

                # Partial days before first full month
                if start_date < first_month_start:
                    partial_start = start_date
                    partial_end = first_month_start - timedelta(days=1)
                    for single_date in daterange(partial_start, partial_end):
                        day_str = single_date.strftime('%Y-%m-%d')
                        url = f'https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{coin}/{request_time_frame}/{coin}-{request_time_frame}-{day_str}.zip'
                        local_zip = os.path.join(download_dir, f"{coin}-{request_time_frame}-{day_str}.zip")
                        steps.insert(0, ('day', day_str, url, local_zip))

                # Partial days after last full month
                if end_date > last_month_end:
                    partial_start = last_month_end + timedelta(days=1)
                    partial_end = end_date
                    for single_date in daterange(partial_start, partial_end):
                        day_str = single_date.strftime('%Y-%m-%d')
                        url = f'https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{coin}/{request_time_frame}/{coin}-{request_time_frame}-{day_str}.zip'

                        local_zip = os.path.join(download_dir, f"{coin}-{request_time_frame}-{day_str}.zip")
                        steps.append(('day', day_str, url, local_zip))
        else:
            # Range less than a month, use daily steps
            for single_date in daterange(start_date, end_date):
                day_str = single_date.strftime('%Y-%m-%d')
                url = f'https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{coin}/{request_time_frame}/{coin}-{request_time_frame}-{day_str}.zip'

                local_zip = os.path.join(download_dir, f"{coin}-{request_time_frame}-{day_str}.zip")
                steps.append(('day', day_str, url, local_zip))
    else:
        # Always daily steps
        for single_date in daterange(start_date, end_date):
            day_str = single_date.strftime('%Y-%m-%d')
            url = f'https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{coin}/{request_time_frame}/{coin}-{request_time_frame}-{day_str}.zip'
            local_zip = os.path.join(download_dir, f"{coin}-{request_time_frame}-{day_str}.zip")
            steps.append(('day', day_str, url, local_zip))

    return steps

def download_and_unzip_steps(steps, download_dir, separate_storage_path=None):
    os.makedirs(download_dir, exist_ok=True)
    missing = []
    extracted_files = []
    with tqdm(steps, desc="Downloading and unzipping", unit="step") as pbar:
        for step_type, identifier, url, local_zip in pbar:
            # Download if not exists
            if not os.path.exists(local_zip):
                success = download_file(url, local_zip)
                if not success:
                    missing.append((step_type, identifier))
                    pbar.write(f"Failed to download {step_type} {identifier}")
                    continue

            #Store to separete disc
            if separate_storage_path is not None:
                if isinstance(separate_storage_path, str):
                    #check if path exists (for now we assume)
                    try:
                        os.makedirs(separate_storage_path, exist_ok=True)
                        shutil.copy2(local_zip, os.path.join(separate_storage_path, os.path.basename(local_zip)))
                    except Exception as e:
                        warnings.warn(f'Saving zip {local_zip} to {separate_storage_path} failed: {e}. Continuing...')

            # Unzip with flush
            try:
                with zipfile.ZipFile(local_zip, 'r') as zip_ref:
                    for file_info in zip_ref.infolist():
                        zip_ref.extract(file_info, download_dir)
                        extracted_path = os.path.join(download_dir, file_info.filename)
                        try:
                            with open(extracted_path, 'rb') as f:
                                os.fsync(f.fileno())
                        except Exception:
                            pass
                #TODO: to be removed and the following section uncommented when they final fix  hits
                extracted_files.append(str(local_zip).replace('.zip', '.csv'))

            except Exception as e:
                missing.append((step_type, identifier))
                pbar.write(f"Failed to unzip {local_zip}: {e}")
                continue

            # Remove zip to save space
            os.remove(local_zip)
            # # Wait for CSV file(s) to appear
            # csv_pattern = os.path.join(download_dir, f"{coin}_trades_{identifier}.csv")
            # timeout = 30
            # poll_interval = 1
            # elapsed = 0
            # csv_files = []
            # while elapsed < timeout:
            #     csv_files = glob.glob(csv_pattern)
            #     if csv_files:
            #         break
            #     time.sleep(poll_interval)
            #     elapsed += poll_interval
            #
            # if not csv_files:
            #     missing.append((step_type, identifier))
            #     pbar.write(f"CSV file not found for {step_type} {identifier} after waiting {timeout} seconds")
            #     continue
            #
            # extracted_files.extend(csv_files)
            # pbar.set_postfix_str(f"Extracted {step_type} {identifier}")

    print("\nDownload & unzip completed.")
    print(f"Extracted files ({len(extracted_files)}):")
    for f in extracted_files:
        print(f"  {os.path.basename(f)}")

    if missing:
        print(f"\nMissing downloads/unzips ({len(missing)}):")
        for m in missing:
            print(f"  {m[0]} {m[1]}")

    return extracted_files, missing


def fill_missing_hours(df, time_col='agg_time', freq='1H'):
    """
    Given a DataFrame with a datetime column `time_col`, ensure continuous time index
    with frequency `freq`. Missing timestamps are filled with zeros.
    """
    df = df.sort_values(time_col).reset_index(drop=True)
    df[time_col] = pd.to_datetime(df[time_col])

    full_index = pd.date_range(start=df[time_col].iloc[0], end=df[time_col].iloc[-1], freq=freq)
    df = df.set_index(time_col).reindex(full_index, fill_value=0).rename_axis(time_col).reset_index()

    return df


def fix_time_jumps_in_saved_csv(
    agg_csv_path,
    aggregate_timeframe='1h',
    timestamp_col='timestamp'
):
    try:
        # Try reading with timestamp as a column
        df = pd.read_csv(agg_csv_path, parse_dates=[timestamp_col])
    except KeyError:
        # If fails, read with timestamp as index
        df = pd.read_csv(agg_csv_path, index_col=0, parse_dates=True)
        # Reset index to get timestamp as a column
        df = df.reset_index().rename(columns={df.index.name: timestamp_col})

    # Ensure timestamp column is datetime
    df[timestamp_col] = pd.to_datetime(df[timestamp_col])

    # Sort by timestamp column
    df = df.sort_values(timestamp_col).reset_index(drop=True)

    # Determine full expected time range
    start_time = df[timestamp_col].iloc[0]
    end_time = df[timestamp_col].iloc[-1]
    full_time_range = pd.date_range(start=start_time, end=end_time, freq=aggregate_timeframe)

    # Convert existing timestamps to a set for fast lookup
    existing_times = set(df[timestamp_col])

    # Prepare list to hold missing rows
    missing_rows = []

    print(f"Checking for missing timestamps between {start_time} and {end_time}...")

    for ts in tqdm(full_time_range, desc="Fixing time jumps/gaps in saved location"):
        if ts not in existing_times:
            # Create a zero-filled row for missing timestamp
            zero_row = {col: 0 for col in df.columns if col != timestamp_col}
            zero_row[timestamp_col] = ts
            missing_rows.append(zero_row)

    # Append missing rows if any
    if missing_rows:
        df = pd.concat([df, pd.DataFrame(missing_rows)], ignore_index=True)

    # Resort by timestamp again after adding missing rows
    df = df.sort_values(timestamp_col).reset_index(drop=True)

    # Save back to CSV (overwrite original file)
    df.to_csv(agg_csv_path, index=False)

    print(f"Done! Filled {len(missing_rows)} missing timestamps with zero rows.")

    return df

def count_all_zero_rows(df, time_col='timestamp'):
    """
    Counts rows where all columns except the time_col are zero.

    Parameters:
    - df: pandas DataFrame
    - time_col: name of the timestamp/time column to exclude from zero check

    Returns:
    - int: number of rows with all zero values except time_col
    """
    # Select columns excluding the time_col
    data_cols = df.columns.difference([time_col])

    # Create boolean mask where all data columns are zero
    zero_mask = (df[data_cols] == 0).all(axis=1)

    # Count how many rows satisfy this
    count = zero_mask.sum()

    return count

def clean_and_fix_indices(df):
    initial_count = len(df)

    # Convert 'timestamp' to datetime, try both ms and ISO formats
    try:
        df['time'] = pd.to_datetime(df['timestamp'], unit='ms', errors='coerce')
    except Exception:
        df['time'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df = df.dropna(subset=['time'])

    # Drop rows with missing or invalid 'percentage', 'depth', 'notional'
    df = df.dropna(subset=['percentage', 'depth', 'notional'])

    # Convert columns to appropriate types, coercing errors to NaN then filling
    df['percentage'] = pd.to_numeric(df['percentage'], errors='coerce')
    df['depth'] = pd.to_numeric(df['depth'], errors='coerce')
    df['notional'] = pd.to_numeric(df['notional'], errors='coerce')

    # Drop rows where conversion failed (NaN)
    df = df.dropna(subset=['percentage', 'depth', 'notional'])

    # Fill missing values by forward/backward fill or default
    for col, default, dtype in [('percentage', 0, float), ('depth', 0.0, float), ('notional', 0.0, float)]:
        df[col] = df[col].ffill().bfill().fillna(default).astype(dtype)

    dropped_count = initial_count - len(df)
    print(f"Dropped {dropped_count} problematic rows out of {initial_count} rows.")

    if df.empty:
        return None

    # Drop the original 'timestamp' column if desired, keep 'time'
    df = df.drop(columns=['timestamp'], errors='ignore')

    return df

def aggregate_and_cleanup_premiumindices_depth(
    csv_file_list,
    aggregate_timeframe,
    agg_csv_path,
    stored_where='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/data/premiumindices/',
    chunk_size=10**6
):
    os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
    header_written = os.path.exists(agg_csv_path)

    # Expected columns in raw premium indices CSVs
    expected_columns = [
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'count',
        'taker_buy_volume', 'taker_buy_quote_volume', 'ignore'
    ]

    for csv_file in tqdm(csv_file_list, desc="Aggregating Premium Indices CSVs", unit="file"):
        full_path = os.path.join(stored_where, csv_file)
        try:
            # Load CSV with expected columns
            df = pd.read_csv(full_path, header=0, names=expected_columns, low_memory=False)

            initial_count = len(df)

            # Drop rows with invalid or missing open_time
            df['open_time'] = pd.to_datetime(df['open_time'], unit='ms', errors='coerce')
            df = df.dropna(subset=['open_time'])
            df = df.rename(columns={'open_time': 'timestamp'})

            # print(df.head(5))

            # Convert quote columns to numeric and drop rows with NaNs
            quote_cols = ['quote_volume', 'taker_buy_quote_volume']
            df[quote_cols] = df[quote_cols].apply(pd.to_numeric, errors='coerce')
            df = df.dropna(subset=quote_cols)

            dropped_count = initial_count - len(df)
            print(f"File: {csv_file} - Dropped {dropped_count} problematic rows out of {initial_count} total rows.")

            if df.empty:
                print(f"Warning: {csv_file} is empty after cleaning. Skipping.")
                continue

            # Aggregate per hour (or aggregate_timeframe)
            # df = clean_and_fix_indices(df)
            aggregated = aggregate_premium_indices_hourly(df, aggregate_timeframe)
            # aggregated = aggregated.reset_index()  # if timestamp is index, convert to column
            # Save aggregated data, append mode, no index
            aggregated.to_csv(agg_csv_path, mode='a', header=not header_written, index=False)
            header_written = True

            # Remove raw CSV after processing to save space
            # os.remove(full_path)

        except Exception as e:
            print(f"Error processing {csv_file}: {e}. Skipping this file.")

    print(f'Done processing all premium indices files!')

    # Fix time jumps/gaps in the saved aggregated CSV
    fixed_df = fix_time_jumps_in_saved_csv(
        agg_csv_path=agg_csv_path,
        aggregate_timeframe=aggregate_timeframe,
        timestamp_col='timestamp'
    )

    # Save fixed dataframe without index
    fixed_df.to_csv(agg_csv_path, index=False)

    # Count zero dominance rows
    zero_count = count_all_zero_rows(fixed_df, time_col='timestamp')
    print(
        f"Zero dominance: {zero_count / len(fixed_df) * 100:.2f}% ({zero_count} rows with all zero values except timestamp)")
#=======================================
#DECLARATION OF TARGET VARIABLES
#=======================================
coin='YFIUSDT'
start_date_str = '2021-01-01'
end_date_str = '2025-06-10'
aggregate_timeframe ='1h'
download_dir ='data/premiumindices'
use_monthly = False
#=======================================
agg_csv_path = os.path.join(
    r"C:\Users\james\PycharmProjects\hedging\Futures_Statistics\Clients\stored_data\Aggregated_PremiumIndices",
    f"{coin}_premi_timeframe_{aggregate_timeframe}.csv"
)
os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
os.makedirs(download_dir, exist_ok=True)
coin = coin.upper()
#=======================================
#---- PART 1, LEAVE IN COMMNET IF ITS TIME FOR PART 2 (AGGREGATE) ----
#=======================================
#steps calculation
# steps = calculate_steps(start_date=start_date_str, end_date=end_date_str, coin=coin, download_dir=download_dir, use_monthly=use_monthly)
# print(f'steps are:\n{steps}\n\nCheck if they correspond with what you wished')
# #Data extraction
# extracted_files, missing = download_and_unzip_steps(steps=steps, download_dir=download_dir, separate_storage_path=f'D:\CryptoPremiumIndices\Futures\{coin}')
# print(f'Achtung: \nMissing downloads:')
# for i in range(len(missing)):
#     print(f'\t{missing[i]}')
# print(f'\n\n\nPrinting below the extracted files in list format (csv locations) so that you can call the aggregator and store them:\n========\n{[x.split(f'{download_dir}\\')[1] for x in extracted_files]}\n=========\n')
# exit()
#=======================================


#=======================================
#---- PART 2 (AGGREGATION) ----
#=======================================
#keep this in comment when extracting, since for some reason python won't see the data. The program needs to terminate first in order for python to see the new csvs
# csvs_list = [] #hard write here (manually/ following the above print statement your list)
# folder_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/data/premiumindices'
# file_extension = '.csv'  # change as needed, or None for all files
# if file_extension:
#     files = [f for f in os.listdir(folder_path) if f.endswith(file_extension) and 'BTC' in f]
# else:
#     files = os.listdir(folder_path)
csvs_list =['YFIUSDT-1m-2021-01-01.csv', 'YFIUSDT-1m-2021-01-02.csv', 'YFIUSDT-1m-2021-01-03.csv', 'YFIUSDT-1m-2021-01-04.csv', 'YFIUSDT-1m-2021-01-05.csv', 'YFIUSDT-1m-2021-01-06.csv', 'YFIUSDT-1m-2021-01-07.csv', 'YFIUSDT-1m-2021-01-08.csv', 'YFIUSDT-1m-2021-01-09.csv', 'YFIUSDT-1m-2021-01-10.csv', 'YFIUSDT-1m-2021-01-11.csv', 'YFIUSDT-1m-2021-01-12.csv', 'YFIUSDT-1m-2021-01-13.csv', 'YFIUSDT-1m-2021-01-14.csv', 'YFIUSDT-1m-2021-01-15.csv', 'YFIUSDT-1m-2021-01-16.csv', 'YFIUSDT-1m-2021-01-17.csv', 'YFIUSDT-1m-2021-01-18.csv', 'YFIUSDT-1m-2021-01-19.csv', 'YFIUSDT-1m-2021-01-20.csv', 'YFIUSDT-1m-2021-01-21.csv', 'YFIUSDT-1m-2021-01-22.csv', 'YFIUSDT-1m-2021-01-23.csv', 'YFIUSDT-1m-2021-01-24.csv', 'YFIUSDT-1m-2021-02-21.csv', 'YFIUSDT-1m-2021-02-22.csv', 'YFIUSDT-1m-2021-02-23.csv', 'YFIUSDT-1m-2021-02-24.csv', 'YFIUSDT-1m-2021-02-25.csv', 'YFIUSDT-1m-2021-02-26.csv', 'YFIUSDT-1m-2021-02-27.csv', 'YFIUSDT-1m-2021-02-28.csv', 'YFIUSDT-1m-2021-03-01.csv', 'YFIUSDT-1m-2021-03-02.csv', 'YFIUSDT-1m-2021-03-03.csv', 'YFIUSDT-1m-2021-03-04.csv', 'YFIUSDT-1m-2021-03-05.csv', 'YFIUSDT-1m-2021-03-06.csv', 'YFIUSDT-1m-2021-03-07.csv', 'YFIUSDT-1m-2021-03-08.csv', 'YFIUSDT-1m-2021-03-09.csv', 'YFIUSDT-1m-2021-03-10.csv', 'YFIUSDT-1m-2021-03-11.csv', 'YFIUSDT-1m-2021-03-12.csv', 'YFIUSDT-1m-2021-03-13.csv', 'YFIUSDT-1m-2021-03-14.csv', 'YFIUSDT-1m-2021-03-15.csv', 'YFIUSDT-1m-2021-03-16.csv', 'YFIUSDT-1m-2021-03-17.csv', 'YFIUSDT-1m-2021-03-18.csv', 'YFIUSDT-1m-2021-03-19.csv', 'YFIUSDT-1m-2021-03-20.csv', 'YFIUSDT-1m-2021-03-21.csv', 'YFIUSDT-1m-2021-03-22.csv', 'YFIUSDT-1m-2021-03-23.csv', 'YFIUSDT-1m-2021-03-24.csv', 'YFIUSDT-1m-2021-03-25.csv', 'YFIUSDT-1m-2021-03-26.csv', 'YFIUSDT-1m-2021-03-27.csv', 'YFIUSDT-1m-2021-03-28.csv', 'YFIUSDT-1m-2021-03-29.csv', 'YFIUSDT-1m-2021-03-30.csv', 'YFIUSDT-1m-2021-03-31.csv', 'YFIUSDT-1m-2021-04-01.csv', 'YFIUSDT-1m-2021-04-02.csv', 'YFIUSDT-1m-2021-04-03.csv', 'YFIUSDT-1m-2021-04-04.csv', 'YFIUSDT-1m-2021-04-05.csv', 'YFIUSDT-1m-2021-04-06.csv', 'YFIUSDT-1m-2021-04-07.csv', 'YFIUSDT-1m-2021-04-08.csv', 'YFIUSDT-1m-2021-04-09.csv', 'YFIUSDT-1m-2021-04-10.csv', 'YFIUSDT-1m-2021-04-11.csv', 'YFIUSDT-1m-2021-04-12.csv', 'YFIUSDT-1m-2021-04-13.csv', 'YFIUSDT-1m-2021-04-14.csv', 'YFIUSDT-1m-2021-04-15.csv', 'YFIUSDT-1m-2021-04-16.csv', 'YFIUSDT-1m-2021-04-17.csv', 'YFIUSDT-1m-2021-04-18.csv', 'YFIUSDT-1m-2021-04-19.csv', 'YFIUSDT-1m-2021-04-20.csv', 'YFIUSDT-1m-2021-04-21.csv', 'YFIUSDT-1m-2021-04-22.csv', 'YFIUSDT-1m-2021-04-23.csv', 'YFIUSDT-1m-2021-04-24.csv', 'YFIUSDT-1m-2021-04-25.csv', 'YFIUSDT-1m-2021-04-26.csv', 'YFIUSDT-1m-2021-04-27.csv', 'YFIUSDT-1m-2021-04-28.csv', 'YFIUSDT-1m-2021-04-29.csv', 'YFIUSDT-1m-2021-04-30.csv', 'YFIUSDT-1m-2021-05-01.csv', 'YFIUSDT-1m-2021-05-02.csv', 'YFIUSDT-1m-2021-05-03.csv', 'YFIUSDT-1m-2021-05-04.csv', 'YFIUSDT-1m-2021-05-05.csv', 'YFIUSDT-1m-2021-05-06.csv', 'YFIUSDT-1m-2021-05-07.csv', 'YFIUSDT-1m-2021-05-08.csv', 'YFIUSDT-1m-2021-05-09.csv', 'YFIUSDT-1m-2021-05-10.csv', 'YFIUSDT-1m-2021-05-11.csv', 'YFIUSDT-1m-2021-05-12.csv', 'YFIUSDT-1m-2021-05-13.csv', 'YFIUSDT-1m-2021-05-14.csv', 'YFIUSDT-1m-2021-05-15.csv', 'YFIUSDT-1m-2021-05-16.csv', 'YFIUSDT-1m-2021-05-17.csv', 'YFIUSDT-1m-2021-05-18.csv', 'YFIUSDT-1m-2021-05-19.csv', 'YFIUSDT-1m-2021-05-20.csv', 'YFIUSDT-1m-2021-05-21.csv', 'YFIUSDT-1m-2021-05-22.csv', 'YFIUSDT-1m-2021-05-23.csv', 'YFIUSDT-1m-2021-05-24.csv', 'YFIUSDT-1m-2021-05-25.csv', 'YFIUSDT-1m-2021-05-26.csv', 'YFIUSDT-1m-2021-05-27.csv', 'YFIUSDT-1m-2021-05-28.csv', 'YFIUSDT-1m-2021-05-29.csv', 'YFIUSDT-1m-2021-05-30.csv', 'YFIUSDT-1m-2021-05-31.csv', 'YFIUSDT-1m-2021-06-01.csv', 'YFIUSDT-1m-2021-06-02.csv', 'YFIUSDT-1m-2021-06-03.csv', 'YFIUSDT-1m-2021-06-04.csv', 'YFIUSDT-1m-2021-06-05.csv', 'YFIUSDT-1m-2021-06-06.csv', 'YFIUSDT-1m-2021-06-09.csv', 'YFIUSDT-1m-2021-06-12.csv', 'YFIUSDT-1m-2021-06-13.csv', 'YFIUSDT-1m-2021-06-14.csv', 'YFIUSDT-1m-2021-06-15.csv', 'YFIUSDT-1m-2021-06-16.csv', 'YFIUSDT-1m-2021-06-17.csv', 'YFIUSDT-1m-2021-06-18.csv', 'YFIUSDT-1m-2021-06-19.csv', 'YFIUSDT-1m-2021-06-20.csv', 'YFIUSDT-1m-2021-06-21.csv', 'YFIUSDT-1m-2021-06-22.csv', 'YFIUSDT-1m-2021-06-23.csv', 'YFIUSDT-1m-2021-06-24.csv', 'YFIUSDT-1m-2021-06-25.csv', 'YFIUSDT-1m-2021-06-26.csv', 'YFIUSDT-1m-2021-06-29.csv', 'YFIUSDT-1m-2021-06-30.csv', 'YFIUSDT-1m-2021-07-01.csv', 'YFIUSDT-1m-2021-07-02.csv', 'YFIUSDT-1m-2021-07-03.csv', 'YFIUSDT-1m-2021-07-04.csv', 'YFIUSDT-1m-2021-07-05.csv', 'YFIUSDT-1m-2021-07-06.csv', 'YFIUSDT-1m-2021-07-07.csv', 'YFIUSDT-1m-2021-07-08.csv', 'YFIUSDT-1m-2021-07-09.csv', 'YFIUSDT-1m-2021-07-10.csv', 'YFIUSDT-1m-2021-07-11.csv', 'YFIUSDT-1m-2021-07-12.csv', 'YFIUSDT-1m-2021-07-13.csv', 'YFIUSDT-1m-2021-07-14.csv', 'YFIUSDT-1m-2021-07-15.csv', 'YFIUSDT-1m-2021-07-16.csv', 'YFIUSDT-1m-2021-07-17.csv', 'YFIUSDT-1m-2021-07-18.csv', 'YFIUSDT-1m-2021-07-19.csv', 'YFIUSDT-1m-2021-07-20.csv', 'YFIUSDT-1m-2021-07-21.csv', 'YFIUSDT-1m-2021-07-22.csv', 'YFIUSDT-1m-2021-07-23.csv', 'YFIUSDT-1m-2021-07-24.csv', 'YFIUSDT-1m-2021-07-25.csv', 'YFIUSDT-1m-2021-07-26.csv', 'YFIUSDT-1m-2021-07-27.csv', 'YFIUSDT-1m-2021-07-28.csv', 'YFIUSDT-1m-2021-07-29.csv', 'YFIUSDT-1m-2021-07-30.csv', 'YFIUSDT-1m-2021-07-31.csv', 'YFIUSDT-1m-2021-08-01.csv', 'YFIUSDT-1m-2021-08-02.csv', 'YFIUSDT-1m-2021-08-03.csv', 'YFIUSDT-1m-2021-08-04.csv', 'YFIUSDT-1m-2021-08-05.csv', 'YFIUSDT-1m-2021-08-06.csv', 'YFIUSDT-1m-2021-08-07.csv', 'YFIUSDT-1m-2021-08-08.csv', 'YFIUSDT-1m-2021-08-09.csv', 'YFIUSDT-1m-2021-08-10.csv', 'YFIUSDT-1m-2021-08-11.csv', 'YFIUSDT-1m-2021-08-12.csv', 'YFIUSDT-1m-2021-08-13.csv', 'YFIUSDT-1m-2021-08-14.csv', 'YFIUSDT-1m-2021-08-15.csv', 'YFIUSDT-1m-2021-08-16.csv', 'YFIUSDT-1m-2021-08-17.csv', 'YFIUSDT-1m-2021-08-18.csv', 'YFIUSDT-1m-2021-08-19.csv', 'YFIUSDT-1m-2021-08-20.csv', 'YFIUSDT-1m-2021-08-21.csv', 'YFIUSDT-1m-2021-08-22.csv', 'YFIUSDT-1m-2021-08-23.csv', 'YFIUSDT-1m-2021-08-24.csv', 'YFIUSDT-1m-2021-08-25.csv', 'YFIUSDT-1m-2021-08-26.csv', 'YFIUSDT-1m-2021-08-27.csv', 'YFIUSDT-1m-2021-08-28.csv', 'YFIUSDT-1m-2021-08-29.csv', 'YFIUSDT-1m-2021-08-30.csv', 'YFIUSDT-1m-2021-08-31.csv', 'YFIUSDT-1m-2021-09-01.csv', 'YFIUSDT-1m-2021-09-02.csv', 'YFIUSDT-1m-2021-09-03.csv', 'YFIUSDT-1m-2021-09-04.csv', 'YFIUSDT-1m-2021-09-05.csv', 'YFIUSDT-1m-2021-09-06.csv', 'YFIUSDT-1m-2021-09-07.csv', 'YFIUSDT-1m-2021-09-08.csv', 'YFIUSDT-1m-2021-09-09.csv', 'YFIUSDT-1m-2021-09-10.csv', 'YFIUSDT-1m-2021-09-11.csv', 'YFIUSDT-1m-2021-09-12.csv', 'YFIUSDT-1m-2021-09-13.csv', 'YFIUSDT-1m-2021-09-14.csv', 'YFIUSDT-1m-2021-09-15.csv', 'YFIUSDT-1m-2021-09-16.csv', 'YFIUSDT-1m-2021-09-17.csv', 'YFIUSDT-1m-2021-09-18.csv', 'YFIUSDT-1m-2021-09-19.csv', 'YFIUSDT-1m-2021-09-20.csv', 'YFIUSDT-1m-2021-09-21.csv', 'YFIUSDT-1m-2021-09-22.csv', 'YFIUSDT-1m-2021-09-23.csv', 'YFIUSDT-1m-2021-09-24.csv', 'YFIUSDT-1m-2021-09-25.csv', 'YFIUSDT-1m-2021-09-26.csv', 'YFIUSDT-1m-2021-09-27.csv', 'YFIUSDT-1m-2021-09-28.csv', 'YFIUSDT-1m-2021-09-29.csv', 'YFIUSDT-1m-2021-09-30.csv', 'YFIUSDT-1m-2021-10-01.csv', 'YFIUSDT-1m-2021-10-02.csv', 'YFIUSDT-1m-2021-10-03.csv', 'YFIUSDT-1m-2021-10-04.csv', 'YFIUSDT-1m-2021-10-05.csv', 'YFIUSDT-1m-2021-10-06.csv', 'YFIUSDT-1m-2021-10-07.csv', 'YFIUSDT-1m-2021-10-08.csv', 'YFIUSDT-1m-2021-10-09.csv', 'YFIUSDT-1m-2021-10-10.csv', 'YFIUSDT-1m-2021-10-11.csv', 'YFIUSDT-1m-2021-10-12.csv', 'YFIUSDT-1m-2021-10-13.csv', 'YFIUSDT-1m-2021-10-14.csv', 'YFIUSDT-1m-2021-10-15.csv', 'YFIUSDT-1m-2021-10-16.csv', 'YFIUSDT-1m-2021-10-17.csv', 'YFIUSDT-1m-2021-10-18.csv', 'YFIUSDT-1m-2021-10-19.csv', 'YFIUSDT-1m-2021-10-20.csv', 'YFIUSDT-1m-2021-10-21.csv', 'YFIUSDT-1m-2021-10-22.csv', 'YFIUSDT-1m-2021-10-23.csv', 'YFIUSDT-1m-2021-10-24.csv', 'YFIUSDT-1m-2021-10-25.csv', 'YFIUSDT-1m-2021-10-26.csv', 'YFIUSDT-1m-2021-10-27.csv', 'YFIUSDT-1m-2021-10-28.csv', 'YFIUSDT-1m-2021-10-29.csv', 'YFIUSDT-1m-2021-10-30.csv', 'YFIUSDT-1m-2021-10-31.csv', 'YFIUSDT-1m-2021-11-01.csv', 'YFIUSDT-1m-2021-11-02.csv', 'YFIUSDT-1m-2021-11-03.csv', 'YFIUSDT-1m-2021-11-04.csv', 'YFIUSDT-1m-2021-11-05.csv', 'YFIUSDT-1m-2021-11-06.csv', 'YFIUSDT-1m-2021-11-07.csv', 'YFIUSDT-1m-2021-11-08.csv', 'YFIUSDT-1m-2021-11-09.csv', 'YFIUSDT-1m-2021-11-10.csv', 'YFIUSDT-1m-2021-11-11.csv', 'YFIUSDT-1m-2021-11-12.csv', 'YFIUSDT-1m-2021-11-13.csv', 'YFIUSDT-1m-2021-11-14.csv', 'YFIUSDT-1m-2021-11-15.csv', 'YFIUSDT-1m-2021-11-16.csv', 'YFIUSDT-1m-2021-11-17.csv', 'YFIUSDT-1m-2021-11-18.csv', 'YFIUSDT-1m-2021-11-19.csv', 'YFIUSDT-1m-2021-11-20.csv', 'YFIUSDT-1m-2021-11-21.csv', 'YFIUSDT-1m-2021-11-22.csv', 'YFIUSDT-1m-2021-11-23.csv', 'YFIUSDT-1m-2021-11-24.csv', 'YFIUSDT-1m-2021-11-25.csv', 'YFIUSDT-1m-2021-11-26.csv', 'YFIUSDT-1m-2021-11-27.csv', 'YFIUSDT-1m-2021-11-28.csv', 'YFIUSDT-1m-2021-11-29.csv', 'YFIUSDT-1m-2021-11-30.csv', 'YFIUSDT-1m-2021-12-01.csv', 'YFIUSDT-1m-2021-12-02.csv', 'YFIUSDT-1m-2021-12-03.csv', 'YFIUSDT-1m-2021-12-04.csv', 'YFIUSDT-1m-2021-12-05.csv', 'YFIUSDT-1m-2021-12-06.csv', 'YFIUSDT-1m-2021-12-07.csv', 'YFIUSDT-1m-2021-12-08.csv', 'YFIUSDT-1m-2021-12-09.csv', 'YFIUSDT-1m-2021-12-10.csv', 'YFIUSDT-1m-2021-12-11.csv', 'YFIUSDT-1m-2021-12-12.csv', 'YFIUSDT-1m-2021-12-13.csv', 'YFIUSDT-1m-2021-12-14.csv', 'YFIUSDT-1m-2021-12-15.csv', 'YFIUSDT-1m-2021-12-16.csv', 'YFIUSDT-1m-2021-12-17.csv', 'YFIUSDT-1m-2021-12-18.csv', 'YFIUSDT-1m-2021-12-19.csv', 'YFIUSDT-1m-2021-12-20.csv', 'YFIUSDT-1m-2021-12-21.csv', 'YFIUSDT-1m-2021-12-22.csv', 'YFIUSDT-1m-2021-12-23.csv', 'YFIUSDT-1m-2021-12-24.csv', 'YFIUSDT-1m-2021-12-25.csv', 'YFIUSDT-1m-2021-12-26.csv', 'YFIUSDT-1m-2021-12-27.csv', 'YFIUSDT-1m-2021-12-28.csv', 'YFIUSDT-1m-2021-12-29.csv', 'YFIUSDT-1m-2021-12-30.csv', 'YFIUSDT-1m-2021-12-31.csv', 'YFIUSDT-1m-2022-01-01.csv', 'YFIUSDT-1m-2022-01-02.csv', 'YFIUSDT-1m-2022-01-03.csv', 'YFIUSDT-1m-2022-01-04.csv', 'YFIUSDT-1m-2022-01-05.csv', 'YFIUSDT-1m-2022-01-06.csv', 'YFIUSDT-1m-2022-01-07.csv', 'YFIUSDT-1m-2022-01-08.csv', 'YFIUSDT-1m-2022-01-09.csv', 'YFIUSDT-1m-2022-01-10.csv', 'YFIUSDT-1m-2022-01-11.csv', 'YFIUSDT-1m-2022-01-12.csv', 'YFIUSDT-1m-2022-01-13.csv', 'YFIUSDT-1m-2022-01-14.csv', 'YFIUSDT-1m-2022-01-15.csv', 'YFIUSDT-1m-2022-01-16.csv', 'YFIUSDT-1m-2022-01-17.csv', 'YFIUSDT-1m-2022-01-18.csv', 'YFIUSDT-1m-2022-01-19.csv', 'YFIUSDT-1m-2022-01-20.csv', 'YFIUSDT-1m-2022-01-21.csv', 'YFIUSDT-1m-2022-01-22.csv', 'YFIUSDT-1m-2022-01-23.csv', 'YFIUSDT-1m-2022-01-24.csv', 'YFIUSDT-1m-2022-01-25.csv', 'YFIUSDT-1m-2022-01-26.csv', 'YFIUSDT-1m-2022-01-27.csv', 'YFIUSDT-1m-2022-01-28.csv', 'YFIUSDT-1m-2022-01-29.csv', 'YFIUSDT-1m-2022-01-30.csv', 'YFIUSDT-1m-2022-01-31.csv', 'YFIUSDT-1m-2022-02-01.csv', 'YFIUSDT-1m-2022-02-02.csv', 'YFIUSDT-1m-2022-02-03.csv', 'YFIUSDT-1m-2022-02-04.csv', 'YFIUSDT-1m-2022-02-05.csv', 'YFIUSDT-1m-2022-02-06.csv', 'YFIUSDT-1m-2022-02-07.csv', 'YFIUSDT-1m-2022-02-08.csv', 'YFIUSDT-1m-2022-02-09.csv', 'YFIUSDT-1m-2022-02-10.csv', 'YFIUSDT-1m-2022-02-11.csv', 'YFIUSDT-1m-2022-02-12.csv', 'YFIUSDT-1m-2022-02-13.csv', 'YFIUSDT-1m-2022-02-14.csv', 'YFIUSDT-1m-2022-02-15.csv', 'YFIUSDT-1m-2022-02-16.csv', 'YFIUSDT-1m-2022-02-17.csv', 'YFIUSDT-1m-2022-02-18.csv', 'YFIUSDT-1m-2022-02-19.csv', 'YFIUSDT-1m-2022-02-20.csv', 'YFIUSDT-1m-2022-02-21.csv', 'YFIUSDT-1m-2022-02-22.csv', 'YFIUSDT-1m-2022-02-23.csv', 'YFIUSDT-1m-2022-02-24.csv', 'YFIUSDT-1m-2022-02-25.csv', 'YFIUSDT-1m-2022-02-26.csv', 'YFIUSDT-1m-2022-02-27.csv', 'YFIUSDT-1m-2022-02-28.csv', 'YFIUSDT-1m-2022-03-01.csv', 'YFIUSDT-1m-2022-03-02.csv', 'YFIUSDT-1m-2022-03-03.csv', 'YFIUSDT-1m-2022-03-04.csv', 'YFIUSDT-1m-2022-03-05.csv', 'YFIUSDT-1m-2022-03-06.csv', 'YFIUSDT-1m-2022-03-07.csv', 'YFIUSDT-1m-2022-03-08.csv', 'YFIUSDT-1m-2022-03-09.csv', 'YFIUSDT-1m-2022-03-10.csv', 'YFIUSDT-1m-2022-03-11.csv', 'YFIUSDT-1m-2022-03-12.csv', 'YFIUSDT-1m-2022-03-13.csv', 'YFIUSDT-1m-2022-03-14.csv', 'YFIUSDT-1m-2022-03-15.csv', 'YFIUSDT-1m-2022-03-16.csv', 'YFIUSDT-1m-2022-03-17.csv', 'YFIUSDT-1m-2022-03-18.csv', 'YFIUSDT-1m-2022-03-19.csv', 'YFIUSDT-1m-2022-03-20.csv', 'YFIUSDT-1m-2022-03-21.csv', 'YFIUSDT-1m-2022-03-22.csv', 'YFIUSDT-1m-2022-03-23.csv', 'YFIUSDT-1m-2022-03-24.csv', 'YFIUSDT-1m-2022-03-25.csv', 'YFIUSDT-1m-2022-03-26.csv', 'YFIUSDT-1m-2022-03-27.csv', 'YFIUSDT-1m-2022-03-28.csv', 'YFIUSDT-1m-2022-03-29.csv', 'YFIUSDT-1m-2022-03-30.csv', 'YFIUSDT-1m-2022-03-31.csv', 'YFIUSDT-1m-2022-04-01.csv', 'YFIUSDT-1m-2022-04-02.csv', 'YFIUSDT-1m-2022-04-03.csv', 'YFIUSDT-1m-2022-04-04.csv', 'YFIUSDT-1m-2022-04-05.csv', 'YFIUSDT-1m-2022-04-06.csv', 'YFIUSDT-1m-2022-04-07.csv', 'YFIUSDT-1m-2022-04-08.csv', 'YFIUSDT-1m-2022-04-09.csv', 'YFIUSDT-1m-2022-04-10.csv', 'YFIUSDT-1m-2022-04-11.csv', 'YFIUSDT-1m-2022-04-12.csv', 'YFIUSDT-1m-2022-04-13.csv', 'YFIUSDT-1m-2022-04-14.csv', 'YFIUSDT-1m-2022-04-15.csv', 'YFIUSDT-1m-2022-04-16.csv', 'YFIUSDT-1m-2022-04-17.csv', 'YFIUSDT-1m-2022-04-18.csv', 'YFIUSDT-1m-2022-04-19.csv', 'YFIUSDT-1m-2022-04-20.csv', 'YFIUSDT-1m-2022-04-21.csv', 'YFIUSDT-1m-2022-04-22.csv', 'YFIUSDT-1m-2022-04-23.csv', 'YFIUSDT-1m-2022-04-24.csv', 'YFIUSDT-1m-2022-04-25.csv', 'YFIUSDT-1m-2022-04-26.csv', 'YFIUSDT-1m-2022-04-27.csv', 'YFIUSDT-1m-2022-04-28.csv', 'YFIUSDT-1m-2022-04-29.csv', 'YFIUSDT-1m-2022-04-30.csv', 'YFIUSDT-1m-2022-05-01.csv', 'YFIUSDT-1m-2022-05-02.csv', 'YFIUSDT-1m-2022-05-03.csv', 'YFIUSDT-1m-2022-05-04.csv', 'YFIUSDT-1m-2022-05-05.csv', 'YFIUSDT-1m-2022-05-06.csv', 'YFIUSDT-1m-2022-05-07.csv', 'YFIUSDT-1m-2022-05-08.csv', 'YFIUSDT-1m-2022-05-09.csv', 'YFIUSDT-1m-2022-05-10.csv', 'YFIUSDT-1m-2022-05-11.csv', 'YFIUSDT-1m-2022-05-12.csv', 'YFIUSDT-1m-2022-05-13.csv', 'YFIUSDT-1m-2022-05-14.csv', 'YFIUSDT-1m-2022-05-15.csv', 'YFIUSDT-1m-2022-05-16.csv', 'YFIUSDT-1m-2022-05-17.csv', 'YFIUSDT-1m-2022-05-18.csv', 'YFIUSDT-1m-2022-05-19.csv', 'YFIUSDT-1m-2022-05-20.csv', 'YFIUSDT-1m-2022-05-21.csv', 'YFIUSDT-1m-2022-05-22.csv', 'YFIUSDT-1m-2022-05-23.csv', 'YFIUSDT-1m-2022-05-24.csv', 'YFIUSDT-1m-2022-05-25.csv', 'YFIUSDT-1m-2022-05-26.csv', 'YFIUSDT-1m-2022-05-27.csv', 'YFIUSDT-1m-2022-05-28.csv', 'YFIUSDT-1m-2022-05-29.csv', 'YFIUSDT-1m-2022-05-30.csv', 'YFIUSDT-1m-2022-05-31.csv', 'YFIUSDT-1m-2022-06-01.csv', 'YFIUSDT-1m-2022-06-02.csv', 'YFIUSDT-1m-2022-06-03.csv', 'YFIUSDT-1m-2022-06-04.csv', 'YFIUSDT-1m-2022-06-05.csv', 'YFIUSDT-1m-2022-06-06.csv', 'YFIUSDT-1m-2022-06-07.csv', 'YFIUSDT-1m-2022-06-08.csv', 'YFIUSDT-1m-2022-06-09.csv', 'YFIUSDT-1m-2022-06-10.csv', 'YFIUSDT-1m-2022-06-11.csv', 'YFIUSDT-1m-2022-06-12.csv', 'YFIUSDT-1m-2022-06-13.csv', 'YFIUSDT-1m-2022-06-14.csv', 'YFIUSDT-1m-2022-06-15.csv', 'YFIUSDT-1m-2022-06-16.csv', 'YFIUSDT-1m-2022-06-17.csv', 'YFIUSDT-1m-2022-06-18.csv', 'YFIUSDT-1m-2022-06-19.csv', 'YFIUSDT-1m-2022-06-20.csv', 'YFIUSDT-1m-2022-06-21.csv', 'YFIUSDT-1m-2022-06-22.csv', 'YFIUSDT-1m-2022-06-23.csv', 'YFIUSDT-1m-2022-06-24.csv', 'YFIUSDT-1m-2022-06-25.csv', 'YFIUSDT-1m-2022-06-26.csv', 'YFIUSDT-1m-2022-06-27.csv', 'YFIUSDT-1m-2022-06-28.csv', 'YFIUSDT-1m-2022-06-29.csv', 'YFIUSDT-1m-2022-06-30.csv', 'YFIUSDT-1m-2022-07-01.csv', 'YFIUSDT-1m-2022-07-02.csv', 'YFIUSDT-1m-2022-07-03.csv', 'YFIUSDT-1m-2022-07-04.csv', 'YFIUSDT-1m-2022-07-05.csv', 'YFIUSDT-1m-2022-07-06.csv', 'YFIUSDT-1m-2022-07-07.csv', 'YFIUSDT-1m-2022-07-08.csv', 'YFIUSDT-1m-2022-07-09.csv', 'YFIUSDT-1m-2022-07-10.csv', 'YFIUSDT-1m-2022-07-11.csv', 'YFIUSDT-1m-2022-07-12.csv', 'YFIUSDT-1m-2022-07-13.csv', 'YFIUSDT-1m-2022-07-14.csv', 'YFIUSDT-1m-2022-07-15.csv', 'YFIUSDT-1m-2022-07-16.csv', 'YFIUSDT-1m-2022-07-17.csv', 'YFIUSDT-1m-2022-07-18.csv', 'YFIUSDT-1m-2022-07-19.csv', 'YFIUSDT-1m-2022-07-20.csv', 'YFIUSDT-1m-2022-07-21.csv', 'YFIUSDT-1m-2022-07-22.csv', 'YFIUSDT-1m-2022-07-23.csv', 'YFIUSDT-1m-2022-07-24.csv', 'YFIUSDT-1m-2022-07-25.csv', 'YFIUSDT-1m-2022-07-26.csv', 'YFIUSDT-1m-2022-07-27.csv', 'YFIUSDT-1m-2022-07-28.csv', 'YFIUSDT-1m-2022-07-29.csv', 'YFIUSDT-1m-2022-07-30.csv', 'YFIUSDT-1m-2022-07-31.csv', 'YFIUSDT-1m-2022-08-01.csv', 'YFIUSDT-1m-2022-08-02.csv', 'YFIUSDT-1m-2022-08-03.csv', 'YFIUSDT-1m-2022-08-04.csv', 'YFIUSDT-1m-2022-08-05.csv', 'YFIUSDT-1m-2022-08-06.csv', 'YFIUSDT-1m-2022-08-07.csv', 'YFIUSDT-1m-2022-08-08.csv', 'YFIUSDT-1m-2022-08-09.csv', 'YFIUSDT-1m-2022-08-10.csv', 'YFIUSDT-1m-2022-08-11.csv', 'YFIUSDT-1m-2022-08-12.csv', 'YFIUSDT-1m-2022-08-13.csv', 'YFIUSDT-1m-2022-08-14.csv', 'YFIUSDT-1m-2022-08-15.csv', 'YFIUSDT-1m-2022-08-16.csv', 'YFIUSDT-1m-2022-08-17.csv', 'YFIUSDT-1m-2022-08-18.csv', 'YFIUSDT-1m-2022-08-19.csv', 'YFIUSDT-1m-2022-08-20.csv', 'YFIUSDT-1m-2022-08-21.csv', 'YFIUSDT-1m-2022-08-22.csv', 'YFIUSDT-1m-2022-08-23.csv', 'YFIUSDT-1m-2022-08-24.csv', 'YFIUSDT-1m-2022-08-25.csv', 'YFIUSDT-1m-2022-08-26.csv', 'YFIUSDT-1m-2022-08-27.csv', 'YFIUSDT-1m-2022-08-28.csv', 'YFIUSDT-1m-2022-08-29.csv', 'YFIUSDT-1m-2022-08-30.csv', 'YFIUSDT-1m-2022-08-31.csv', 'YFIUSDT-1m-2022-09-01.csv', 'YFIUSDT-1m-2022-09-02.csv', 'YFIUSDT-1m-2022-09-03.csv', 'YFIUSDT-1m-2022-09-04.csv', 'YFIUSDT-1m-2022-09-05.csv', 'YFIUSDT-1m-2022-09-06.csv', 'YFIUSDT-1m-2022-09-07.csv', 'YFIUSDT-1m-2022-09-08.csv', 'YFIUSDT-1m-2022-09-09.csv', 'YFIUSDT-1m-2022-09-10.csv', 'YFIUSDT-1m-2022-09-11.csv', 'YFIUSDT-1m-2022-09-12.csv', 'YFIUSDT-1m-2022-09-13.csv', 'YFIUSDT-1m-2022-09-14.csv', 'YFIUSDT-1m-2022-09-15.csv', 'YFIUSDT-1m-2022-09-16.csv', 'YFIUSDT-1m-2022-09-17.csv', 'YFIUSDT-1m-2022-09-18.csv', 'YFIUSDT-1m-2022-09-19.csv', 'YFIUSDT-1m-2022-09-20.csv', 'YFIUSDT-1m-2022-09-21.csv', 'YFIUSDT-1m-2022-09-22.csv', 'YFIUSDT-1m-2022-09-23.csv', 'YFIUSDT-1m-2022-09-24.csv', 'YFIUSDT-1m-2022-09-25.csv', 'YFIUSDT-1m-2022-09-26.csv', 'YFIUSDT-1m-2022-09-27.csv', 'YFIUSDT-1m-2022-09-28.csv', 'YFIUSDT-1m-2022-09-29.csv', 'YFIUSDT-1m-2022-09-30.csv', 'YFIUSDT-1m-2022-10-01.csv', 'YFIUSDT-1m-2022-10-02.csv', 'YFIUSDT-1m-2022-10-03.csv', 'YFIUSDT-1m-2022-10-04.csv', 'YFIUSDT-1m-2022-10-05.csv', 'YFIUSDT-1m-2022-10-06.csv', 'YFIUSDT-1m-2022-10-07.csv', 'YFIUSDT-1m-2022-10-08.csv', 'YFIUSDT-1m-2022-10-09.csv', 'YFIUSDT-1m-2022-10-10.csv', 'YFIUSDT-1m-2022-10-11.csv', 'YFIUSDT-1m-2022-10-12.csv', 'YFIUSDT-1m-2022-10-13.csv', 'YFIUSDT-1m-2022-10-14.csv', 'YFIUSDT-1m-2022-10-15.csv', 'YFIUSDT-1m-2022-10-16.csv', 'YFIUSDT-1m-2022-10-17.csv', 'YFIUSDT-1m-2022-10-18.csv', 'YFIUSDT-1m-2022-10-19.csv', 'YFIUSDT-1m-2022-10-20.csv', 'YFIUSDT-1m-2022-10-21.csv', 'YFIUSDT-1m-2022-10-22.csv', 'YFIUSDT-1m-2022-10-23.csv', 'YFIUSDT-1m-2022-10-24.csv', 'YFIUSDT-1m-2022-10-25.csv', 'YFIUSDT-1m-2022-10-26.csv', 'YFIUSDT-1m-2022-10-27.csv', 'YFIUSDT-1m-2022-10-28.csv', 'YFIUSDT-1m-2022-10-29.csv', 'YFIUSDT-1m-2022-10-30.csv', 'YFIUSDT-1m-2022-10-31.csv', 'YFIUSDT-1m-2022-11-01.csv', 'YFIUSDT-1m-2022-11-02.csv', 'YFIUSDT-1m-2022-11-03.csv', 'YFIUSDT-1m-2022-11-04.csv', 'YFIUSDT-1m-2022-11-05.csv', 'YFIUSDT-1m-2022-11-06.csv', 'YFIUSDT-1m-2022-11-07.csv', 'YFIUSDT-1m-2022-11-08.csv', 'YFIUSDT-1m-2022-11-09.csv', 'YFIUSDT-1m-2022-11-10.csv', 'YFIUSDT-1m-2022-11-11.csv', 'YFIUSDT-1m-2022-11-12.csv', 'YFIUSDT-1m-2022-11-13.csv', 'YFIUSDT-1m-2022-11-14.csv', 'YFIUSDT-1m-2022-11-15.csv', 'YFIUSDT-1m-2022-11-16.csv', 'YFIUSDT-1m-2022-11-17.csv', 'YFIUSDT-1m-2022-11-18.csv', 'YFIUSDT-1m-2022-11-19.csv', 'YFIUSDT-1m-2022-11-20.csv', 'YFIUSDT-1m-2022-11-21.csv', 'YFIUSDT-1m-2022-11-22.csv', 'YFIUSDT-1m-2022-11-23.csv', 'YFIUSDT-1m-2022-11-24.csv', 'YFIUSDT-1m-2022-11-25.csv', 'YFIUSDT-1m-2022-11-26.csv', 'YFIUSDT-1m-2022-11-27.csv', 'YFIUSDT-1m-2022-11-28.csv', 'YFIUSDT-1m-2022-11-29.csv', 'YFIUSDT-1m-2022-11-30.csv', 'YFIUSDT-1m-2022-12-01.csv', 'YFIUSDT-1m-2022-12-02.csv', 'YFIUSDT-1m-2022-12-03.csv', 'YFIUSDT-1m-2022-12-04.csv', 'YFIUSDT-1m-2022-12-05.csv', 'YFIUSDT-1m-2022-12-06.csv', 'YFIUSDT-1m-2022-12-07.csv', 'YFIUSDT-1m-2022-12-08.csv', 'YFIUSDT-1m-2022-12-09.csv', 'YFIUSDT-1m-2022-12-10.csv', 'YFIUSDT-1m-2022-12-11.csv', 'YFIUSDT-1m-2022-12-12.csv', 'YFIUSDT-1m-2022-12-13.csv', 'YFIUSDT-1m-2022-12-14.csv', 'YFIUSDT-1m-2022-12-15.csv', 'YFIUSDT-1m-2022-12-16.csv', 'YFIUSDT-1m-2022-12-17.csv', 'YFIUSDT-1m-2022-12-18.csv', 'YFIUSDT-1m-2022-12-19.csv', 'YFIUSDT-1m-2022-12-20.csv', 'YFIUSDT-1m-2022-12-21.csv', 'YFIUSDT-1m-2022-12-22.csv', 'YFIUSDT-1m-2022-12-23.csv', 'YFIUSDT-1m-2022-12-24.csv', 'YFIUSDT-1m-2022-12-25.csv', 'YFIUSDT-1m-2022-12-26.csv', 'YFIUSDT-1m-2022-12-27.csv', 'YFIUSDT-1m-2022-12-28.csv', 'YFIUSDT-1m-2022-12-29.csv', 'YFIUSDT-1m-2022-12-30.csv', 'YFIUSDT-1m-2022-12-31.csv', 'YFIUSDT-1m-2023-01-01.csv', 'YFIUSDT-1m-2023-01-02.csv', 'YFIUSDT-1m-2023-01-03.csv', 'YFIUSDT-1m-2023-01-04.csv', 'YFIUSDT-1m-2023-01-05.csv', 'YFIUSDT-1m-2023-01-06.csv', 'YFIUSDT-1m-2023-01-07.csv', 'YFIUSDT-1m-2023-01-08.csv', 'YFIUSDT-1m-2023-01-09.csv', 'YFIUSDT-1m-2023-01-10.csv', 'YFIUSDT-1m-2023-01-11.csv', 'YFIUSDT-1m-2023-01-12.csv', 'YFIUSDT-1m-2023-01-13.csv', 'YFIUSDT-1m-2023-01-14.csv', 'YFIUSDT-1m-2023-01-15.csv', 'YFIUSDT-1m-2023-01-16.csv', 'YFIUSDT-1m-2023-01-17.csv', 'YFIUSDT-1m-2023-01-18.csv', 'YFIUSDT-1m-2023-01-19.csv', 'YFIUSDT-1m-2023-01-20.csv', 'YFIUSDT-1m-2023-01-21.csv', 'YFIUSDT-1m-2023-01-22.csv', 'YFIUSDT-1m-2023-01-23.csv', 'YFIUSDT-1m-2023-01-24.csv', 'YFIUSDT-1m-2023-01-25.csv', 'YFIUSDT-1m-2023-01-26.csv', 'YFIUSDT-1m-2023-01-27.csv', 'YFIUSDT-1m-2023-01-28.csv', 'YFIUSDT-1m-2023-01-29.csv', 'YFIUSDT-1m-2023-01-30.csv', 'YFIUSDT-1m-2023-01-31.csv', 'YFIUSDT-1m-2023-02-01.csv', 'YFIUSDT-1m-2023-02-02.csv', 'YFIUSDT-1m-2023-02-03.csv', 'YFIUSDT-1m-2023-02-04.csv', 'YFIUSDT-1m-2023-02-05.csv', 'YFIUSDT-1m-2023-02-06.csv', 'YFIUSDT-1m-2023-02-07.csv', 'YFIUSDT-1m-2023-02-08.csv', 'YFIUSDT-1m-2023-02-09.csv', 'YFIUSDT-1m-2023-02-10.csv', 'YFIUSDT-1m-2023-02-11.csv', 'YFIUSDT-1m-2023-02-12.csv', 'YFIUSDT-1m-2023-02-13.csv', 'YFIUSDT-1m-2023-02-14.csv', 'YFIUSDT-1m-2023-02-15.csv', 'YFIUSDT-1m-2023-02-16.csv', 'YFIUSDT-1m-2023-02-17.csv', 'YFIUSDT-1m-2023-02-18.csv', 'YFIUSDT-1m-2023-02-19.csv', 'YFIUSDT-1m-2023-02-20.csv', 'YFIUSDT-1m-2023-02-21.csv', 'YFIUSDT-1m-2023-02-22.csv', 'YFIUSDT-1m-2023-02-23.csv', 'YFIUSDT-1m-2023-02-24.csv', 'YFIUSDT-1m-2023-02-25.csv', 'YFIUSDT-1m-2023-02-26.csv', 'YFIUSDT-1m-2023-02-27.csv', 'YFIUSDT-1m-2023-02-28.csv', 'YFIUSDT-1m-2023-03-01.csv', 'YFIUSDT-1m-2023-03-02.csv', 'YFIUSDT-1m-2023-03-03.csv', 'YFIUSDT-1m-2023-03-04.csv', 'YFIUSDT-1m-2023-03-05.csv', 'YFIUSDT-1m-2023-03-06.csv', 'YFIUSDT-1m-2023-03-07.csv', 'YFIUSDT-1m-2023-03-08.csv', 'YFIUSDT-1m-2023-03-09.csv', 'YFIUSDT-1m-2023-03-10.csv', 'YFIUSDT-1m-2023-03-11.csv', 'YFIUSDT-1m-2023-03-12.csv', 'YFIUSDT-1m-2023-03-13.csv', 'YFIUSDT-1m-2023-03-14.csv', 'YFIUSDT-1m-2023-03-15.csv', 'YFIUSDT-1m-2023-03-16.csv', 'YFIUSDT-1m-2023-03-17.csv', 'YFIUSDT-1m-2023-03-18.csv', 'YFIUSDT-1m-2023-03-19.csv', 'YFIUSDT-1m-2023-03-20.csv', 'YFIUSDT-1m-2023-03-21.csv', 'YFIUSDT-1m-2023-03-22.csv', 'YFIUSDT-1m-2023-03-23.csv', 'YFIUSDT-1m-2023-03-24.csv', 'YFIUSDT-1m-2023-03-25.csv', 'YFIUSDT-1m-2023-03-26.csv', 'YFIUSDT-1m-2023-03-27.csv', 'YFIUSDT-1m-2023-03-28.csv', 'YFIUSDT-1m-2023-03-29.csv', 'YFIUSDT-1m-2023-03-30.csv', 'YFIUSDT-1m-2023-03-31.csv', 'YFIUSDT-1m-2023-04-01.csv', 'YFIUSDT-1m-2023-04-02.csv', 'YFIUSDT-1m-2023-04-03.csv', 'YFIUSDT-1m-2023-04-04.csv', 'YFIUSDT-1m-2023-04-05.csv', 'YFIUSDT-1m-2023-04-06.csv', 'YFIUSDT-1m-2023-04-07.csv', 'YFIUSDT-1m-2023-04-08.csv', 'YFIUSDT-1m-2023-04-09.csv', 'YFIUSDT-1m-2023-04-10.csv', 'YFIUSDT-1m-2023-04-11.csv', 'YFIUSDT-1m-2023-04-12.csv', 'YFIUSDT-1m-2023-04-13.csv', 'YFIUSDT-1m-2023-04-14.csv', 'YFIUSDT-1m-2023-04-15.csv', 'YFIUSDT-1m-2023-04-16.csv', 'YFIUSDT-1m-2023-04-17.csv', 'YFIUSDT-1m-2023-04-18.csv', 'YFIUSDT-1m-2023-04-19.csv', 'YFIUSDT-1m-2023-04-20.csv', 'YFIUSDT-1m-2023-04-21.csv', 'YFIUSDT-1m-2023-04-22.csv', 'YFIUSDT-1m-2023-04-23.csv', 'YFIUSDT-1m-2023-04-24.csv', 'YFIUSDT-1m-2023-04-25.csv', 'YFIUSDT-1m-2023-04-26.csv', 'YFIUSDT-1m-2023-04-27.csv', 'YFIUSDT-1m-2023-04-28.csv', 'YFIUSDT-1m-2023-04-29.csv', 'YFIUSDT-1m-2023-04-30.csv', 'YFIUSDT-1m-2023-05-01.csv', 'YFIUSDT-1m-2023-05-02.csv', 'YFIUSDT-1m-2023-05-03.csv', 'YFIUSDT-1m-2023-05-04.csv', 'YFIUSDT-1m-2023-05-05.csv', 'YFIUSDT-1m-2023-05-06.csv', 'YFIUSDT-1m-2023-05-07.csv', 'YFIUSDT-1m-2023-05-08.csv', 'YFIUSDT-1m-2023-05-09.csv', 'YFIUSDT-1m-2023-05-10.csv', 'YFIUSDT-1m-2023-05-11.csv', 'YFIUSDT-1m-2023-05-12.csv', 'YFIUSDT-1m-2023-05-13.csv', 'YFIUSDT-1m-2023-05-14.csv', 'YFIUSDT-1m-2023-05-15.csv', 'YFIUSDT-1m-2023-05-16.csv', 'YFIUSDT-1m-2023-05-17.csv', 'YFIUSDT-1m-2023-05-18.csv', 'YFIUSDT-1m-2023-05-19.csv', 'YFIUSDT-1m-2023-05-20.csv', 'YFIUSDT-1m-2023-05-21.csv', 'YFIUSDT-1m-2023-05-22.csv', 'YFIUSDT-1m-2023-05-23.csv', 'YFIUSDT-1m-2023-05-24.csv', 'YFIUSDT-1m-2023-05-25.csv', 'YFIUSDT-1m-2023-05-26.csv', 'YFIUSDT-1m-2023-05-27.csv', 'YFIUSDT-1m-2023-05-28.csv', 'YFIUSDT-1m-2023-05-29.csv', 'YFIUSDT-1m-2023-05-30.csv', 'YFIUSDT-1m-2023-05-31.csv', 'YFIUSDT-1m-2023-06-01.csv', 'YFIUSDT-1m-2023-06-02.csv', 'YFIUSDT-1m-2023-06-03.csv', 'YFIUSDT-1m-2023-06-04.csv', 'YFIUSDT-1m-2023-06-05.csv', 'YFIUSDT-1m-2023-06-06.csv', 'YFIUSDT-1m-2023-06-07.csv', 'YFIUSDT-1m-2023-06-08.csv', 'YFIUSDT-1m-2023-06-09.csv', 'YFIUSDT-1m-2023-06-10.csv', 'YFIUSDT-1m-2023-06-11.csv', 'YFIUSDT-1m-2023-06-12.csv', 'YFIUSDT-1m-2023-06-13.csv', 'YFIUSDT-1m-2023-06-14.csv', 'YFIUSDT-1m-2023-06-15.csv', 'YFIUSDT-1m-2023-06-16.csv', 'YFIUSDT-1m-2023-06-17.csv', 'YFIUSDT-1m-2023-06-18.csv', 'YFIUSDT-1m-2023-06-19.csv', 'YFIUSDT-1m-2023-06-20.csv', 'YFIUSDT-1m-2023-06-21.csv', 'YFIUSDT-1m-2023-06-22.csv', 'YFIUSDT-1m-2023-06-23.csv', 'YFIUSDT-1m-2023-06-24.csv', 'YFIUSDT-1m-2023-06-25.csv', 'YFIUSDT-1m-2023-06-26.csv', 'YFIUSDT-1m-2023-06-27.csv', 'YFIUSDT-1m-2023-06-28.csv', 'YFIUSDT-1m-2023-06-29.csv', 'YFIUSDT-1m-2023-06-30.csv', 'YFIUSDT-1m-2023-07-01.csv', 'YFIUSDT-1m-2023-07-02.csv', 'YFIUSDT-1m-2023-07-03.csv', 'YFIUSDT-1m-2023-07-04.csv', 'YFIUSDT-1m-2023-07-05.csv', 'YFIUSDT-1m-2023-07-06.csv', 'YFIUSDT-1m-2023-07-07.csv', 'YFIUSDT-1m-2023-07-08.csv', 'YFIUSDT-1m-2023-07-09.csv', 'YFIUSDT-1m-2023-07-10.csv', 'YFIUSDT-1m-2023-07-11.csv', 'YFIUSDT-1m-2023-07-12.csv', 'YFIUSDT-1m-2023-07-13.csv', 'YFIUSDT-1m-2023-07-14.csv', 'YFIUSDT-1m-2023-07-15.csv', 'YFIUSDT-1m-2023-07-16.csv', 'YFIUSDT-1m-2023-07-17.csv', 'YFIUSDT-1m-2023-07-18.csv', 'YFIUSDT-1m-2023-07-19.csv', 'YFIUSDT-1m-2023-07-20.csv', 'YFIUSDT-1m-2023-07-21.csv', 'YFIUSDT-1m-2023-07-22.csv', 'YFIUSDT-1m-2023-07-23.csv', 'YFIUSDT-1m-2023-07-24.csv', 'YFIUSDT-1m-2023-07-25.csv', 'YFIUSDT-1m-2023-07-26.csv', 'YFIUSDT-1m-2023-07-27.csv', 'YFIUSDT-1m-2023-07-28.csv', 'YFIUSDT-1m-2023-07-29.csv', 'YFIUSDT-1m-2023-07-30.csv', 'YFIUSDT-1m-2023-07-31.csv', 'YFIUSDT-1m-2023-08-01.csv', 'YFIUSDT-1m-2023-08-02.csv', 'YFIUSDT-1m-2023-08-03.csv', 'YFIUSDT-1m-2023-08-04.csv', 'YFIUSDT-1m-2023-08-05.csv', 'YFIUSDT-1m-2023-08-06.csv', 'YFIUSDT-1m-2023-08-07.csv', 'YFIUSDT-1m-2023-08-08.csv', 'YFIUSDT-1m-2023-08-09.csv', 'YFIUSDT-1m-2023-08-10.csv', 'YFIUSDT-1m-2023-08-11.csv', 'YFIUSDT-1m-2023-08-12.csv', 'YFIUSDT-1m-2023-08-13.csv', 'YFIUSDT-1m-2023-08-14.csv', 'YFIUSDT-1m-2023-08-15.csv', 'YFIUSDT-1m-2023-08-16.csv', 'YFIUSDT-1m-2023-08-17.csv', 'YFIUSDT-1m-2023-08-18.csv', 'YFIUSDT-1m-2023-08-19.csv', 'YFIUSDT-1m-2023-08-20.csv', 'YFIUSDT-1m-2023-08-21.csv', 'YFIUSDT-1m-2023-08-22.csv', 'YFIUSDT-1m-2023-08-23.csv', 'YFIUSDT-1m-2023-08-24.csv', 'YFIUSDT-1m-2023-08-25.csv', 'YFIUSDT-1m-2023-08-26.csv', 'YFIUSDT-1m-2023-08-27.csv', 'YFIUSDT-1m-2023-08-28.csv', 'YFIUSDT-1m-2023-08-29.csv', 'YFIUSDT-1m-2023-08-30.csv', 'YFIUSDT-1m-2023-08-31.csv', 'YFIUSDT-1m-2023-09-01.csv', 'YFIUSDT-1m-2023-09-02.csv', 'YFIUSDT-1m-2023-09-03.csv', 'YFIUSDT-1m-2023-09-04.csv', 'YFIUSDT-1m-2023-09-05.csv', 'YFIUSDT-1m-2023-09-06.csv', 'YFIUSDT-1m-2023-09-07.csv', 'YFIUSDT-1m-2023-09-08.csv', 'YFIUSDT-1m-2023-09-09.csv', 'YFIUSDT-1m-2023-09-10.csv', 'YFIUSDT-1m-2023-09-11.csv', 'YFIUSDT-1m-2023-09-12.csv', 'YFIUSDT-1m-2023-09-13.csv', 'YFIUSDT-1m-2023-09-14.csv', 'YFIUSDT-1m-2023-09-15.csv', 'YFIUSDT-1m-2023-09-16.csv', 'YFIUSDT-1m-2023-09-17.csv', 'YFIUSDT-1m-2023-09-18.csv', 'YFIUSDT-1m-2023-09-19.csv', 'YFIUSDT-1m-2023-09-20.csv', 'YFIUSDT-1m-2023-09-21.csv', 'YFIUSDT-1m-2023-09-22.csv', 'YFIUSDT-1m-2023-09-23.csv', 'YFIUSDT-1m-2023-09-24.csv', 'YFIUSDT-1m-2023-09-25.csv', 'YFIUSDT-1m-2023-09-26.csv', 'YFIUSDT-1m-2023-09-27.csv', 'YFIUSDT-1m-2023-09-28.csv', 'YFIUSDT-1m-2023-09-29.csv', 'YFIUSDT-1m-2023-09-30.csv', 'YFIUSDT-1m-2023-10-01.csv', 'YFIUSDT-1m-2023-10-02.csv', 'YFIUSDT-1m-2023-10-03.csv', 'YFIUSDT-1m-2023-10-04.csv', 'YFIUSDT-1m-2023-10-05.csv', 'YFIUSDT-1m-2023-10-06.csv', 'YFIUSDT-1m-2023-10-07.csv', 'YFIUSDT-1m-2023-10-08.csv', 'YFIUSDT-1m-2023-10-09.csv', 'YFIUSDT-1m-2023-10-10.csv', 'YFIUSDT-1m-2023-10-11.csv', 'YFIUSDT-1m-2023-10-12.csv', 'YFIUSDT-1m-2023-10-13.csv', 'YFIUSDT-1m-2023-10-14.csv', 'YFIUSDT-1m-2023-10-15.csv', 'YFIUSDT-1m-2023-10-16.csv', 'YFIUSDT-1m-2023-10-17.csv', 'YFIUSDT-1m-2023-10-18.csv', 'YFIUSDT-1m-2023-10-19.csv', 'YFIUSDT-1m-2023-10-20.csv', 'YFIUSDT-1m-2023-10-21.csv', 'YFIUSDT-1m-2023-10-22.csv', 'YFIUSDT-1m-2023-10-23.csv', 'YFIUSDT-1m-2023-10-24.csv', 'YFIUSDT-1m-2023-10-25.csv', 'YFIUSDT-1m-2023-10-26.csv', 'YFIUSDT-1m-2023-10-27.csv', 'YFIUSDT-1m-2023-10-28.csv', 'YFIUSDT-1m-2023-10-29.csv', 'YFIUSDT-1m-2023-10-30.csv', 'YFIUSDT-1m-2023-10-31.csv', 'YFIUSDT-1m-2023-11-01.csv', 'YFIUSDT-1m-2023-11-02.csv', 'YFIUSDT-1m-2023-11-03.csv', 'YFIUSDT-1m-2023-11-04.csv', 'YFIUSDT-1m-2023-11-05.csv', 'YFIUSDT-1m-2023-11-06.csv', 'YFIUSDT-1m-2023-11-07.csv', 'YFIUSDT-1m-2023-11-08.csv', 'YFIUSDT-1m-2023-11-09.csv', 'YFIUSDT-1m-2023-11-10.csv', 'YFIUSDT-1m-2023-11-11.csv', 'YFIUSDT-1m-2023-11-12.csv', 'YFIUSDT-1m-2023-11-13.csv', 'YFIUSDT-1m-2023-11-14.csv', 'YFIUSDT-1m-2023-11-15.csv', 'YFIUSDT-1m-2023-11-16.csv', 'YFIUSDT-1m-2023-11-17.csv', 'YFIUSDT-1m-2023-11-18.csv', 'YFIUSDT-1m-2023-11-19.csv', 'YFIUSDT-1m-2023-11-20.csv', 'YFIUSDT-1m-2023-11-21.csv', 'YFIUSDT-1m-2023-11-22.csv', 'YFIUSDT-1m-2023-11-23.csv', 'YFIUSDT-1m-2023-11-24.csv', 'YFIUSDT-1m-2023-11-25.csv', 'YFIUSDT-1m-2023-11-26.csv', 'YFIUSDT-1m-2023-11-27.csv', 'YFIUSDT-1m-2023-11-28.csv', 'YFIUSDT-1m-2023-11-29.csv', 'YFIUSDT-1m-2023-11-30.csv', 'YFIUSDT-1m-2023-12-01.csv', 'YFIUSDT-1m-2023-12-02.csv', 'YFIUSDT-1m-2023-12-03.csv', 'YFIUSDT-1m-2023-12-04.csv', 'YFIUSDT-1m-2023-12-05.csv', 'YFIUSDT-1m-2023-12-06.csv', 'YFIUSDT-1m-2023-12-07.csv', 'YFIUSDT-1m-2023-12-08.csv', 'YFIUSDT-1m-2023-12-09.csv', 'YFIUSDT-1m-2023-12-10.csv', 'YFIUSDT-1m-2023-12-11.csv', 'YFIUSDT-1m-2023-12-12.csv', 'YFIUSDT-1m-2023-12-13.csv', 'YFIUSDT-1m-2023-12-14.csv', 'YFIUSDT-1m-2023-12-15.csv', 'YFIUSDT-1m-2023-12-16.csv', 'YFIUSDT-1m-2023-12-17.csv', 'YFIUSDT-1m-2023-12-18.csv', 'YFIUSDT-1m-2023-12-19.csv', 'YFIUSDT-1m-2023-12-20.csv', 'YFIUSDT-1m-2023-12-21.csv', 'YFIUSDT-1m-2023-12-22.csv', 'YFIUSDT-1m-2023-12-23.csv', 'YFIUSDT-1m-2023-12-24.csv', 'YFIUSDT-1m-2023-12-25.csv', 'YFIUSDT-1m-2023-12-26.csv', 'YFIUSDT-1m-2023-12-27.csv', 'YFIUSDT-1m-2023-12-28.csv', 'YFIUSDT-1m-2023-12-29.csv', 'YFIUSDT-1m-2023-12-30.csv', 'YFIUSDT-1m-2023-12-31.csv', 'YFIUSDT-1m-2024-01-01.csv', 'YFIUSDT-1m-2024-01-02.csv', 'YFIUSDT-1m-2024-01-03.csv', 'YFIUSDT-1m-2024-01-04.csv', 'YFIUSDT-1m-2024-01-05.csv', 'YFIUSDT-1m-2024-01-06.csv', 'YFIUSDT-1m-2024-01-07.csv', 'YFIUSDT-1m-2024-01-08.csv', 'YFIUSDT-1m-2024-01-09.csv', 'YFIUSDT-1m-2024-01-10.csv', 'YFIUSDT-1m-2024-01-11.csv', 'YFIUSDT-1m-2024-01-12.csv', 'YFIUSDT-1m-2024-01-13.csv', 'YFIUSDT-1m-2024-01-14.csv', 'YFIUSDT-1m-2024-01-15.csv', 'YFIUSDT-1m-2024-01-16.csv', 'YFIUSDT-1m-2024-01-17.csv', 'YFIUSDT-1m-2024-01-18.csv', 'YFIUSDT-1m-2024-01-19.csv', 'YFIUSDT-1m-2024-01-20.csv', 'YFIUSDT-1m-2024-01-21.csv', 'YFIUSDT-1m-2024-01-22.csv', 'YFIUSDT-1m-2024-01-23.csv', 'YFIUSDT-1m-2024-01-24.csv', 'YFIUSDT-1m-2024-01-25.csv', 'YFIUSDT-1m-2024-01-26.csv', 'YFIUSDT-1m-2024-01-27.csv', 'YFIUSDT-1m-2024-01-28.csv', 'YFIUSDT-1m-2024-01-29.csv', 'YFIUSDT-1m-2024-01-30.csv', 'YFIUSDT-1m-2024-01-31.csv', 'YFIUSDT-1m-2024-02-01.csv', 'YFIUSDT-1m-2024-02-02.csv', 'YFIUSDT-1m-2024-02-03.csv', 'YFIUSDT-1m-2024-02-04.csv', 'YFIUSDT-1m-2024-02-05.csv', 'YFIUSDT-1m-2024-02-06.csv', 'YFIUSDT-1m-2024-02-07.csv', 'YFIUSDT-1m-2024-02-08.csv', 'YFIUSDT-1m-2024-02-09.csv', 'YFIUSDT-1m-2024-02-10.csv', 'YFIUSDT-1m-2024-02-11.csv', 'YFIUSDT-1m-2024-02-12.csv', 'YFIUSDT-1m-2024-02-13.csv', 'YFIUSDT-1m-2024-02-14.csv', 'YFIUSDT-1m-2024-02-15.csv', 'YFIUSDT-1m-2024-02-16.csv', 'YFIUSDT-1m-2024-02-17.csv', 'YFIUSDT-1m-2024-02-18.csv', 'YFIUSDT-1m-2024-02-19.csv', 'YFIUSDT-1m-2024-02-20.csv', 'YFIUSDT-1m-2024-02-21.csv', 'YFIUSDT-1m-2024-02-22.csv', 'YFIUSDT-1m-2024-02-23.csv', 'YFIUSDT-1m-2024-02-24.csv', 'YFIUSDT-1m-2024-02-25.csv', 'YFIUSDT-1m-2024-02-26.csv', 'YFIUSDT-1m-2024-02-27.csv', 'YFIUSDT-1m-2024-02-28.csv', 'YFIUSDT-1m-2024-02-29.csv', 'YFIUSDT-1m-2024-03-01.csv', 'YFIUSDT-1m-2024-03-02.csv', 'YFIUSDT-1m-2024-03-03.csv', 'YFIUSDT-1m-2024-03-04.csv', 'YFIUSDT-1m-2024-03-05.csv', 'YFIUSDT-1m-2024-03-06.csv', 'YFIUSDT-1m-2024-03-07.csv', 'YFIUSDT-1m-2024-03-08.csv', 'YFIUSDT-1m-2024-03-09.csv', 'YFIUSDT-1m-2024-03-10.csv', 'YFIUSDT-1m-2024-03-11.csv', 'YFIUSDT-1m-2024-03-12.csv', 'YFIUSDT-1m-2024-03-13.csv', 'YFIUSDT-1m-2024-03-14.csv', 'YFIUSDT-1m-2024-03-15.csv', 'YFIUSDT-1m-2024-03-16.csv', 'YFIUSDT-1m-2024-03-17.csv', 'YFIUSDT-1m-2024-03-18.csv', 'YFIUSDT-1m-2024-03-19.csv', 'YFIUSDT-1m-2024-03-20.csv', 'YFIUSDT-1m-2024-03-21.csv', 'YFIUSDT-1m-2024-03-22.csv', 'YFIUSDT-1m-2024-03-23.csv', 'YFIUSDT-1m-2024-03-24.csv', 'YFIUSDT-1m-2024-03-25.csv', 'YFIUSDT-1m-2024-03-26.csv', 'YFIUSDT-1m-2024-03-27.csv', 'YFIUSDT-1m-2024-03-28.csv', 'YFIUSDT-1m-2024-03-29.csv', 'YFIUSDT-1m-2024-03-30.csv', 'YFIUSDT-1m-2024-03-31.csv', 'YFIUSDT-1m-2024-04-01.csv', 'YFIUSDT-1m-2024-04-02.csv', 'YFIUSDT-1m-2024-04-03.csv', 'YFIUSDT-1m-2024-04-04.csv', 'YFIUSDT-1m-2024-04-05.csv', 'YFIUSDT-1m-2024-04-06.csv', 'YFIUSDT-1m-2024-04-07.csv', 'YFIUSDT-1m-2024-04-08.csv', 'YFIUSDT-1m-2024-04-09.csv', 'YFIUSDT-1m-2024-04-10.csv', 'YFIUSDT-1m-2024-04-11.csv', 'YFIUSDT-1m-2024-04-12.csv', 'YFIUSDT-1m-2024-04-13.csv', 'YFIUSDT-1m-2024-04-14.csv', 'YFIUSDT-1m-2024-04-15.csv', 'YFIUSDT-1m-2024-04-16.csv', 'YFIUSDT-1m-2024-04-17.csv', 'YFIUSDT-1m-2024-04-18.csv', 'YFIUSDT-1m-2024-04-19.csv', 'YFIUSDT-1m-2024-04-20.csv', 'YFIUSDT-1m-2024-04-21.csv', 'YFIUSDT-1m-2024-04-22.csv', 'YFIUSDT-1m-2024-04-23.csv', 'YFIUSDT-1m-2024-04-24.csv', 'YFIUSDT-1m-2024-04-25.csv', 'YFIUSDT-1m-2024-04-26.csv', 'YFIUSDT-1m-2024-04-27.csv', 'YFIUSDT-1m-2024-04-28.csv', 'YFIUSDT-1m-2024-04-29.csv', 'YFIUSDT-1m-2024-04-30.csv', 'YFIUSDT-1m-2024-05-01.csv', 'YFIUSDT-1m-2024-05-02.csv', 'YFIUSDT-1m-2024-05-03.csv', 'YFIUSDT-1m-2024-05-04.csv', 'YFIUSDT-1m-2024-05-05.csv', 'YFIUSDT-1m-2024-05-06.csv', 'YFIUSDT-1m-2024-05-07.csv', 'YFIUSDT-1m-2024-05-08.csv', 'YFIUSDT-1m-2024-05-09.csv', 'YFIUSDT-1m-2024-05-10.csv', 'YFIUSDT-1m-2024-05-11.csv', 'YFIUSDT-1m-2024-05-12.csv', 'YFIUSDT-1m-2024-05-13.csv', 'YFIUSDT-1m-2024-05-14.csv', 'YFIUSDT-1m-2024-05-15.csv', 'YFIUSDT-1m-2024-05-16.csv', 'YFIUSDT-1m-2024-05-17.csv', 'YFIUSDT-1m-2024-05-18.csv', 'YFIUSDT-1m-2024-05-19.csv', 'YFIUSDT-1m-2024-05-20.csv', 'YFIUSDT-1m-2024-05-21.csv', 'YFIUSDT-1m-2024-05-22.csv', 'YFIUSDT-1m-2024-05-23.csv', 'YFIUSDT-1m-2024-05-24.csv', 'YFIUSDT-1m-2024-05-25.csv', 'YFIUSDT-1m-2024-05-26.csv', 'YFIUSDT-1m-2024-05-27.csv', 'YFIUSDT-1m-2024-05-28.csv', 'YFIUSDT-1m-2024-05-29.csv', 'YFIUSDT-1m-2024-05-30.csv', 'YFIUSDT-1m-2024-05-31.csv', 'YFIUSDT-1m-2024-06-01.csv', 'YFIUSDT-1m-2024-06-02.csv', 'YFIUSDT-1m-2024-06-03.csv', 'YFIUSDT-1m-2024-06-04.csv', 'YFIUSDT-1m-2024-06-05.csv', 'YFIUSDT-1m-2024-06-06.csv', 'YFIUSDT-1m-2024-06-07.csv', 'YFIUSDT-1m-2024-06-08.csv', 'YFIUSDT-1m-2024-06-09.csv', 'YFIUSDT-1m-2024-06-10.csv', 'YFIUSDT-1m-2024-06-11.csv', 'YFIUSDT-1m-2024-06-12.csv', 'YFIUSDT-1m-2024-06-13.csv', 'YFIUSDT-1m-2024-06-14.csv', 'YFIUSDT-1m-2024-06-15.csv', 'YFIUSDT-1m-2024-06-16.csv', 'YFIUSDT-1m-2024-06-17.csv', 'YFIUSDT-1m-2024-06-18.csv', 'YFIUSDT-1m-2024-06-19.csv', 'YFIUSDT-1m-2024-06-20.csv', 'YFIUSDT-1m-2024-06-21.csv', 'YFIUSDT-1m-2024-06-22.csv', 'YFIUSDT-1m-2024-06-23.csv', 'YFIUSDT-1m-2024-06-24.csv', 'YFIUSDT-1m-2024-06-25.csv', 'YFIUSDT-1m-2024-06-26.csv', 'YFIUSDT-1m-2024-06-27.csv', 'YFIUSDT-1m-2024-06-28.csv', 'YFIUSDT-1m-2024-06-29.csv', 'YFIUSDT-1m-2024-06-30.csv', 'YFIUSDT-1m-2024-07-01.csv', 'YFIUSDT-1m-2024-07-02.csv', 'YFIUSDT-1m-2024-07-03.csv', 'YFIUSDT-1m-2024-07-04.csv', 'YFIUSDT-1m-2024-07-05.csv', 'YFIUSDT-1m-2024-07-06.csv', 'YFIUSDT-1m-2024-07-07.csv', 'YFIUSDT-1m-2024-07-08.csv', 'YFIUSDT-1m-2024-07-09.csv', 'YFIUSDT-1m-2024-07-10.csv', 'YFIUSDT-1m-2024-07-11.csv', 'YFIUSDT-1m-2024-07-12.csv', 'YFIUSDT-1m-2024-07-13.csv', 'YFIUSDT-1m-2024-07-14.csv', 'YFIUSDT-1m-2024-07-15.csv', 'YFIUSDT-1m-2024-07-16.csv', 'YFIUSDT-1m-2024-07-17.csv', 'YFIUSDT-1m-2024-07-18.csv', 'YFIUSDT-1m-2024-07-19.csv', 'YFIUSDT-1m-2024-07-20.csv', 'YFIUSDT-1m-2024-07-21.csv', 'YFIUSDT-1m-2024-07-22.csv', 'YFIUSDT-1m-2024-07-23.csv', 'YFIUSDT-1m-2024-07-24.csv', 'YFIUSDT-1m-2024-07-25.csv', 'YFIUSDT-1m-2024-07-26.csv', 'YFIUSDT-1m-2024-07-27.csv', 'YFIUSDT-1m-2024-07-28.csv', 'YFIUSDT-1m-2024-07-29.csv', 'YFIUSDT-1m-2024-07-30.csv', 'YFIUSDT-1m-2024-07-31.csv', 'YFIUSDT-1m-2024-08-01.csv', 'YFIUSDT-1m-2024-08-02.csv', 'YFIUSDT-1m-2024-08-03.csv', 'YFIUSDT-1m-2024-08-04.csv', 'YFIUSDT-1m-2024-08-05.csv', 'YFIUSDT-1m-2024-08-06.csv', 'YFIUSDT-1m-2024-08-07.csv', 'YFIUSDT-1m-2024-08-08.csv', 'YFIUSDT-1m-2024-08-09.csv', 'YFIUSDT-1m-2024-08-10.csv', 'YFIUSDT-1m-2024-08-11.csv', 'YFIUSDT-1m-2024-08-12.csv', 'YFIUSDT-1m-2024-08-13.csv', 'YFIUSDT-1m-2024-08-14.csv', 'YFIUSDT-1m-2024-08-15.csv', 'YFIUSDT-1m-2024-08-16.csv', 'YFIUSDT-1m-2024-08-17.csv', 'YFIUSDT-1m-2024-08-18.csv', 'YFIUSDT-1m-2024-08-19.csv', 'YFIUSDT-1m-2024-08-20.csv', 'YFIUSDT-1m-2024-08-21.csv', 'YFIUSDT-1m-2024-08-22.csv', 'YFIUSDT-1m-2024-08-23.csv', 'YFIUSDT-1m-2024-08-24.csv', 'YFIUSDT-1m-2024-08-25.csv', 'YFIUSDT-1m-2024-08-26.csv', 'YFIUSDT-1m-2024-08-27.csv', 'YFIUSDT-1m-2024-08-28.csv', 'YFIUSDT-1m-2024-08-29.csv', 'YFIUSDT-1m-2024-08-30.csv', 'YFIUSDT-1m-2024-08-31.csv', 'YFIUSDT-1m-2024-09-01.csv', 'YFIUSDT-1m-2024-09-02.csv', 'YFIUSDT-1m-2024-09-03.csv', 'YFIUSDT-1m-2024-09-04.csv', 'YFIUSDT-1m-2024-09-05.csv', 'YFIUSDT-1m-2024-09-06.csv', 'YFIUSDT-1m-2024-09-07.csv', 'YFIUSDT-1m-2024-09-08.csv', 'YFIUSDT-1m-2024-09-09.csv', 'YFIUSDT-1m-2024-09-10.csv', 'YFIUSDT-1m-2024-09-11.csv', 'YFIUSDT-1m-2024-09-12.csv', 'YFIUSDT-1m-2024-09-13.csv', 'YFIUSDT-1m-2024-09-14.csv', 'YFIUSDT-1m-2024-09-15.csv', 'YFIUSDT-1m-2024-09-16.csv', 'YFIUSDT-1m-2024-09-17.csv', 'YFIUSDT-1m-2024-09-18.csv', 'YFIUSDT-1m-2024-09-19.csv', 'YFIUSDT-1m-2024-09-20.csv', 'YFIUSDT-1m-2024-09-21.csv', 'YFIUSDT-1m-2024-09-22.csv', 'YFIUSDT-1m-2024-09-23.csv', 'YFIUSDT-1m-2024-09-24.csv', 'YFIUSDT-1m-2024-09-25.csv', 'YFIUSDT-1m-2024-09-26.csv', 'YFIUSDT-1m-2024-09-27.csv', 'YFIUSDT-1m-2024-09-28.csv', 'YFIUSDT-1m-2024-09-29.csv', 'YFIUSDT-1m-2024-09-30.csv', 'YFIUSDT-1m-2024-10-01.csv', 'YFIUSDT-1m-2024-10-02.csv', 'YFIUSDT-1m-2024-10-03.csv', 'YFIUSDT-1m-2024-10-04.csv', 'YFIUSDT-1m-2024-10-05.csv', 'YFIUSDT-1m-2024-10-06.csv', 'YFIUSDT-1m-2024-10-07.csv', 'YFIUSDT-1m-2024-10-08.csv', 'YFIUSDT-1m-2024-10-09.csv', 'YFIUSDT-1m-2024-10-10.csv', 'YFIUSDT-1m-2024-10-11.csv', 'YFIUSDT-1m-2024-10-12.csv', 'YFIUSDT-1m-2024-10-13.csv', 'YFIUSDT-1m-2024-10-14.csv', 'YFIUSDT-1m-2024-10-15.csv', 'YFIUSDT-1m-2024-10-16.csv', 'YFIUSDT-1m-2024-10-17.csv', 'YFIUSDT-1m-2024-10-18.csv', 'YFIUSDT-1m-2024-10-19.csv', 'YFIUSDT-1m-2024-10-20.csv', 'YFIUSDT-1m-2024-10-21.csv', 'YFIUSDT-1m-2024-10-22.csv', 'YFIUSDT-1m-2024-10-23.csv', 'YFIUSDT-1m-2024-10-24.csv', 'YFIUSDT-1m-2024-10-25.csv', 'YFIUSDT-1m-2024-10-26.csv', 'YFIUSDT-1m-2024-10-27.csv', 'YFIUSDT-1m-2024-10-28.csv', 'YFIUSDT-1m-2024-10-29.csv', 'YFIUSDT-1m-2024-10-30.csv', 'YFIUSDT-1m-2024-10-31.csv', 'YFIUSDT-1m-2024-11-01.csv', 'YFIUSDT-1m-2024-11-02.csv', 'YFIUSDT-1m-2024-11-03.csv', 'YFIUSDT-1m-2024-11-04.csv', 'YFIUSDT-1m-2024-11-05.csv', 'YFIUSDT-1m-2024-11-06.csv', 'YFIUSDT-1m-2024-11-07.csv', 'YFIUSDT-1m-2024-11-08.csv', 'YFIUSDT-1m-2024-11-09.csv', 'YFIUSDT-1m-2024-11-10.csv', 'YFIUSDT-1m-2024-11-11.csv', 'YFIUSDT-1m-2024-11-12.csv', 'YFIUSDT-1m-2024-11-13.csv', 'YFIUSDT-1m-2024-11-14.csv', 'YFIUSDT-1m-2024-11-15.csv', 'YFIUSDT-1m-2024-11-16.csv', 'YFIUSDT-1m-2024-11-17.csv', 'YFIUSDT-1m-2024-11-18.csv', 'YFIUSDT-1m-2024-11-19.csv', 'YFIUSDT-1m-2024-11-20.csv', 'YFIUSDT-1m-2024-11-21.csv', 'YFIUSDT-1m-2024-11-22.csv', 'YFIUSDT-1m-2024-11-23.csv', 'YFIUSDT-1m-2024-11-24.csv', 'YFIUSDT-1m-2024-11-25.csv', 'YFIUSDT-1m-2024-11-26.csv', 'YFIUSDT-1m-2024-11-27.csv', 'YFIUSDT-1m-2024-11-28.csv', 'YFIUSDT-1m-2024-11-29.csv', 'YFIUSDT-1m-2024-11-30.csv', 'YFIUSDT-1m-2024-12-01.csv', 'YFIUSDT-1m-2024-12-02.csv', 'YFIUSDT-1m-2024-12-03.csv', 'YFIUSDT-1m-2024-12-04.csv', 'YFIUSDT-1m-2024-12-05.csv', 'YFIUSDT-1m-2024-12-06.csv', 'YFIUSDT-1m-2024-12-07.csv', 'YFIUSDT-1m-2024-12-08.csv', 'YFIUSDT-1m-2024-12-09.csv', 'YFIUSDT-1m-2024-12-10.csv', 'YFIUSDT-1m-2024-12-11.csv', 'YFIUSDT-1m-2024-12-12.csv', 'YFIUSDT-1m-2024-12-13.csv', 'YFIUSDT-1m-2024-12-14.csv', 'YFIUSDT-1m-2024-12-15.csv', 'YFIUSDT-1m-2024-12-16.csv', 'YFIUSDT-1m-2024-12-17.csv', 'YFIUSDT-1m-2024-12-18.csv', 'YFIUSDT-1m-2024-12-19.csv', 'YFIUSDT-1m-2024-12-20.csv', 'YFIUSDT-1m-2024-12-21.csv', 'YFIUSDT-1m-2024-12-22.csv', 'YFIUSDT-1m-2024-12-23.csv', 'YFIUSDT-1m-2024-12-24.csv', 'YFIUSDT-1m-2024-12-25.csv', 'YFIUSDT-1m-2024-12-26.csv', 'YFIUSDT-1m-2024-12-27.csv', 'YFIUSDT-1m-2024-12-28.csv', 'YFIUSDT-1m-2024-12-29.csv', 'YFIUSDT-1m-2024-12-30.csv', 'YFIUSDT-1m-2024-12-31.csv', 'YFIUSDT-1m-2025-01-01.csv', 'YFIUSDT-1m-2025-01-02.csv', 'YFIUSDT-1m-2025-01-03.csv', 'YFIUSDT-1m-2025-01-04.csv', 'YFIUSDT-1m-2025-01-05.csv', 'YFIUSDT-1m-2025-01-06.csv', 'YFIUSDT-1m-2025-01-07.csv', 'YFIUSDT-1m-2025-01-08.csv', 'YFIUSDT-1m-2025-01-09.csv', 'YFIUSDT-1m-2025-01-10.csv', 'YFIUSDT-1m-2025-01-11.csv', 'YFIUSDT-1m-2025-01-12.csv', 'YFIUSDT-1m-2025-01-13.csv', 'YFIUSDT-1m-2025-01-14.csv', 'YFIUSDT-1m-2025-01-15.csv', 'YFIUSDT-1m-2025-01-16.csv', 'YFIUSDT-1m-2025-01-17.csv', 'YFIUSDT-1m-2025-01-18.csv', 'YFIUSDT-1m-2025-01-19.csv', 'YFIUSDT-1m-2025-01-20.csv', 'YFIUSDT-1m-2025-01-21.csv', 'YFIUSDT-1m-2025-01-22.csv', 'YFIUSDT-1m-2025-01-23.csv', 'YFIUSDT-1m-2025-01-24.csv', 'YFIUSDT-1m-2025-01-25.csv', 'YFIUSDT-1m-2025-01-26.csv', 'YFIUSDT-1m-2025-01-27.csv', 'YFIUSDT-1m-2025-01-28.csv', 'YFIUSDT-1m-2025-01-29.csv', 'YFIUSDT-1m-2025-01-30.csv', 'YFIUSDT-1m-2025-01-31.csv', 'YFIUSDT-1m-2025-02-01.csv', 'YFIUSDT-1m-2025-02-02.csv', 'YFIUSDT-1m-2025-02-03.csv', 'YFIUSDT-1m-2025-02-04.csv', 'YFIUSDT-1m-2025-02-05.csv', 'YFIUSDT-1m-2025-02-06.csv', 'YFIUSDT-1m-2025-02-07.csv', 'YFIUSDT-1m-2025-02-08.csv', 'YFIUSDT-1m-2025-02-09.csv', 'YFIUSDT-1m-2025-02-10.csv', 'YFIUSDT-1m-2025-02-11.csv', 'YFIUSDT-1m-2025-02-12.csv', 'YFIUSDT-1m-2025-02-13.csv', 'YFIUSDT-1m-2025-02-14.csv', 'YFIUSDT-1m-2025-02-15.csv', 'YFIUSDT-1m-2025-02-16.csv', 'YFIUSDT-1m-2025-02-17.csv', 'YFIUSDT-1m-2025-02-18.csv', 'YFIUSDT-1m-2025-02-19.csv', 'YFIUSDT-1m-2025-02-20.csv', 'YFIUSDT-1m-2025-02-21.csv', 'YFIUSDT-1m-2025-02-22.csv', 'YFIUSDT-1m-2025-02-23.csv', 'YFIUSDT-1m-2025-02-24.csv', 'YFIUSDT-1m-2025-02-25.csv', 'YFIUSDT-1m-2025-02-26.csv', 'YFIUSDT-1m-2025-02-27.csv', 'YFIUSDT-1m-2025-02-28.csv', 'YFIUSDT-1m-2025-03-01.csv', 'YFIUSDT-1m-2025-03-02.csv', 'YFIUSDT-1m-2025-03-03.csv', 'YFIUSDT-1m-2025-03-04.csv', 'YFIUSDT-1m-2025-03-05.csv', 'YFIUSDT-1m-2025-03-06.csv', 'YFIUSDT-1m-2025-03-07.csv', 'YFIUSDT-1m-2025-03-08.csv', 'YFIUSDT-1m-2025-03-09.csv', 'YFIUSDT-1m-2025-03-10.csv', 'YFIUSDT-1m-2025-03-11.csv', 'YFIUSDT-1m-2025-03-12.csv', 'YFIUSDT-1m-2025-03-13.csv', 'YFIUSDT-1m-2025-03-14.csv', 'YFIUSDT-1m-2025-03-15.csv', 'YFIUSDT-1m-2025-03-16.csv', 'YFIUSDT-1m-2025-03-17.csv', 'YFIUSDT-1m-2025-03-18.csv', 'YFIUSDT-1m-2025-03-19.csv', 'YFIUSDT-1m-2025-03-20.csv', 'YFIUSDT-1m-2025-03-21.csv', 'YFIUSDT-1m-2025-03-22.csv', 'YFIUSDT-1m-2025-03-23.csv', 'YFIUSDT-1m-2025-03-24.csv', 'YFIUSDT-1m-2025-03-25.csv', 'YFIUSDT-1m-2025-03-26.csv', 'YFIUSDT-1m-2025-03-27.csv', 'YFIUSDT-1m-2025-03-28.csv', 'YFIUSDT-1m-2025-03-29.csv', 'YFIUSDT-1m-2025-03-30.csv', 'YFIUSDT-1m-2025-03-31.csv', 'YFIUSDT-1m-2025-04-01.csv', 'YFIUSDT-1m-2025-04-02.csv', 'YFIUSDT-1m-2025-04-03.csv', 'YFIUSDT-1m-2025-04-04.csv', 'YFIUSDT-1m-2025-04-05.csv', 'YFIUSDT-1m-2025-04-06.csv', 'YFIUSDT-1m-2025-04-07.csv', 'YFIUSDT-1m-2025-04-08.csv', 'YFIUSDT-1m-2025-04-09.csv', 'YFIUSDT-1m-2025-04-10.csv', 'YFIUSDT-1m-2025-04-11.csv', 'YFIUSDT-1m-2025-04-12.csv', 'YFIUSDT-1m-2025-04-13.csv', 'YFIUSDT-1m-2025-04-14.csv', 'YFIUSDT-1m-2025-04-15.csv', 'YFIUSDT-1m-2025-04-16.csv', 'YFIUSDT-1m-2025-04-17.csv', 'YFIUSDT-1m-2025-04-18.csv', 'YFIUSDT-1m-2025-04-19.csv', 'YFIUSDT-1m-2025-04-20.csv', 'YFIUSDT-1m-2025-04-21.csv', 'YFIUSDT-1m-2025-04-22.csv', 'YFIUSDT-1m-2025-04-23.csv', 'YFIUSDT-1m-2025-04-24.csv', 'YFIUSDT-1m-2025-04-25.csv', 'YFIUSDT-1m-2025-04-26.csv', 'YFIUSDT-1m-2025-04-27.csv', 'YFIUSDT-1m-2025-04-28.csv', 'YFIUSDT-1m-2025-04-29.csv', 'YFIUSDT-1m-2025-04-30.csv', 'YFIUSDT-1m-2025-05-01.csv', 'YFIUSDT-1m-2025-05-02.csv', 'YFIUSDT-1m-2025-05-03.csv', 'YFIUSDT-1m-2025-05-04.csv', 'YFIUSDT-1m-2025-05-05.csv', 'YFIUSDT-1m-2025-05-06.csv', 'YFIUSDT-1m-2025-05-07.csv', 'YFIUSDT-1m-2025-05-08.csv', 'YFIUSDT-1m-2025-05-09.csv', 'YFIUSDT-1m-2025-05-10.csv', 'YFIUSDT-1m-2025-05-11.csv', 'YFIUSDT-1m-2025-05-12.csv', 'YFIUSDT-1m-2025-05-13.csv', 'YFIUSDT-1m-2025-05-14.csv', 'YFIUSDT-1m-2025-05-15.csv', 'YFIUSDT-1m-2025-05-16.csv', 'YFIUSDT-1m-2025-05-17.csv', 'YFIUSDT-1m-2025-05-18.csv', 'YFIUSDT-1m-2025-05-19.csv', 'YFIUSDT-1m-2025-05-20.csv', 'YFIUSDT-1m-2025-05-21.csv', 'YFIUSDT-1m-2025-05-22.csv', 'YFIUSDT-1m-2025-05-23.csv', 'YFIUSDT-1m-2025-05-24.csv', 'YFIUSDT-1m-2025-05-25.csv', 'YFIUSDT-1m-2025-05-26.csv', 'YFIUSDT-1m-2025-05-27.csv', 'YFIUSDT-1m-2025-05-28.csv', 'YFIUSDT-1m-2025-05-29.csv', 'YFIUSDT-1m-2025-05-30.csv', 'YFIUSDT-1m-2025-05-31.csv', 'YFIUSDT-1m-2025-06-01.csv', 'YFIUSDT-1m-2025-06-02.csv', 'YFIUSDT-1m-2025-06-03.csv', 'YFIUSDT-1m-2025-06-04.csv', 'YFIUSDT-1m-2025-06-05.csv', 'YFIUSDT-1m-2025-06-06.csv', 'YFIUSDT-1m-2025-06-07.csv', 'YFIUSDT-1m-2025-06-08.csv', 'YFIUSDT-1m-2025-06-09.csv', 'YFIUSDT-1m-2025-06-10.csv']
aggregate_and_cleanup_premiumindices_depth(csv_file_list=csvs_list, aggregate_timeframe=aggregate_timeframe, agg_csv_path=agg_csv_path)
#=======================================



#=======================================
#EXTRA NOTE: WHEN UPDATING THE CURRENT DATA (AS OF NOW ITS IN CSV FORMATION NOT DB), PLS CHECK TO NOT LEAVE DUPLICATE DATA
#IF THE ACCURACY ISN'T PERFECT ON HOUR LEVEL, JUST REMOVE THE LAST COMPLETELY FROM THE SAVED DATA AND ADD IT AGAIN THROUGH THE START DATE
#THANK YOU
#=======================================
#=======================================