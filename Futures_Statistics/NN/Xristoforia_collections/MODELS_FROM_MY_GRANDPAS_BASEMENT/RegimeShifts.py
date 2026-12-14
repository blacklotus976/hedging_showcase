import ruptures as rpt
import pandas as pd
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
def detect_regime_shifts(df, features=None, timestamp_col='timestamp', model="linear", pen=200):
    """
    Detect regime shifts in multivariate time series data using ruptures.

    Note:
        "rbf" (default) is sensitive to distribution changes.

        "l2" focuses on mean shifts.

        "linear" detects linear trend changes.

    Args:
        df (pd.DataFrame): DataFrame containing OHLCV, features, and timestamp column.
        features (list or None): List of column names to use for detection. If None, use all except timestamp.
        timestamp_col (str): Name of the timestamp column.
        model (str): Model used by ruptures (e.g., "rbf", "l2", "linear").
        pen (float): Penalty controlling number of change points (higher = fewer).

    Returns:
        change_points (list): List of indices where regime shifts detected.
        change_dates (list): List of timestamps corresponding to change points.
    """
    # Select features for change point detection
    if features is None:
        features = [col for col in df.columns if col != timestamp_col]

    data = df[features].values

    # Fit ruptures PELT algorithm
    algo = rpt.Pelt(model=model).fit(data)
    change_points = algo.predict(pen=pen)

    # Map change point indices to timestamps (exclude last point if it equals length)
    change_points = [cp for cp in change_points if cp < len(df)]
    change_dates = df.iloc[change_points][timestamp_col].tolist()

    print(f"Detected {len(change_points)} regime shifts at:")
    for cp, dt in zip(change_points, change_dates):
        print(f"  Index: {cp}, Date: {dt}")

    return change_points, change_dates

#EXAMPLE --- KEEP ALWAYS IN COMMENTS AFTER TESTING --- IMPORTATION FROM OTHER MODULES WILL LEAD TO CYCLICAL IMPORTATIONS AND MISUSES
# from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# start_date = '2025-01-01 00:00:00'
# end_date = '2025-01-07 00:00:00'
# ohlcv_data = mdfc.get_ohlcv_data(coin='BTC/USDT', start_date=start_date, end_date=end_date)
# ohlcv_data = ohlcv_data[ohlcv_data['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
df = pd.read_csv(f'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/collected_theoretical_and_practical_distances_for_hedge_test.csv')
# Or detect using all features except timestamp
unique_timeframes = df['timeframe_ahead'].unique()
unique_coins = df['coin'].unique()
for coin in unique_coins:
    for timeframe in unique_timeframes:
        print(f'For combo : {coin} and {timeframe}')
        data_df = df[(df['timeframe_ahead']==timeframe) & (df['coin']==coin)].drop(columns=['coin', 'timeframe_ahead'])
        change_points, change_dates = detect_regime_shifts(df, timestamp_col='range', pen=15)




