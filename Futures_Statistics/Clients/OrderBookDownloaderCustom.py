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

#notes: trades daily and monthly (but daily to avoid too large files. orderbook depth only daily, premium indices daily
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

def aggregate_raw_orderbook_data(df, aggregate_timeframe='1h'):
    # Convert timestamp to datetime
    df['time'] = pd.to_datetime(df['timestamp'])
    df.drop(columns=['timestamp'], inplace=True)

    # Drop rows with missing or invalid data
    df = df.dropna(subset=['percentage', 'depth', 'notional'])

    # Convert columns to appropriate dtypes
    df['percentage'] = pd.to_numeric(df['percentage'], errors='coerce')
    df['depth'] = pd.to_numeric(df['depth'], errors='coerce')
    df['notional'] = pd.to_numeric(df['notional'], errors='coerce')
    df = df.dropna(subset=['percentage', 'depth', 'notional'])

    # Floor time to aggregation timeframe
    df['agg_time'] = df['time'].dt.floor(aggregate_timeframe)

    # Aggregate
    agg = df.groupby(['agg_time', 'percentage']).agg({
        'depth': ['mean', 'max', 'sum'],
        'notional': ['mean', 'max', 'sum']
    }).reset_index()

    # Flatten columns
    agg.columns = ['agg_time', 'percentage', 'depth_mean', 'depth_max', 'depth_sum',
                   'notional_mean', 'notional_max', 'notional_sum']

    # Pivot to wide format for depth_mean (add others similarly if needed)
    depth_mean = agg.pivot(index='agg_time', columns='percentage', values='depth_mean')
    depth_mean.columns = [f'depth_mean_{int(p)}p' for p in depth_mean.columns]
    depth_mean = depth_mean.fillna(0)

    # Compute depth imbalance feature
    pos_depth = agg[agg['percentage'] > 0].groupby('agg_time')['depth_mean'].sum()
    neg_depth = agg[agg['percentage'] < 0].groupby('agg_time')['depth_mean'].sum()
    imbalance = (pos_depth - neg_depth) / (pos_depth + neg_depth + 1e-9)  # avoid div zero
    imbalance = imbalance.rename('depth_imbalance')

    # Combine features
    features = depth_mean.copy()
    features['depth_imbalance'] = imbalance.fillna(0)
    # --- Ensure continuous time index with no missing intervals ---
    features.index = pd.to_datetime(features.index)  # ensure datetime index
    full_index = pd.date_range(start=features.index.min(), end=features.index.max(), freq=aggregate_timeframe)
    features = features.reindex(full_index, fill_value=0)

    features.reset_index(inplace=True)
    features.rename(columns={'index': 'agg_time'}, inplace=True)

    return features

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

def calculate_steps(start_date, end_date, use_monthly, download_dir, coin):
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
                    #https://data.binance.vision/data/futures/um/daily/bookDepth/BTCUSDT/BTCUSDT-bookDepth-2025-06-06.zip
                    #https://data.binance.vision/data/futures/um/daily/bookDepth/BTCUSDT/BTCUSDT-bookDepth-2021-01-01.zip
                    url= f'https://data.binance.vision/data/futures/um/monthly/bookDepth/{coin}/{coin}-bookDepth-{month_str}.zip'
                    local_zip = os.path.join(download_dir, f"{coin}-bookDepth-{month_str}.zip")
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
                        url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{coin}/{coin}-bookDepth-{day_str}.zip"
                        local_zip = os.path.join(download_dir, f"{coin}-bookDepth-{day_str}.zip")
                        steps.insert(0, ('day', day_str, url, local_zip))

                # Partial days after last full month
                if end_date > last_month_end:
                    partial_start = last_month_end + timedelta(days=1)
                    partial_end = end_date
                    for single_date in daterange(partial_start, partial_end):
                        day_str = single_date.strftime('%Y-%m-%d')
                        url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{coin}/{coin}-bookDepth-{day_str}.zip"
                        local_zip = os.path.join(download_dir, f"{coin}-bookDepth-{day_str}.zip")
                        steps.append(('day', day_str, url, local_zip))
        else:
            # Range less than a month, use daily steps
            for single_date in daterange(start_date, end_date):
                day_str = single_date.strftime('%Y-%m-%d')
                url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{coin}/{coin}-bookDepth-{day_str}.zip"
                local_zip = os.path.join(download_dir, f"{coin}-bookDepth-{day_str}.zip")
                steps.append(('day', day_str, url, local_zip))
    else:
        # Always daily steps
        for single_date in daterange(start_date, end_date):
            day_str = single_date.strftime('%Y-%m-%d')
            url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{coin}/{coin}-bookDepth-{day_str}.zip"
            local_zip = os.path.join(download_dir, f"{coin}-bookDepth-{day_str}.zip")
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

def clean_and_fix_orderbook_depth(df):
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
    # Load the aggregated CSV
    df = pd.read_csv(agg_csv_path, index_col=0, parse_dates=True)

    # Sort by timestamp column
    df[timestamp_col] = pd.to_datetime(df[timestamp_col])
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

    # Save back to CSV (overwrite or to new file)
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

def aggregate_and_cleanup_orderbook_depth(
    csv_file_list,
    aggregate_timeframe,
    agg_csv_path,
    stored_where='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/data/orderbookdepth/',
    chunk_size=10**6
):
    os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
    header_written = os.path.exists(agg_csv_path)
    expected_columns = ['timestamp', 'percentage', 'depth', 'notional']

    for csv_file in tqdm(csv_file_list, desc="Aggregating Orderbook Depth CSVs", unit="file"):
        full_path = os.path.join(stored_where, csv_file)
        try:
            # Load CSV with expected columns
            df = pd.read_csv(full_path, header=None, names=expected_columns, low_memory=False)

            initial_count = len(df)

            # --- Clean problematic rows ---
            # Convert 'timestamp' to datetime
            df['time'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df = df.dropna(subset=['time'])

            # Convert numeric columns and drop rows with invalid values
            for col in ['percentage', 'depth', 'notional']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            df = df.dropna(subset=['percentage', 'depth', 'notional'])

            dropped_count = initial_count - len(df)
            print(f"File: {csv_file} - Dropped {dropped_count} problematic rows out of {initial_count} total rows.")

            if df.empty:
                print(f"Warning: {csv_file} is empty after cleaning. Skipping.")
                continue


            clean_df = clean_and_fix_orderbook_depth(df)
            # Proceed with aggregation using your orderbook depth aggregation function
            aggregated = aggregate_raw_orderbook_data(df, aggregate_timeframe)
            aggregated = aggregated.reset_index()  # if timestamp is index, convert to column
            aggregated = aggregated.rename(columns={'agg_time': 'timestamp'})  # rename for clarity
            aggregated.to_csv(agg_csv_path, mode='a', header=not header_written, index=False)
            header_written = True
            # Remove raw CSV after processing to save space
            # os.remove(full_path)

        except Exception as e:
            print(f"Error processing {csv_file}: {e}. Skipping this file.")
    print(F'ECERYTHING WAS SAVED AT: {agg_csv_path}')

    print(f'Done processing all order book depth files!')
    fixed_df = fix_time_jumps_in_saved_csv(
        agg_csv_path=agg_csv_path,
        aggregate_timeframe=aggregate_timeframe,  # or '1min', etc.
        timestamp_col='timestamp'
    )
    fixed_df.to_csv(agg_csv_path, index=True)
    zero_count = count_all_zero_rows(fixed_df, time_col='timestamp')
    print(f"Zero dominance: {zero_count/len(fixed_df)*100} % ({zero_count} rows with all zero values except timestamp)")

#=======================================
#DECLARATION OF TARGET VARIABLES
#=======================================
coins = ['DOGEUSDT', 'MATICUSDT', 'DOTUSDT', 'LINKUSDT', 'BCHUSDT', 'TRXUSDT']
start_date_str = '2023-01-01'
end_date_str = '2025-10-10'
aggregate_timeframe ='1min'
part='aggregate' #or 'aggregate'
for coin in coins:
    download_dir = f"E:/BinanceData/CryptoOderbookDepths/Futures/{coin}"
    use_monthly = False
    #=======================================
    agg_csv_path = os.path.join(
        r"C:\Users\james\PycharmProjects\hedging\Futures_Statistics\Clients\stored_data\Aggregated_OrderBookDepths",
        f"{coin}_obd_timeframe_{aggregate_timeframe}.csv"
    )
    os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
    os.makedirs(download_dir, exist_ok=True)
    coin = coin.upper()
    if part == 'download':
        #=======================================
        #---- PART 1, LEAVE IN COMMNET IF ITS TIME FOR PART 2 (AGGREGATE) ----
        #=======================================
        #steps calculation
        steps = calculate_steps(start_date=start_date_str, end_date=end_date_str, coin=coin, download_dir=download_dir, use_monthly=use_monthly)
        print(f'steps are:\n{steps}\n\nCheck if they correspond with what you wished')
        #Data extraction
        extracted_files, missing = download_and_unzip_steps(steps=steps, download_dir=f'E:\BinanceData\CryptoOderbookDepths\Futures\{coin}', separate_storage_path=None)
        print(f'Achtung: \nMissing downloads:')
        for i in range(len(missing)):
            print(f'\t{missing[i]}')
        print(f'\n\n\nPrinting below the extracted files in list format (csv locations) so that you can call the aggregator and store them:\n========\n{[x.split(f'{download_dir}\\')[1] for x in extracted_files]}\n=========\n')

        #=======================================

    elif part == 'aggregate':
        #=======================================
        #---- PART 2 (AGGREGATION) ----
        #=======================================
        #keep this in comment when extracting, since for some reason python won't see the data. The program needs to terminate first in order for python to see the new csvs
        # csvs_list = [] #hard write here (manually/ following the above print statement your list)
        folder_path = download_dir
        file_extension = '.csv'  # change as needed, or None for all files
        if file_extension:
            files = [f for f in os.listdir(folder_path) if coin.split('USD')[0] in f] #f.endswith(file_extension) and
        else:
            files = os.listdir(folder_path)
        nwe_files = []
        for file in files:
            temp = file.split('bookDepth')
            date_part = temp[1]
            date_part = date_part.replace('.csv', '')
            date_part = date_part[1:]  # Remove leading hyphen
            if date_part >=start_date_str and date_part <=end_date_str:
                nwe_files.append(file)
        csvs_list = nwe_files
        print(csvs_list)
        aggregate_and_cleanup_orderbook_depth(stored_where=download_dir, csv_file_list=csvs_list, aggregate_timeframe=aggregate_timeframe, agg_csv_path=agg_csv_path)
        #=======================================






#=======================================
#EXTRA NOTE: WHEN UPDATING THE CURRENT DATA (AS OF NOW ITS IN CSV FORMATION NOT DB), PLS CHECK TO NOT LEAVE DUPLICATE DATA
#IF THE ACCURACY ISN'T PERFECT ON HOUR LEVEL, JUST REMOVE THE LAST COMPLETELY FROM THE SAVED DATA AND ADD IT AGAIN THROUGH THE START DATE
#THANK YOU
#=======================================
#=======================================