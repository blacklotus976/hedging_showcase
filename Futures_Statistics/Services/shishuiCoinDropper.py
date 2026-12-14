import time
from Futures_Statistics.Services import UiUiTheAnalyser

"""THIS FUNCTION SELECTS THE MOST SUITABLE COIN ON A GIVEN COIN LIST
        GENAUER GESAGT:CHECKS IF AVG UP AND AVG DOWN ARE CLOSE (EXTREME TREND NOT HAPPENING)
                    SCORES/EVALUATES A COIN BASED ON RETRACEMENT INDEX
                    ADDS +100 BONUS IF THE AVG UP AND AVG DOWN (ALREADY CHECKED IF CLOSE) ARE ABOVE 0.1 INDICATING A CRAZY UPDOWN BEHAVIOUR
        RETURNS THE BEST COIN, OR SLEEPS FOR 5 MINUTES AND GOES AGAIN (CALLS HIMSELF --HIM AS HE IS SHISHUI!)

"""
def select_coin(coin_list, timeframe, past_hours):
    selected_coin = None
    max_score = -100
    best_avg_up = None
    best_avg_down = None
    best_status = None

    for coin in coin_list:
        symbol = coin.replace(' ', '').replace('/', '')

        # Fetch OHLCV data and calculate averages
        average_up, average_down, df = UiUiTheAnalyser.calculate_average_up_down(coin, timeframe, past_hours)

        if average_up is not None and average_down is not None:
            # Criteria 1: Average Up close to Average Down
            if abs(average_up - average_down) < 0.01:

                # Criteria 2: High Retracement Index (>150)
                high_retracement_index , low_retracement_index = UiUiTheAnalyser.retracement_index_nologs(symbol, 1, '1m')
                if high_retracement_index > 150:
                    score = high_retracement_index
                    # Criteria 3: Significant Movement (adjust threshold as needed)
                    if abs(average_up) > 0.1 or abs(average_down) > 0.1:

                        score = score + 100*abs(average_down - average_up)

                    score = score + abs(average_up - average_down) * 100
                    coin_status = UiUiTheAnalyser.check_coin_status(coin)
                    if "Live, Active with High Volume, Significant Movement" in coin_status:
                        # Select coin with highest score
                        score = score + 100

                    if score > max_score:
                            max_score = score
                            selected_coin = coin
                            best_status = coin_status
                            best_avg_up = average_up
                            best_avg_down = average_down

    if selected_coin == None:
        print("its a bad time to find a coin, retrying in 5")
        time.sleep(300)
        return select_coin(coin_list, timeframe, past_hours)
    else:
            return selected_coin, max_score, best_status, best_avg_up, best_avg_down