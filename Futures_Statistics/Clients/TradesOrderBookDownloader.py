import os
import glob
import subprocess
import pandas as pd
from datetime import datetime
from tqdm import tqdm
import shutil
import zipfile

def fetch_and_aggregate_trades(
    symbol,
    start_date,
    end_date,
    aggregate_timeframe='1h',
    download_dir='data'
):
    """
    Fetch futures trades CSVs for a symbol and date range using binance-historical-data CLI,
    combine CSVs, and aggregate trades.

    Parameters:
    - symbol: str, e.g. 'BTC/USDT'
    - start_date, end_date: str, 'YYYY-MM-DD' format
    - aggregate_timeframe: str, e.g. '1h', '15min'
    - download_dir: str, directory to save downloaded CSVs

    Returns:
    - aggregated DataFrame with trade features
    """

    # Prepare symbol for CLI (lowercase, no slash)
    symbol_cli = symbol.replace('/', '').lower()

    # Create download directory if it doesn't exist
    os.makedirs(download_dir, exist_ok=True)

    # Binance-historical-data CLI expects date ranges as YYYY-MM (month precision)
    start_ym = datetime.strptime(start_date, '%Y-%m-%d').strftime('%Y-%m')
    end_ym = datetime.strptime(end_date, '%Y-%m-%d').strftime('%Y-%m')

    # Full path to npx.cmd (adjust if needed)
    npx_path = r"C:\Program Files\nodejs\npx.cmd"

    cmd = [
        npx_path,
        'binance-fetch',
        '-d', start_ym, end_ym,
        '-p', 'usd-m',
        '-t', 'trades',
        '-s', symbol_cli,
        '-o', download_dir
    ]

    print(f"Running command: {' '.join(cmd)}")
    subprocess.run(
        cmd,
        cwd=r"C:\Users\james\PycharmProjects\hedging\Futures_Statistics\Clients\binance-historical-data",
        check=True
    )

    # Check if CSV files exist in download_dir
    csv_pattern = os.path.join(download_dir, f'{symbol_cli}_trades_*.csv')
    csv_files = sorted(glob.glob(csv_pattern))

    # If no CSVs found, look for zipped files in Downloads and move + extract them
    if not csv_files:
        print(f"No CSV files found in {download_dir}. Searching Downloads for zip files...")

        downloads_dir = os.path.join(os.path.expanduser('~'), 'Downloads')
        zip_pattern = os.path.join(downloads_dir, f"{symbol_cli}-trades-*.zip")
        zip_files = sorted(glob.glob(zip_pattern))

        if not zip_files:
            raise FileNotFoundError(f"No zipped trade files found in Downloads matching {symbol_cli}")

        print(f"Found {len(zip_files)} zip files in Downloads. Moving and extracting...")

        for zip_file in tqdm(zip_files, desc="Moving and extracting zip files"):
            # Move zip file to download_dir
            dest_zip_path = os.path.join(download_dir, os.path.basename(zip_file))
            shutil.move(zip_file, dest_zip_path)

            # Extract zip contents into download_dir
            with zipfile.ZipFile(dest_zip_path, 'r') as zip_ref:
                zip_ref.extractall(download_dir)

            # Optionally, remove the zip file after extraction
            os.remove(dest_zip_path)

        # After extraction, update csv_files list
        csv_files = sorted(glob.glob(csv_pattern))

        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in {download_dir} after extracting zip files")

    # Read and concatenate CSVs with tqdm progress bar
    df_list = []
    print(f"Reading {len(csv_files)} CSV files:")
    for file in tqdm(csv_files, desc="Loading CSVs", unit="file"):
        df = pd.read_csv(file)
        df_list.append(df)

    combined_df = pd.concat(df_list, ignore_index=True)

    # Save combined CSV with symbol and date range in filename
    combined_csv_path = os.path.join(
        download_dir,
        f"{symbol_cli}_trades_{start_ym}_to_{end_ym}_combined.csv"
    )
    combined_df.to_csv(combined_csv_path, index=False)
    print(f"Combined CSV saved to: {combined_csv_path}")

    # TODO: Call your aggregation function here if needed, e.g.:
    # aggregated = aggregate_trades_with_long_short(combined_df, aggregate_timeframe=aggregate_timeframe)
    # return aggregated

    return combined_df  # or return aggregated if aggregation is done here


# Example usage:
df = fetch_and_aggregate_trades(
    symbol='SOL/USDT',
    start_date='2023-01-01',
    end_date='2025-06-10',
    aggregate_timeframe='1h',
    download_dir='data'
)
