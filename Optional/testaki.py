import os

import numpy as np
import itertools
import csv
import pandas as pd
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
from tqdm import tqdm


def get_detailed_report(vector, btc_prems, y_0, roots):
    strike_keys = sorted(btc_prems.keys(), key=lambda x: int(x.replace('%', '')))
    strikes = [int(k.replace('%', '')) / 100 for k in strike_keys]
    strike_pts = [s * 100 for s in strikes]
    critical_points = sorted(list(set([0.0] + strike_pts + roots)))
    all_critical = sorted([-p for p in critical_points] + critical_points)
    test_bounds = [-99.0] + all_critical + [99.0]

    def get_pl_at(x_pct):
        x_abs = abs(x_pct) / 100
        val = y_0
        slope = 0
        for i in range(len(vector)):
            if x_abs > strikes[i]:
                dist = strikes[i] - (strikes[i - 1] if i > 0 else 0)
                val += slope * dist * 100
                slope += vector[i]
            else:
                dist = x_abs - (strikes[i - 1] if i > 0 else 0)
                val += slope * dist * 100
                return val
        val += slope * (x_abs - strikes[-1]) * 100
        return val

    ranges = []
    for i in range(len(test_bounds) - 1):
        low, high = test_bounds[i], test_bounds[i + 1]
        p_low, p_high = round(get_pl_at(low), 2), round(get_pl_at(high), 2)
        status = "WIN" if (p_low + p_high) / 2 > 0 else "LOSS"
        l_lbl = "-oo" if low == -99.0 else f"{low}%"
        h_lbl = "+oo" if high == 99.0 else f"{high}%"
        ranges.append(f"[{l_lbl} to {h_lbl}]: {status}({p_low}->{p_high})")
    return " | ".join(ranges)


def solve_and_log_space(btc_prems, weight_range=(-2, 2), output_file='option_strategies_audit.csv'):
    strike_keys = sorted(btc_prems.keys(), key=lambda x: int(x.replace('%', '')))
    all_prems = [btc_prems[k] for k in strike_keys]
    strikes = [int(k.replace('%', '')) / 100 for k in strike_keys]
    n_strikes = len(all_prems)
    fee_per_strangle_pct = 0.1

    possible_weights = range(weight_range[0], weight_range[1] + 1)
    total_combos = (len(possible_weights) ** n_strikes) - 1

    with open(output_file, 'w', newline='') as f:
        fieldnames = ["vector", "shape", "y_0", "max_win", "max_loss", "rr_ratio", "roots", "range_analysis"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        pbar = tqdm(total=total_combos, desc="Scanning Strategy Space")
        batch = []

        for vector in itertools.product(possible_weights, repeat=n_strikes):
            pbar.update(1)
            if all(v == 0 for v in vector): continue

            # Strict Net Credit Filter
            total_credit = sum(-v * p for v, p in zip(vector, all_prems))
            total_fees = sum(abs(v) * fee_per_strangle_pct for v in vector)
            y_0 = total_credit - total_fees
            if y_0 <= 0: continue

            pts = [(0.0, y_0)]
            curr_slope, max_w, min_l = 0, y_0, y_0
            for i in range(n_strikes):
                x_s, y_s = pts[-1]
                y_e = y_s + (curr_slope * (strikes[i] - x_s) * 100)
                pts.append((strikes[i], y_e))
                curr_slope += vector[i]
                max_w, min_l = max(max_w, y_e), min(min_l, y_e)

            roots = []
            for i in range(len(pts) - 1):
                p1, p2 = pts[i], pts[i + 1]
                if (p1[1] > 0 >= p2[1]) or (p1[1] < 0 <= p2[1]):
                    if p1[1] != p2[1]:
                        roots.append(round(p1[0] + (abs(p1[1]) * ((p2[0] - p1[0]) / abs(p2[1] - p1[1]))), 4))

            ends_positive = curr_slope > 0 or (curr_slope == 0 and pts[-1][1] > 0)
            num_roots = len(roots)
            shape = "N/A"

            # Detailed Shape Logic
            if num_roots == 1 and not ends_positive:
                shape = "V"
            elif num_roots == 2 and ends_positive:
                shape = "W"
            elif num_roots >= 3:
                shape = "Weird W" if ends_positive else "Weird V"

            if shape != "N/A":
                root_pcts = [round(r * 100, 2) for r in roots]
                batch.append({
                    "vector": list(vector),
                    "shape": shape,
                    "y_0": round(y_0, 2),
                    "max_win": round(max_w, 2),
                    "max_loss": round(min_l, 2),
                    # Ratio of Peak Center vs Deepest Trench
                    "rr_ratio": round(abs(y_0 / min_l), 4) if min_l < 0 else 999,
                    "roots": root_pcts,
                    "range_analysis": get_detailed_report(vector, btc_prems, y_0, root_pcts)
                })

            if len(batch) >= 5000:
                writer.writerows(batch)
                batch = []

        if batch: writer.writerows(batch)
        pbar.close()


def run_rankings_analysis(filename='option_strategies_audit.csv'):
    print("\n" + "=" * 60 + "\nRANKING RESULTS\n" + "=" * 60)
    try:
        df = pd.read_csv(filename)
    except:
        return

    for shape in ['W', 'V', 'Weird W', 'Weird V']:
        subset = df[df['shape'] == shape]
        if subset.empty: continue
        top = subset.sort_values(by='rr_ratio', ascending=False).head(3)
        print(f"\n>>> BEST {shape} STRATEGIES (Ratio = Center Profit / Max Loss)")
        for _, row in top.iterrows():
            print(f"Vector: {row['vector']} | RR Ratio: {row['rr_ratio']}")
            for r in row['range_analysis'].split(" | "):
                if "WIN" in r or "LOSS" in r:
                    print(f"  {r}")
            print("-" * 20)


def run_ev_analysis(audit_file='option_strategies_audit.csv', btc_prems=None):
    print("\n" + "=" * 60 + "\nEXPECTED VALUE (EV) RANKING - THE 'REAL' WINNERS\n" + "=" * 60)

    # 1. Define your historical frequency map from the 7668 days data
    # We use midpoints of your ranges to estimate average P/L in those buckets
    freq_map = {
        (0.0, 1.0): 42.41,
        (1.0, 2.0): 23.79,
        (2.0, 3.0): 13.62,
        (3.0, 4.0): 9.39,
        (4.0, 5.0): 5.16,
        (5.0, 7.0): 3.29,
        (7.0, 10.0): 2.03,
        (10.0, 15.0): 0.31  # Outer win zone
    }

    try:
        df = pd.read_csv(audit_file)
    except:
        print("Audit file not found. Run solve_and_log_space first.")
        return

    strike_keys = sorted(btc_prems.keys(), key=lambda x: int(x.replace('%', '')))
    strikes = [int(k.replace('%', '')) / 100 for k in strike_keys]

    def get_ev(row):
        vector = eval(row['vector']) if isinstance(row['vector'], str) else row['vector']
        y_0 = row['y_0']

        # Helper to calculate P/L at any specific move %
        def calculate_pl(x_pct):
            x_abs = abs(x_pct) / 100
            val = y_0
            slope = 0
            for i in range(len(vector)):
                if x_abs > strikes[i]:
                    dist = strikes[i] - (strikes[i - 1] if i > 0 else 0)
                    val += slope * dist * 100
                    slope += vector[i]
                else:
                    dist = x_abs - (strikes[i - 1] if i > 0 else 0)
                    val += slope * dist * 100
                    return val
            val += slope * (x_abs - strikes[-1]) * 100
            return val

        # Multiply Probability * P/L for each bucket
        total_ev = 0
        for (low, high), prob in freq_map.items():
            mid_point = (low + high) / 2
            pl_at_move = calculate_pl(mid_point)
            total_ev += (prob / 100) * pl_at_move
        return total_ev

    # Calculate Score
    print("Calculating scores for all vectors...")
    df['ev_score'] = df.apply(get_ev, axis=1)

    # Sort and Save
    df_sorted = df.sort_values(by='ev_score', ascending=False)
    df_sorted.to_csv('best_money_makers.csv', index=False)

    # Show Top 5
    top_5 = df_sorted.head(10)
    for i, row in top_5.iterrows():
        print(f"RANK: {row['shape']} | Vector: {row['vector']}")
        print(f"  Avg Daily Profit: ${row['ev_score']:.2f} (per $100 contracts)")
        print(f"  Center Rent (y_0): {row['y_0']} | Max Trench: {row['max_loss']}")
        print("-" * 30)


# Load and clean
# df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Optional/for_spyros_to_see_moves.csv')
# df = df[(df['coin'] == 'BTC/USDT') & (df['days'] == '1') & (df['target'] == '1') & (df['started']>='2025-01-01')]
# df['abs_move'] = pd.to_numeric(df['final_move_pct'], errors='coerce').abs()
# df = df.dropna(subset=['abs_move'])
#
# total_days = len(df)
# print(f"Total Trading Days: {total_days}\n")
# print(f"{'Range (%)':<15} | {'Days':<6} | {'Percentage':<10}")
# print("-" * 35)
#
# # 2. The Trench (1.79% to 10%) - Broken into steps
# ranges = [(0,1), (1, 2), (2,3), (3, 4), (4, 5), (5, 7), (7, 10)]
# for low, high in ranges:
#     count = len(df[(df['abs_move'] > low) & (df['abs_move'] <= high)])
#     print(f"{low:>4} to {high:>2}: {count:<6} | {(count/total_days)*100:.2f}%")
#
# # 3. The Outer Win Zone (10%+)
# outer_win = df[df['abs_move'] > 10]
# print(f"{'10 to +oo':<15} | {len(outer_win):<6} | {(len(outer_win)/total_days)*100:.2f}%")
# exit()
# # --- EXECUTION ---
# btc_prems = {'1%': 1.66, '2%': 1.0, '3%': 0.6, '4%': 0.6, '5%': 0.35, '6%': 0.18, '7%': 0.14, '10%': 0.04, '15%': 0.03}
# solve_and_log_space(btc_prems)
# run_rankings_analysis()
#
# # --- EXECUTE THE NEW SECTION ---
# run_ev_analysis(btc_prems=btc_prems)



def calculate_ev(vector, prems_dict, stats):
    """
    vector: e.g., [-2, 1, 1, 0, 0, 0, 0, 0, 0]
            (Indices match: 1%, 2%, 3%, 4%, 5%, 6%, 7%, 10%, 15%)
    """
    strikes = [1, 2, 3, 4, 5, 6, 7, 10, 15]
    prems_list = [prems_dict[f'{s}%'] for s in strikes]

    # 1. Total Premium Collected (Positive = Credit, Negative = Debit)
    # We multiply -1 because selling a leg (-2) gives us positive cash.
    total_credit = sum(-v * p for v, p in zip(vector, prems_list))

    expected_value = 0
    total_net = 0
    results_breakdown = []

    for s_entry in stats:
        move = s_entry['move']
        prob = s_entry['prob']

        # 2. Calculate Intrinsic Loss for each leg
        # If we are short (-2) at 1% and market moves to 3%, loss is 2 * (3-1) = 4
        intrinsic_pnl = 0
        for i, weight in enumerate(vector):
            strike = strikes[i]
            if move > strike:
                # Loss for Short, Gain for Long
                intrinsic_pnl += weight * (move - strike)

        net_at_range = total_credit + intrinsic_pnl
        expected_value += net_at_range * prob
        total_net += net_at_range
        results_breakdown.append(net_at_range)

    return {
        "EV": round(expected_value, 4),
        "Avg_Net": round(total_net / len(stats), 2),
        "Max_Loss": round(min(results_breakdown), 2),
        "Max_Win": round(max(results_breakdown), 2)
    }


# --- DATA INPUTS ---
# Added the actual "Days" from your table to perform a real backtest
market_stats = [
    {'range': '0-1%', 'days': 271, 'move': 0.5},
    {'range': '1-2%', 'days': 152, 'move': 1.5},
    {'range': '2-3%', 'days': 87, 'move': 2.5},
    {'range': '3-4%', 'days': 60, 'move': 3.5},
    {'range': '4-5%', 'days': 33, 'move': 4.5},
    {'range': '5-7%', 'days': 21, 'move': 6.0},
    {'range': '7-10%', 'days': 13, 'move': 8.5},
    {'range': '10%+', 'days': 2, 'move': 15.0}
]

market_stats= [ #_only2025
    {'range': '0-1%', 'days': 133, 'move': 0.5},
    {'range': '1-2%', 'days': 63, 'move': 1.5},
    {'range': '2-3%', 'days': 34, 'move': 2.5},
    {'range': '3-4%', 'days': 23, 'move': 3.5},
    {'range': '4-5%', 'days': 10, 'move': 4.5},
    {'range': '5-7%', 'days': 6, 'move': 6.0},
    {'range': '7-10%', 'days': 3, 'move': 8.5},
    {'range': '10%+', 'days': 0, 'move': 15.0}
]

total_days = sum(s['days'] for s in market_stats)  # Should be 639 days

my_prems = {'1%': 1.66, '2%': 1.0, '3%': 0.6, '4%': 0.6, '5%': 0.35, '6%': 0.18, '7%': 0.14, '10%': 0.04, '15%': 0.03}


def calculate_backtest(vector, prems_dict, stats):
    strikes = [1, 2, 3, 4, 5, 6, 7, 10, 15]
    total_days = sum(s['days'] for s in stats)

    # 0.05% per side = 0.10% total round-trip fee per unit of notional
    fee_per_unit = 0.10

    # 1. Calculate Net Premium Collected
    # We bake the fees directly into the cashflow of each leg
    total_credit = 0
    for i, weight in enumerate(vector):
        strike_key = f'{strikes[i]}%'
        raw_prem = prems_dict[strike_key]

        if weight < 0:  # SELLING: We get paid premium but pay fee
            # Example: -2 * (1.66 - 0.10) = +3.12% credit
            total_credit += abs(weight) * (raw_prem - fee_per_unit)
        elif weight > 0:  # BUYING: We pay premium AND pay fee
            # Example: 2 * (-1.66 - 0.10) = -3.52% debit
            total_credit -= weight * (raw_prem + fee_per_unit)

    total_historical_net = 0
    winning_days = 0
    results_per_range = []

    for s_entry in stats:
        move = s_entry['move']
        days_occurred = s_entry['days']

        intrinsic_pnl = 0
        for i, weight in enumerate(vector):
            strike = strikes[i]
            if move > strike:
                # This part stays the same: PnL based on market movement
                intrinsic_pnl += weight * (move - strike)

        # 2. Daily Net (Credit is already fee-adjusted!)
        net_one_day = total_credit + intrinsic_pnl

        if net_one_day > 0:
            winning_days += days_occurred

        total_historical_net += (net_one_day * days_occurred)
        results_per_range.append(net_one_day)

    return {
        "Total_Net_Profit": round(total_historical_net, 2),
        "Avg_Net_Per_Day": round(total_historical_net / total_days, 4),
        "Win_Rate": round((winning_days / total_days) * 100, 2),
        "Max_Loss": round(min(results_per_range), 2),
        "Max_Win": round(max(results_per_range), 2)
    }
# --- OPTIMIZATION CONFIG ---
elements = [-5,-4, -3, -2, -1, 0, 1, 2,3,4,5]
vector_length = 9
total_combinations = len(elements) ** vector_length
output_file = "backtest_results.csv"


def run_optimization():
    if os.path.exists(output_file):
        os.remove(output_file)

    vector_generator = itertools.product(elements, repeat=vector_length)
    buffer_list = []

    # Optimization: Filter for "Safe" vectors (sum <= 0) to avoid infinite loss scenarios
    for vec in tqdm(vector_generator, total=total_combinations, desc="Backtesting Vectors"):

        # Logic Check: If you want 'Safe' vectors, uncomment next line
        # if sum(vec) > 0: continue

        result = calculate_backtest(vec, my_prems, market_stats)

        # Only save if it actually made money in the backtest
        if result['Total_Net_Profit'] > 0:
            result['vector'] = str(vec)
            buffer_list.append(result)

        if len(buffer_list) >= 1000:
            df_chunk = pd.DataFrame(buffer_list)
            file_exists = os.path.isfile(output_file)
            df_chunk.to_csv(output_file, mode='a', index=False, header=not file_exists)
            buffer_list = []

    if buffer_list:
        pd.DataFrame(buffer_list).to_csv(output_file, mode='a', index=False, header=not os.path.isfile(output_file))

    return output_file


# --- RUN AND DISPLAY ---
of = run_optimization()
this_df = pd.read_csv(of)

# The denominator is the 'Gap' between your worst nightmare and your best dream
risk_gap = abs(abs(this_df['Max_Loss']) - abs(this_df['Max_Win']))

# We add 0.1 to avoid division by zero and include Avg_Net as the driver
this_df['Safety_Score'] = this_df['Avg_Net_Per_Day'] / (risk_gap + 0.1)
this_df['Safety_Score'] = this_df['Avg_Net_Per_Day'] * (this_df['Max_Win'] / (abs(this_df['Max_Loss']) + 0.1))
# 2. Add a Hard Filter (The "Survival" Clause)
# Let's say you never want to lose more than 15 units in a single day.
# 3. Sort by the new Score
top_safe_winners = this_df.sort_values(by='Safety_Score', ascending=False).head(10)
print(f"\nTOP 10 SAFE VECTORS (Risk-Adjusted):\n{top_safe_winners}")
top_winners = this_df.sort_values(by='Total_Net_Profit', ascending=False).head(10)
print(f"\nTOP 10 Total_Net_Profit VECTORS (Risk-Adjusted):\n{top_winners}")
top_winners = this_df.sort_values(by='Win_Rate', ascending=False).head(10)
print(f"\nTOP 10 Win_Rate VECTORS (Risk-Adjusted):\n{top_winners}")
top_winners = this_df.sort_values(by='Avg_Net_Per_Day', ascending=False).head(10)
print(f"\nTOP 10 Avg_Net_Per_Day VECTORS (Risk-Adjusted):\n{top_winners}")