import itertools
from datetime import datetime, timedelta

from matplotlib import pyplot as plt
from tqdm import tqdm

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import numpy as np
import pandas as pd
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc

ANH = ANH_backTest(fees=0)
coin = 'APT/USDT'
mode = 'month'
number = 1
start_date = '2024-07-01T00:00:00Z'
end_date = '2025-01-01T00:00:00Z'

profits = np.arange(0.25, 4.75, 0.75)
takeouts = []
for combo in itertools.product([1, 2, 3, 4, 0], repeat=5):
    if sum(combo) == 10.0:
        takeouts.append(tuple(x * 10 for x in combo))
targets = uiui.generate_combinations(profits, 0.49)
total_iterations = len(targets) * len(takeouts)
print(f"Warning: This script is intended to be used for testing purposes only. Do not use in production.")
print(f"Warning: This script doesn't match db analysis depth, it's meant to estimate the profit expectations of time_period, based on previous...")
print(f"Warning: Modify the analysis depth on your own, but overdiving will slow it really down and it's not worth it (data aren't saved anywhere or something")
print(f"Warning: Currently set for NOOH only...")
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
def EXPECTED(ranges):
    array_of_gross = list()
    for i in range(len(ranges)-1 -1):
        start_date = ranges[i][0]
        end_date = ranges[i][1]
        try:
            ohlcv_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
            continue

        #print("Training on [TIME_PERIOD] from", start_date, "to", end_date)
        results = []
        with tqdm(total=total_iterations, desc=f"Finding Optimal Combinations for [TIME_PERIOD] {start_date}->{end_date}") as pbar:
            for target_combo in targets:
                for takeout in takeouts:
                    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(df=df, targets=target_combo, takeouts=takeout, leverage=1, print_statements=False)
                    results.append({
                        'targets': target_combo,
                        'takeouts': takeout,
                        'gross': gross,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'avg_trade_duration': avg_trade_duration,
                        'win_rate': win_rate,
                        'statistics': statistics
                     })
                    pbar.update(1)

        results_df = pd.DataFrame(results)
        results_df = results_df.sort_values(['net', 'avg_profit_per_trade'], ascending=[False, False])
        best_targets = results_df.iloc[0]['targets']
        best_takeouts = results_df.iloc[0]['takeouts']

        start_date_next = ranges[i+1][0]
        end_date_next = ranges[i+1][1]
        try:
            ohlcv_data = mdfc.get_ohlcv_data(coin, start_date_next, end_date_next)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
            continue
        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(
            df=df.copy(), targets=target_combo, takeouts=takeout, leverage=1, print_statements=False)
        print(f"Results of [TIME_PERIOD] {start_date_next}->{end_date_next} based on previous' ([TIME_PERIOD] : {start_date}->{end_date}) best targets and takeouts ({best_targets}, {best_takeouts}) ___::___")
        print(f"\tGross: {gross}")
        print(f"\tNet: {net}")
        print(f"\tCases Counter: {cases_counter}")
        print(f"\tAverage Profit Per Trade: {avg_profit_per_trade}")
        print(f"\tAverage Trade Duration: {avg_trade_duration}")
        print(f"\tWin Rate: {win_rate}")
        print(f"\tStatistics: {statistics}")
        array_of_gross.append(gross)

    return array_of_gross
def EXPECTED_CUMMULATIVE_PAST_TIME_PERIODS(ranges):
    array_of_gross = list()
    start_date = ranges[0][0]
    for i in range(len(ranges) - 1 - 1):
        end_date = ranges[i][1]
        try:
            ohlcv_data = mdfc.get_ohlcv_data(coin, start_date, end_date)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
            continue

        # print("Training on [TIME_PERIOD] from", start_date, "to", end_date)
        results = []
        with tqdm(total=total_iterations,
                  desc=f"Finding Optimal Combinations for [TIME_PERIOD] {start_date}->{end_date}") as pbar:
            for target_combo in targets:
                for takeout in takeouts:
                    gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(
                        df=df, targets=target_combo, takeouts=takeout, leverage=1, print_statements=False)
                    results.append({
                        'targets': target_combo,
                        'takeouts': takeout,
                        'gross': gross,
                        'net': net,
                        'cases_counter': cases_counter,
                        'avg_profit_per_trade': avg_profit_per_trade,
                        'avg_trade_duration': avg_trade_duration,
                        'win_rate': win_rate,
                        'statistics': statistics
                    })
                    pbar.update(1)

        results_df = pd.DataFrame(results)
        results_df = results_df.sort_values(['net', 'avg_profit_per_trade'], ascending=[False, False])
        best_targets = results_df.iloc[0]['targets']
        best_takeouts = results_df.iloc[0]['takeouts']

        start_date_next = ranges[i + 1][0]
        end_date_next = ranges[i + 1][1]
        try:
            ohlcv_data = mdfc.get_ohlcv_data(coin, start_date_next, end_date_next)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        except Exception as e:
            print(f"Unable to fetch data for {start_date} to {end_date}, error: {e}")
            continue
        gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(
            df=df.copy(), targets=target_combo, takeouts=takeout, leverage=1, print_statements=False)
        print(
            f"Results of [TIME_PERIOD] {start_date_next}->{end_date_next} based on previous' ([TIME_PERIOD] : {start_date}->{end_date}) best targets and takeouts ({best_targets}, {best_takeouts}) ___::___")
        print(f"\tGross: {gross}")
        print(f"\tNet: {net}")
        print(f"\tCases Counter: {cases_counter}")
        print(f"\tAverage Profit Per Trade: {avg_profit_per_trade}")
        print(f"\tAverage Trade Duration: {avg_trade_duration}")
        print(f"\tWin Rate: {win_rate}")
        print(f"\tStatistics: {statistics}")
        array_of_gross.append(gross)
    return array_of_gross

if __name__ == '__main__':
    ranges = generate_month_ranges(start_date, end_date, mode, number)
    print(ranges)
    time_period_gross = EXPECTED(ranges)
    time_period_cummulative_gross = EXPECTED_CUMMULATIVE_PAST_TIME_PERIODS(ranges)
    print(f"Gross based on last time period: {time_period_gross}")
    print(f"Gross based on all previous time periods: {time_period_cummulative_gross}")
    fig, ax = plt.subplots(figsize=(14, 7))
    ax.plot(time_period_gross, label='Gross based on last time period', marker='o')
    ax.plot(time_period_cummulative_gross, label='Gross based on all previous time periods', marker='x')
    ax.set_title('Performance Comparison')
    ax.set_xlabel('Time Period')
    ax.set_ylabel('Gross Profit')
    ax.legend()
    plt.show()
