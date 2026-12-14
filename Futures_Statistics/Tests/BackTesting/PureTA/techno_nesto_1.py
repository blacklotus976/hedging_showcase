import pandas as pd
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

def hourly_long_strategy(df, threshold=1.0):
    """
    Function to detect negative hourly closes exceeding a threshold
    and execute long trades for the next hour.

    Parameters:
        df (pd.DataFrame): OHLCV data with 'timestamp' and 'close' columns.
        threshold (float): Negative close threshold for entering a long trade.

    Returns:
        pd.DataFrame: Recorded trades with entry/exit prices and PnL.
    """
    # Ensure DataFrame is sorted by timestamp
    df = df.sort_values('timestamp').reset_index(drop=True)

    trades = []
    for i in range(1, len(df) - 1):
        # Calculate percentage change from previous hour
        percent_change = (df.loc[i, 'close'] - df.loc[i - 1, 'close']) / df.loc[i - 1, 'close'] * 100

        if percent_change < -threshold:  # If close is negative by more than the threshold
            # Open long trade for the next hour
            entry_price = df.loc[i + 1, 'close']
            exit_price = df.loc[i + 2, 'close']  # Assume we hold for one hour

            pnl = (exit_price - entry_price) / entry_price * 100  # Calculate profit or loss percentage

            trades.append({
                'entry_time': df.loc[i + 1, 'timestamp'],
                'exit_time': df.loc[i + 2, 'timestamp'],
                'entry_price': entry_price,
                'exit_price': exit_price,
                'pnl': pnl
            })

    # Return trades as a DataFrame
    return pd.DataFrame(trades)





df = mdfc.get_ohlcv_data('APT/USDT', '2025-01-01 00:00:00', '2025-02-27 00:00:00')
df = uiui.reverse_timestamp_conversion(df)
# df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
df = df[df['timestamp'].apply(lambda x: (x.split(' ')[1]) == '00:00:00')]
# Backtest the strategy
results= hourly_long_strategy(df, threshold=2)

print(results)
print(f'Total Net Profit: {results["pnl"].sum()}%')
print(f'Average Trade PnL: {results["pnl"].mean()}%')
print(f'Win Rate: {len(results[results["pnl"] > 0]) / len(results) * 100 if len(results) > 0 else 0}%')