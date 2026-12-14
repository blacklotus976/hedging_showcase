import json

from matplotlib import pyplot as plt
import sys
from contextlib import redirect_stdout
from Futures_Statistics.Tests.BackTesting import CustomTACollection as ctc
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# from Futures_Statistics.Tests.BackTesting.ANH_stuff.NESTORAS_KYNHGHTO_PROJECT import LarwseBrokolokoMouThaPaixoumeKynhgitoAmaMePiaseisThaSteilwGrammaElori
# kynhgito = LarwseBrokolokoMouThaPaixoumeKynhgitoAmaMePiaseisThaSteilwGrammaElori(fees=0)
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import numpy as np
import ccxt
import pandas as pd
from datetime import datetime, timedelta
output_file_logs = "krisreport_logs.txt"
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest

'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)  # Show all rows
pd.set_option('display.max_columns', None)  # Show all columns
pd.set_option('display.width', None)  # Ensure that each row will be displayed fully
pd.set_option('display.colheader_justify', 'left')  # Left-align column headers
pd.set_option('display.precision', 7)  # Set precision for floating-point numbers
pd.set_option('display.max_colwidth', None)

import sys
ANH = ANH_backTest(fees=0)
"""GENERAL DECLARATIONS"""
COIN = 'APT/USDT'
start_date = '2022-12-01T00:00:00Z'
end_date = '2024-12-31T00:00:00Z'
timeframe = '1m'

TARGETS =(0.25, 0.5, 0.75, 4.75, 5.0) #[0.5, 1, 1.5, 4.75, 5.25]
TAKEOUTS =[10, 20, 30, 30, 10] #[10, 30, 40, 10, 10]
# TARGETS =(0.5 ,0.75, 1.5)
# TAKEOUTS = [25,25,50]
#'1558083', 'enh_static_5', '527.0791699356477', '527.0791699356477', '523', '1.007799560106401', '88.7189292543021', '77552.3518164436', 'BTC/USDC', '(0.25, 0.5, 0.75, 4.75, 5.0)', '[10, 20, 30, 30, 10]', '/4'


TVP=4


"""ALWAYS SET ACCORDING TO THE STRATEGY"""
#SET PARAMETERS (BTC BJORDUM OF TOP AVG_PNL_PER_TRADE DESC SORT)
LOSS = 3.75
TARGET = 1.25
LongWindow = 140
ShortWindow = 10
VolumeSpike = 1.4


# Output file for results
output_file = "KrisReport.txt"

def generate_month_ranges(start, end, mode='month', number=1):
    """
    Generates a list of (start_date, end_date) tuples for each set of months, weeks, or days within a date range.

    Args:
        start (str): The start date in ISO format (e.g., '2021-01-01T00:00:00Z').
        end (str): The end date in ISO format (e.g., '2024-10-31T00:00:00Z').
        mode (str): 'month', 'week', or 'day' to define the granularity of the ranges.
        number (int): Number of months, weeks, or days in each set.

    Returns:
        list: A list of tuples containing start and end dates for each range.
    """
    start_date = datetime.strptime(start, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.strptime(end, '%Y-%m-%dT%H:%M:%SZ')
    current_date = start_date
    ranges = []

    while current_date < end_date:
        range_start = current_date

        if mode == 'month':
            next_date = range_start + timedelta(days=32 * number)  # Approximation for months
            range_end = datetime(next_date.year, next_date.month, 1) - timedelta(seconds=1)
        elif mode == 'week':
            range_end = range_start + timedelta(weeks=number) - timedelta(seconds=1)
        elif mode == 'day':
            range_end = range_start + timedelta(days=number) - timedelta(seconds=1)
        else:
            raise ValueError("Invalid mode. Choose 'month', 'week', or 'day'.")

        range_end = min(range_end, end_date)  # Ensure the range doesn't go beyond the overall end_date
        ranges.append((range_start.isoformat() + 'Z', range_end.isoformat() + 'Z'))
        current_date = range_end + timedelta(seconds=1)

    db_formatted_ranges = []
    for range in ranges:
        start = range[0].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        end = range[1].replace('T', ' ').replace('59Z', '00').replace('Z', '')
        db_formatted_ranges.append((start, end))
        #'2021-01-01 00:00:00'
    return db_formatted_ranges


def enhanced_analyze_results(monthly_results, total_results, output_file="KrisReport.txt"):
    """
    Performs an enhanced analysis of the results, providing deeper statistical and financial insights.

    Args:
        monthly_results (dict): Results for each month.
        total_results (dict): Aggregated results.
        output_file (str): Path to the output file.
    """
    with open(output_file, 'w') as f:
        # === Parameters Section ===
        f.write("=== Backtest Parameters ===\n\n")
        f.write("Note: Slippage is ignored due to market conditions (<10K in 200K/s volume).\n")
        f.write("\n")

        # === Monthly Analysis ===
        f.write("=== Monthly Analysis Results ===\n\n")
        monthly_pnl = []
        cumulative_pnl = 0
        compounding_pnl = 1

        for month, result in monthly_results.items():
            net = result['net']
            gross = result['gross']
            trades = result['trades']
            win_rate = result['win_rate']
            avg_profit_per_trade = result['avg_profit_per_trade']
            avg_duration = result['average_duration']

            # Collect data for additional analysis
            monthly_pnl.append(net)
            cumulative_pnl += net
            compounding_pnl *= (1 + (net / 100))  # Assuming percentages; adjust if absolute

            # Write monthly results
            f.write(f"Month: {month}\n")
            f.write(f"Net: {net:.2f}, Gross: {gross:.2f}, Trades: {trades}\n")
            f.write(f"Win Rate: {win_rate:.2f}, Avg Profit Per Trade: {avg_profit_per_trade:.2f}\n")
            f.write(f"Average Trade Duration: {avg_duration:.2f}\n\n")

        # === Total Results ===
        f.write("=== Total Results ===\n\n")
        f.write(
            f"Net: {total_results['net']:.2f}, Gross: {total_results['gross']:.2f}, Trades: {total_results['trades']}\n")
        f.write(
            f"Win Rate: {total_results['win_rate']:.2f}, Avg Profit Per Trade: {total_results['avg_profit_per_trade']:.2f}\n")
        f.write(f"Cumulative Net Profit: {cumulative_pnl:.2f}\n")
        f.write(f"Compounded Returns: {(compounding_pnl - 1) * 100:.2f}%\n\n")

        # === Advanced Metrics ===
        f.write("=== Advanced Metrics ===\n\n")

        # Sharpe Ratio
        monthly_returns = np.array(monthly_pnl) / 100  # Assuming percentages
        sharpe_ratio = np.mean(monthly_returns) / np.std(monthly_returns) if np.std(monthly_returns) != 0 else 0
        f.write(f"Sharpe Ratio: {sharpe_ratio:.2f} (Higher is better)\n")

        # Max Drawdown
        cumulative_returns = np.cumsum(monthly_pnl)
        rolling_max = np.maximum.accumulate(cumulative_returns)
        drawdowns = rolling_max - cumulative_returns
        max_drawdown = np.max(drawdowns)
        f.write(f"Max Drawdown: {max_drawdown:.2f} (Lower is better)\n")

        # Monthly Volatility
        monthly_volatility = np.std(monthly_returns) * 100
        f.write(f"Monthly Volatility: {monthly_volatility:.2f}%\n")

        # Profit Factor
        gross_profit = sum(x for x in monthly_pnl if x > 0)
        gross_loss = abs(sum(x for x in monthly_pnl if x < 0))
        profit_factor = gross_profit / gross_loss if gross_loss != 0 else float('inf')
        f.write(f"Profit Factor: {profit_factor:.2f} (Above 1.5 is strong)\n")

        # Win/Loss Distribution
        wins = [x for x in monthly_pnl if x > 0]
        losses = [x for x in monthly_pnl if x < 0]
        win_mean = np.mean(wins) if wins else 0
        loss_mean = np.mean(losses) if losses else 0
        f.write(f"Average Win: {win_mean:.2f}, Average Loss: {loss_mean:.2f}\n")
        if loss_mean>0:
            f.write(f"Win/Loss Ratio: {abs(win_mean / loss_mean):.2f} (Higher is better)\n\n")
        else:
            f.write(f"Win/Loss Ratio: {abs(win_mean)} / 0 (Higher is better)\n\n")


        # Consistency Analysis
        profitable_months = sum(1 for pnl in monthly_pnl if pnl > 0)
        f.write(
            f"Profitable Months: {profitable_months}/{len(monthly_pnl)} ({(profitable_months / len(monthly_pnl)) * 100:.2f}%)\n")

        # === Trends and Visuals ===
        f.write("=== Trends and Visuals ===\n\n")

        # Linear Regression on Monthly PnL
        if len(monthly_pnl) > 1:
            slope, intercept = np.polyfit(range(len(monthly_pnl)), monthly_pnl, 1)
            f.write(f"Linear Trend of Monthly PnL: Slope = {slope:.2f}, Intercept = {intercept:.2f}\n")
            f.write("A positive slope indicates upward performance; negative slope indicates decline.\n\n")

        # Winning/Losing Streaks
        winning_streak = losing_streak = max_winning_streak = max_losing_streak = 0
        for pnl in monthly_pnl:
            if pnl > 0:
                winning_streak += 1
                max_winning_streak = max(max_winning_streak, winning_streak)
                losing_streak = 0
            elif pnl < 0:
                losing_streak += 1
                max_losing_streak = max(max_losing_streak, losing_streak)
                winning_streak = 0
        f.write(f"Longest Winning Streak: {max_winning_streak} months\n")
        f.write(f"Longest Losing Streak: {max_losing_streak} months\n")

        # Heatmap Placeholder (Exported for Visualization)
        f.write("\n[Visual heatmap or graph can be added for further clarity.]\n")

        # === Recommendations ===
        f.write("\n=== Summary and Recommendations ===\n\n")
        if cumulative_pnl > 0:
            f.write(
                "The strategy appears profitable over the tested period. Focus on managing drawdowns and optimizing win/loss ratio.\n")
        else:
            f.write("The strategy needs improvement; consider revising parameters or evaluating market assumptions.\n")
        f.write("Further testing on different datasets or market conditions is recommended.\n")


"""SET FOR BJORDUM OR ENH_STATIC_5"""
def main(mode, number):
    month_ranges = generate_month_ranges(start_date, end_date, mode=mode, number=number)
    print(month_ranges)

    monthly_results = {}
    total_results = {
        'net': 0,
        'gross': 0,
        'trades': 0,
        'avg_profit_per_trade': 0,
        'win_rate': 0,
        'count': 0 , # Used for averaging,
        'average_duration':0,
    }

    for start, end in month_ranges:
        print(f"Processing data for period: {start} to {end}")
        try:
            ohlcv_data = mdfc.get_ohlcv_data(COIN, start, end)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start} to {end}, error: {e}")
            continue

        # Backtesting for the month
        # net, gross, trades, target, stoploss, avg_profit_per_trade, win_rate, long_win_rate, short_win_rate, leverage, average_duration = ctc.backtest_bjordum(
        #     start_date=start, df=df.copy(), profit=TARGET, loss=LOSS, volume_spike=VolumeSpike, short_window=ShortWindow, long_window=LongWindow,
        #     leverage=1
        # )

        with open(output_file_logs, 'w') as f:
            with redirect_stdout(f):
                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5__after_3rd_target_EEA_is_enabled(
                #     df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                #     print_statements=True)

                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5__after_3rd_target_EEA_is_enabled_TOWARDS_1_ONLY(
                #     df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                #     print_statements=True)

                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5(
                #     df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                #     print_statements=True)

                gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_OHONLY(
                    df=df.copy(), targets=(0.5, 1.0, 1.5, 2.0, 3), takeouts=None, leverage=1, oh_level=(2.5, 3),
                    oh_takeouts=[20, 80], tvp=4, print_statements=False)

                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBA5(
                #     df=df.copy(), targets=(0.25, 1.75, 2.5, 4.0, 4.75), takeouts4=(0, 20, 40, 40), leverage=1,
                #     print_statements=False)

                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.SIBEN5(
                #     df=df.copy(), targets=(0.25, 1.0, 1.75, 2.5, 3.25), takeouts4=(10, 10, 40, 40), leverage=1, oh_level=[1,1.5],
                #     tvp=1,
                #     print_statements=False)
                # TARGETS = (1.0, 1.5, 3.0, 4.5, 5.0)
                # TAKEOUTS = (40, 30, 10, 10, 10)
                # target_change_functions_json = '''{
                #         "function": "change_targets_proximity",
                #         "parameters": {
                #             "proximity_threshold": 0.06,
                #             "adjustment_factor": 0.1
                #         }
                #     }'''
                # data = json.loads(target_change_functions_json)
                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = kynhgito.NOOH_KYNIGITO(
                #     df=df.copy(),
                #     targets=TARGETS,
                #     takeouts=TAKEOUTS,
                #     leverage=1,
                #     look_back=10,
                #     print_statements=False,
                #     targets_change_info=data
                # )


                # gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_3__EXPERIMENTAL(
                #     df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, termination_dividor=TVP,
                #     print_statements=True)

        monthly_results[f"{start} to {end}"] = {
            'net': net,
            'gross': gross,
            'trades': cases_counter,
            'avg_profit_per_trade': avg_profit_per_trade,
            'win_rate': win_rate,
            'average_duration':avg_trade_duration,
        }

        # Update total results
        total_results['net'] += net
        total_results['gross'] += gross
        total_results['trades'] += cases_counter
        total_results['avg_profit_per_trade'] += avg_profit_per_trade
        total_results['average_duration'] += avg_trade_duration
        total_results['win_rate'] += win_rate
        total_results['count'] += 1

    # Average results for totals
    if total_results['count'] > 0:
        total_results['avg_profit_per_trade'] /= total_results['count']
        total_results['win_rate'] /= total_results['count']
        total_results['average_duration'] /=total_results['count']
    # Perform analysis
    enhanced_analyze_results(monthly_results, total_results)
    return monthly_results


def calculate_weighted_scores(monthly_results, output_file="KrisReport.txt"):
    """
    Calculate weighted scores for monthly results based on recency.
    More recent months have higher weights.
    """
    weights = {}
    total_weight = 0
    num_months = len(monthly_results)

    # Assign weights based on recency
    for i, month in enumerate(monthly_results.keys()):
        weight = (i + 1) / num_months
        weights[month] = weight
        total_weight += weight

    # Normalize weights
    for month in weights:
        weights[month] /= total_weight

    weighted_scores = {}
    total_weighted_net = 0
    total_weighted_gross = 0
    total_trades = 0
    # Calculate weighted scores

    for month, result in monthly_results.items():
        weighted_net = result['net'] * weights[month]
        weighted_gross = result['gross'] * weights[month]
        total_trades += result['trades']

        weighted_scores[month] = {
            'net': weighted_net,
            'gross': weighted_gross,
            'avg_profit_per_trade': result['avg_profit_per_trade']/result['trades'],

        }

        total_weighted_net += weighted_net
        total_weighted_gross += weighted_gross

    # Calculate weighted average profit per trade
    weighted_avg_profit_per_trade = total_weighted_net / total_trades if total_trades != 0 else 0

    # Write weighted scores to the output file
    with open(output_file, 'a') as f:
        f.write("\n=== Weighted Scores ===\n\n")
        for month, scores in weighted_scores.items():
            f.write(f"Month: {month}\n")
            f.write(f"Net: {scores['net']:.2f}, Gross: {scores['gross']:.2f}\n")
        f.write(f"\nTotal Weighted Net: {total_weighted_net:.2f}\n")
        f.write(f"Total Weighted Gross: {total_weighted_gross:.2f}\n")
        f.write(f"Weighted Avg Profit Per Trade: {weighted_avg_profit_per_trade:.2f}\n")

    return weighted_scores


def plot_monthly_statistics(monthly_results, weighted_scores):
    """
    Plot average statistics per month for all months.
    """
    months = list(monthly_results.keys())
    net_profits = [result['net'] for result in monthly_results.values()]
    gross_profits = [result['gross'] for result in monthly_results.values()]
    trades = [result['trades'] for result in monthly_results.values()]
    avg_profit_per_trade = [result['avg_profit_per_trade'] for result in monthly_results.values()]
    win_rates = [result['win_rate'] for result in monthly_results.values()]
    average_durations = [result['average_duration'] for result in monthly_results.values()]

    weighted_net_profits = [result['net'] for result in weighted_scores.values()]
    weighted_gross_profits = [result['gross'] for result in weighted_scores.values()]
    weighted_avg_profit_per_trade = [result['avg_profit_per_trade'] for result in weighted_scores.values()]

    plt.figure(figsize=(10, 6))
    plt.plot(months, net_profits, label='Net Profits')
    plt.plot(months, weighted_net_profits, label='Weighted Net Profits', linestyle='--')
    plt.xlabel('Month')
    plt.ylabel('Net Profits')
    plt.legend()
    plt.show()

    plt.figure(figsize=(10, 6))
    plt.plot(months, gross_profits, label='Gross Profits')
    plt.plot(months, weighted_gross_profits, label='Weighted Gross Profits', linestyle='--')
    plt.xlabel('Month')
    plt.ylabel('Gross Profits')
    plt.legend()
    plt.show()

    plt.figure(figsize=(10, 6))
    plt.plot(months, trades, label='Trades')
    plt.xlabel('Month')
    plt.ylabel('Trades')
    plt.legend()
    plt.show()

    plt.figure(figsize=(10, 6))
    plt.plot(months, avg_profit_per_trade, label='Avg Profit Per Trade')
    plt.plot(months, weighted_avg_profit_per_trade, label='Weighted Avg Profit Per Trade', linestyle='--')
    plt.xlabel('Month')
    plt.ylabel('Avg Profit Per Trade')
    plt.legend()
    plt.show()



def test1_static5():
    query = """
           SELECT 
               a.Id,
               a.typeId,
               a.gross,
               a.nett,
               a.trades,
               a.avgprofitPerTrade,
               a.winRate,
               a.avgDuration,
               MAX(CASE WHEN b.Parameter = 'Coin' THEN b.Value END) AS Coin,
               MAX(CASE WHEN b.Parameter = 'Targets' THEN b.Value END) AS Targets,
               MAX(CASE WHEN b.Parameter = 'Takeouts' THEN b.Value END) AS Takeouts,
               MAX(CASE WHEN b.Parameter = 'TerminationValueDividor' THEN b.Value END) AS TerminationValueDividor
           FROM 
               rkw.simulations a, rkw.simulationparametersindex b 
           WHERE 
               a.Id = b.Id 
               AND a.typeId = 'enh_static_5' AND b.typeId = 'enh_static_5'  
               AND a.winRate > 80 
               AND a.avgprofitPerTrade > 0.8
           GROUP BY 
               a.Id, a.typeId, a.gross, a.nett, a.trades, a.avgprofitPerTrade, a.winRate, a.avgDuration
           ORDER BY 
               Coin ASC,
               a.winRate DESC
           LIMIT 1000;
           """

    connection = mdfc.get_db_connection()
    cursor = connection.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    data = pd.DataFrame(rows, columns=columns)
    print(f"Fetched {len(data)} rows.\n")
    filtered_data = data[data['Coin'] == 'APT/USDT']
    print(f"Filtered {len(filtered_data)} rows.\n")

    results = []
    results_first_tp_removed = []
    df = mdfc.get_ohlcv_data('APT/USDT', '2024-11-01 00:00:00', '2024-12-18 00:00:00')
    # Step 3: Iterate through rows and call the function
    for _, row in filtered_data.iterrows():
        targets = eval(row['Targets'])  # Parse Targets
        # targets = list(map(float, row['Targets'].split(',')))  # Parse Targets
        # print(targets)
        takeouts = eval(row['Takeouts'])
        adjusted_takeouts = takeouts.copy()
        adjusted_takeouts[4] = adjusted_takeouts[4] + adjusted_takeouts[0]
        adjusted_takeouts[0] = 0
        # takeouts = list(map(float, row['Takeouts'].split(',')))  # Parse Takeouts
        # print(takeouts)
        # tvp = float(row['TerminationValueDividor'])  # Parse TVP
        tvp = float(row['TerminationValueDividor'].split('/')[1])
        # print(tvp)
        # Prepare the DataFrame for ENH_static_5
        # Call the function
        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5(
            df=df.copy(), targets=targets, takeouts=takeouts, leverage=1, termination_dividor=tvp,
            print_statements=False
        )

        results.append({
            "gross": gross,
            "net": net,
            "cases_counter": cases_counter,
            "avg_profit_per_trade": avg_profit_per_trade,
            "avg_trade_duration": avg_trade_duration,
            "win_rate": win_rate,
            "statistics": statistics,
            "targets": targets,
            "takeouts": takeouts,
            "tvp": tvp
        })

        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_5(
            df=df.copy(), targets=targets, takeouts=adjusted_takeouts, leverage=1, termination_dividor=tvp,
            print_statements=False
        )

        results_first_tp_removed.append({
            "gross": gross,
            "net": net,
            "cases_counter": cases_counter,
            "avg_profit_per_trade": avg_profit_per_trade,
            "avg_trade_duration": avg_trade_duration,
            "win_rate": win_rate,
            "statistics": statistics,
            "targets": targets,
            "takeouts": adjusted_takeouts,
            "tvp": tvp
        })

    # Create a DataFrame from the results
    results_df = pd.DataFrame(results)
    results_df_first_tp_removed = pd.DataFrame(results_first_tp_removed)

    # Sort the DataFrame by 'net' in descending order
    sorted_results_df = results_df.sort_values(by='net', ascending=False)
    sorted_results_df_first_tp_removed = results_df_first_tp_removed.sort_values(by='net', ascending=False)
    # Print the sorted DataFrame
    print(f"static 5 original:")
    print(sorted_results_df)
    print('\n')
    print("static 5 first tp removed:")
    print(sorted_results_df_first_tp_removed)
def test2_Static4():
    query = """
           SELECT 
               a.Id,
               a.typeId,
               a.gross,
               a.nett,
               a.trades,
               a.avgprofitPerTrade,
               a.winRate,
               a.avgDuration,
               MAX(CASE WHEN b.Parameter = 'Coin' THEN b.Value END) AS Coin,
               MAX(CASE WHEN b.Parameter = 'Targets' THEN b.Value END) AS Targets,
               MAX(CASE WHEN b.Parameter = 'Takeouts' THEN b.Value END) AS Takeouts,
               MAX(CASE WHEN b.Parameter = 'TerminationValueDividor' THEN b.Value END) AS TerminationValueDividor
           FROM 
               rkw.simulations a, rkw.simulationparametersindex b 
           WHERE 
               a.Id = b.Id 
               AND a.typeId = 'enh_static_5' AND b.typeId = 'enh_static_5'  
               AND a.winRate > 80 
               AND a.avgprofitPerTrade > 0.8
           GROUP BY 
               a.Id, a.typeId, a.gross, a.nett, a.trades, a.avgprofitPerTrade, a.winRate, a.avgDuration
           ORDER BY 
               Coin ASC,
               a.winRate DESC
           LIMIT 1000;
           """

    connection = mdfc.get_db_connection()
    cursor = connection.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    data = pd.DataFrame(rows, columns=columns)
    print(f"Fetched {len(data)} rows.\n")
    filtered_data = data[data['Coin'] == 'APT/USDT']
    print(f"Filtered {len(filtered_data)} rows.\n")

    takeouts_list = [[30, 30, 30, 10], [10, 30, 30, 30], [25, 25, 25, 25], [30, 10, 30, 30], [30, 30, 10, 30],
                     [20, 30, 20, 30]]
    results = []
    df = mdfc.get_ohlcv_data('APT/USDT', '2024-11-01 00:00:00', '2024-12-18 00:00:00')

    # Iterate through rows and call the function for each target and TVP combination
    for _, row in filtered_data.iterrows():
        targets = eval(row['Targets'])[1:]  # Parse Targets and remove the first value
        tvp = float(row['TerminationValueDividor'].split('/')[1])  # Parse TVP

        for takeouts in takeouts_list:
            # Call the function with original takeouts
            gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_static_4(
                df=df.copy(), targets=targets, takeouts=takeouts, leverage=1, termination_dividor=tvp,
                print_statements=False
            )

            results.append({
                "gross": gross,
                "net": net,
                "cases_counter": cases_counter,
                "avg_profit_per_trade": avg_profit_per_trade,
                "avg_trade_duration": avg_trade_duration,
                "win_rate": win_rate,
                "statistics": statistics,
                "targets": targets,
                "takeouts": takeouts,
                "tvp": tvp
            })
    print('\n')
    results = pd.DataFrame(results)
    results = results.sort_values(by='net', ascending=False)
    print(results)

if __name__ == '__main__':
    monthly_results = main(mode='week', number=1)
    # weighted_scores = calculate_weighted_scores(monthly_results)
    # plot_monthly_statistics(monthly_results, weighted_scores)
    # test1_static5()
    # test2_Static4()

