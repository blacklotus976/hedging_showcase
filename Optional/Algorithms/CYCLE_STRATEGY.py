import itertools

import pandas as pd
from tqdm import tqdm

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Optional.default_btc_premiums import get_premium_from_stored_examples


def add_time(ts, n=7, mode='day'):
    return uiui.add_time(ts, n=n, mode=mode)

# Logging helper
def log(msg, depth=0):
    print("    " * depth + msg)



def run_queue_strategy(
    df,
    target_pct=0.04,
    max_target_pct=0.10,
    strangle_days=7,
    premium_assumed=0.005,
    max_nests=None,
    save_to_csv=False):

    queue = []  # active positions
    logs = []
    history = []  # actions for CSV export
    closed_positions = []
    total_btc_bought_open_usd = 0.0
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

        # ───────────── ROOT OPEN ─────────────
        if not queue:
            circle_counter += 1
            cid = str(circle_counter)

            put = spot * (1 - target_pct)
            call = spot * (1 + target_pct)
            premium = spot * premium_assumed * 2

            btc_held += 1
            usd_allocated += put
            total_premiums += premium
            total_btc_bought_usd += put
            total_btc_bought_open_usd += spot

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

            log_msg(
                actual_ts,
                f"🎯 START ROOT {cid} | Bought 1 BTC at {spot} | Allocated USD {put:,.0f} | "
                f"Put strike: {put:,.0f}, Call strike: {call:,.0f} | Target: {target_pct * 100:.1f}%"
            )

            log_msg(
                actual_ts,
                f"💰 Strangle started | Collected double premium: ${premium:,.0f} "
                f"[CALL STRIKE: {call:,.0f} | PUT STRIKE: {put:,.0f} | CURRENT SPOT: {spot:,.0f}]"
            )

            record_history(actual_ts, 'BUY_BTC', 1, spot, cid)
            record_history(actual_ts, 'PREMIUM', premium, spot, cid)

            current_ts = add_time(actual_ts, strangle_days)
            continue

        active = queue[-1]

        # ───────────── CALL ITM ─────────────
        if spot >= active['call_strike']:
            btc_bought_price = active['btc_price']
            sold_usd = active['btc_bought'] * spot
            profit = sold_usd - btc_bought_price
            total_btc_bought_open_usd -= btc_bought_price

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

            log_msg(
                actual_ts,
                f"✅ CALL ITM [{active['cid']}] | Bought at {btc_bought_price} | "
                f"Sold at {spot} | Profit ${profit:,.0f}"
            )

            record_history(actual_ts, 'SELL_BTC', active['btc_bought'], spot, active['cid'])
            queue.pop()

            # cascade closes (unchanged)
            while queue and spot >= queue[-1]['call_strike']:
                parent = queue.pop()
                btc_bought_price = parent['btc_price']
                sold_usd = parent['btc_bought'] * spot
                profit = sold_usd - btc_bought_price
                total_btc_bought_open_usd -= btc_bought_price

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

                log_msg(
                    actual_ts,
                    f"✅ CASCADE CLOSE [{parent['cid']}] | Bought at {btc_bought_price} | "
                    f"Sold at {spot} | Profit ${profit:,.0f} | Triggered by child CALL ITM"
                )

                record_history(actual_ts, 'SELL_BTC', parent['btc_bought'], spot, parent['cid'])

            current_ts = add_time(actual_ts, strangle_days)
            continue

        # ───────────── PUT ITM ─────────────
        if spot <= active['put_strike']:

            # 🔒 MAX NESTS GUARD (new, minimal)
            if at_max_nests():
                log_msg(
                    actual_ts,
                    f"🛑 MAX NESTS ({max_nests}) | PUT ignored | Spot {spot}"
                )
                current_ts = add_time(actual_ts, 1)
                continue

            circle_counter += 1
            cid = f"{active['cid']}.{len(queue)}"

            loss_to_cover = active['put_strike'] - spot
            extra_pct = min(
                loss_to_cover / spot,
                max_target_pct - target_pct
            ) if loss_to_cover > 0 else 0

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

            log_msg(
                actual_ts,
                f"❌ PUT EXPIRED ITM [{active['cid']}] → Bought 1 BTC at {spot}, spawn {cid} | "
                f"Put strike: {put:,.0f}, Call strike: {call:,.0f} | Target: {target_pct * 100:.1f}%"
                + (f" + Extra: {extra_pct * 100:.2f}%" if extra_pct > 0 else "")
                + f" | Side: PUT"
            )

            log_msg(
                actual_ts,
                f"💰 Strangle started | Collected double premium: ${premium:,.0f} "
                f"[CALL STRIKE: {call:,.0f} | PUT STRIKE: {put:,.0f} | CURRENT SPOT: {spot:,.0f}]"
            )

            record_history(actual_ts, 'BUY_BTC', 1, spot, cid)
            record_history(actual_ts, 'PREMIUM', premium, spot, cid)

            current_ts = add_time(actual_ts, strangle_days)
            continue

        # ───────────── OTM ─────────────
        if not at_max_nests():
            log_msg(actual_ts, f"😐 OTM [{active['cid']}] | Spot {spot}")
            premium = active['btc_price'] * premium_assumed * 2
            active['premium'] += premium
            total_premiums += premium
            record_history(actual_ts, 'PREMIUM', premium, spot, active['cid'])

            log_msg(
                actual_ts,
                f"💰 Strangle started | Collected double premium: ${premium:,.0f} "
                f"[CALL STRIKE: {active['call_strike']:,.0f} | "
                f"PUT STRIKE: {active['put_strike']:,.0f} | CURRENT SPOT: {spot:,.0f}]"
            )

            current_ts = add_time(actual_ts, strangle_days)
            continue

        # 🧘 CAP MODE — CALL ONLY (new)
        call_premium = spot * premium_assumed
        total_premiums += call_premium
        record_history(actual_ts, 'PREMIUM', call_premium, spot, active['cid'])
        log_msg(
            actual_ts,
            f"🧘 MAX NESTS MODE | CALL resold | Premium ${call_premium:,.0f}"
        )

        current_ts = add_time(actual_ts, 1)

    # ───────────── END SNAPSHOT ─────────────
    final_ts = df.iloc[-1]['timestamp']
    final_spot = df.iloc[-1]['close']

    log_msg(final_ts, "📌 END OF DATA SNAPSHOT:")

    # ───── CLOSED POSITIONS PnL ─────
    log_msg(final_ts, "\t✅ CLOSED POSITIONS (fully realized):")

    if closed_positions:
        closed_buy = sum(p['btc_amount'] * p['btc_price'] for p in closed_positions)
        closed_sell = sum(p['btc_amount'] * p['sell_price'] for p in closed_positions)
        closed_profit = closed_sell - closed_buy

        log_msg(final_ts, f"\t\tBTC bought:  ${closed_buy:,.0f}")
        log_msg(final_ts, f"\t\tBTC sold:   ${closed_sell:,.0f}")
        log_msg(final_ts, f"\t\tRealized PnL: ${closed_sell:,.0f} - ${closed_buy:,.0f} = ${closed_profit:,.0f}")
    else:
        closed_profit = 0.0
        log_msg(final_ts, "\t\tNo closed positions.")

    # ───── OPEN POSITIONS ─────
    log_msg(final_ts, f"\t⚠️ OPEN INVENTORY (current BTC spot = ${final_spot:,.0f}):")

    if queue:
        btc_open = sum(p['btc_bought'] for p in queue)
        total_open_cost = sum(p['btc_price'] for p in queue)  # simple sum of BTC prices
        current_worth = btc_open * final_spot
        net_open_value = current_worth - total_open_cost

        for i, pos in enumerate(queue):
            is_last = (i == len(queue) - 1)
            if is_last:
                log_msg(
                    final_ts,
                    f"\t\t{pos['cid']} | BTC acquired @ ${pos['btc_price']:,.0f} | "
                    f"ACTIVE STRANGLE → PUT ${pos['put_strike']:,.0f} "
                    f"(cash reserved ${pos['usd_allocated']:,.0f}) | CALL ${pos['call_strike']:,.0f} | Depth {pos['depth']}"
                )
            else:
                log_msg(
                    final_ts,
                    f"\t\t{pos['cid']} | BTC acquired @ ${pos['btc_price']:,.0f} | "
                    f"Inventory only (no active options) | Depth {pos['depth']}"
                )

        log_msg(final_ts, f"\t\tTotal cost of open positions: ${total_open_cost:,.0f}")
        log_msg(final_ts, f"\t\tCurrent market value of open positions: ${current_worth:,.0f}")
        log_msg(final_ts, f"\t\tNet value (market - cost) of open positions: ${net_open_value:,.0f}")
    else:
        total_open_cost = 0.0
        net_open_value = 0.0
        log_msg(final_ts, "\t\tNo open inventory.")

    # ───── PREMIUMS ─────
    log_msg(final_ts, f"\t💰 PREMIUMS COLLECTED (all time): ${total_premiums:,.0f}")

    # ───── ESTIMATED TOTAL NET ─────
    estimated_total_net = closed_profit + net_open_value + total_premiums

    log_msg(final_ts, "\t💹 ESTIMATED TOTAL NET (closed PnL + open positions + premiums):")
    log_msg(final_ts, f"\t\tClosed PnL: ${closed_profit:,.0f}")
    log_msg(final_ts, f"\t\tOpen positions net value: ${net_open_value:,.0f}")
    log_msg(final_ts, f"\t\tPremiums collected: ${total_premiums:,.0f}")
    log_msg(final_ts, f"\t\tTOTAL ESTIMATED NET = ${estimated_total_net:,.0f}")

    # ───── MAX CAPITAL REQUIRED ─────
    if history:
        btc_positions = {}
        max_alloc = 0
        max_alloc_ts = None

        for r in history:
            if r['action'] == 'BUY_BTC':
                btc_positions[r['cid']] = r['price']
            elif r['action'] == 'SELL_BTC':
                btc_positions.pop(r['cid'], None)

            current_alloc = sum(btc_positions.values())
            if current_alloc > max_alloc:
                max_alloc = current_alloc
                max_alloc_ts = r['timestamp']

        log_msg(final_ts, f"\t🏦 MAX CAPITAL REQUIRED: ${max_alloc:,.0f} at {max_alloc_ts}")

        # ───── WALLET RECONSTRUCTION ─────
        log_msg(final_ts, "📊 WALLET RECONSTRUCTION (cashflow from HISTORY):")

        btc_held = 0.0
        total_btc_bought_usd = 0.0
        total_btc_sold_usd = 0.0
        total_premiums = 0.0

        # Process history
        for r in history:
            if r['action'] == 'BUY_BTC':
                btc_held += r['amount']
                total_btc_bought_usd += r['amount'] * r['price']
            elif r['action'] == 'SELL_BTC':
                btc_held -= r['amount']
                total_btc_sold_usd += r['amount'] * r['price']
            elif r['action'] == 'PREMIUM':
                total_premiums += r['amount']

        # Current BTC value
        current_btc_value = btc_held * final_spot

        # Spot net = total sold + current BTC value - total bought
        spot_net = (total_btc_sold_usd + current_btc_value) - total_btc_bought_usd

        # Net including premiums
        total_net_with_premiums = spot_net + total_premiums

        # Return relative to total BTC bought
        return_pct = (total_net_with_premiums / total_btc_bought_usd) * 100

        # Logging
        log_msg(final_ts, f"\tBTC held: {btc_held:.4f} BTC")
        log_msg(final_ts, f"\tCurrent BTC value = {btc_held:.4f} × ${final_spot:,.0f} = ${current_btc_value:,.0f}")
        log_msg(final_ts, f"\tTotal BTC bought (history): ${total_btc_bought_usd:,.0f}")
        log_msg(final_ts, f"\tTotal BTC sold (history): ${total_btc_sold_usd:,.0f}")
        log_msg(final_ts, f"\tSpot net (sold + current BTC - bought) = ${spot_net:,.0f}")
        log_msg(final_ts, f"\tPremiums collected: ${total_premiums:,.0f}")
        log_msg(final_ts, f"\tTOTAL NET PROFIT = ${total_net_with_premiums:,.0f}")
        log_msg(final_ts, f"\tEstimated return relative to total BTC bought: {return_pct:.2f}%")

    history_df = pd.DataFrame(history)
    if save_to_csv:
        name = f'queue_strategy_history_{df['timestamp'].iloc[0].split(' ')[0]}___{df['timestamp'].iloc[-1].split(' ')[0]}_strangle_Days_{strangle_days}_targetsstrikes_{target_pct}_max_target_adj_{max_target_pct}_max_nests_{max_nests}_premiumassumed_{premium_assumed}'
        try:
            name += f'_for_coin_{df['coin'].iloc[0]}'
        except: pass
        history_df.to_csv(f'{name}.csv', index=False)
    # return logs, history_df




#right click to mdfc -> go to declarations or usages -> make it see your csvs. αλλιως πες μου να σ τρεξω προσομοιωσεις και να σ στειλω αποτελεσματα
# df=mdfc.get_ohlcv_data(coin='BTC/USDT', start_date='2025-01-01 00:00:00', end_date='2025-10-01 00:00:00')
# run_queue_strategy(df, target_pct=0.01, max_target_pct=0.03, strangle_days=1, premium_assumed=0.005, max_nests=None, save_to_csv=True)
# run_queue_strategy(df, target_pct=0.01, max_target_pct=0.03, strangle_days=1, premium_assumed=0.005, max_nests=3, save_to_csv=True)

import matplotlib.pyplot as plt
def intrinsic_curve(prices, open_price, good_targets, bad_targets,good_targets_weights, bad_targets_weight):
    """
    Smooth intrinsic payoff curve based on good and bad targets.
    Each target acts like an option strike.
    """
    intrinsic_values = []

    # Convert % targets into strike prices
    good_strikes = [open_price * (1 + g/100) for g in good_targets]
    bad_strikes = [open_price * (1 + b/100) for b in bad_targets]

    for p in tqdm(prices):
        payoff = 0

        # Long calls at good strikes
        for strike in good_strikes:
            payoff += max(0, p - strike) * good_targets_weights[good_strikes.index(strike)]

        # Short calls at bad strikes
        for strike in bad_strikes:
            payoff -= max(0, p - strike) * bad_targets_weight[bad_strikes.index(strike)]

        intrinsic_values.append(payoff)

    # Plot the curve
    plt.figure(figsize=(10, 6))
    plt.plot(prices, intrinsic_values, linewidth=2)
    plt.axhline(0, color='black', linestyle='--')
    plt.axvline(open_price, color='grey', linestyle='--', label="Open Price")
    plt.title("Smooth Intrinsic Payoff Curve")
    plt.xlabel("Price")
    plt.ylabel("Intrinsic Value")
    plt.legend()
    plt.grid(True)
    plt.show()

    return intrinsic_values

# Example usage
# prices = list(range(100000, 140000, 10))
# open_price = 100000
# good_targets = [1,5]       # buy calls at +5%, +10%
# bad_targets = [2,3,4]   # sell calls at +15%, +20%, +25%
# good_targets_weights = [1,1]
# bad_targets_weight = [1,1,1]
#
# intrinsic_vals = intrinsic_curve(prices, open_price, good_targets, bad_targets, good_targets_weights, bad_targets_weight)
# exit()



from datetime import datetime

def days_between(ts1: str, ts2: str) -> float:
    """
    Takes two timestamps in string format 'YYYY-MM-DD HH:MM:SS'
    and returns the distance between them as a float in days.
    """
    fmt = "%Y-%m-%d %H:%M:%S"
    dt1 = datetime.strptime(ts1, fmt)
    dt2 = datetime.strptime(ts2, fmt)
    delta = dt2 - dt1
    return delta.total_seconds() / 86400.0  # 86400 seconds in a day
def stupid_long_short_strangle(
    df,
    good_targets,                    # e.g., [1]  (% moves you BUY as long strangles)
    bad_targets=[],                     # e.g., [2, 3] (% moves you SELL as short strangles)
    premiums_for_good_targets=None,       # e.g., [2.2]  (% of notional you PAY per good target)
    premiums_for_bad_targets=None,        # e.g., [1.1, 0.7] (% of notional you RECEIVE per bad target)
    jump_days=1,
    fee_rate=0.0005,
    debug_statements=False,
    log_to_df=False
):

    if log_to_df:
        log_records = []

    failed=False
    new_good_targets_premiums = []
    new_bad_targets_premiums = []
    for target in good_targets:
        response = get_premium_from_stored_examples(days=jump_days, pct=target)
        if response is None:
            if debug_statements: print(f'No premium found for good target {target}% over {jump_days} days.')
            failed=True
            break
        else:
            new_good_targets_premiums.append(response)
    if len(bad_targets) > 0:
        for target in bad_targets:
            response = get_premium_from_stored_examples(days=jump_days, pct=target)
            if response is None:
                if debug_statements: print(f'No premium found for bad target {target}% over {jump_days} days.')
                failed=True
                break
            else:
                new_bad_targets_premiums.append(response)

    if not failed:
        premiums_for_good_targets = new_good_targets_premiums
        if len(bad_targets) > 0:
            premiums_for_bad_targets = new_bad_targets_premiums
        if debug_statements: print(f'Using retrieved premiums for good targets: {premiums_for_good_targets}')
        if len(bad_targets) > 0:
            if debug_statements: print(f'Using retrieved premiums for bad targets: {premiums_for_bad_targets}')





    iterator = df['timestamp'].iloc[0]
    current_price = df[df['timestamp'] >= iterator]['close'].values[0]
    all_fees = 0
    profit_intrinsic = []   # list of per-step net intrinsic (good minus bad)
    all_premiums = 0.0
    all_possible_cases = 0

    while iterator < df['timestamp'].iloc[-1]:
        all_possible_cases += 1
        if len(bad_targets) > 0:
            daily_fee = (len(good_targets) + len(bad_targets)) * 2 * current_price * fee_rate
        else:
            daily_fee = len(good_targets) * 2 * current_price * fee_rate

        all_fees += daily_fee
        if log_to_df:
            if debug_statements: print(f'fees calcualted for {len(good_targets)} good and {len(bad_targets)} bad targets.')
            log_records.append({
                'timestamp': iterator,
                'current_price': current_price,
                'amount': daily_fee,
                'action': 'fee_charge_at_open',
                'comment': 'nothing',
                'for_strangle': 'sum of stragnles * 2 * fee on current spot'
            })




        # --- premiums at entry (percent of notional, using current_price) ---
        # pay premiums for good targets
        for idx, premium in enumerate(premiums_for_good_targets):
            paid = (premium * current_price) / 100.0
            all_premiums += paid
            if log_to_df:
                log_records.append({
                    'timestamp': iterator,
                    'current_price': current_price,
                    'amount': paid,
                    'action': 'premium_paid_good_target',
                    'comment': 'nothing',
                    'for_strangle': good_targets[idx]
                })
            if debug_statements: print(f'added premium: {paid:.6f}')

        # receive premiums for bad targets
        if len(bad_targets) > 0:
            for idx, premium in enumerate(premiums_for_bad_targets):
                received = (premium * current_price) / 100.0
                all_premiums -= received
                if debug_statements: print(f'subtracted premium: {received:.6f}')
                if log_to_df:
                    log_records.append({
                        'timestamp': iterator,
                        'current_price': current_price,
                        'amount': received,
                        'action': 'premium_received_bad_target',
                        'comment': 'nothing',
                        'for_strangle': bad_targets[idx]
                    })

        # --- intrinsic at expiry (next_price), computed against STRIKES ---
        next_value = uiui.add_time(iterator, n=jump_days, mode='day')
        try:
            next_price = df[df['timestamp'] >= next_value]['close'].values[0]
        except:
            break
        good_intrinsic = 0.0
        bad_intrinsic = 0.0

        # Long strangles (good)
        for target in good_targets:
            Kc = current_price * (1 + target / 100.0)
            Kp = current_price * (1 - target / 100.0)
            call_payoff = max(next_price - Kc, 0.0)
            put_payoff  = max(Kp - next_price, 0.0)
            payoff = call_payoff + put_payoff
            good_intrinsic += payoff
            if log_to_df:
                log_records.append({
                    'timestamp': next_value,
                    'current_price': next_price,
                    'amount': payoff,
                    'action': 'intrinsic_good_target',
                    'comment': f'{'ITM' if payoff > 0 else 'OTM'}',
                    'for_strangle': f'+-{target}%'
                })

        if debug_statements: print(f'intrinsics good: {good_intrinsic:.6f} | move: {(next_price - current_price)/current_price*100:.4f}%')

        # Short strangles (bad) -> negative of long payoff
        if len(bad_targets) > 0:
            for target in bad_targets:
                Kc = current_price * (1 + target / 100.0)
                Kp = current_price * (1 - target / 100.0)
                call_payoff = max(next_price - Kc, 0.0)
                put_payoff  = max(Kp - next_price, 0.0)
                payoff = call_payoff + put_payoff
                bad_intrinsic -= payoff
                if log_to_df:
                    log_records.append({
                        'timestamp': next_value,
                        'current_price': next_price,
                        'amount': payoff,
                        'action': 'intrinsic_bad_target',
                        'comment': f'{'ITM' if payoff >= 0 else 'OTM'}',
                        'for_strangle':   f'+-{target}%'
                    })

        if debug_statements: print(f'intrinsics bad: {bad_intrinsic  if len(bad_targets) > 0 else 0} | move: {(next_price - current_price)/current_price*100:.4f}%')

        step_intrinsic = good_intrinsic + bad_intrinsic  if len(bad_targets) > 0 else good_intrinsic
        profit_intrinsic.append(step_intrinsic)
        if debug_statements: print(f'Total intrinsics (good - bad): {step_intrinsic:.6f}')

        # advance
        current_price = next_price
        iterator = next_value

    total_intrinsic = sum(profit_intrinsic)
    if debug_statements: print(f'Intrinsic profit (good minus bad): ${total_intrinsic}')
    if debug_statements: print(f'Total premiums (good paid minus bad received) paid: {all_premiums}')
    if debug_statements: print(f'Total fees paid: {all_fees}')
    if debug_statements: print(f'Clean net: {total_intrinsic - all_premiums- all_fees}')
    if debug_statements: print(f'Total cases: {all_possible_cases}, '
                              f'Wins: {len([p for p in profit_intrinsic if p > 0])}, '
                              f'Losses: {len([p for p in profit_intrinsic if p < 0])}')

    obj = {
        'standard_fee_rate_per_leg': fee_rate,
        'standard_premium_assumption_good_targets': premiums_for_good_targets,
        'log_df': pd.DataFrame(log_records) if log_to_df else None
    }
    return total_intrinsic - all_premiums- all_fees, all_possible_cases, min(profit_intrinsic), len([p for p in profit_intrinsic if p > 0]), len([p for p in profit_intrinsic if p < 0]), obj


df = mdfc.get_ohlcv_data(coin='BTC/USDT',
                         start_date='2025-01-01 00:00:00',
                         end_date='2025-10-01 00:00:00')

# stupid_long_short_strangle(df, good_targets=[1], premiums_for_good_targets=[2.2], bad_targets=[2,3,4,5], premiums_for_bad_targets=[1.1,0.7, 0.4, 0.3], jump_days=1)
# stupid_long_short_strangle(df, good_targets=[1], premiums_for_good_targets=[2.63], bad_targets=[4,5,6], premiums_for_bad_targets=[1.46, 0.99, 0.85], jump_days=8)
# stupid_long_short_strangle(df, good_targets=[1], premiums_for_good_targets=[2.63], bad_targets=[6, 7, 10, 15], premiums_for_bad_targets=[1.46, 0.99, 0.85, 0.7], jump_days=15)

all_available_targets = [1,2,3,4,5,6,7,10,15,20,25,30]
all_available_days = [1,2,3,8,15]
giant_df = pd.DataFrame(columns=['timestamp',
                        'current_price',
                        'amount',
                        'action',
                        'comment',
                        'for_strangle',
                        'simulation_id'])
mini_df = pd.DataFrame(columns=['total_net', 'total_cases',
                                'target', 'days',
'standard_fee_rate_per_leg', 'standard_premium_assumption_good_targets', 'simulation_id'])
pbar = tqdm(total=len(all_available_targets)*len(all_available_days))
is_first=True
for target in all_available_targets:
    for day in all_available_days:
        pbar.update(1)
        net, cases, max_loss, wins, losses, obj = stupid_long_short_strangle(
            df,
            good_targets=[target],
            bad_targets=[],
            jump_days=day,
            fee_rate=0.0005,
            debug_statements=is_first,
            log_to_df=True
        )
        is_first=False
        sim_id = f'strangle_{target}pct_over_{day}days'

        standard_fee_rate_per_leg =  obj['standard_fee_rate_per_leg'],
        standard_premium_assumption_good_targets = obj['standard_premium_assumption_good_targets'],
        mini_df = uiui.append(mini_df, {
            'total_net': net,
            'total_cases': cases,

            'target': f'{target}%',
            'days': day,

            'simulation_id': sim_id,
            'standard_fee_rate_per_leg': standard_fee_rate_per_leg,
            'standard_premium_assumption_good_targets': standard_premium_assumption_good_targets

        })
        df_to_log = obj['log_df']
        df_to_log['simulation_id'] = sim_id
        giant_df = uiui.append(giant_df, df_to_log)

giant_df.to_csv('jan25_oct25_longshortstrangles_detailed_logs.csv', index=False)
mini_df.to_csv('jan25_oct25_longshortstrangles_summary.csv', index=False)
exit()


# Precompute total iterations for tqdm
# total_iters = 0
# for idx, current in enumerate(all_available_targets):
#     remaining = all_available_targets[idx+1:]
#     for r in range(1, len(remaining)+1):
#         total_iters += len(list(itertools.combinations(remaining, r)))
# total_iters *= len(all_available_days)
# results = []
# best_score = 0
# with tqdm(total=total_iters, desc="Processing combos") as pbar:
#     for days in all_available_days:
#         for idx, current in enumerate(all_available_targets):
#             premium_of_current = get_premium_from_stored_examples(days, current)
#             remaining = all_available_targets[idx + 1:]
#             for r in range(1, len(remaining) + 1):
#                 for combo in itertools.combinations(remaining, r):
#                     pbar.update(1)
#                     combo_premium = sum([get_premium_from_stored_examples(days,x) for x in combo])
#
#                     if premium_of_current > combo_premium:continue
#                     # print(f'valid combo of shorting {combo} and buying {current} with premiums gotten : {premium_of_current} vs given : {premium_of_current}')
#                     net, cases, max_loss, wins, losses = stupid_long_short_strangle(df,good_targets=[current], bad_targets=combo, jump_days=days, debug_statements=False)
#                     obj = {
#                         'total_net':net,
#                         'total_cases':cases,
#                         'avg_profit':net/cases,
#                         'max_loss':max_loss,
#                         'good_target':f'{current}%',
#                         'bad_targets':combo,
#                         'days':days,
#                         'total_wins':wins,
#                         'total_losses':losses,
#                         'idle_positions':cases -wins-losses
#                     }
#                     if net > best_score:
#                         best_score = net
#                         print(f'new best profit: {obj}')
#                     results.append(obj)
#                     pbar.update(1)
#
# pd.DataFrame(results).to_csv('jan25_oct25_longshortstrangles.csv')

def NOOH_express(df, takeouts, targets, start_index=0, debug_statements=False):
    def printtt(mssg):
        if debug_statements:
            print(f'\t\t{mssg}')

    opened_hedge = False
    trading_amount = 100
    prices = df['close'].values if isinstance(df, pd.DataFrame) else df

    # Initialize variables to avoid undefined behavior
    current_price = prices[start_index] if start_index < len(prices) else None
    open_price = None
    long_amount = 0
    short_amount = 0
    hedge_profit = 0

    for i in range(start_index, len(df)):
        current_price = prices[i]
        if not opened_hedge:
            open_price = current_price
            long_price_targets = [open_price + target * open_price / 100 for target in targets]
            short_price_targets = [open_price - target * open_price / 100 for target in targets]
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0
            short_targets_achieved = [False] * len(short_price_targets)
            long_targets_achieved = [False] * len(long_price_targets)
            printtt(f'opened at {open_price}, targets: {long_price_targets} (long), {short_price_targets} (short)')
        else:
            # Handle hedge logic (unchanged)
            if current_price > open_price:
                if any(short_targets_achieved):
                    opened_hedge = False
                    long_realizing = (current_price - open_price) / open_price * long_amount
                    short_realizing = (open_price - current_price) / open_price * short_amount
                    hedge_profit += long_realizing + short_realizing
                    printtt(f'closed at {current_price}, all profit: {hedge_profit}, returned to open')
                    return hedge_profit, i, 'returns to open'

                for j in range(len(long_price_targets)):
                    if current_price >= long_price_targets[j] and not long_targets_achieved[j]:
                        if j == len(long_price_targets) - 1:
                            long_realizing = (current_price - open_price) / open_price * long_amount
                            short_realizing = (open_price - current_price) / open_price * short_amount
                            hedge_profit += long_realizing + short_realizing
                            opened_hedge = False
                            printtt(f'closed at {current_price}, all profit: {hedge_profit}, extreme case')
                            return hedge_profit, i, 'extreme'

                        else:
                            long_targets_achieved[j] = True
                            long_realizing = (current_price - open_price) / open_price * takeouts[j]
                            long_amount -= takeouts[j]
                            hedge_profit += long_realizing
                            printtt(
                                f'hit [LONG] target [{j + 1}] at {current_price}, realized: {long_realizing}, all profit till now: {hedge_profit}, remaining_long_amount: {long_amount}')
                            continue

                for j in range(len(long_price_targets) - 1):
                    if current_price < long_price_targets[j] and long_targets_achieved[j + 1]:
                        opened_hedge = False
                        long_realizing = (current_price - open_price) / open_price * long_amount
                        short_realizing = (open_price - current_price) / open_price * short_amount
                        hedge_profit += long_realizing + short_realizing
                        printtt(
                            f'retraced to {j + 1} [LONG] at {current_price}, all profit: {hedge_profit}, long_realized: {long_realizing}, short_realized: {short_realizing}')
                        return hedge_profit, i, f'retraces to {j + 1}'

            if current_price < open_price:
                if any(long_targets_achieved):
                    opened_hedge = False
                    long_realizing = (current_price - open_price) / open_price * long_amount
                    short_realizing = (open_price - current_price) / open_price * short_amount
                    hedge_profit += long_realizing + short_realizing
                    printtt(f'closed at {current_price}, all profit: {hedge_profit}, returned to open')
                    return hedge_profit, i, 'returns to open'

                for j in range(len(short_price_targets)):
                    if current_price <= short_price_targets[j] and not short_targets_achieved[j]:
                        if j == len(short_price_targets) - 1:
                            long_realizing = (current_price - open_price) / open_price * long_amount
                            short_realizing = (open_price - current_price) / open_price * short_amount
                            hedge_profit += long_realizing + short_realizing
                            opened_hedge = False
                            printtt(f'closed at {current_price}, all profit: {hedge_profit}, extreme case')
                            return hedge_profit, i, 'extreme'

                        else:
                            short_targets_achieved[j] = True
                            short_realizing = (open_price - current_price) / open_price * takeouts[j]
                            short_amount -= takeouts[j]
                            hedge_profit += short_realizing
                            printtt(
                                f'hit [SHORT] target [{j + 1}] at {current_price}, realized: {short_realizing}, all profit till now: {hedge_profit}, remaining_short_amount: {short_amount}')
                            continue

                for j in range(len(short_price_targets) - 1):
                    if current_price > short_price_targets[j] and short_targets_achieved[j + 1]:
                        opened_hedge = False
                        long_realizing = (current_price - open_price) / open_price * long_amount
                        short_realizing = (open_price - current_price) / open_price * short_amount
                        hedge_profit += long_realizing + short_realizing
                        printtt(
                            f'retraced to {j + 1} [SHORT] at {current_price}, all profit: {hedge_profit}, long_realized: {long_realizing}, short_realized: {short_realizing}')
                        return hedge_profit, i, f'retraces to {j + 1}'

    # Final PnL calculation for "out of range" case
    if opened_hedge and open_price is not None:
        final_pnl_long = (current_price - open_price) / open_price * long_amount
        final_pnl_short = (open_price - current_price) / open_price * short_amount
        final_pnl = final_pnl_long + final_pnl_short
        return final_pnl + hedge_profit, len(df), 'out of range'
    else:
        return hedge_profit, len(df), 'out of range'

def count_frequencies(strings):
    """
    Takes a list of strings and returns a dictionary
    where keys are unique strings and values are their frequencies.
    """
    freq_dict = {}
    for s in strings:
        if s in freq_dict:
            freq_dict[s] += 1
        else:
            freq_dict[s] = 1
    return freq_dict


def generate_targets_with_K(n: int, K: float, pct: float) -> list[float]:
    """
    Generate n evenly spaced targets such that K lies at pct% between the last two.

    Args:
        n (int): number of targets
        K (float): the level that must be pct% between last two targets
        pct (float): percentage (0-100) between last two targets

    Returns:
        list of targets
    """
    # Solve for step size
    step = K / ((n - 1) + pct / 100.0)

    # Generate targets
    targets = [step * (i + 1) for i in range(n)]
    return targets


# Example usage:




# Example usage:
starting_point = df['timestamp'].iloc[0]
results = []
all_dividors = [2,3,4]
all_pcts_of_contract_placement_between_last_targets = [25,50,75,100]
pbar = tqdm(total=len(all_available_targets) * len(all_available_days)*len(all_dividors)*len(all_pcts_of_contract_placement_between_last_targets), desc="Processing NOOH combos")
for n in all_dividors:
    for dist in all_pcts_of_contract_placement_between_last_targets:
        for target_option in all_available_targets:
            target = generate_targets_with_K(n=n, K=target_option, pct=dist)
            if n == 2:
                takeout = [75,25]
            elif n == 3:
                takeout = [40,30,30]
            elif n == 4:
                takeout = [40,20,20,20]
            for day in all_available_days:
                this_range = [starting_point, uiui.add_time(timestamp=starting_point, n=day, mode='day')]
                this_loops_profit = []
                this_loops_statistics_for_extremes = []

                while this_range[1] < df['timestamp'].iloc[-1]:
                    # print(f'about day:{day} and targets:{target} for range: {this_range}')
                    sub_df = df[(df['timestamp'] >= this_range[0]) & (df['timestamp'] < this_range[1])].reset_index(drop=True)
                    end_idx = 0

                    while end_idx < len(sub_df):

                        hedge_profit, end_idx, case = NOOH_express(sub_df,
                                                         takeouts=takeout,
                                                         targets=target,
                                                         start_index=end_idx,
                                                         debug_statements=False)
                        this_loops_profit.append([hedge_profit, case])
                        if case == 'extreme':
                            this_loops_statistics_for_extremes.append({
                                'extreme_case_loss':hedge_profit,
                                'exit_price':sub_df['close'].iloc[end_idx],
                                'entry_price':sub_df['close'].iloc[0],
                                'remaining_time_in_days_expiry':days_between(sub_df['timestamp'].iloc[end_idx], sub_df['timestamp'].iloc[-1])
                            })
                            break

                    this_range = [this_range[1], uiui.add_time(timestamp=this_range[1], n=day, mode='day')]


                obj ={
                    'per_n_days': day,
                    'total_profit': sum([x[0] for x in this_loops_profit]),
                    'analysis': count_frequencies([x[1] for x in this_loops_profit]),
                    'num_cases': len(this_loops_profit),
                    'targets':target,
                    'takeouts_used':takeout,
                    'dividor':n,
                    'extreme_statistics':this_loops_statistics_for_extremes,
                    'contract_placed_at_dist':dist
                }
                results.append(obj)
                pbar.update(1)

pd.DataFrame(results).to_csv('nooh_jan25_oct25_results.csv')




