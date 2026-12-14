import os
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from datetime import timedelta
from tqdm import tqdm

def backtest_combo_fast(
    options_df,
    spot_df,
    n_days=7,
    gt=None,
    bt=None,
    fee_trading=0.0003,
    fee_delivery=0.00015,
    contract_mult=1,
    underlying='ETH',
    apply_delivery_to_long=False,
    verbose=True
):
    if gt is None and bt is None:
        raise ValueError("gt and bt cannot both be None")
    gt = gt or []
    bt = bt or []

    # ---------- 1. Prepare data ----------
    if options_df['hour'].dt.tz is None:
        options_df['hour'] = options_df['hour'].dt.tz_localize('UTC')
    if spot_df['timestamp'].dt.tz is None:
        spot_df['timestamp'] = spot_df['timestamp'].dt.tz_localize('UTC')

    spot_df = spot_df.sort_values('timestamp').reset_index(drop=True)

    # Pre‑parse all unique symbols (light dictionary)
    unique_syms = options_df['symbol'].unique()
    sym_info = {}
    for sym in unique_syms:
        parts = sym.split('-')
        exp_str = parts[1]                     # YYMMDD
        strike = float(parts[2])
        typ = parts[3]                         # C or P
        exp_date = pd.to_datetime('20' + exp_str, format='%Y%m%d', utc=True)
        sym_info[sym] = (exp_date, strike, typ)
    parsed_vals = options_df['symbol'].map(sym_info)
    options_df[['_expiry', '_strike', '_type']] = pd.DataFrame(
        parsed_vals.tolist(), index=options_df.index
    )


    def get_spot(ts):
        idx = spot_df['timestamp'].searchsorted(ts)
        if idx >= len(spot_df):
            return None
        return spot_df.iloc[idx]['close']

    # ---------- 2. Fee helpers ----------
    def trading_fee(premium, spot):  # ← spot now required
        fee_eth = fee_trading  # 0.0003 ETH
        fee_usd = fee_eth * spot  # USD equivalent
        return min(fee_usd, 0.125 * premium)

    def delivery_fee(settlement_val, spot):
        fee_pct = fee_delivery  # 0.00015 from parameter
        fee_from_pct = fee_pct * settlement_val
        fee_min_eth = 0.0001
        fee_min_usd = fee_min_eth * spot
        base_fee = max(fee_from_pct, fee_min_usd)
        return min(base_fee, 0.125 * settlement_val)

    # ---------- 3. Snapshot & selection ----------
    def get_snapshot(ts):
        hour = ts.floor('1h')
        idx = options_df['hour'].searchsorted(hour)
        if idx >= len(options_df):
            return pd.DataFrame()
        first_hour = options_df.iloc[idx]['hour']
        snap = options_df[options_df['hour'] == first_hour].copy()
        return snap

    def select_best(snap, spot, target_pct, direction):
        target_expiry = current_entry + timedelta(days=n_days)
        desired = spot * (1 + target_pct/100) if direction == 'call' else spot * (1 - target_pct/100)

        df = snap[snap['_type'] == ('C' if direction == 'call' else 'P')]
        if df.empty:
            return None

        df = df.copy()
        df['_expiry_diff'] = (df['_expiry'] - target_expiry).abs()
        best_expiry = df.loc[df['_expiry_diff'].idxmin(), '_expiry']
        df = df[df['_expiry'] == best_expiry]

        if df.empty:
            return None

        df['_strike_diff'] = (df['_strike'] - desired).abs()
        return df.loc[df['_strike_diff'].idxmin()]

    # ---------- 4. Main loop ----------
    start = max(options_df['hour'].min(), spot_df['timestamp'].min())
    end   = min(options_df['hour'].max(), spot_df['timestamp'].max())
    current_entry = start
    trades_list = []
    cycle = 0

    # pbar = tqdm(desc="Cycles", unit="cycle")
    while current_entry < end:
        cycle += 1
        spot = get_spot(current_entry)
        if spot is None:
            break

        snap = get_snapshot(current_entry)
        if snap.empty:
            current_entry += timedelta(days=1)
            # pbar.update(1)
            continue

        if verbose:
            print(f"\n{'='*70}")
            print(f"CYCLE {cycle} | {current_entry}")
            print(f"  Spot = {spot:.2f} | Snapshot hour = {snap['hour'].iloc[0]}  ({len(snap)} contracts)")

        legs = []

        # ---- Good targets (buy) ----
        for g in gt:
            call = select_best(snap, spot, g, 'call')
            put  = select_best(snap, spot, g, 'put')
            if call is not None:
                prem = call['open']
                fee = trading_fee(prem, spot)
                sym = call['symbol']
                exp, strike, _ = sym_info[sym]
                actual_pct = (strike - spot) / spot * 100
                legs.append({
                    'target_type': 'good', 'target_pct': g,
                    'option_type': 'call', 'symbol': sym,
                    'strike': strike, 'expiry': exp,
                    'entry_premium': prem, 'entry_fee': fee,
                    'cashflow': -prem - fee,
                    'entry_hour': snap['hour'].iloc[0]
                })
                if verbose:
                    print(f"  BUY  CALL {sym}  target={g}%  actual={actual_pct:.2f}%  strike={strike:.0f}  exp={exp.date()}  prem={prem:.4f}  fee={fee:.4f}")
            if put is not None:
                prem = put['open']
                fee = trading_fee(prem, spot)
                sym = put['symbol']
                exp, strike, _ = sym_info[sym]
                actual_pct = (spot - strike) / spot * 100
                legs.append({
                    'target_type': 'good', 'target_pct': g,
                    'option_type': 'put', 'symbol': sym,
                    'strike': strike, 'expiry': exp,
                    'entry_premium': prem, 'entry_fee': fee,
                    'cashflow': -prem - fee,
                    'entry_hour': snap['hour'].iloc[0]
                })
                if verbose:
                    print(f"  BUY  PUT  {sym}  target={g}%  actual={actual_pct:.2f}%  strike={strike:.0f}  exp={exp.date()}  prem={prem:.4f}  fee={fee:.4f}")

        # ---- Bad targets (sell) ----
        for b in bt:
            call = select_best(snap, spot, b, 'call')
            put  = select_best(snap, spot, b, 'put')
            if call is not None:
                prem = call['open']
                fee = trading_fee(prem, spot)
                sym = call['symbol']
                exp, strike, _ = sym_info[sym]
                actual_pct = (strike - spot) / spot * 100
                legs.append({
                    'target_type': 'bad', 'target_pct': b,
                    'option_type': 'call', 'symbol': sym,
                    'strike': strike, 'expiry': exp,
                    'entry_premium': prem, 'entry_fee': fee,
                    'cashflow': prem - fee,
                    'entry_hour': snap['hour'].iloc[0]
                })
                if verbose:
                    print(f"  SELL CALL {sym}  target={b}%  actual={actual_pct:.2f}%  strike={strike:.0f}  exp={exp.date()}  prem={prem:.4f}  fee={fee:.4f}")
            if put is not None:
                prem = put['open']
                fee = trading_fee(prem, spot)
                sym = put['symbol']
                exp, strike, _ = sym_info[sym]
                actual_pct = (spot - strike) / spot * 100
                legs.append({
                    'target_type': 'bad', 'target_pct': b,
                    'option_type': 'put', 'symbol': sym,
                    'strike': strike, 'expiry': exp,
                    'entry_premium': prem, 'entry_fee': fee,
                    'cashflow': prem - fee,
                    'entry_hour': snap['hour'].iloc[0]
                })
                if verbose:
                    print(f"  SELL PUT  {sym}  target={b}%  actual={actual_pct:.2f}%  strike={strike:.0f}  exp={exp.date()}  prem={prem:.4f}  fee={fee:.4f}")

        if not legs:
            if verbose:
                print("  → No legs could be formed. Skipping day.")
            current_entry += timedelta(days=1)
            # pbar.update(1)
            continue

        if verbose:
            total_cash = sum(l['cashflow'] for l in legs)
            print(f"  Net cashflow at entry = {total_cash:.4f}")

        # Resolve each leg
        cycle_pnl = 0.0
        for leg in legs:
            sym = leg['symbol']
            exp = leg['expiry']
            entry_hour = leg['entry_hour']

            # MTM during hold
            mask = (options_df['symbol'] == sym) & \
                   (options_df['hour'] >= entry_hour) & \
                   (options_df['hour'] <= exp)
            prices = options_df.loc[mask, 'close']
            if len(prices) == 0:
                max_mtm = leg['entry_premium']
                min_mtm = leg['entry_premium']
            else:
                max_mtm = prices.max()
                min_mtm = prices.min()
            leg['max_mtm'] = max_mtm
            leg['min_mtm'] = min_mtm

            # Settlement spot
            spot_expiry = get_spot(exp)
            if spot_expiry is None:
                leg['pnl'] = 0.0
                if verbose:
                    print(f"  [!] No spot at expiry {exp.date()} for {sym}. PnL set to 0.")
                continue

            intrinsic = max(0, spot_expiry - leg['strike']) if leg['option_type'] == 'call' else max(0, leg['strike'] - spot_expiry)
            intrinsic *= contract_mult

            leg['spot_expiry'] = spot_expiry
            leg['intrinsic'] = intrinsic

            if leg['target_type'] == 'good':
                delivery = delivery_fee(intrinsic, spot_expiry) if apply_delivery_to_long else 0.0
                pnl = intrinsic - (leg['entry_premium'] + leg['entry_fee']) - delivery
                leg['delivery_fee'] = delivery
            else:
                delivery = delivery_fee(intrinsic, spot_expiry)
                pnl = (leg['entry_premium'] - leg['entry_fee']) - intrinsic - delivery
                leg['delivery_fee'] = delivery

            leg['pnl'] = pnl
            leg['win'] = pnl > 0
            cycle_pnl += pnl

            if verbose:
                print(f'  Spot at expiry and summary: {spot_expiry:.2f}')
                print(f"  {leg['target_type']:4s} {leg['option_type']:4s} {sym:20s}"
                      f" | prem {leg['entry_premium']:8.4f} | exp {exp.date()} spot {spot_expiry:8.0f}"
                      f" | intrinsic {intrinsic:8.4f} | PnL {pnl:8.4f} {'WIN' if pnl>0 else 'LOSS'}")

            trades_list.append(leg)

        if verbose:
            print(f"  → Cycle PnL = {cycle_pnl:.4f}")

        # Advance to after the latest expiry
        latest_expiry = max(leg['expiry'] for leg in legs)
        current_entry = latest_expiry + timedelta(days=1)
        # pbar.update(1)

    # pbar.close()

    # ---------- 5. Results ----------
    if not trades_list:
        # print("No trades.")
        return pd.DataFrame(), {}

    trades_df = pd.DataFrame(trades_list)
    total_pnl = trades_df['pnl'].sum()
    wins = trades_df['win'].sum()
    total = len(trades_df)
    winrate = wins / total

    long_df  = trades_df[trades_df['target_type'] == 'good']
    short_df = trades_df[trades_df['target_type'] == 'bad']

    # print("\n" + "="*70)
    # print(f"RESULTS – {n_days}d | gt={gt} | bt={bt}")
    # print(f"Legs: {total} | Wins: {wins} | Win rate: {winrate:.1%}")
    # print(f"Total P&L: {total_pnl:.4f} {underlying if underlying else 'units'}")
    # if len(long_df):
    #     print(f"  Long legs P&L: {long_df['pnl'].sum():.4f}, worst MTM drop: {long_df['min_mtm'].min():.4f}")
    # if len(short_df):
    #     print(f"  Short legs P&L: {short_df['pnl'].sum():.4f}, worst MTM inflation: {short_df['max_mtm'].max():.4f}")
    # print("="*70)

    return trades_df, {
        'total_pnl': total_pnl,
        'win_rate': winrate,
        'n_legs': total,
        'long_pnl': long_df['pnl'].sum() if len(long_df) else 0,
        'short_pnl': short_df['pnl'].sum() if len(short_df) else 0,
    }



from itertools import combinations

def generate_filtered_combos(base_targets):
    non_empty = []
    for r in range(1, len(base_targets)+1):
        for combo in combinations(base_targets, r):
            non_empty.append(list(combo))
    sides = [None] + non_empty
    combos = []
    for gt in sides:
        for bt in sides:
            if gt is None and bt is None:
                continue
            # Economic rule: buy near, sell far
            if gt and bt and max(gt) >= min(bt):
                continue
            combos.append((gt, bt))
    return combos

base_targets = [1, 2, 3, 5, 7.5, 10, 15, 20]
all_combos = generate_filtered_combos(base_targets)      # list of (gt or None, bt or None)

all_days = [1,2,3,5,7,10,14,]
coins = ['BTC/USDT']#, 'BNB/USDT', 'ETH/USDT', 'DOGE/USDT', 'SOL/USDT', 'XRP/USDT']

total_iters = len(coins) * len(all_days) * len(all_combos)
pbar = tqdm(total=total_iters, desc="Backtesting combos", unit="combo")

all_results = []
for coin in coins:



    # Load your hourly options (all contracts for ETH)
    options_df = pd.read_csv(f'E:/options_parsed_1h/{coin.split('/USDT')[0]}.csv', parse_dates=['hour'])
    options_df['hour'] = options_df['hour'].dt.tz_localize('UTC') if options_df['hour'].dt.tz is None else \
    options_df['hour'].dt.tz_convert('UTC')
    # print(
    #     f"Loaded {len(options_df)} option rows for {coin} from {options_df['hour'].min()} to {options_df['hour'].max()}")
    # options_eth['hour'] = options_eth['hour'].astype(str)
    # options_eth['hour'] = options_eth['hour'].str.split('+').str[0]  # Remove timezone if present
    # print(options_df['hour'].dtype)
    # print(options_df.head())
    # Load spot data via your mdfc module
    spot_df = mdfc.get_ohlcv_data(
        coin,
        start_date=options_df['hour'].iloc[0],
        end_date=options_df['hour'].iloc[-1],
        get_from_foldr=True
    )
    spot_df['timestamp'] = pd.to_datetime(spot_df['timestamp'], utc=True)
    # spot_eth['timestamp'] = spot_eth['timestamp'].astype(str)
    # print(spot_df['timestamp'].dtype)
    # print(
    #     f"Loaded {len(spot_df)} spot rows for {coin} from {spot_df['timestamp'].min()} to {spot_df['timestamp'].max()}")
    # print(spot_df.head())
    for n in all_days:
        for gt, bt in all_combos:  # ✅ direct unpacking
            # backtest_combo_fast already does: gt = gt or []; bt = bt or []
            trades, summary = backtest_combo_fast(
                options_df=options_df,
                spot_df=spot_df,
                n_days=n,
                gt=gt,
                bt=bt,
                underlying=coin.split('/USDT')[0],
                verbose=False
            )
            all_results.append({
                'coin': coin,
                'n_days': n,
                'gt': gt if gt else [],
                'bt': bt if bt else [],
                **summary
            })
            pbar.update(1)

            if len(all_results) >= 500:
                pd.DataFrame(all_results).to_csv(
                    'combo_backtest_summary.csv', index=False, mode='a',
                    header=not os.path.exists('combo_backtest_summary.csv')
                )
                all_results.clear()

