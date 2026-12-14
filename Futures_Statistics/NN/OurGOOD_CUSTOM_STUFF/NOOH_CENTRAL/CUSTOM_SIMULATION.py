import pandas as pd
from tqdm import tqdm
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest

ANH = ANH_backTest(fees=0)

def compute_features(df):
    """Compute aggregated features for a given DataFrame."""
    features = {
        "volatility_mean": df["high"].sub(df["low"]).mean(),
        "volatility_std": df["high"].sub(df["low"]).std(),
        "price_change_mean": df["close"].pct_change().mean(),
        "price_change_std": df["close"].pct_change().std(),
        "volume_change_mean": df["volume"].pct_change().mean(),
        "volume_change_std": df["volume"].pct_change().std(),
        "rolling_mean_mean": df["close"].rolling(window=14).mean().mean(),
        "rolling_std_mean": df["close"].rolling(window=14).std().mean(),
    }
    return features

def simulate_sequential_model(start_date, end_date, initial_params):
    # Fetch data from the database
    df = mdfc.get_ohlcv_data('APT/USDT', start_date, end_date)
    df = pd.DataFrame(df, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

    # Initialize variables
    current_index = 300
    large_df = pd.DataFrame(columns=[
        "volatility_mean", "volatility_std", "price_change_mean", "price_change_std",
        "volume_change_mean", "volume_change_std", "rolling_mean_mean", "rolling_std_mean",
        'how_many_targets', 'takeouts', 'leverage', 'look_back', 'central_area', 'net'
    ])
    params = initial_params

    # Initialize tqdm progress bar
    pbar = tqdm(total=len(df), desc="Processing candles")

    while current_index < len(df):
        # Call the function with the current index
        net, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(df=df, current_i=current_index, **params)

        # Print session start and end indices along with net profit
        print(f"Session {current_index} -> {end_index}, Net: {net}")

        # Check if the simulation should end
        if net is None and end_index == len(df) - 1:
            break

        # Compute features for the DataFrame slice
        features = compute_features(df.iloc[current_index:end_index])

        # Store the features and parameters in the large DataFrame
        features.update(params)
        features['net'] = net
        large_df.loc[len(large_df)] = features

        # Update the current index
        current_index = end_index

        # Update tqdm progress bar
        pbar.update(end_index - current_index)

        # Compute current features using the last 30 candles before reopening
        if current_index >= 30:
            current_features = compute_features(df.iloc[current_index-30:current_index])
        else:
            current_features = compute_features(df.iloc[:current_index])

        # Find the most matching rows in the large DataFrame
        matching_rows = large_df[(large_df[list(current_features.keys())] == pd.Series(current_features)).all(axis=1)]

        # Select the row with the highest net profit
        if not matching_rows.empty:
            best_row = matching_rows.loc[matching_rows['net'].idxmax()]
            params = best_row.to_dict()

    # Close the tqdm progress bar
    pbar.close()

    return large_df

# Example usage
start_date = '2024-06-01 00:00:00'
end_date = '2025-01-01 00:00:00'
initial_params = {
    'how_many_targets': 3,
    'takeouts': [50, 30, 20],
    'look_back': 180,
    'central_area': 30
}
result_df = simulate_sequential_model(start_date, end_date, initial_params)
print(result_df)