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

def aggregate_trades_with_long_short(df, aggregate_timeframe='1h'):
    # Your aggregation function here (adapt as needed)
    df = df.rename(columns={'time': 'timestamp', 'qty': 'amount'})
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df['taker_side'] = df['is_buyer_maker'].apply(lambda x: 'buy' if x is False else 'sell')

    total_volume = df['amount'].resample(aggregate_timeframe).sum()
    trade_count = df['amount'].resample(aggregate_timeframe).count()
    long_volume = df.loc[df['taker_side'] == 'buy', 'amount'].resample(aggregate_timeframe).sum()
    long_count = df.loc[df['taker_side'] == 'buy', 'amount'].resample(aggregate_timeframe).count()
    short_volume = df.loc[df['taker_side'] == 'sell', 'amount'].resample(aggregate_timeframe).sum()
    short_count = df.loc[df['taker_side'] == 'sell', 'amount'].resample(aggregate_timeframe).count()
    vwap = (df['price'] * df['amount']).resample(aggregate_timeframe).sum() / total_volume
    price_ohlc = df['price'].resample(aggregate_timeframe).ohlc()
    imbalance = (long_volume - short_volume) / (total_volume + 1e-9)

    aggregated = pd.DataFrame({
        'total_volume': total_volume,
        'trade_count': trade_count,
        'long_volume': long_volume,
        'short_volume': short_volume,
        'long_count': long_count,
        'short_count': short_count,
        'trade_imbalance': imbalance,
        'vwap': vwap,
    }).join(price_ohlc)

    return aggregated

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
                    url = f"https://data.binance.vision/data/futures/um/monthly/trades/{coin}/{coin}-trades-{month_str}.zip"
                    local_zip = os.path.join(download_dir, f"{coin}-trades-{month_str}.zip")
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
                        url = f"https://data.binance.vision/data/futures/um/daily/trades/{coin}/{coin}-trades-{day_str}.zip"
                        local_zip = os.path.join(download_dir, f"{coin}-trades-{day_str}.zip")
                        steps.insert(0, ('day', day_str, url, local_zip))

                # Partial days after last full month
                if end_date > last_month_end:
                    partial_start = last_month_end + timedelta(days=1)
                    partial_end = end_date
                    for single_date in daterange(partial_start, partial_end):
                        day_str = single_date.strftime('%Y-%m-%d')
                        url = f"https://data.binance.vision/data/futures/um/daily/trades/{coin}/{coin}-trades-{day_str}.zip"
                        local_zip = os.path.join(download_dir, f"{coin}-trades-{day_str}.zip")
                        steps.append(('day', day_str, url, local_zip))
        else:
            # Range less than a month, use daily steps
            for single_date in daterange(start_date, end_date):
                day_str = single_date.strftime('%Y-%m-%d')
                url = f"https://data.binance.vision/data/futures/um/daily/trades/{coin}/{coin}-trades-{day_str}.zip"
                local_zip = os.path.join(download_dir, f"{coin}-trades-{day_str}.zip")
                steps.append(('day', day_str, url, local_zip))
    else:
        # Always daily steps
        for single_date in daterange(start_date, end_date):
            day_str = single_date.strftime('%Y-%m-%d')
            url = f"https://data.binance.vision/data/futures/um/daily/trades/{coin}/{coin}-trades-{day_str}.zip"
            local_zip = os.path.join(download_dir, f"{coin}-trades-{day_str}.zip")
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

def clean_and_fix(df):
    initial_count = len(df)

    df['time'] = pd.to_datetime(df['time'], unit='ms', errors='coerce')
    df = df.dropna(subset=['time'])

    is_buyer_maker_str = df['is_buyer_maker'].astype(str).str.lower()
    valid_mask = is_buyer_maker_str.isin(['true', 'false', '0', '1'])
    df = df[valid_mask]

    dropped_count = initial_count - len(df)
    print(f"Dropped {dropped_count} problematic rows out of {initial_count} rows.")

    if df.empty:
        return None

    df['is_buyer_maker'] = df['is_buyer_maker'].astype(str).str.lower().map({
        'true': True, 'false': False, '1': True, '0': False
    })

    for col, default, dtype in [('id', 0, int), ('price', 0.0, float), ('qty', 0.0, float),
                                ('quote_qty', 0.0, float)]:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        df[col] = df[col].ffill().bfill().fillna(default).astype(dtype)

    return df


def aggregate_and_cleanup(
    csv_file_list,
    aggregate_timeframe,
    agg_csv_path,
    stored_where='C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/data/trades/',
    temp_dir='D:/CryptoTrades/Futures/temp',
chunk_size=10**6
):
    os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
    header_written = os.path.exists(agg_csv_path)
    expected_columns = ['id', 'price', 'qty', 'quote_qty', 'time', 'is_buyer_maker']

    for csv_file in tqdm(csv_file_list, desc="Aggregating CSVs", unit="file"):
        full_path = os.path.join(stored_where, csv_file)
    #     try:
    #         with zipfile.ZipFile(full_path, 'r') as zip_ref:
    #             for file_info in zip_ref.infolist():
    #                 zip_ref.extract(file_info, temp_dir)
    #                 extracted_path = os.path.join(temp_dir, file_info.filename)
    #     except Exception as e:
    #         print(f'skipping {csv_file} due to error: {e}')
    #         continue
    #     print(f'path updated to {extracted_path} from {full_path}')
    #     full_path = extracted_path



        try:
        # try:
            df = pd.read_csv(full_path, header=None, names=expected_columns, low_memory=False)
            # # Handle empty or no-column dataframes
            # if df.empty or df.columns.size == 0:
            #     print(f"Warning: {csv_file} is empty or has no columns. Assigning default columns.")
            #     df = pd.DataFrame(columns=expected_columns)

            # Add missing columns with NaN
            # missing_cols = set(expected_columns) - set(df.columns)
            # for col in missing_cols:
            #     df[col] = pd.NA

            # Reorder columns
            # df = df[expected_columns]

            initial_count = len(df)

            # --- Clean problematic rows ---

            # Convert 'time' to datetime, coerce errors to NaT
            df['time'] = pd.to_datetime(df['time'], unit='ms', errors='coerce')

            # Drop rows where 'time' is NaT (invalid timestamps)
            df = df.dropna(subset=['time'])

            # Normalize 'is_buyer_maker' to string lower for comparison
            is_buyer_maker_str = df['is_buyer_maker'].astype(str).str.lower()

            # Keep rows where 'is_buyer_maker' is valid boolean-like
            valid_mask = is_buyer_maker_str.isin(['true', 'false', '0', '1'])

            df = df[valid_mask]

            dropped_count = initial_count - len(df)
            print(f"File: {csv_file} - Dropped {dropped_count} problematic rows out of {initial_count} total rows.")

            if df.empty:
                print(f"Warning: {csv_file} is empty after dropping problematic rows. Skipping.")
                continue

            # Convert 'is_buyer_maker' to boolean
            df['is_buyer_maker'] = df['is_buyer_maker'].astype(str).str.lower().map({
                'true': True, 'false': False, '1': True, '0': False
            })

            # Fix missing or invalid 'id' - fill with previous or next or default 0
            df['id'] = pd.to_numeric(df['id'], errors='coerce')
            df['id'] = df['id'].ffill().bfill().fillna(0).astype(int)

            # Fix missing or invalid 'price'
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            df['price'] = df['price'].ffill().bfill().fillna(0.0)

            # Fix missing or invalid 'qty'
            df['qty'] = pd.to_numeric(df['qty'], errors='coerce')
            df['qty'] = df['qty'].ffill().bfill().fillna(0.0)

            # Fix missing or invalid 'quote_qty'
            df['quote_qty'] = pd.to_numeric(df['quote_qty'], errors='coerce')
            df['quote_qty'] = df['quote_qty'].ffill().bfill().fillna(0.0)

            # Proceed with aggregation
            aggregated = aggregate_trades_with_long_short(df, aggregate_timeframe)
            aggregated.reset_index(inplace=True)  # if datetime index used

            aggregated.to_csv(agg_csv_path, mode='a', header=not header_written, index=False)
            header_written = True
            # except (MemoryError, pd.errors.ParserError) as e:
            #     print(f"{type(e).__name__} encountered processing {csv_file}: {e}. Switching to Dask processing.")
            #
            #     # Read CSV with Dask
            #     ddf = dd.read_csv(
            #         full_path,
            #         header=None,
            #         names=expected_columns,
            #         assume_missing=True,
            #         blocksize=chunk_size * 100  # approximate bytes per partition; adjust as needed
            #     )
            #
            #     # Apply cleaning per partition
            #     ddf = ddf.map_partitions(clean_and_fix)
            #
            #     # Drop empty partitions (if any)
            #     ddf = ddf.dropna(subset=['time'])
            #
            #     # Define aggregation function for Dask partitions
            #     def dask_aggregate(df):
            #         if df.empty:
            #             return df
            #         return aggregate_trades_with_long_short(df, aggregate_timeframe)
            #
            #     # Aggregate each partition
            #     aggregated_ddf = ddf.map_partitions(dask_aggregate)
            #
            #     # Compute to get combined pandas DataFrame
            #     combined_agg = aggregated_ddf.compute()
            #
            #     if combined_agg.empty:
            #         print(f"Warning: {csv_file} yielded no valid data after Dask cleaning. Skipping.")
            #         continue
            #
            #     # Final aggregation to merge overlapping intervals
            #     final_agg = aggregate_trades_with_long_short(combined_agg, aggregate_timeframe)
            #     final_agg.reset_index(inplace=True)
            #
            #     final_agg.to_csv(agg_csv_path, mode='a', header=not header_written, index=False)
            #     header_written = True
            #
            # os.remove(full_path)  # delete raw CSV after processing

        except Exception as e:
            print(f"Error processing {csv_file}: {e}. Skipping this file.")

    print(f'Done, thanks for calling me, byyyyyyyyeeeeeeeeeeee (sensational)!!!')

#=======================================
#DECLARATION OF TARGET VARIABLES
#=======================================
coins=['DOGEUSDT']
start_date_str = '2025-08-12'
end_date_str = '2025-11-20'
aggregate_timeframe ='1min'# kado ena lepto

use_monthly = False
part='aggregate' #or 'aggregate'
#=======================================

for coin in coins:
    download_dir = f'E:/BinanceData/CryptoTrades/Futures/{coin}'  # 'data/trades'
    agg_csv_path = os.path.join(
        r"E:\special\stored_data\Aggregated_Trades",
        f"{coin}_agg_timeframe_{aggregate_timeframe}.csv"
    )
    folder_path = f'E:/BinanceData/CryptoTrades/Futures/{coin}'  # 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/data/trades'
    os.makedirs(os.path.dirname(agg_csv_path), exist_ok=True)
    os.makedirs(download_dir, exist_ok=True)
    coin = coin.upper()

    if part == 'download':
        #=======================================
        #---- PART 1, LEAVE IN COMMNET IF ITS TIME FOR PART 2 (AGGREGATE) ----
        #=======================================
        # steps calculation
        steps = calculate_steps(start_date=start_date_str, end_date=end_date_str, coin=coin, download_dir=download_dir, use_monthly=use_monthly)
        print(f'steps are:\n{steps}\n\nCheck if they correspond with what you wished')
        #Data extraction
        extracted_files, missing = download_and_unzip_steps(steps=steps, download_dir=folder_path, separate_storage_path=None)#f'E:\BinanceData\CryptoTrades\Futures)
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

        file_extension = '.csv'  # change as needed, or None for all files
        if file_extension:
            files = [f for f in os.listdir(folder_path) if coin.split('USD')[0] in f] #f.endswith(file_extension) and
        else:
            files = os.listdir(folder_path)
        nwe_files = []
        for file in files:
            temp = file.split('trades')
            date_part = temp[1]
            date_part = date_part.replace('.csv', '')
            date_part = date_part[1:]  # Remove leading hyphen
            if date_part >=start_date_str and date_part <=end_date_str:
                nwe_files.append(file)


        csvs_list = nwe_files
        # csvs_list = ['ETHUSDT-trades-2024-07-01.csv', 'ETHUSDT-trades-2024-07-02.csv', 'ETHUSDT-trades-2024-07-03.csv', 'ETHUSDT-trades-2024-07-04.csv', 'ETHUSDT-trades-2024-07-05.csv', 'ETHUSDT-trades-2024-07-06.csv', 'ETHUSDT-trades-2024-07-07.csv', 'ETHUSDT-trades-2024-07-08.csv', 'ETHUSDT-trades-2024-07-09.csv', 'ETHUSDT-trades-2024-07-10.csv', 'ETHUSDT-trades-2024-07-11.csv', 'ETHUSDT-trades-2024-07-12.csv', 'ETHUSDT-trades-2024-07-13.csv', 'ETHUSDT-trades-2024-07-14.csv', 'ETHUSDT-trades-2024-07-15.csv', 'ETHUSDT-trades-2024-07-16.csv', 'ETHUSDT-trades-2024-07-17.csv', 'ETHUSDT-trades-2024-07-18.csv', 'ETHUSDT-trades-2024-07-19.csv', 'ETHUSDT-trades-2024-07-20.csv', 'ETHUSDT-trades-2024-07-21.csv', 'ETHUSDT-trades-2024-07-22.csv', 'ETHUSDT-trades-2024-07-23.csv', 'ETHUSDT-trades-2024-07-24.csv', 'ETHUSDT-trades-2024-07-25.csv', 'ETHUSDT-trades-2024-07-26.csv', 'ETHUSDT-trades-2024-07-27.csv', 'ETHUSDT-trades-2024-07-28.csv', 'ETHUSDT-trades-2024-07-29.csv', 'ETHUSDT-trades-2024-07-30.csv', 'ETHUSDT-trades-2024-07-31.csv', 'ETHUSDT-trades-2024-08-01.csv', 'ETHUSDT-trades-2024-08-02.csv', 'ETHUSDT-trades-2024-08-03.csv', 'ETHUSDT-trades-2024-08-04.csv', 'ETHUSDT-trades-2024-08-05.csv', 'ETHUSDT-trades-2024-08-06.csv', 'ETHUSDT-trades-2024-08-07.csv', 'ETHUSDT-trades-2024-08-08.csv', 'ETHUSDT-trades-2024-08-09.csv', 'ETHUSDT-trades-2024-08-10.csv', 'ETHUSDT-trades-2024-08-11.csv', 'ETHUSDT-trades-2024-08-12.csv', 'ETHUSDT-trades-2024-08-13.csv', 'ETHUSDT-trades-2024-08-14.csv', 'ETHUSDT-trades-2024-08-15.csv', 'ETHUSDT-trades-2024-08-16.csv', 'ETHUSDT-trades-2024-08-17.csv', 'ETHUSDT-trades-2024-08-18.csv', 'ETHUSDT-trades-2024-08-19.csv', 'ETHUSDT-trades-2024-08-20.csv', 'ETHUSDT-trades-2024-08-21.csv', 'ETHUSDT-trades-2024-08-22.csv', 'ETHUSDT-trades-2024-08-23.csv', 'ETHUSDT-trades-2024-08-24.csv', 'ETHUSDT-trades-2024-08-25.csv', 'ETHUSDT-trades-2024-08-26.csv', 'ETHUSDT-trades-2024-08-27.csv', 'ETHUSDT-trades-2024-08-28.csv', 'ETHUSDT-trades-2024-08-29.csv', 'ETHUSDT-trades-2024-08-30.csv', 'ETHUSDT-trades-2024-08-31.csv', 'ETHUSDT-trades-2024-09-01.csv', 'ETHUSDT-trades-2024-09-02.csv', 'ETHUSDT-trades-2024-09-03.csv', 'ETHUSDT-trades-2024-09-04.csv', 'ETHUSDT-trades-2024-09-05.csv', 'ETHUSDT-trades-2024-09-06.csv', 'ETHUSDT-trades-2024-09-07.csv', 'ETHUSDT-trades-2024-09-08.csv', 'ETHUSDT-trades-2024-09-09.csv', 'ETHUSDT-trades-2024-09-10.csv', 'ETHUSDT-trades-2024-09-11.csv', 'ETHUSDT-trades-2024-09-12.csv', 'ETHUSDT-trades-2024-09-13.csv', 'ETHUSDT-trades-2024-09-14.csv', 'ETHUSDT-trades-2024-09-15.csv', 'ETHUSDT-trades-2024-09-16.csv', 'ETHUSDT-trades-2024-09-17.csv', 'ETHUSDT-trades-2024-09-18.csv', 'ETHUSDT-trades-2024-09-19.csv', 'ETHUSDT-trades-2024-09-20.csv', 'ETHUSDT-trades-2024-09-21.csv', 'ETHUSDT-trades-2024-09-22.csv', 'ETHUSDT-trades-2024-09-23.csv', 'ETHUSDT-trades-2024-09-24.csv', 'ETHUSDT-trades-2024-09-25.csv', 'ETHUSDT-trades-2024-09-26.csv', 'ETHUSDT-trades-2024-09-27.csv', 'ETHUSDT-trades-2024-09-28.csv', 'ETHUSDT-trades-2024-09-29.csv', 'ETHUSDT-trades-2024-09-30.csv', 'ETHUSDT-trades-2024-10-01.csv', 'ETHUSDT-trades-2024-10-02.csv', 'ETHUSDT-trades-2024-10-03.csv', 'ETHUSDT-trades-2024-10-04.csv', 'ETHUSDT-trades-2024-10-05.csv', 'ETHUSDT-trades-2024-10-06.csv', 'ETHUSDT-trades-2024-10-07.csv', 'ETHUSDT-trades-2024-10-08.csv', 'ETHUSDT-trades-2024-10-09.csv', 'ETHUSDT-trades-2024-10-10.csv', 'ETHUSDT-trades-2024-10-11.csv', 'ETHUSDT-trades-2024-10-12.csv', 'ETHUSDT-trades-2024-10-13.csv', 'ETHUSDT-trades-2024-10-14.csv', 'ETHUSDT-trades-2024-10-15.csv', 'ETHUSDT-trades-2024-10-16.csv', 'ETHUSDT-trades-2024-10-17.csv', 'ETHUSDT-trades-2024-10-18.csv', 'ETHUSDT-trades-2024-10-19.csv', 'ETHUSDT-trades-2024-10-20.csv', 'ETHUSDT-trades-2024-10-21.csv', 'ETHUSDT-trades-2024-10-22.csv', 'ETHUSDT-trades-2024-10-23.csv', 'ETHUSDT-trades-2024-10-24.csv', 'ETHUSDT-trades-2024-10-25.csv', 'ETHUSDT-trades-2024-10-26.csv', 'ETHUSDT-trades-2024-10-27.csv', 'ETHUSDT-trades-2024-10-28.csv', 'ETHUSDT-trades-2024-10-29.csv', 'ETHUSDT-trades-2024-10-30.csv', 'ETHUSDT-trades-2024-10-31.csv', 'ETHUSDT-trades-2024-11-01.csv', 'ETHUSDT-trades-2024-11-02.csv', 'ETHUSDT-trades-2024-11-03.csv', 'ETHUSDT-trades-2024-11-04.csv', 'ETHUSDT-trades-2024-11-05.csv', 'ETHUSDT-trades-2024-11-06.csv', 'ETHUSDT-trades-2024-11-07.csv', 'ETHUSDT-trades-2024-11-08.csv', 'ETHUSDT-trades-2024-11-09.csv', 'ETHUSDT-trades-2024-11-10.csv', 'ETHUSDT-trades-2024-11-11.csv', 'ETHUSDT-trades-2024-11-12.csv', 'ETHUSDT-trades-2024-11-13.csv', 'ETHUSDT-trades-2024-11-14.csv', 'ETHUSDT-trades-2024-11-15.csv', 'ETHUSDT-trades-2024-11-16.csv', 'ETHUSDT-trades-2024-11-17.csv', 'ETHUSDT-trades-2024-11-18.csv', 'ETHUSDT-trades-2024-11-19.csv', 'ETHUSDT-trades-2024-11-20.csv', 'ETHUSDT-trades-2024-11-21.csv', 'ETHUSDT-trades-2024-11-22.csv', 'ETHUSDT-trades-2024-11-23.csv', 'ETHUSDT-trades-2024-11-24.csv', 'ETHUSDT-trades-2024-11-25.csv', 'ETHUSDT-trades-2024-11-26.csv', 'ETHUSDT-trades-2024-11-27.csv', 'ETHUSDT-trades-2024-11-28.csv', 'ETHUSDT-trades-2024-11-29.csv', 'ETHUSDT-trades-2024-11-30.csv', 'ETHUSDT-trades-2024-12-01.csv', 'ETHUSDT-trades-2024-12-02.csv', 'ETHUSDT-trades-2024-12-03.csv', 'ETHUSDT-trades-2024-12-04.csv', 'ETHUSDT-trades-2024-12-05.csv', 'ETHUSDT-trades-2024-12-06.csv', 'ETHUSDT-trades-2024-12-07.csv', 'ETHUSDT-trades-2024-12-08.csv', 'ETHUSDT-trades-2024-12-09.csv', 'ETHUSDT-trades-2024-12-10.csv', 'ETHUSDT-trades-2024-12-11.csv', 'ETHUSDT-trades-2024-12-12.csv', 'ETHUSDT-trades-2024-12-13.csv', 'ETHUSDT-trades-2024-12-14.csv', 'ETHUSDT-trades-2024-12-15.csv', 'ETHUSDT-trades-2024-12-16.csv', 'ETHUSDT-trades-2024-12-17.csv', 'ETHUSDT-trades-2024-12-18.csv', 'ETHUSDT-trades-2024-12-19.csv', 'ETHUSDT-trades-2024-12-20.csv', 'ETHUSDT-trades-2024-12-21.csv', 'ETHUSDT-trades-2024-12-22.csv', 'ETHUSDT-trades-2024-12-23.csv', 'ETHUSDT-trades-2024-12-24.csv', 'ETHUSDT-trades-2024-12-25.csv', 'ETHUSDT-trades-2024-12-26.csv', 'ETHUSDT-trades-2024-12-27.csv', 'ETHUSDT-trades-2024-12-28.csv', 'ETHUSDT-trades-2024-12-29.csv', 'ETHUSDT-trades-2024-12-30.csv', 'ETHUSDT-trades-2024-12-31.csv']
        aggregate_and_cleanup(csv_file_list=csvs_list, aggregate_timeframe=aggregate_timeframe, agg_csv_path=agg_csv_path, stored_where=folder_path)
    #=======================================






#=======================================
#EXTRA NOTE: WHEN UPDATING THE CURRENT DATA (AS OF NOW ITS IN CSV FORMATION NOT DB), PLS CHECK TO NOT LEAVE DUPLICATE DATA
#IF THE ACCURACY ISN'T PERFECT ON HOUR LEVEL, JUST REMOVE THE LAST COMPLETELY FROM THE SAVED DATA AND ADD IT AGAIN THROUGH THE START DATE
#THANK YOU
#=======================================