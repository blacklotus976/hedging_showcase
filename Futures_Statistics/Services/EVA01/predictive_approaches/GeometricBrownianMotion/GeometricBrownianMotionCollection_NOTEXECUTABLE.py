from datetime import datetime, timedelta
import time
import seaborn as sns
import ccxt
import numpy as np
from matplotlib import pyplot as plt
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Services.EVA01.predictive_approaches.MonteCarlo import MonteCarloCollection_NOTEXECUTABLE as mc
from Futures_Statistics.Tests.BackTesting.BackTestingService import  utilities

"""GEOMETRIC BROWNIAN MOTION DECLARATION"""
def simulate_gbm(S0, mu, sigma, dt, T, N):
    start_process = time.perf_counter()
    M = int(T / dt)
    S = np.zeros((M + 1, N))
    S[0] = S0
    for t in range(1, M + 1):
        dW = np.random.normal(0, np.sqrt(dt), N)
        S[t] = S[t - 1] * np.exp((mu - 0.5 * sigma ** 2) * dt + sigma * dW)
    duration = time.perf_counter() - start_process
    return S

def backtest(start_date, hours, coin='BTCUSDT', coin1='BTC/USDT', timeframe='1m', leverage=20):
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

        data_for_drift_rate = uiui.fetch_ohlcv(coin1, timeframe, 1 * 24)
        drift_rate = uiui.calculate_drift(data_for_drift_rate)
        volatility = uiui.get_volatility(coin1)

        dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
        T = hours * 1 / 24  # Total time (1 hour) in years
        N = 1000  # Number of paths
        start = time.time()
        price_paths = simulate_gbm(S0=initial_price, mu=drift_rate, sigma=volatility, dt=dt, T=T, N=N)


        print(f"Current PNL = {total_score}%")

        # Determine trend direction and configure the trade
        direction = mc.determine_trend(price_paths)
        print(f"Starting trade on {current_date} with direction: {direction}")

        target_price, final_target, stop_loss = mc.configure_trade(price_paths, initial_price, direction)
        print(
            f"Configured trade: Entry Price = {initial_price}, Target Price = {target_price}, Final Target = {final_target}, Stop Loss = {stop_loss}")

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
                status = mc.check_trade_conditions(candle, initial_price, target_price, final_target, stop_loss,
                                                direction)

                if status in ["hit_final_target", "hit_stop_loss"]:
                    trade_active = False
                    if status == "hit_stop_loss" and target_hit:
                        pnl = ((target_price - initial_price) if direction == 'long' else (
                                initial_price - target_price)) / initial_price * 100 * leverage * 0.5
                        only_first_target_cases +=1
                        print(f"Trade ended with status: {status}, after hitting first target Final P&L: {pnl:.2f}%")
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
                    hours_since_start.append(
                        (current_date - datetime.strptime(start_date, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600)
                    break

                elif status == "hit_target" and not target_hit:
                    target_hit = True
                    stop_loss = initial_price  # Move stop-loss to breakeven

            if trade_active:
                # If the trade is still active, request additional hours of data
                print("Trade still active, requesting additional hours of data...")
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
    plt.title('Total PNL per Trade-GBM')
    plt.xlabel('Trade Number')
    plt.ylabel('PNL (%)')
    plt.grid(True)
    plt.legend()
    plt.show()

    # Plot Cumulative PNL over Time
    plt.figure(figsize=(10, 6))
    plt.plot(hours_since_start, cumulative_pnl)
    plt.title('Cumulative PNL Over Time -GBM')
    plt.xlabel('Hours Since Start')
    plt.ylabel('Cumulative PNL (%)')
    plt.grid(True)
    plt.show()

    # Plot Density of PNLs
    plt.figure(figsize=(10, 6))
    sns.kdeplot(pnl_per_trade, fill=True)
    plt.axvline(x=300, color='g', linestyle='--', label='+300 Level')
    plt.axvline(x=-300, color='r', linestyle='--', label='-300 Level')
    plt.title('Density Plot of Trade PNLs-GBM')
    plt.xlabel('PNL (%)')
    plt.ylabel('Density')
    plt.legend()
    plt.grid(True)
    plt.show()

    print(f"\n\n\nResults of GeometricBrownianMotion trading simulation for {coin1} from {start_date} till now ({leverage} times leveraged pnls and fees):")
    print(f"Total PNL = {total_score}")
    total_trades = only_first_target_cases+stop_loss_cases+full_profit_cases
    print(f"Statistics --analysis happened on prediction horizon of {hours} hours ahead:\n Total Trades : {total_trades}, --> total fees : {leverage*0.01*2*total_trades}")
    print(f"Hit only one Target : {only_first_target_cases} out of {total_trades} or {only_first_target_cases/total_trades*100}%")
    print(f"Hit both Targets : {full_profit_cases} out of {total_trades} or {full_profit_cases / total_trades * 100}%")
    print(f"Hit Stop Loss : {stop_loss_cases} out of {total_trades} or {stop_loss_cases / total_trades * 100}%")

# backtest("2023-01-01T00:00:00Z",1)
def plot_gbm_simulation(S, S0, title="Geometric Brownian Motion Simulation", confidence_interval=True):
    plt.figure(figsize=(12, 6))

    # Plot all paths
    for i in range(S.shape[1]):
        plt.plot(S[:, i], color='lightblue', alpha=0.5)

    # Plot confidence intervals if requested
    if confidence_interval:
        lower_bound = np.percentile(S, 25, axis=1)
        upper_bound = np.percentile(S, 75, axis=1)
        plt.plot(lower_bound, color='red', label='25th Percentile (Lower Bound)', linewidth=2)
        plt.plot(upper_bound, color='green', label='75th Percentile (Upper Bound)', linewidth=2)
        plt.fill_between(range(S.shape[0]), lower_bound, upper_bound, color='yellow', alpha=0.2,
                         label='Confidence Interval (25-75th Percentile)')

    # Plot the initial price
    plt.axhline(S0, color='black', linestyle='--', label=f'Initial Price: {S0}', linewidth=2)

    # Title and labels
    plt.title(title)
    plt.xlabel('Time Steps')
    plt.ylabel('Price')
    plt.legend()
    plt.show()


# if __name__ == "__main__":
#
#
#
#     data_for_drift_rate = uiui.fetch_ohlcv('BTC/USDT', '1m', 1 * 24)
#     close = data_for_drift_rate[len(data_for_drift_rate) - 1][4]
#     drift_rate = uiui.calculate_drift(data_for_drift_rate)
#     volatility = uiui.get_volatility('BTC/USDT')
#     initial_price = close
#     hours = 1
#     dt = 1 / (60 * 24)  # Time step (in years) for minute-level data
#     T = hours * 1 / 24  # Total time (1 hour) in years
#     N = 1000  # Number of paths
#     start = time.time()
#     price_paths = simulate_gbm(S0=initial_price, mu=drift_rate, sigma=volatility, dt=dt, T=T, N=N)
#
#
#
#     # Plot the results
#     plot_gbm_simulation(price_paths, initial_price, title="GBM Simulation with Confidence Interval (Hourly Data)")
