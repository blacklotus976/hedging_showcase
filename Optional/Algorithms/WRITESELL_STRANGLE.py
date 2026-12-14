import pandas as pd
from tqdm import tqdm

from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui


def write_sell_strangle(ohlcv_for_one_coin: pd.DataFrame, notional=0.01, premium_pct=0.01,
                        expiry_days=14, targets=[-0.20, 0.20]):
    df = ohlcv_for_one_coin.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp').reset_index(drop=True)

    results = []
    total_pnl = 0
    wins = 0
    total_trades = 0

    i = 0
    while i < len(df):
        entry_price = df.loc[i, 'close']
        entry_date = df.loc[i, 'timestamp']

        # STRIKES ✓ CORRECT
        put_strike = entry_price * (1 + targets[0])
        call_strike = entry_price * (1 + targets[1])

        # PREMIUMS ✓ CORRECT (spot-based)
        spot_value = entry_price * notional
        total_credit = spot_value * premium_pct * 2  # Both legs

        # ✅ FIX: EXACT 14-DAY CYCLE
        target_expiry = entry_date + pd.Timedelta(days=expiry_days)
        expiry_candidates = df[df['timestamp'] >= target_expiry]

        if expiry_candidates.empty:
            break

        expiry_idx = expiry_candidates.index[0]  # First after 14 days
        expiry_price = df.loc[expiry_idx, 'close']
        expiry_date = df.loc[expiry_idx, 'timestamp']

        # INTRINSIC ✓ CORRECT
        put_intrinsic = max(0, put_strike - expiry_price) * notional
        call_intrinsic = max(0, expiry_price - call_strike) * notional
        total_intrinsic = put_intrinsic + call_intrinsic

        trade_pnl = total_credit - total_intrinsic
        total_pnl += trade_pnl
        total_trades += 1
        wins += (trade_pnl > 0)

        status = "WIN" if trade_pnl > 0 else "LOSS"
        # print(f"Entry ${entry_price:.0f} | Credit ${total_credit:.2f} | "
        #       f"Expiry ${expiry_price:.0f} | PnL ${trade_pnl:.2f} ({status})")

        results.append({
            'entry_date': entry_date, 'entry_price': entry_price,
            'put_strike': put_strike, 'call_strike': call_strike,
            'total_credit': total_credit, 'expiry_date': expiry_date,
            'expiry_price': expiry_price, 'pnl': trade_pnl, 'status': status
        })

        # ✅ FIX: JUMP FULL 14-DAY CYCLE
        i = expiry_idx + 1  # Next day after expiry = new entry

    # FULL SUMMARY
    results_df = pd.DataFrame(results)
    win_rate = wins / total_trades if total_trades > 0 else 0
    avg_profit = total_pnl / total_trades if total_trades > 0 else 0
    # print("\n" + "=" * 60)
    print(f"Total Trades: {total_trades} | Win Rate: {win_rate:.1%}")
    print(f"Avg PnL: ${avg_profit:.2f} | Total PnL: ${total_pnl:.2f}")
    print(f"Max Loss: ${results_df['pnl'].min():.2f}")
    print(f'\n')
    # results_df.to_csv('strangle_corrected.csv', index=False)
    return results_df

# RUN:
# all_coins = ['BTC/USDT', ]#'ETH/USDT', 'SOL/USDT']#, 'XRP/USDT', 'DOGE/USDT']
# all_combs =[[1, [-0.005, 0.005]]] # [[7,[-0.1, 0.1]], [7, [-0.05, 0.05]], [14, [-0.1, 0.1]],  [14, [-0.15, 0.15]], [14, [-0.2, 0.2]], [21, [-0.3, 0.3]], [21, [-0.2, 0.2]], [30, [-0.4, 0.4]]]
# results_df_whole = pd.DataFrame()
# is_first=True
# pbar = tqdm(total=len(all_coins)*len(all_combs), desc="Overall Backtests")
# for coin in all_coins:
#     df_btc = mdfc.get_ohlcv_data(coin=coin, start_date='2025-01-01 00:00:00', end_date='2025-10-01 00:00:00')
#     for comb in all_combs:
#         print(f'combo: {comb} for coin: {coin}')
#         notional = 1000 / df_btc['close'].iloc[int(len(df_btc)/2)] if coin != 'BTC/USDT' else 0.01
#         results_df = write_sell_strangle(df_btc, expiry_days=comb[0], targets=comb[1], notional=notional)
#         results_df['coin'] = coin
#         results_df['notional_used'] = notional
#         results_df['back_test_id'] = f"COIN_{coin.replace('/','')}_EXPIRYINDAYS{comb[0]}_STRIKES{int(comb[1][0]*100)}%UP&DOWNFROMCURRENTSPOT"
#         if is_first:
#             results_df_whole = results_df
#             is_first=False
#         else:
#             results_df_whole = uiui.append(results_df_whole, results_df)
#         pbar.update(1)

# results_df_whole.to_csv('strangle_daily_btc_1%_strikes.csv', index=False)



def write_sell_strangle_compounding_notional(ohlcv_for_one_coin: pd.DataFrame, initial_notional=0.01, premium_pct=0.015,
                                             expiry_days=14, targets=[-0.20, 0.20]):
    df = ohlcv_for_one_coin.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp').reset_index(drop=True)

    results = []
    total_pnl = 0
    wins = 0
    total_trades = 0
    current_notional = initial_notional  # START 0.01 BTC

    i = 0
    while i < len(df):
        entry_price = df.loc[i, 'close']
        entry_date = df.loc[i, 'timestamp']

        # STRIKES
        put_strike = entry_price * (1 + targets[0])
        call_strike = entry_price * (1 + targets[1])

        # PREMIUMS with CURRENT notional
        spot_value = entry_price * current_notional
        total_credit = spot_value * premium_pct * 2

        # 14-DAY CYCLE
        target_expiry = entry_date + pd.Timedelta(days=expiry_days)
        expiry_candidates = df[df['timestamp'] >= target_expiry]

        if expiry_candidates.empty:
            break

        expiry_idx = expiry_candidates.index[0]
        expiry_price = df.loc[expiry_idx, 'close']
        expiry_date = df.loc[expiry_idx, 'timestamp']

        # INTRINSIC with CURRENT notional
        put_intrinsic = max(0, put_strike - expiry_price) * current_notional
        call_intrinsic = max(0, expiry_price - call_strike) * current_notional
        total_intrinsic = put_intrinsic + call_intrinsic

        trade_pnl = total_credit - total_intrinsic
        total_pnl += trade_pnl
        total_trades += 1
        wins += (trade_pnl > 0)

        status = "WIN" if trade_pnl > 0 else "LOSS"

        # ✅ CORRECT: Use expiry_price for compounding
        if status == "WIN":
            usd_value = spot_value + trade_pnl
            current_notional = usd_value / expiry_price  # Day 14 price!

        results.append({
            'entry_date': entry_date, 'entry_price': entry_price,
            'notional_btc': current_notional,
            'total_credit': total_credit,
            'expiry_price': expiry_price,
            'pnl': trade_pnl, 'status': status
        })

        # ✅ FIXED: DAY-BASED JUMP (not index)
        next_target_date = entry_date + pd.Timedelta(days=14)  # 14-day cycle
        next_candidates = df[df['timestamp'] >= next_target_date]

        if next_candidates.empty:
            break

        i = next_candidates.index[0]  # Next entry after 14 days

    # SUMMARY
    results_df = pd.DataFrame(results)
    win_rate = wins / total_trades if total_trades > 0 else 0
    avg_profit = total_pnl / total_trades if total_trades > 0 else 0

    print("\n" + "=" * 70)
    print("NOTIONAL-COMPOUNDING STRANGLE RESULTS")
    print("=" * 70)
    print(f"Start Notional: {initial_notional:.4f} BTC")
    print(f"End Notional:   {current_notional:.4f} BTC")
    print(f"Notional Growth:{((current_notional / initial_notional) - 1) * 100:.1f}%")
    print(f"Total Trades:   {total_trades} | Win Rate: {win_rate:.1%}")
    print(f"Avg PnL:        ${avg_profit:.2f} | Total PnL: ${total_pnl:.2f}")
    return results_df

# all_coins = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT', 'DOGE/USDT']
# all_combs = [[7,[-0.1, 0.1]], [7, [-0.05, 0.05]], [14, [-0.1, 0.1]], [14, [-0.2, 0.2]], [21, [-0.3, 0.3]], [21, [-0.2, 0.2]], [30, [-0.4, 0.4]]]
# results_df_whole = pd.DataFrame()
# is_first=True
# pbar = tqdm(total=len(all_coins)*len(all_combs), desc="Overall Backtests")
# for coin in all_coins:
#     df_btc = mdfc.get_ohlcv_data(coin=coin, start_date='2024-01-01 00:00:00', end_date='2025-10-01 00:00:00')
#     for comb in all_combs:
#         starting_notional = 1000 / df_btc['close'].iloc[int(len(df_btc)/2)] if coin != 'BTC/USDT' else 0.01
#         results_df = write_sell_strangle_compounding_notional(df_btc, expiry_days=comb[0], targets=comb[1], initial_notional=starting_notional)
#         results_df['coin'] = coin
#         results_df['back_test_id'] = f"COIN_{coin.replace('/','')}_EXPIRYINDAYS{comb[0]}_STRIKES{int(comb[1][0]*100)}%UP&DOWNFROMCURRENTSPOT"
#         if is_first:
#             results_df_whole = results_df
#             is_first=False
#         else:
#             results_df_whole = uiui.append(results_df_whole, results_df)
#         pbar.update(1)
#
# results_df_whole.to_csv('strangle_all_coins_all_combs_no_overlap_compounding_notion_every_trade.csv', index=False)




def write_sell_strangle_overlapping(ohlcv_for_one_coin: pd.DataFrame, notional=0.01, premium_pct=0.012,
                                    expiry_days=14, targets=[-0.20, 0.20], step_days=7):
    df = ohlcv_for_one_coin.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp').reset_index(drop=True)

    positions = []  # Store all opened positions
    total_pnl = 0
    wins = 0
    total_trades = 0

    # PHASE 1: OPEN POSITIONS every 'step_days'
    current_date = df['timestamp'].iloc[0]
    i = 0

    while i < len(df):
        entry_price = df.loc[i, 'close']
        entry_date = df.loc[i, 'timestamp']

        # STRIKES ✓ CORRECT
        put_strike = entry_price * (1 + targets[0])
        call_strike = entry_price * (1 + targets[1])

        # PREMIUMS ✓ CORRECT (spot-based)
        spot_value = entry_price * notional
        total_credit = spot_value * premium_pct * 2  # Both legs

        positions.append({
            'entry_idx': i,
            'entry_date': entry_date,
            'entry_price': entry_price,
            'put_strike': put_strike,
            'call_strike': call_strike,
            'total_credit': total_credit,
            'expiry_idx': None,
            'expiry_date': None,
            'expiry_price': None,
            'pnl': None,
            'status': None
        })

        # ✅ DAY-BASED STEP: Jump 'step_days' ahead
        next_target_date = entry_date + pd.Timedelta(days=step_days)
        next_candidates = df[df['timestamp'] >= next_target_date]

        if next_candidates.empty:
            break

        i = next_candidates.index[0]  # Next entry after step_days

    # PHASE 2: RESOLVE POSITIONS (expiry_days ahead from each entry)
    for pos in tqdm(positions, desc="Resolving Positions"):
        target_expiry = pos['entry_date'] + pd.Timedelta(days=expiry_days)
        expiry_candidates = df[df['timestamp'] >= target_expiry]

        if expiry_candidates.empty:
            # No expiry data - discard position
            continue

        expiry_idx = expiry_candidates.index[0]
        expiry_price = df.loc[expiry_idx, 'close']
        expiry_date = df.loc[expiry_idx, 'timestamp']

        # INTRINSIC ✓ CORRECT
        put_intrinsic = max(0, pos['put_strike'] - expiry_price) * notional
        call_intrinsic = max(0, expiry_price - pos['call_strike']) * notional
        total_intrinsic = put_intrinsic + call_intrinsic

        trade_pnl = pos['total_credit'] - total_intrinsic
        status = "WIN" if trade_pnl > 0 else "LOSS"
        total_pnl += trade_pnl
        total_trades += 1
        wins += (trade_pnl > 0)

        # Update position
        pos.update({
            'expiry_idx': expiry_idx,
            'expiry_date': expiry_date,
            'expiry_price': expiry_price,
            'pnl': trade_pnl,
            'status': status
        })

    # FILTER RESOLVED POSITIONS ONLY
    results = [pos for pos in positions if pos['pnl'] is not None]
    results_df = pd.DataFrame(results)

    win_rate = wins / total_trades if total_trades > 0 else 0
    avg_profit = total_pnl / total_trades if total_trades > 0 else 0

    print(f"Total Opened Positions: {len(positions)} | Resolved: {len(results)}")
    print(f"Total Trades: {total_trades} | Win Rate: {win_rate:.1%}")
    print(f"Avg PnL: ${avg_profit:.2f} | Total PnL: ${total_pnl:.2f}")
    print(f"Max Loss: ${results_df['pnl'].min():.2f}")

    return results_df


# all_coins = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT', 'DOGE/USDT']
# all_combs = [[7,[-0.1, 0.1]], [7, [-0.05, 0.05]], [14, [-0.1, 0.1]], [14, [-0.2, 0.2]], [21, [-0.3, 0.3]], [21, [-0.2, 0.2]], [30, [-0.4, 0.4]]]
# results_df_whole = pd.DataFrame()
# is_first=True
# pbar = tqdm(total=len(all_coins)*len(all_combs), desc="Overall Backtests")
# for coin in all_coins:
#     df_btc = mdfc.get_ohlcv_data(coin=coin, start_date='2024-01-01 00:00:00', end_date='2025-10-01 00:00:00')
#     for comb in all_combs:
#         notional = 1000 / df_btc['close'].iloc[int(len(df_btc)/2)] if coin != 'BTC/USDT' else 0.01
#         results_df = write_sell_strangle_overlapping(df_btc, expiry_days=comb[0], targets=comb[1], notional=notional, step_days=1)
#         results_df['coin'] = coin
#         results_df['back_test_id'] = f"COIN_{coin.replace('/','')}_EXPIRYINDAYS{comb[0]}_STRIKES{int(comb[1][0]*100)}%UP&DOWNFROMCURRENTSPOT"
#         if is_first:
#             results_df_whole = results_df
#             is_first=False
#         else:
#             results_df_whole = uiui.append(results_df_whole, results_df)
#         pbar.update(1)
#
# results_df_whole.to_csv('strangle_all_coins_all_combs_overlap1day_standard_notional.csv', index=False)


def write_sell_strangle_overlapping_compounding(ohlcv_for_one_coin: pd.DataFrame, initial_notional=0.01,
                                                premium_pct=0.015,
                                                expiry_days=14, targets=[-0.20, 0.20], step_days=7):
    df = ohlcv_for_one_coin.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp').reset_index(drop=True)

    positions = []
    total_pnl = 0
    wins = 0
    total_trades = 0
    current_notional = initial_notional

    # PHASE 1: OPEN + IMMEDIATE RESOLVE (for compounding)
    i = 0
    while i < len(df):
        entry_price = df.loc[i, 'close']
        entry_date = df.loc[i, 'timestamp']

        # OPEN with current notional
        spot_value = entry_price * current_notional
        put_strike = entry_price * (1 + targets[0])
        call_strike = entry_price * (1 + targets[1])
        total_credit = spot_value * premium_pct * 2

        # IMMEDIATELY RESOLVE (for compounding)
        target_expiry = entry_date + pd.Timedelta(days=expiry_days)
        expiry_candidates = df[df['timestamp'] >= target_expiry]

        if expiry_candidates.empty:
            break

        expiry_idx = expiry_candidates.index[0]
        expiry_price = df.loc[expiry_idx, 'close']

        # Calculate PnL
        put_intrinsic = max(0, put_strike - expiry_price) * current_notional
        call_intrinsic = max(0, expiry_price - call_strike) * current_notional
        total_intrinsic = put_intrinsic + call_intrinsic
        trade_pnl = total_credit - total_intrinsic

        status = "WIN" if trade_pnl > 0 else "LOSS"
        total_pnl += trade_pnl
        total_trades += 1
        wins += (trade_pnl > 0)

        # ✅ COMPOUND IMMEDIATELY
        if status == "WIN":
            usd_value = spot_value + trade_pnl
            current_notional = usd_value / entry_price  # GROWS for next!

        # Store resolved position
        positions.append({
            'entry_date': entry_date, 'entry_price': entry_price,
            'notional_btc': current_notional, 'total_credit': total_credit,
            'expiry_price': expiry_price, 'pnl': trade_pnl, 'status': status
        })

        # DAY-BASED STEP to next opening
        next_target_date = entry_date + pd.Timedelta(days=step_days)
        next_candidates = df[df['timestamp'] >= next_target_date]

        if next_candidates.empty:
            break

        i = next_candidates.index[0]

    # SUMMARY
    results_df = pd.DataFrame(positions)
    win_rate = wins / total_trades if total_trades > 0 else 0
    avg_profit = total_pnl / total_trades if total_trades > 0 else 0

    print(f"Total Trades: {total_trades} | Win Rate: {win_rate:.1%}")
    print(f"Avg PnL: ${avg_profit:.2f} | Total PnL: ${total_pnl:.2f}")
    print(f"Start Notional: {initial_notional:.4f}BTC | End: {current_notional:.4f}BTC")
    print(f"Notional Growth: {((current_notional / initial_notional) - 1) * 100:.1f}%")

    results_df.to_csv('strangle_overlapping_compounding_fixed.csv', index=False)
    return results_df


# CORRECT USAGE:
# df_btc = mdfc.get_ohlcv_data(coin='BTC/USDT', start_date='2024-01-01 00:00:00', end_date='2025-10-01 00:00:00')
# results, stats = write_sell_strangle(df_btc, notional=0.01)  # $1k position
# results, stats = write_sell_strangle_compounding_notional(df_btc, initial_notional=0.01)
# results, stats = write_sell_strangle_overlapping(df_btc, notional=0.01,step_days=1)
# _ = write_sell_strangle_overlapping_compounding(df_btc, initial_notional=0.01, step_days=1)# Refactored WRITE-SELL STRANGLE ENGINE
# Persistent Circle Object Model
# ---------------------------------
# This version fixes:
# - No re-allocation on OTM
# - Persistent circles across expiries
# - True nesting via child circles
# - Hierarchical IDs
# - Full premium ledger
# - No premature data termination
import pandas as pd

# Dummy uiui.add_time function, replace with your actual
def add_time(ts, n=7, mode='day'):
    return uiui.add_time(ts, n=n, mode=mode)

# Logging helper
def log(msg, depth=0):
    print("    " * depth + msg)


def run_queue_strategy_old(df, target_pct=0.04, max_target_pct=0.10, strangle_days=7, premium_assumed=0.005, max_nests=None):

    queue = []  # active positions
    logs = []
    history = []  # actions for CSV export
    closed_positions = []

    total_premiums = 0.0
    total_btc_bought_usd = 0.0
    total_btc_sold_usd = 0.0
    btc_held = 0
    usd_allocated = 0.0
    circle_counter = 0

    def log_msg(ts, msg):
        logs.append(f"{ts} | {msg}")
        print(f"{ts} | {msg}")

    def record_history(ts, action, amount, price, cid):
        history.append({
            'timestamp': ts,
            'action': action,
            'amount': amount,
            'price': price,
            'cid': cid
        })

    def at_max_nests():
        return max_nests is not None and len(queue) >= max_nests

    def get_spot(ts):
        row = df[df['timestamp'] >= ts].iloc[0]
        return row['close'], row['timestamp']

    current_ts = df.iloc[0]['timestamp']

    while current_ts <= df.iloc[-1]['timestamp']:
        spot, actual_ts = get_spot(current_ts)

        if not queue:
            # Open root circle
            circle_counter += 1
            cid = str(circle_counter)
            put = spot * (1 - target_pct)
            call = spot * (1 + target_pct)
            premium = spot * premium_assumed * 2
            btc_held += 1
            usd_allocated += put
            total_premiums += premium
            total_btc_bought_usd += put

            queue.append({
                'cid': cid,
                'btc_price': spot,
                'put_strike': put,
                'call_strike': call,
                'premium': premium,
                'btc_bought': 1,
                'usd_allocated': put,
                'ts_open': actual_ts,
                'depth': 0
            })

            log_msg(actual_ts, f"🎯 START ROOT {cid} | Bought 1 BTC at {spot} | Allocated USD {put:,.0f} | "
                               f"Put strike: {put:,.0f}, Call strike: {call:,.0f} | Target: {target_pct * 100:.1f}%")
            log_msg(actual_ts,
                    f"💰 Strangle started | Collected double premium: ${premium:,.0f} [CALL STRIKE: {call:,.0f} | PUT STRIKE: {put:,.0f} | CURRENT SPOT: {spot:,.0f}]")

            record_history(actual_ts, 'BUY_BTC', 1, spot, cid)
            record_history(actual_ts, 'PREMIUM', premium, spot, cid)

            current_ts = add_time(actual_ts, strangle_days)
            continue

        active = queue[-1]

        if spot >= active['call_strike']:
            # CALL ITM → close this circle
            btc_bought_price = active['btc_price']
            sold_usd = active['btc_bought'] * spot
            profit = sold_usd - btc_bought_price
            btc_held -= active['btc_bought']
            usd_allocated -= active['usd_allocated']
            total_btc_sold_usd += sold_usd

            closed_positions.append({
                'cid': active['cid'],
                'btc_amount': active['btc_bought'],
                'btc_price': btc_bought_price,
                'sell_price': spot,
                'usd_allocated': active['usd_allocated'],
                'profit': profit
            })

            log_msg(actual_ts, f"✅ CALL ITM [{active['cid']}] | Bought at {btc_bought_price} | Sold at {spot} | Profit ${profit:,.0f}")
            record_history(actual_ts, 'SELL_BTC', active['btc_bought'], spot, active['cid'])
            queue.pop()

            # cascade closes if nested CALL exceeds parent call strike
            while queue and spot >= queue[-1]['call_strike']:
                parent = queue.pop()
                btc_bought_price = parent['btc_price']
                sold_usd = parent['btc_bought'] * spot
                profit = sold_usd - btc_bought_price
                btc_held -= parent['btc_bought']
                usd_allocated -= parent['usd_allocated']
                total_btc_sold_usd += sold_usd

                closed_positions.append({
                    'cid': parent['cid'],
                    'btc_amount': parent['btc_bought'],
                    'btc_price': btc_bought_price,
                    'sell_price': spot,
                    'usd_allocated': parent['usd_allocated'],
                    'profit': profit
                })

                log_msg(actual_ts, f"✅ CASCADE CLOSE [{parent['cid']}] | Bought at {btc_bought_price} | Sold at {spot} | Profit ${profit:,.0f} | Triggered by child CALL ITM")
                record_history(actual_ts, 'SELL_BTC', parent['btc_bought'], spot, parent['cid'])

        elif spot <= active['put_strike']:
            # PUT ITM → buy new BTC and spawn nested strangle
            circle_counter += 1
            cid = f"{active['cid']}.{len(queue)}"
            loss_to_cover = active['put_strike'] - spot
            extra_pct = min(loss_to_cover / spot, max_target_pct - target_pct) if loss_to_cover > 0 else 0
            put = spot * (1 - target_pct - extra_pct)
            call = spot * (1 + target_pct + extra_pct)
            premium = spot * premium_assumed * 2
            btc_held += 1
            usd_allocated += put
            total_premiums += premium
            total_btc_bought_usd += put

            queue.append({
                'cid': cid,
                'btc_price': spot,
                'put_strike': put,
                'call_strike': call,
                'premium': premium,
                'btc_bought': 1,
                'usd_allocated': put,
                'ts_open': actual_ts,
                'depth': active['depth'] + 1
            })

            log_msg(actual_ts, f"❌ PUT EXPIRED ITM [{active['cid']}] → Bought 1 BTC at {spot}, spawn {cid} | "
                               f"Put strike: {put:,.0f}, Call strike: {call:,.0f} | Target: {target_pct * 100:.1f}%"
                    + (f" + Extra: {extra_pct * 100:.2f}%" if extra_pct > 0 else "") + f" | Side: PUT")
            log_msg(actual_ts,
                    f"💰 Strangle started | Collected double premium: ${premium:,.0f} [CALL STRIKE: {call:,.0f} | PUT STRIKE: {put:,.0f} | CURRENT SPOT: {spot:,.0f}]")


            record_history(actual_ts, 'BUY_BTC', 1, spot, cid)
            record_history(actual_ts, 'PREMIUM', premium, spot, cid)

        else:
            # OTM → roll strangle
            log_msg(actual_ts, f"😐 OTM [{active['cid']}] | Spot {spot}")
            # collect new premium for rolled strangle
            premium = active['btc_price'] * premium_assumed * 2
            active['premium'] += premium
            total_premiums += premium
            record_history(actual_ts, 'PREMIUM', premium, spot, active['cid'])
            log_msg(actual_ts, f"💰 Strangle started | Collected double premium: ${premium:,.0f} [CALL STRIKE: {active['call_strike']:,.0f} | PUT STRIKE: {active['put_strike']:,.0f} | CURRENT SPOT: {spot:,.0f}]")

        current_ts = add_time(actual_ts, strangle_days)

    # End of data snapshot
    final_spot = df.iloc[-1]['close']

    log_msg(df.iloc[-1]['timestamp'], "📌 END OF DATA SNAPSHOT:")

    # 1️⃣ Closed positions summary
    log_msg(df.iloc[-1]['timestamp'], f"\t✅ Closed positions summary:")
    if closed_positions:
        btc_bought_closed = sum(pos['btc_amount'] * pos['btc_price'] for pos in closed_positions)
        btc_sold_closed = sum(pos['btc_amount'] * pos['sell_price'] for pos in closed_positions)
        closed_profit = btc_sold_closed - btc_bought_closed
        log_msg(df.iloc[-1]['timestamp'], f"\t\tTotal BTC bought (closed): ${btc_bought_closed:,.0f}")
        log_msg(df.iloc[-1]['timestamp'], f"\t\tTotal BTC sold (closed): ${btc_sold_closed:,.0f}")
        log_msg(df.iloc[-1]['timestamp'], f"\t\tProfit from closed positions: ${closed_profit:,.0f}")
    else:
        log_msg(df.iloc[-1]['timestamp'], "\t\tNo positions closed.")

    # 2️⃣ Open positions summary
    log_msg(df.iloc[-1]['timestamp'], f"\t⚠️ Open positions right now:")
    if queue:
        total_allocated_open = sum(pos['usd_allocated'] for pos in queue)
        btc_held_open = sum(pos['btc_bought'] for pos in queue)
        btc_current_value = sum(pos['btc_bought'] * final_spot for pos in queue)
        log_msg(df.iloc[-1]['timestamp'],
                f"\t\tTotal BTC held: {btc_held_open} | Total allocated USD: ${total_allocated_open:,.0f} | Current BTC value: ${btc_current_value:,.0f}")
        for pos in queue:
            log_msg(df.iloc[-1]['timestamp'],
                    f"\t\t{pos['cid']} | BTC bought at {pos['btc_price']} | Allocated USD {pos['usd_allocated']:,.0f} | Put {pos['put_strike']} | Call {pos['call_strike']} | Depth {pos['depth']}")
    else:
        log_msg(df.iloc[-1]['timestamp'], "\t\tNo open positions.")

    # 3️⃣ Premiums summary
    log_msg(df.iloc[-1]['timestamp'], f"\t💰 Total premiums collected (closed + open): ${total_premiums:,.0f}")

    # 4️⃣ Overall PnL: closed profit + unrealized open positions + premiums
    unrealized_open = btc_current_value - total_allocated_open if queue else 0
    overall_pnl = (closed_profit if closed_positions else 0) + unrealized_open + total_premiums
    log_msg(df.iloc[-1]['timestamp'], f"\t💹 Total clean portfolio value (realized + unrealized + premiums): ${overall_pnl:,.0f}")
    # 5️⃣ Maximum USD allocation snapshot
    if history:
        # Track allocation over time
        btc_positions = {}
        max_alloc = 0
        max_alloc_ts = None
        for record in history:
            ts = record['timestamp']
            cid = record['cid']
            if record['action'] == 'BUY_BTC':
                btc_positions[cid] = record['price']
            elif record['action'] == 'SELL_BTC' and cid in btc_positions:
                btc_positions.pop(cid)

            current_alloc = sum(btc_positions.values())
            if current_alloc > max_alloc:
                max_alloc = current_alloc
                max_alloc_ts = ts

        if max_alloc_ts:
            log_msg(df.iloc[-1]['timestamp'], f"\t💹 Maximum USD allocation: ${max_alloc:,.0f} at {max_alloc_ts}")

    history_df = pd.DataFrame(history)
    return logs, history_df



