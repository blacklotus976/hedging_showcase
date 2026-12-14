from Futures_Statistics.secrets_config import SECRETS
import sqlite3
from datetime import datetime, timedelta
import time
import seaborn as sns
import ccxt
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from Futures_Statistics.Clients import bybit_Client_hosted
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from ta import volatility as volta
from ta import trend

monteCarlo_db_path = "C:/Users/james/Documents/MCGBM_TESTS.db"
"""GENERAL FUNCTION FOR GENERATION OF MONTE CALO CONTINUATIONS"""
def monte_carlo_simulation(S0, dt, T, N, historical_returns=None):
    """
    Simulate stock prices using a pure Monte Carlo method.

    :param S0: Initial stock price
    :param dt: Time step in years
    :param T: Total time in years
    :param N: Number of simulations
    :param historical_returns: Historical returns (optional) for resampling
    :return: A list of simulated price paths
    """
    num_steps = int(T / dt)
    paths = np.zeros((N, num_steps + 1))
    paths[:, 0] = S0

    if historical_returns is None:
        # If no historical returns provided, use a simple random walk with normal distribution
        for i in range(1, num_steps + 1):
            random_changes = np.random.uniform(-0.01, 0.01, N)  # Uniform random walk
            paths[:, i] = paths[:, i-1] * (1 + random_changes)
    else:
        # Use historical returns to generate paths
        for i in range(1, num_steps + 1):
            random_returns = np.random.choice(historical_returns, N)
            paths[:, i] = paths[:, i-1] * (1 + random_returns)

    return paths

"""DETERMINES TRADE'S POSSIBLE DIRECTION"""
def determine_trend(paths):
    # Calculate the average movement for each path
    avg_movement = np.mean(paths[:, -1] - paths[:, 0])

    # Determine the trend direction
    if avg_movement > 0:
        return 'long'
    else:
        return 'short'

"""DETERMINES TARGETS AND STOPLOSS FOR POSSIBLE TRADE"""
def configure_trade(paths, initial_price, direction):
    # Ensure initial_price is a float
    initial_price = float(initial_price)

    # Calculate half distance based on the paths
    half_distance = (np.max(paths[:, -1]) - np.min(paths[:, -1])) / 2

    if direction == 'long':
        final_target = np.max(paths[:, -1])
        # target_price = initial_price + half_distance
        target_price = (final_target + initial_price)/2
        stop_loss = (initial_price + np.min(paths[:, -1]))/2
    else:  # short
        final_target = np.min(paths[:, -1])
        # target_price = initial_price - half_distance
        target_price = (final_target + initial_price) / 2
        stop_loss = (initial_price + np.max(paths[:, -1]))/2

    return target_price, final_target, stop_loss


"""FILTERS LEVELS FOR PLOT'S PATHS' DENSITY"""
def calculate_bounds(paths, lower_percentile=25, upper_percentile=75):
    lower_bound = np.percentile(paths, lower_percentile, axis=0)
    upper_bound = np.percentile(paths, upper_percentile, axis=0)
    return lower_bound, upper_bound

"""ANALYSES THE RETRACEMENT OF THE PATHS OF THE PLOT"""
def analyze_retracement(paths, levels):
    retrace_count = []

    for level in levels:
        retrace_to_prev = 0

        for path in paths:
            crossed = False
            retraced = False
            for i in range(1, len(path)):
                if path[i] >= level and not crossed:
                    crossed = True
                if crossed and path[i] < level:
                    retraced = True
                    break

            if crossed and retraced:
                retrace_to_prev += 1

        retrace_count.append(retrace_to_prev)

    return retrace_count

"""PLOTS A GRAPH WITH ALL PATHS FILTERED AND WITH TARGETS FOR EACH DIRECTION"""
def plot_with_targets(paths, lower_bound, upper_bound, best_upper_targets, best_lower_targets):
    plt.figure(figsize=(12, 6))

    # Plot all paths
    for path in paths:
        plt.plot(path, color='lightblue', alpha=0.1)

    # Plot the outer bounds
    plt.plot(lower_bound, color='red', label='Lower Bound (25th Percentile)', linewidth=2)
    plt.plot(upper_bound, color='green', label='Upper Bound (75th Percentile)', linewidth=2)

    # Plot the target lines
    for target in best_upper_targets:
        plt.axhline(target, color='orange', linestyle='--', linewidth=1)
    for target in best_lower_targets:
        plt.axhline(target, color='purple', linestyle='--', linewidth=1)

    plt.fill_between(range(len(lower_bound)), lower_bound, upper_bound, color='yellow', alpha=0.2,
                     label='Confidence Interval')

    plt.title('Monte Carlo Simulated Paths with Target Levels')
    plt.xlabel('Time Steps')
    plt.ylabel('Price')
    plt.legend()
    plt.show()


"""CONVERTS TARGETS TO PERCENTAGE"""
def calculate_target_percentages(initial_price, upper_targets, lower_targets, leverage):
    long_targets = [(target - initial_price) / initial_price * leverage * 100 for target in upper_targets]
    short_targets = [(initial_price - target) / initial_price * leverage * 100 for target in lower_targets]

    return long_targets, short_targets


"""FINDS BEST TARGETS FOR EACH DIRECTION BASED ON DENSITY FILTERING AND INITIAL PRICE"""
def find_best_targets(paths, initial_price, lower_percentile=25, upper_percentile=75, num_targets=5):
    # Calculate bounds
    lower_bound, upper_bound = calculate_bounds(paths, lower_percentile, upper_percentile)

    # Generate a range of potential target levels between the bounds
    candidate_levels = np.linspace(lower_bound[-1], upper_bound[-1], num_targets * 2)

    # Analyze how many paths retrace after crossing each level
    retrace_count = analyze_retracement(paths, candidate_levels)

    # Correct the logic: for long, we want levels above initial price; for short, we want levels below
    best_upper_targets = sorted(candidate_levels[num_targets:],
                                key=lambda x: -retrace_count[candidate_levels.tolist().index(x)])
    best_lower_targets = sorted(candidate_levels[:num_targets],
                                key=lambda x: -retrace_count[candidate_levels.tolist().index(x)])

    # Plot the paths with the best targets
    plot_with_targets(paths, lower_bound, upper_bound, best_upper_targets, best_lower_targets)

    return best_upper_targets, best_lower_targets

"""CHECKS THE STATUS OF A TRADE, USED IN BACKTEST AND LIVE TEST FUNCTION BELOW"""
def check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction):
    t,o,h,l,c,v = candle
    if direction == 'long':
        if h >= final_target:
            return "hit_final_target"
        elif h >= target_price:
            return "hit_target"
        elif l <= stop_loss:
            return "hit_stop_loss"
        elif h <= target_price and l>=stop_loss:
            return "ongoing"
    else:  # short
        if l <= final_target:
            return "hit_final_target"
        elif l <= target_price:
            return "hit_target"
        elif h >= stop_loss:
            return "hit_stop_loss"
        elif l >= target_price and h<=stop_loss:
            return "ongoing"
    return "continue"

def check_trade_conditions_price(current_price, initial_price, target_price, final_target, stop_loss, direction):

    if direction == 'long':
        if current_price >= final_target:
            return "hit_final_target"
        elif current_price >= target_price:
            return "hit_target"
        elif current_price <= stop_loss:
            return "hit_stop_loss"
        elif current_price <= target_price and current_price>=stop_loss:
            return "ongoing"
    else:  # short
        if current_price <= final_target:
            return "hit_final_target"
        elif current_price <= target_price:
            return "hit_target"
        elif current_price >= stop_loss:
            return "hit_stop_loss"
        elif current_price >= target_price and current_price<=stop_loss:
            return "ongoing"
    return "continue"

"""TEST FUNCTION TO BRING ALL ABOVE TOGETHER AND SHOW IN A GRAPH"""
def test_retracable_targets_through_graph():
    bybit_api_spy = bybit_Client_hosted.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"],
                                             api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
    hours = 1
    LEVERAGE = 30
    COIN = 'BTCUSDT'
    COIN1 = 'BTC/USDT'
    past_data = uiui.fetch_ohlcv(symbol=COIN1, timeframe='1m', hours=6 * hours)
    # Decompose candles to get close prices
    close_prices = [candle[4] for candle in past_data]
    # Calculate historical returns
    returns = np.diff(close_prices) / close_prices[:-1]
    start_time = time.time()
    initial_price = bybit_api_spy.get_future_price(COIN)
    format = len(str(initial_price)) - 2
    print(f"format is {format} based on price {initial_price}")

    # Fetch drift and volatility
    data_for_drift_rate = uiui.fetch_ohlcv(COIN1, '1m', 1 * 24)
    drift_rate = uiui.calculate_drift(data_for_drift_rate)
    volatility = uiui.get_volatility(COIN1)

    S0 = initial_price
    dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
    T = hours * 1 / 24  # Total time (in years)
    N = 1000  # Number of simulations

    simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
    initial_price = simulated_paths[0, 0]  # Assuming initial price is the first value in the paths

    # Calculate best targets
    upper_targets, lower_targets = find_best_targets(simulated_paths, initial_price)

    # Calculate percentages
    long_percentages, short_percentages = calculate_target_percentages(initial_price, upper_targets, lower_targets,
                                                                       LEVERAGE)

    print(f"LONG targets are : {upper_targets} and SHORT targets are : {lower_targets}")
    print(f"LONG PERCENTAGE TARGETS ARE : {long_percentages} AND SHORT PERCENTAGE TARGETS ARE : {short_percentages}")

    return upper_targets, lower_targets, long_percentages, short_percentages


"""MONTE CARLO BASIC BACKTEST FUNCTION"""#TODO: ADD TO BACKTEST COLLECTION


def backtest(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    if past_hours is None:
        print("past hours are none")
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        #print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        #print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        #print(
            #f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:

                if mini_counter % 3 == 0:
                   try:
                       _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                   except Exception as e:
                       counter+=1
                       continue
                elif mini_counter % 3 == 1:
                    try:
                         _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    except Exception as e:
                        counter += 1
                        continue
                else:
                    try:
                        _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                          period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    except Exception as e:
                        counter += 1
                        continue
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])  # Price at the end of each minute
                # status = check_trade_conditions(current_price, initial_price, target_price, final_target, stop_loss,
                #                                 direction)
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
                                                direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases +=1
                        #print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    #print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss" :
                        stop_loss_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    if status == "hit_final_target":
                        full_profit_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl = pnl + middle_target_pnl
                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional hours of data
                #print("Trade still active, requesting additional hours of data...")
                current_date = period_end  # Move to the next period
                time.sleep(5)

            # Move to the next trading period
            current_date = period_end

        # Move to the next period

        current_date = period_end

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period:{start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period:{start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period:{start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    print(f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases+stop_loss_cases+full_profit_cases
    print(f"Statistics --analysis happened on prediction horizon of {hours} hours ahead using {6 if not past_hours else past_hours} past data:\n Total Trades : {total_trades}, --> total fees : {leverage*0.01*2*total_trades}")
    print(f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases/total_trades*100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")

# def backtest_onLoadedDf(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
#     if past_hours is None:
#         print("past hours are none")
#     total_score = 0
#     pnl_per_trade = []
#     cumulative_pnl = []
#     hours_since_start = []
#     stop_loss_cases = 0
#     only_first_target_cases = 0
#     full_profit_cases = 0
#
#
#
#     counter = 0
#
#     while current_date < end_date:
#         counter += 1
#
#         # Fetch data for returns calculation
#         if past_hours is None:
#             past_start = current_date - timedelta(hours=6 * hours)
#         else:
#             past_start = current_date - timedelta(hours=past_hours * hours)
#         past_end = current_date
#
#
#         close_prices = [candle[4] for candle in past_data]
#         returns = np.diff(close_prices) / close_prices[:-1]
#
#         # Set the initial price as the last price from the past data
#         initial_price = close_prices[-1]
#
#         # Perform Monte Carlo Simulation using the returns
#         S0 = initial_price
#         dt = 1 / (60 * 24)
#         T = hours / 24
#         N = 1000
#         simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
#         # print(f"Current PNL = {total_score}%")
#
#         # Determine trend direction and configure the trade
#         direction = determine_trend(simulated_paths)
#         # print(f"Starting trade on {current_date} with direction: {direction}")
#
#         target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
#         # print(
#         # f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")
#
#         # Initialize trade parameters
#         trade_active = True
#         target_hit = False
#         pnl = 0
#         mini_counter = 0
#
#         while trade_active and current_date < end_date:
#             mini_counter += 1
#             period_end = current_date + timedelta(hours=hours)
#
#             try:
#
#
#             for candle in trade_data:
#                 current_price = float(candle[4])  # Price at the end of each minute
#                 # status = check_trade_conditions(current_price, initial_price, target_price, final_target, stop_loss,
#                 #                                 direction)
#                 status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
#                                                 direction)
#
#                 if status in ["hit_final_target", "hit_stop_loss"]:
#                     trade_active = False
#                     if status == "hit_stop_loss" and target_hit:
#                         pnl = ((target_price - initial_price) if direction == 'long' else (
#                                 initial_price - target_price)) / initial_price * 100 * leverage * 0.5
#                         only_first_target_cases += 1
#                         # print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
#                         total_score += pnl
#                         break
#
#                     pnl = ((current_price - initial_price) if direction == 'long' else (
#                             initial_price - current_price)) / initial_price * 100 * leverage
#                     # print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
#                     if status == "hit_stop_loss":
#                         stop_loss_cases += 1
#                         pnl = ((current_price - initial_price) if direction == 'long' else (
#                                 initial_price - current_price)) / initial_price * 100 * leverage
#                     if status == "hit_final_target":
#                         full_profit_cases += 1
#                         pnl = ((current_price - initial_price) if direction == 'long' else (
#                                 initial_price - current_price)) / initial_price * 100 * leverage * 0.5
#                         middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
#                                 initial_price - target_price)) / initial_price * 100 * leverage * 0.5
#                         pnl = pnl + middle_target_pnl
#                     total_score += pnl
#                     pnl_per_trade.append(pnl)
#                     cumulative_pnl.append(total_score)
#                     hours_since_start.append(
#                         (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
#                     break
#
#                 elif status == "hit_target" and not target_hit:
#                     target_hit = True
#                     stop_loss = initial_price  # Move stop-loss to breakeven
#
#             if trade_active:
#                 # If the trade is still active, request additional hours of data
#                 # print("Trade still active, requesting additional hours of data...")
#                 current_date = period_end  # Move to the next period
#                 time.sleep(5)
#
#             # Move to the next trading period
#             current_date = period_end
#
#         # Move to the next period
#
#         current_date = period_end
#
#     # Plot Total PNL per Trade
#     plt.figure(figsize=(10, 6))
#     plt.plot(pnl_per_trade, marker='o')
#     plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
#     plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
#     plt.title(f'Total PNL per Trade--Period:{start_date}')
#     plt.xlabel('Trade Number')
#     plt.ylabel('PNL (%)')
#     plt.grid(True)
#     plt.legend()
#     plt.show()
#
#     # Plot Cumulative PNL over Time
#     plt.figure(figsize=(10, 6))
#     plt.plot(hours_since_start, cumulative_pnl)
#     plt.title(f'Cumulative PNL Over Time--Period:{start_date}')
#     plt.xlabel('Hours Since Start')
#     plt.ylabel('Cumulative PNL (%)')
#     plt.grid(True)
#     plt.show()
#
#     # Plot Density of PNLs
#     plt.figure(figsize=(10, 6))
#     sns.kdeplot(pnl_per_trade, fill=True)
#     plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
#     plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
#     plt.title(f'Density Plot of Trade PNLs --Period:{start_date}')
#     plt.xlabel('PNL (%)')
#     plt.ylabel('Density')
#     plt.legend()
#     plt.grid(True)
#     plt.show()
#
#     print(
#         f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
#     print(f"Total PNL = {total_score}")
#     total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
#     print(
#         f"Statistics --analysis happened on prediction horizon of {hours} hours ahead using {6 if not past_hours else past_hours} past data:\n Total Trades : {total_trades}, --> total fees : {leverage * 0.01 * 2 * total_trades}")
#     print(
#         f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases / total_trades * 100}%")
#     print(
#         f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
#     print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")

def backtest_same_exchange(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    if past_hours is None:
        print("past hours are none")
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    util = utilities(exchange)


    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:


        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date
        try:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        except:
            time.sleep(5)
            print("error fetching")
            continue


        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        #print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        #print(
            #f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except:
                time.sleep(5)
                print("error fetching")
                continue

            for candle in trade_data:
                current_price = float(candle[4])  # Price at the end of each minute
                # status = check_trade_conditions(current_price, initial_price, target_price, final_target, stop_loss,
                #                                 direction)
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
                                                direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases +=1
                        #print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    #print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss" :
                        stop_loss_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    if status == "hit_final_target":
                        full_profit_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl = pnl + middle_target_pnl
                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional hours of data
                #print("Trade still active, requesting additional hours of data...")
                current_date = period_end  # Move to the next period
                time.sleep(5)

            # Move to the next trading period
            current_date = period_end

        # Move to the next period

        current_date = period_end

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period:{start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period:{start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period:{start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    print(f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases+stop_loss_cases+full_profit_cases
    print(f"Statistics --analysis happened on prediction horizon of {hours} hours ahead using {6 if not past_hours else past_hours} past data:\n Total Trades : {total_trades}, --> total fees : {leverage*0.01*2*total_trades}")
    print(f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases/total_trades*100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")


"""SAME AS ABOVE BUT FOR MINUTE FORECASTING"""
def backtest_minutes(start_date, minutes, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    minutes_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.utcnow()
    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        past_start = current_date - timedelta(minutes=6 * minutes)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24 * 60)  # dt is now in minutes
        T = minutes / (24 * 60)
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(minutes=minutes)

            try:
                if mini_counter % 3 == 0:
                    try:
                        _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                         period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    except Exception as e:
                        counter += 1
                        continue
                elif mini_counter % 3 == 1:
                    try:
                        _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                          period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    except Exception as e:
                        counter += 1
                        continue
                else:
                    try:
                        _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                          period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    except Exception as e:
                        counter += 1
                        continue
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])  # Price at the end of each minute
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
                                                direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl
                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    minutes_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 60)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional minutes of data
                print("Trade still active, requesting additional minutes of data...")
                current_date = period_end  # Move to the next period
                time.sleep(5)

            # Move to the next trading period
            current_date = period_end

        # Move to the next period
        current_date = period_end

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Total PNL per Trade')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(minutes_since_start, cumulative_pnl)
    plt.title('Cumulative PNL Over Time')
    plt.xlabel('Minutes Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Density Plot of Trade PNLs')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    print(f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(f"Statistics -- analysis happened on prediction horizon of {minutes} minutes ahead:\n Total Trades : {total_trades}, --> total fees : {leverage*0.01*2*total_trades}")
    print(f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases/total_trades*100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")


"""SAME AS ABOVE BUT NO PRINTS AND LOGS IN A DATABASE"""
def backtest_run_on_db(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, db_path=monteCarlo_db_path):
    # Connect to the SQLite database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()


    total_score = 0
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.utcnow()
    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        past_start = current_date - timedelta(hours=6 * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        #print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        #print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        #print(
            #f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])  # Price at the end of each minute
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
                                                direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        #print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    #print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl = pnl + middle_target_pnl
                    total_score += pnl

                    # Calculate volatility and average volume
                    trades_data, _ = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                    volatility = uiui.calculate_volatility_candles(trades_data)
                    avg_volume = uiui.calculate_avg_volume(trades_data)

                    # Insert trade data into the database
                    cursor.execute("""
                            INSERT INTO trades (DATE, COIN, OPEN, PREDICTION_T, PREDICTION_SL, PREDICTION_M, RESULT_UNLEVERAGED, CLOSE_DATE, VOLATILITY, AVG_VOL)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                              coin1,
                              initial_price,
                              final_target,
                              stop_loss,
                              target_price,
                              pnl / leverage,  # Unleveraged result
                              period_end.strftime('%Y-%m-%dT%H:%M:%SZ'),
                              volatility,
                              avg_volume))

                    conn.commit()

                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional hours of data
                #print("Trade still active, requesting additional hours of data...")
                current_date = period_end  # Move to the next period
                time.sleep(5)

            # Move to the next trading period
            current_date = period_end

        # Move to the next period
        current_date = period_end

    # Close the database connection
    conn.close()

    print(
        f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged PnLs and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(
        f"Statistics -- analysis happened on prediction horizon of {hours} hours ahead:\n Total Trades : {total_trades}, --> total fees : {leverage * 0.01 * 2 * total_trades}")
    print(
        f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases / total_trades * 100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")

"""GETS DATA FROM THE DB AND PLOTS THEM"""
def monteCarlo_graph(start_date, end_date, coin, leverage=1, db_path=monteCarlo_db_path):
    # Connect to the SQLite database
    conn = sqlite3.connect(db_path)

    # Query to fetch trades between the specified start and end date, for a given coin
    query = """
            SELECT DATE, RESULT_UNLEVERAGED
            FROM MC_1hour
            WHERE DATE >= ? AND DATE <= ? AND COIN = ?
            ORDER BY DATE
        """

    cursor = conn.cursor()
    rows = cursor.execute(query, (start_date, end_date, coin)).fetchall()

    # Close the database connection
    conn.close()

    if not rows:
        print("No trades found for the specified parameters.")
        return

    # Split the fetched data into two lists: datetimes and pnls
    datetimes = [row[0] for row in rows]
    pnls = [row[1] for row in rows]

    # Convert start_date to datetime format
    formated_datetimes = [pd.to_datetime(datetime) for datetime in datetimes]

    # Calculate the P&L for each trade based on the leverage
    formated_pnls = [pnl * leverage for pnl in pnls]

    # Calculate cumulative P&L
    cumulative_pnl = pd.Series(formated_pnls).cumsum()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(formated_datetimes, cumulative_pnl, marker='o', color='b')
    plt.title(f'Cumulative PNL Over Time ({coin}, Leverage={leverage})')
    plt.xlabel('Trade Date')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.show()

    # Plot P&L per trade
    plt.figure(figsize=(14, 7))
    plt.bar(range(len(formated_pnls)), formated_pnls, color='g')
    plt.title(f'P&L Per Trade ({coin}, Leverage={leverage})')
    plt.xlabel('Trade Number')
    plt.ylabel('P&L (%)')
    plt.show()

    print(
        f"\n\n\nResults of MonteCarlo trading simulation for {coin} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {cumulative_pnl.iloc[-1]}")
    total_trades = len(formated_pnls)
    print(
        f"Statistics --analysis happened on prediction horizon of {1} hours ahead:\n Total Trades : {total_trades}, --> total fees : {leverage * 0.01 * 2 * total_trades}")
    print("extra statistics lack because i'm bored and can't fix the db to store everything and also bored to calculate trhough what i got back!!! if someone wants to fix it make the db hold case result.")

"""SAME AS BACKTEST BELOW BUT WITHOUT EXTRAS HOURS"""
def backTest_noExtraHours(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    end_date = datetime.utcnow()
    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        past_start = current_date - timedelta(hours=6 * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        period_end = current_date + timedelta(hours=hours)

        while trade_active and current_date < period_end:
            mini_counter += 1

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                print(f"Error fetching data: {e}")
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])  # Price at the end of each minute
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl = pnl + middle_target_pnl
                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active but no target or stop-loss was hit
                print("No target or stop-loss hit. Calculating P&L based on last closing price...")
                pnl = ((current_price - initial_price) if direction == 'long' else (
                        initial_price - current_price)) / initial_price * 100 * leverage
                total_score += pnl
                pnl_per_trade.append(pnl)
                cumulative_pnl.append(total_score)
                hours_since_start.append(
                    (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                print(f"Final P&L based on last closing price: {pnl:.2f}%")

            # Move to the next trading period
            current_date = period_end

    # Plot cumulative P&L over time
    sns.set(style="whitegrid")
    plt.figure(figsize=(14, 7))
    plt.plot(hours_since_start, cumulative_pnl, marker='o', color='b')
    plt.title('Cumulative P&L Over Time')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative P&L (%)')
    plt.show()

    # Plot P&L per trade
    plt.figure(figsize=(14, 7))
    plt.bar(range(len(pnl_per_trade)), pnl_per_trade, color='g')
    plt.title('P&L Per Trade')
    plt.xlabel('Trade Number')
    plt.ylabel('P&L (%)')
    plt.show()

    # Plot trade outcome distribution
    plt.figure(figsize=(10, 6))
    outcomes = ['Stop Loss', 'First Target Only', 'Full Profit']
    counts = [stop_loss_cases, only_first_target_cases, full_profit_cases]
    sns.barplot(x=outcomes, y=counts, palette="muted")
    plt.title('Trade Outcome Distribution')
    plt.xlabel('Outcome')
    plt.ylabel('Number of Cases')
    plt.show()

    print(
        f"\n\n\nResults of MonteCarlo trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(
        f"Statistics -- analysis happened on prediction horizon of {hours} minutes ahead:\n Total Trades : {total_trades}, --> total fees : {leverage * 0.01 * 2 * total_trades}")
    print(
        f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases / total_trades * 100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")


"""MONTE CARLO BADIC LIVE SIMULATION FUNCTION"""
def test_trade(leverage=20):
    bybit_api_spy = bybit_Client_hosted.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"],
                                api_secret=SECRETS["BYBIT_SPY_API_SECRET"])
    hours = 1
    COIN = 'BTCUSDT'
    COIN1 = 'BTC/USDT'
    past_data = uiui.fetch_ohlcv(symbol=COIN1, timeframe='1m', hours=6 * hours)
    close_prices = [candle[4] for candle in past_data]
    returns = np.diff(close_prices) / close_prices[:-1]

    initial_price = float(bybit_api_spy.get_future_price(COIN))  # Ensure float conversion
    S0 = initial_price
    dt = 1 / (60 * 24)
    T = hours * 1 / 24
    N = 1000
    simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)

    # Determine the direction of the trend
    direction = determine_trend(simulated_paths)
    print(f"Determined trend direction: {direction}")

    # Configure the trade
    target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
    print(f"Configured trade: Entry Price = {initial_price} Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")
    print(f"In pct terms: first target : {abs(initial_price-target_price)/initial_price*100*leverage}, final target : {abs(initial_price-final_target)/initial_price*100*leverage}, stop-loss : {-abs(initial_price-stop_loss)/initial_price*100*leverage}")
    trade_active = True
    target_hit = False
    entry_price = initial_price  # This is the price when the trade was initiated

    while trade_active:
        time.sleep(20)  # Check every minute (adjust as needed)
        current_price = float(bybit_api_spy.get_future_price(COIN))  # Ensure float conversion
        print(f"Current Price: {current_price}")

        # Calculate P&L
        if direction == 'long':
            pnl = (current_price - entry_price)/entry_price * 100 * leverage
        elif direction == 'short':
            pnl = (entry_price - current_price)/ entry_price * 100 * leverage
        else:
            pnl = 0



        status = check_trade_conditions(current_price, entry_price, target_price, final_target, stop_loss, direction)
        print(f"Trade Status: {status}, P&L: {pnl}")

        if status in ["hit_final_target", "hit_stop_loss"]:
            trade_active = False

        elif status == "hit_target" and not target_hit:
            target_hit = True
            stop_loss = entry_price  # Move stop-loss to breakeven
        elif status == 'ongoing':continue


    print(f"Trade ended with status: {status}, Final P&L: {pnl}")


"""MONTE CARLO LIVE SIMULATION HOURS"""
def liveTest_hours(api, hours_predict, hours_evt, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20):
    total_score = 0
    total_score_in_hours_end = 0
    pnl_per_trade = []
    pnl_per_trade_supposed_end = []
    cumulative_pnl = []
    cumulative_pnl_supposed_end = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0
    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)


    counter = 0

    start_evt = time.time()


    while time.time() - start_evt < hours_evt*60*60:
        counter += 1

        # Fetch data for returns calculation
        past_data = uiui.fetch_ohlcv(coin1,hours=6*hours_predict)

        close_prices = [candle[4] for candle in past_data]
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours_predict / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on [DATETIME] {datetime.now().strftime("%m/%d/%Y, %H:%M:%S")} with direction: {direction}")

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        target_price = float(target_price)
        final_target = float(final_target)
        stop_loss = float(stop_loss)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        inner_start = time.time()
        time_passed_flag = False

        while trade_active:



            mini_counter += 1

            try:
                current_price = float(api.get_future_price(coin))
            except Exception as e:
                time.sleep(10)
                continue

            if time.time() - inner_start > 60*60*hours_predict and not time_passed_flag:
                current_pnl = (current_price-initial_price)/initial_price*100*leverage if direction == 'long' else -(current_price-initial_price)/initial_price*100*leverage
                print(f"Prediction Horizon [1H] passed, current pnl : {current_pnl}")
                time_passed_flag = True
                pnl_per_trade_supposed_end.append(current_pnl)
                total_score_in_hours_end+=current_pnl
                cumulative_pnl_supposed_end.append(total_score_in_hours_end)



            status = check_trade_conditions_price(current_price, initial_price, target_price, final_target, stop_loss,
                                                direction)

            if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases +=1
                        print(f"Trade ended at [DATETIME] {datetime.now().strftime("%m/%d/%Y, %H:%M:%S")} with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                            initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")
                    if status == "hit_stop_loss" :
                        stop_loss_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    if status == "hit_final_target":
                        full_profit_cases+=1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl = pnl + middle_target_pnl
                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(round(time.time()-start_evt)/60/60)


            elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional hours of data
                #print("Trade still active, requesting additional hours of data...")

                time.sleep(60)





    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Total PNL per Trade')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade_supposed_end, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Total PNL per Trade at forecasatings predictions end')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title('Cumulative PNL Over Time')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()



    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl_supposed_end)
    plt.title('Cumulative PNL Over Time (after forecastings horizons end)')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Density Plot of Trade PNLs')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    print(f"\n\n\nResults of MonteCarlo trading simulation for {coin1}  ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases+stop_loss_cases+full_profit_cases
    print(f"Statistics --analysis happened on prediction horizon of {hours_predict} hours ahead:\n Total Trades : {total_trades}, --> total fees : {leverage*0.01*2*total_trades}")
    print(f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases/total_trades*100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")

def calculate_supertrend(df, atr_period=10, multiplier=3):
    df['atr'] = volta.average_true_range(df['high'], df['low'], df['close'], window=atr_period)
    df['upper_band'] = (df['high'] + df['low']) / 2 + (multiplier * df['atr'])
    df['lower_band'] = (df['high'] + df['low']) / 2 - (multiplier * df['atr'])
    df['supertrend'] = np.nan
    df['supertrend_direction'] = 0

    for i in range(atr_period, len(df)):
        if df['close'].iloc[i-1] <= df['upper_band'].iloc[i-1]:
            df.loc[df.index[i], 'supertrend'] = df['lower_band'].iloc[i]
        else:
            df.loc[df.index[i], 'supertrend'] = df['upper_band'].iloc[i]

        if df['close'].iloc[i] > df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = 1  # Bullish
        elif df['close'].iloc[i] < df['supertrend'].iloc[i]:
            df.loc[df.index[i], 'supertrend_direction'] = -1  # Bearish

    return df

def add_BBBANDS_indicators(df):
    # Bollinger Bands
    bb_indicator = volta.BollingerBands(df['close'])
    df['bb_middle_band'] = bb_indicator.bollinger_mavg()
    df['bb_upper_band'] = bb_indicator.bollinger_hband()
    df['bb_lower_band'] = bb_indicator.bollinger_lband()
    return df

def backtest_with_supertrend(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    aligned_and_successful = 0
    aligned_and_failed = 0
    different_and_successful = 0
    different_and_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        past_start = current_date - timedelta(hours=6 * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Supertrend
        df = calculate_supertrend(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Supertrend direction at entry
        supertrend_direction = df['supertrend_direction'].iloc[-1]
        supertrend_str = 'Bullish' if supertrend_direction == 1 else 'Bearish' if supertrend_direction == -1 else 'Neutral'

        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        if entry_direction == supertrend_direction:
            alignment = 'Aligned'
        else:
            alignment = 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Supertrend at entry: {supertrend_str} ({alignment})")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    if alignment == 'Aligned' and pnl > 0:
                        aligned_and_successful += 1
                    elif alignment == 'Aligned' and pnl <= 0:
                        aligned_and_failed += 1
                    elif alignment == 'Different' and pnl > 0:
                        different_and_successful += 1
                    elif alignment == 'Different' and pnl <= 0:
                        different_and_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append((current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(f"\nResults of MonteCarlo trading simulation with Supertrend analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Supertrend Alignment Statistics
    print(f"\nSupertrend Alignment Stats:")
    print(f"Aligned and Successful: {aligned_and_successful} trades or {aligned_and_successful / total_trades * 100:.2f}%")
    print(f"Aligned and Failed: {aligned_and_failed} trades or {aligned_and_failed / total_trades * 100:.2f}%")
    print(f"Different and Successful: {different_and_successful} trades or {different_and_successful / total_trades * 100:.2f}%")
    print(f"Different and Failed: {different_and_failed} trades or {different_and_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

def backtest_with_bbbands(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    aligned_and_successful = 0
    aligned_and_failed = 0
    different_and_successful = 0
    different_and_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Bollinger Bands
        df = add_BBBANDS_indicators(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Bollinger Bands status at entry
        lower_band = df['bb_lower_band'].iloc[-1]
        upper_band = df['bb_upper_band'].iloc[-1]
        bb_status = 'Above Upper Band' if initial_price > upper_band else 'Below Lower Band' if initial_price < lower_band else 'Within Bands'

        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        if (entry_direction == 1 and initial_price < lower_band) or (entry_direction == -1 and initial_price > upper_band):
            alignment = 'Aligned'
        else:
            alignment = 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Bollinger Bands at entry: {bb_status} ({alignment})")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    if alignment == 'Aligned' and pnl > 0:
                        aligned_and_successful += 1
                    elif alignment == 'Aligned' and pnl <= 0:
                        aligned_and_failed += 1
                    elif alignment == 'Different' and pnl > 0:
                        different_and_successful += 1
                    elif alignment == 'Different' and pnl <= 0:
                        different_and_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append((current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(f"\nResults of Monte Carlo trading simulation with Bollinger Bands analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead using {6 if past_hours else past_hours} past hours of data each time:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Bollinger Bands Alignment Statistics
    print(f"\nBollinger Bands Alignment Stats:")
    print(f"Aligned and Successful: {aligned_and_successful} trades or {aligned_and_successful / total_trades * 100:.2f}%")
    print(f"Aligned and Failed: {aligned_and_failed} trades or {aligned_and_failed / total_trades * 100:.2f}%")
    print(f"Different and Successful: {different_and_successful} trades or {different_and_successful / total_trades * 100:.2f}%")
    print(f"Different and Failed: {different_and_failed} trades or {different_and_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

def backtest_with_bbbands_applied(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    aligned_and_successful = 0
    aligned_and_failed = 0
    different_and_successful = 0
    different_and_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'), past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Bollinger Bands
        df = add_BBBANDS_indicators(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Bollinger Bands status at entry
        lower_band = df['bb_lower_band'].iloc[-1]
        upper_band = df['bb_upper_band'].iloc[-1]
        bb_status = 'Above Upper Band' if initial_price > upper_band else 'Below Lower Band' if initial_price < lower_band else 'Within Bands'

        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        if (entry_direction == 1 and initial_price < lower_band) or (entry_direction == -1 and initial_price > upper_band):
            alignment = 'Aligned'
        else:
            alignment = 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Bollinger Bands at entry: {bb_status} ({alignment})")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'), period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    if alignment == 'Different':
                        print(f"Trade simulated but never entered, because bb bands alignment was {alignment}")
                        trade_active = False
                        hours_since_start.append(
                            (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                        break
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    if alignment == 'Aligned' and pnl > 0:
                        aligned_and_successful += 1
                    elif alignment == 'Aligned' and pnl <= 0:
                        aligned_and_failed += 1
                    elif alignment == 'Different' and pnl > 0:
                        different_and_successful += 1
                    elif alignment == 'Different' and pnl <= 0:
                        different_and_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append((current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(f"\nResults of Monte Carlo trading simulation with Bollinger Bands analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead using {6 if past_hours else past_hours} past hours of data each time:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Bollinger Bands Alignment Statistics
    print(f"\nBollinger Bands Alignment Stats:")
    print(f"Aligned and Successful: {aligned_and_successful} trades or {aligned_and_successful / total_trades * 100:.2f}%")
    print(f"Aligned and Failed: {aligned_and_failed} trades or {aligned_and_failed / total_trades * 100:.2f}%")
    print(f"Different and Successful: {different_and_successful} trades or {different_and_successful / total_trades * 100:.2f}%")
    print(f"Different and Failed: {different_and_failed} trades or {different_and_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()


def add_parsar_indicators(df):
    # Calculate Parabolic SAR
    parsar_indicator = trend.PSARIndicator(df['high'], df['low'], df['close'], step=0.02, max_step=0.2)

    df['psar'] = parsar_indicator.psar()
    return df

def backtest_with_parsar(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    aligned_and_successful = 0
    aligned_and_failed = 0
    different_and_successful = 0
    different_and_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Parabolic SAR
        df = add_parsar_indicators(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Parabolic SAR status at entry
        parsar_value = df['psar'].iloc[-1]
        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        # Check alignment with Parabolic SAR
        if (entry_direction == 1 and initial_price > parsar_value) or (
                entry_direction == -1 and initial_price < parsar_value):
            alignment = 'Aligned'
        else:
            alignment = 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Parabolic SAR at entry: {alignment}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    #strategy applied section
                    # if alignment == 'Different':
                    #     print(f"Trade simulated but never entered, because Parabolic SAR alignment was {alignment}")
                    #     trade_active = False
                    #     hours_since_start.append(
                    #         (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    #     break
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                    initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    if alignment == 'Aligned' and pnl > 0:
                        aligned_and_successful += 1
                    elif alignment == 'Aligned' and pnl <= 0:
                        aligned_and_failed += 1
                    elif alignment == 'Different' and pnl > 0:
                        different_and_successful += 1
                    elif alignment == 'Different' and pnl <= 0:
                        different_and_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(
        f"\nResults of Monte Carlo trading simulation with Parabolic SAR analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(
        f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead using {6 if past_hours else past_hours} past hours of data each time:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(
        f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Parabolic SAR Alignment Statistics
    print(f"\nParabolic SAR Alignment Stats:")
    print(
        f"Aligned and Successful: {aligned_and_successful} trades or {aligned_and_successful / total_trades * 100:.2f}%")
    print(f"Aligned and Failed: {aligned_and_failed} trades or {aligned_and_failed / total_trades * 100:.2f}%")
    print(
        f"Different and Successful: {different_and_successful} trades or {different_and_successful / total_trades * 100:.2f}%")
    print(f"Different and Failed: {different_and_failed} trades or {different_and_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    return total_score, total_trades

def backtest_with_parsar_bb(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    parsar_bb_aligned_successful = 0
    parsar_bb_aligned_failed = 0
    parsar_bb_diff_successful = 0
    parsar_bb_diff_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Parabolic SAR and Bollinger Bands
        df = add_parsar_indicators(df)
        df = add_BBBANDS_indicators(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Parabolic SAR and BB Bands status at entry
        parsar_value = df['psar'].iloc[-1]
        bb_middle_band = df['bb_middle_band'].iloc[-1]
        bb_upper_band = df['bb_upper_band'].iloc[-1]
        bb_lower_band = df['bb_lower_band'].iloc[-1]

        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        # Check alignment with Parabolic SAR
        parsar_alignment = 'Aligned' if (entry_direction == 1 and initial_price > parsar_value) or (
                entry_direction == -1 and initial_price < parsar_value) else 'Different'

        # Check alignment with BB Bands
        bb_alignment = 'Aligned' if (entry_direction == 1 and initial_price < bb_middle_band) or (
                entry_direction == -1 and initial_price > bb_middle_band) else 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Parabolic SAR at entry: {parsar_alignment}, BB Bands at entry: {bb_alignment}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                    initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    # Check combined alignment
                    combined_alignment = parsar_alignment + ' & ' + bb_alignment
                    if combined_alignment == 'Aligned & Aligned' and pnl > 0:
                        parsar_bb_aligned_successful += 1
                    elif combined_alignment == 'Aligned & Aligned' and pnl <= 0:
                        parsar_bb_aligned_failed += 1
                    elif combined_alignment == 'Different & Different' and pnl > 0:
                        parsar_bb_diff_successful += 1
                    elif combined_alignment == 'Different & Different' and pnl <= 0:
                        parsar_bb_diff_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(
        f"\nResults of Monte Carlo trading simulation with Parabolic SAR and BB Bands analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(
        f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead using {6 if past_hours else past_hours} past hours of data each time:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(
        f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Parabolic SAR and BB Bands Alignment Statistics
    print(f"\nParabolic SAR and BB Bands Alignment Stats:")
    print(
        f"Aligned & Aligned and Successful: {parsar_bb_aligned_successful} trades or {parsar_bb_aligned_successful / total_trades * 100:.2f}%")
    print(f"Aligned & Aligned and Failed: {parsar_bb_aligned_failed} trades or {parsar_bb_aligned_failed / total_trades * 100:.2f}%")
    print(
        f"Different & Different and Successful: {parsar_bb_diff_successful} trades or {parsar_bb_diff_successful / total_trades * 100:.2f}%")
    print(f"Different & Different and Failed: {parsar_bb_diff_failed} trades or {parsar_bb_diff_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    return total_score, total_trades


def backtest_with_parsar_applied(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20, end_date=None, past_hours=None):
    total_score = 0
    pnl_per_trade = []
    cumulative_pnl = []
    hours_since_start = []
    stop_loss_cases = 0
    only_first_target_cases = 0
    full_profit_cases = 0

    aligned_and_successful = 0
    aligned_and_failed = 0
    different_and_successful = 0
    different_and_failed = 0

    exchange = ccxt.binance()
    exchange1 = ccxt.mexc()
    exchange2 = ccxt.bybit()
    util = utilities(exchange)
    util1 = utilities(exchange1)
    util2 = utilities(exchange2)

    current_date = datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')
    if end_date is None:
        end_date = datetime.utcnow()
    else:
        end_date = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%SZ')

    counter = 0

    while current_date < end_date:
        counter += 1

        # Fetch data for returns calculation
        if past_hours is None:
            past_start = current_date - timedelta(hours=6 * hours)
        else:
            past_start = current_date - timedelta(hours=past_hours * hours)
        past_end = current_date

        if counter % 3 == 0:
            _, past_data = util.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                            past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        elif counter % 3 == 1:
            _, past_data = util1.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            _, past_data = util2.fetch_ohlcv(coin1, timeframe, past_start.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                             past_end.strftime('%Y-%m-%dT%H:%M:%SZ'))

        df = pd.DataFrame(past_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # Calculate Parabolic SAR
        df = add_parsar_indicators(df)

        close_prices = df['close'].values
        returns = np.diff(close_prices) / close_prices[:-1]

        # Set the initial price as the last price from the past data
        initial_price = close_prices[-1]

        # Perform Monte Carlo Simulation using the returns
        S0 = initial_price
        dt = 1 / (60 * 24)
        T = hours / 24
        N = 1000
        simulated_paths = monte_carlo_simulation(S0, dt, T, N, returns)
        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = determine_trend(simulated_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        # Get Parabolic SAR status at entry
        parsar_value = df['psar'].iloc[-1]
        if direction == 'long':
            entry_direction = 1
        else:
            entry_direction = -1

        # Check alignment with Parabolic SAR
        if (entry_direction == 1 and initial_price > parsar_value) or (
                entry_direction == -1 and initial_price < parsar_value):
            alignment = 'Aligned'
        else:
            alignment = 'Different'

        target_price, final_target, stop_loss = configure_trade(simulated_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

        print(f"Parabolic SAR at entry: {alignment}")

        # Initialize trade parameters
        trade_active = True
        target_hit = False
        pnl = 0
        mini_counter = 0

        while trade_active and current_date < end_date:
            mini_counter += 1
            period_end = current_date + timedelta(hours=hours)

            try:
                if mini_counter % 3 == 0:
                    _, trade_data = util.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                     period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                elif mini_counter % 3 == 1:
                    _, trade_data = util1.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
                else:
                    _, trade_data = util2.fetch_ohlcv(coin1, timeframe, current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                                      period_end.strftime('%Y-%m-%dT%H:%M:%SZ'))
            except Exception as e:
                time.sleep(2)
                continue

            for candle in trade_data:
                current_price = float(candle[4])
                status = check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss, direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    #TODO:strategy applied section\

                    if alignment == 'Different':
                        print(f"Trade simulated but never entered, because Parabolic SAR alignment was {alignment}")
                        trade_active = False
                        hours_since_start.append(
                            (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                        break
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases += 1
                        print(f"Trade ended with status: {status}, after hitting first target. Final P&L: {pnl:.2f}%")
                        total_score += pnl
                        break

                    pnl = ((current_price - initial_price) if direction == 'long' else (
                                initial_price - current_price)) / initial_price * 100 * leverage
                    print(f"Trade ended with status: {status}, Final P&L: {pnl:.2f}%")

                    if status == "hit_stop_loss":
                        stop_loss_cases += 1
                    if status == "hit_final_target":
                        full_profit_cases += 1
                        pnl = ((current_price - initial_price) if direction == 'long' else (
                                    initial_price - current_price)) / initial_price * 100 * leverage * 0.5
                        middle_target_pnl = ((target_price - initial_price) if direction == 'long' else (
                                    initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        pnl += middle_target_pnl

                    if alignment == 'Aligned' and pnl > 0:
                        aligned_and_successful += 1
                    elif alignment == 'Aligned' and pnl <= 0:
                        aligned_and_failed += 1
                    elif alignment == 'Different' and pnl > 0:
                        different_and_successful += 1
                    elif alignment == 'Different' and pnl <= 0:
                        different_and_failed += 1

                    total_score += pnl
                    pnl_per_trade.append(pnl)
                    cumulative_pnl.append(total_score)
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                print("Trade still active, requesting additional hours of data...")
                current_date = period_end
                time.sleep(5)

            current_date = period_end

        current_date = period_end

    # Print Statistics
    print(
        f"\nResults of Monte Carlo trading simulation with Parabolic SAR analysis for {coin1} from {start_date} till now ({leverage}x leverage):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases + stop_loss_cases + full_profit_cases
    print(
        f"Statistics -- Analysis over a prediction horizon of {hours} hours ahead using {6 if past_hours else past_hours} past hours of data each time:")
    print(f"Total Trades: {total_trades}, Total fees: {leverage * 0.01 * 2 * total_trades}%")
    print(
        f"Hit only one Target: {only_first_target_cases} trades or {only_first_target_cases / total_trades * 100:.2f}%")
    print(f"Hit both Targets: {full_profit_cases} trades or {full_profit_cases / total_trades * 100:.2f}%")
    print(f"Hit Stop Loss: {stop_loss_cases} trades or {stop_loss_cases / total_trades * 100:.2f}%")

    # Parabolic SAR Alignment Statistics
    print(f"\nParabolic SAR Alignment Stats:")
    print(
        f"Aligned and Successful: {aligned_and_successful} trades or {aligned_and_successful / total_trades * 100:.2f}%")
    print(f"Aligned and Failed: {aligned_and_failed} trades or {aligned_and_failed / total_trades * 100:.2f}%")
    print(
        f"Different and Successful: {different_and_successful} trades or {different_and_successful / total_trades * 100:.2f}%")
    print(f"Different and Failed: {different_and_failed} trades or {different_and_failed / total_trades * 100:.2f}%")

    # Plot Total PNL per Trade
    plt.figure(figsize=(10, 6))
    plt.plot(pnl_per_trade, marker='o')
    plt.axhline(y=300, color='g', linestyle='--', label='+300 Level')
    plt.axhline(y=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Total PNL per Trade--Period: {start_date}')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title(f'Cumulative PNL Over Time--Period: {start_date}')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title(f'Density Plot of Trade PNLs --Period: {start_date}')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    return total_score, total_trades







