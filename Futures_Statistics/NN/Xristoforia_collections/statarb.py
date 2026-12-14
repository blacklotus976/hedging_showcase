import itertools
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
import numpy as np
import tqdm
from itertools import combinations



def calculate_correlation(df1, df2, start, end):
    return df1['close'].iloc[start:end].corr(df2['close'].iloc[start:end])

def find_correlation_rebalance_point(df1, df2, current_idx, window):
    """
    Use relative % returns to define the midpoint.
    Each coin is expected to revert toward the average % return.
    """
    start_idx = current_idx - window
    if start_idx < 0:
        raise ValueError("Not enough data for correlation window.")

    start_price1 = df1['close'].iloc[start_idx]
    start_price2 = df2['close'].iloc[start_idx]
    current_price1 = df1['close'].iloc[current_idx]
    current_price2 = df2['close'].iloc[current_idx]

    # Relative percentage returns
    pct1 = (current_price1 / start_price1) - 1
    pct2 = (current_price2 / start_price2) - 1

    # Midpoint of % return
    avg_pct = (pct1 + pct2) / 2

    # Calculate price targets based on mean % return
    target_price1 = start_price1 * (1 + avg_pct)
    target_price2 = start_price2 * (1 + avg_pct)

    return target_price1, target_price2


def run_pair_backtest(df1, df2, lookback=120, short_term_correl_value=0.2, min_corr=0.8, disruption_pct=0.25, target_factor=2, stoploss=30):
    """
    Backtest one pair of coins for correlation disruption.
    Returns list of trade signals.
    """
    trades = []
    in_position=False
    pbar = tqdm.tqdm(total=len(df1), desc="Backtesting", unit="steps")

    for i in range(lookback, len(df1)):
        pbar.update(1)
        if in_position:
            if not active1 and not active2:
                in_position = False
                trades.append({'total_pnl': pnl1 + pnl2, 'first_coins_pnl': pnl1, 'second_coins_pnl': pnl2})
                continue
            current_price1= df1['close'].iloc[i]
            current_price2= df2['close'].iloc[i]

            if active1:
                if dir1 == 'LONG':
                    if current_price1 <= entry_price1 * (1 -stoploss / 100):
                        if any(targets_hit1):
                            active1 = False
                        else:
                            pnl1 += (current_price1 - entry_price1) / entry_price1 * 100
                            active1 = False
                    for j, target in enumerate(targets1):
                        if current_price1 >= target and not targets_hit1:
                            pnl1 += (target - entry_price1) / entry_price1 * 100 * 1 / target_factor
                            targets_hit1[j] = True
                            if target == targets1[-1]:
                                #hit all targets close this
                                active1 = False
                if dir1 == 'SHORT':
                    if current_price1 >= entry_price1 * (1 + stoploss / 100):
                        if any(targets_hit2):
                            active1 = False
                        else:
                            pnl1 += (entry_price1 - current_price1) / entry_price1 * 100
                            active1 = False
                    for j, target in enumerate(targets1):
                        if current_price1 <= target and not targets_hit1:
                            pnl1 += (entry_price1 - target) / entry_price1 * 100 * 1 / target_factor
                            targets_hit1[j] = True
                            if target == targets1[-1]:
                                #hit all targets close this
                                active1 = False


            if active2:
                if dir2 == 'LONG':
                    if current_price2 <= entry_price2 * (1 -stoploss / 100):
                        if any(targets_hit2):
                            active2 = False
                        else:
                            pnl2 += (current_price2 - entry_price2) / entry_price2 * 100
                            active2 = False
                    for target in targets2:
                        if current_price2 >= target and not targets_hit2:
                            pnl2 += (target - entry_price2) / entry_price2 * 100 * 1 / target_factor
                            if target == targets2[-1]:
                                #hit all targets close this
                                active2 = False
                if dir2 == 'SHORT':
                    if current_price2 >= entry_price2 * (1 + stoploss / 100):
                        if any(targets_hit2):
                            active2 = False
                        else:
                            pnl2 += (entry_price2 - current_price2) / entry_price2 * 100
                            active2 = False
                    for target in targets2:
                        if current_price2 <= target and not targets_hit2:
                            pnl2 += (entry_price2 - target) / entry_price2 * 100 * 1 / target_factor
                            if target == targets2[-1]:
                                #hit all targets close this
                                active2 = False

            continue

        else:

            # Calculate correlation over the lookback window
            corr = calculate_correlation(df1, df2, i - lookback, i)

            # Has it been historically correlated?
            if corr is None or np.isnan(corr) or corr < min_corr:
                continue

            # Check current short-term correlation (last N minutes)
            short_corr_window = int(lookback * short_term_correl_value)
            recent_corr = calculate_correlation(df1, df2, i - short_corr_window, i)

            if recent_corr is None or np.isnan(recent_corr):
                continue

            # Has correlation disrupted enough?
            if corr - recent_corr >= disruption_pct:

                entry_price1 = df1['close'].iloc[i]
                entry_price2 = df2['close'].iloc[i]
                # Get target prices (where we expect the prices to revert to)
                target1, target2 = find_correlation_rebalance_point(df1, df2, i, short_corr_window)
                dir1 = 'LONG' if target1 > entry_price1 else 'SHORT'
                dir2 = 'LONG' if target2 > entry_price2 else 'SHORT'
                total_target_step_1 = (target1 - entry_price1)/ target_factor
                targets1 = [entry_price1 + total_target_step_1 * i for i in range(1, target_factor + 1)] if dir1 == 'LONG' else [entry_price1 - total_target_step_1 * i for i in range(1, target_factor + 1)]

                targets_hit1 = [False] * len(targets1)

                total_target_step_2 = (target2 - entry_price2)/ target_factor
                targets2 = [entry_price2 + total_target_step_2 * i for i in
                            range(1, target_factor + 1)] if dir2 == 'LONG' else [entry_price2 - total_target_step_2 * i
                                                                                 for i in range(1, target_factor + 1)]

                targets_hit2 = [False] * len(targets2)

                pnl1 = 0
                pnl2 = 0
                active1=True
                active2 = True
                continue

    pbar.close()
    return trades


# Your coin list
coin_pairs = [['BTC/USDT', 'ETH/USDT'], ['SOL/USDT', 'ADA/USDT'], ['XRP/USDT', 'XLM/USDT'], ['DOGE/USDT', 'SHIB/USDT'], ['LTC/USDT', 'BCH/USDT'], ['UNI/USDT', 'AAVE/USDT'], ['SAND/USDT', 'MANA/USDT'], ['DOT/USDT', 'ATOM/USDT']]
all_coins = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'ADA/USDT', 'XRP/USDT', 'XLM/USDT', 'DOGE/USDT', 'SHIB/USDT', 'LTC/USDT', 'BCH/USDT', 'UNI/USDT', 'AAVE/USDT', 'SAND/USDT', 'MANA/USDT', 'DOT/USDT', 'ATOM/USDT']

# Example params to test
stoploss_values = [10, 20, 30]
min_corr_values = [0.6, 0.7, 0.8, 0.85, 0.9]
disruption_values = [0.1, 0.2, 0.25, 0.3]

# Placeholder for results
all_results = []
best_found = 0
cdata = {}
# Load your data
for coin in all_coins:
    df = mdfc.get_ohlcv_data(coin, '2024-06-01 00:00:00', '2025-01-01 00:00:00')
    cdata[coin] = df
# Loop through each pair
for coin1, coin2 in coin_pairs:
    df1 = cdata[coin1]
    df2 = cdata[coin2]

    print(f"Testing pair: {coin1} vs {coin2}")

    for stoploss in stoploss_values:
        for min_corr in min_corr_values:
            for disruption in disruption_values:
                trades = run_pair_backtest(
                    df1, df2,
                    lookback=120,
                    short_term_correl_value=0.2,
                    min_corr=min_corr,
                    disruption_pct=disruption,
                    target_factor=3,
                    stoploss=stoploss
                )

                total_pnl = sum([t['total_pnl'] for t in trades])
                n_trades = len(trades)

                result = {
                    'pair': f"{coin1}-{coin2}",
                    'stoploss': stoploss,
                    'min_corr': min_corr,
                    'disruption_pct': disruption,
                    'num_trades': n_trades,
                    'total_pnl': total_pnl,
                    'avg_pnl_per_trade': total_pnl / n_trades if n_trades > 0 else 0,
                    'win_rate': sum([1 for t in trades if t['total_pnl'] > 0]) / n_trades if n_trades > 0 else 0,
                }
                if total_pnl> best_found:
                    best_found = total_pnl
                    print(f"Best found so far: {result}, with row: {result}")
                all_results.append(result)

                print(
                    f" → {n_trades} trades | Total PnL: {total_pnl:.2f}% | avg_profit: { total_pnl / n_trades if n_trades > 0 else 0} | win rate: {sum([1 for t in trades if t['total_pnl'] > 0]) / n_trades if n_trades > 0 else 0} |Stoploss: {stoploss} | Corr: {min_corr} | Disrupt: {disruption}")

#print top combinatio ov variables 9based on max net for each pair of coins)
df_results = pd.DataFrame(all_results)
df_results.sort_values(by='total_pnl', ascending=False, inplace=True)
df_results.to_csv('pair_backtest_results.csv', index=False)
# Print the best results
print("Best results:")
print(df_results.head(10))
