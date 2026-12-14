from itertools import combinations
import pandas as pd
from matplotlib import pyplot as plt
import seaborn as sns
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.NN.OurGOOD_CUSTOM_STUFF.GREM_BREAD_AND_CAKE_FACTORIES import FEATURES as ff


# Function to check if a combination has all pairwise correlations below the threshold

def is_valid_combination(combination, corr_matrix, threshold=0.2):
    for i in range(len(combination)):
        for j in range(i + 1, len(combination)):
            if abs(corr_matrix.loc[combination[i], combination[j]]) > threshold:
                return False
    return True

def main(df: pd.DataFrame, n: int, mode: str, columns: list = None, do_plot: bool = False):
    if df.empty:
        print("Dataframe is empty. Exiting...")
        return None

    try:
        df = uiui.reverse_timestamp_conversion(df)
    except:
        pass

    # Feature Columns
    if columns is None:
        columns = ff.get_available_features()
    stats_df = pd.DataFrame(columns=columns)

    # Generate Ranges
    ranges = uiui.split_ranges(df['timestamp'].iloc[0], df['timestamp'].iloc[-1], n, mode)

    # Process Data
    for range_start, range_end in ranges:
        split_df = df[(df['timestamp'] >= range_start) & (df['timestamp'] <= range_end)]
        features = ff.compute_features(split_df, normalize=True)
        index = len(stats_df)
        stats_df.loc[index] = features

    # Compute Correlation Matrix
    corr = stats_df.corr()

    # Generate all possible combinations of features
    all_combinations = []
    total_combinations = sum(1 for size in range(1, len(columns) + 1) for _ in combinations(columns, size))
    with tqdm(total=total_combinations, desc="Processing combinations") as pbar:
        for size in range(1, len(columns) + 1):
            for combo in combinations(columns, size):
                if is_valid_combination(combo, corr):
                    all_combinations.append(combo)
                pbar.update(1)

    print("\n**Number of Valid Combinations:**", len(all_combinations))

    # Plot Correlation Matrix
    if do_plot:
        plt.figure(figsize=(10, 8))
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f")
        plt.title("Feature Correlation Matrix")
        plt.show()

    return all_combinations

#TODO: SOS--> UNCOMMENT FOLLOWING BLOK OF CODE TO RUN WITHOUT EXTERNAL CALL (TEST), DON'T FORGET TO COMMENT IT BACK IN THE END

if __name__ == '__main__':
    # Parameters
    start_date = '2024-01-01T00:00:00Z'
    end_date = '2024-10-31T00:00:00Z'
    n = 1
    mode = 'day'
    coin = 'ADA/USDT'
    egirl_plays_valorant_df = mdfc.get_ohlcv_data(coin, start_date, end_date)
    egirl_plays_valorant_df = uiui.reverse_timestamp_conversion(egirl_plays_valorant_df)
    print(egirl_plays_valorant_df.head(5))
    print(main(df=egirl_plays_valorant_df, n=n, mode=mode, columns=None, do_plot=True))

