import time
from Futures_Statistics.Clients import bybit_Client_hosted
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
util = utilities(ccxt.binance())
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
def calculate_difference(diff_prices):
    # Calculate the difference between the last two prices
    if len(diff_prices) >= 3:
        #print("Dividing {} by {}".format(diff_prices[-1], diff_prices[-2]))
        try:
            return float(diff_prices[-1])/float(diff_prices[-2])
        except ZeroDivisionError:
            return float(diff_prices[-1]) / (float(diff_prices[-2]) +0.1)

    else:
        return None


def calculate_acceleration(differences):
    # Calculate acceleration based on differences
    if len(differences) >= 2:
        try:
            #print("Dividing {} by {}".format(differences[-1],differences[-2]))
            return float(differences[-1])/float(differences[-2])
        except ZeroDivisionError:
            return float(differences[-1]) / (float(differences[-2])+0.01)
    else:
        return None


def print_prices_diffs_acceleration(prices, differences, accelerations):
    # Print prices
    print("Prices: ", end="")
    for price in prices:
        print("{:.2f}".format(price).ljust(8), end="  ")
    print()

    # Print differences
    print("Differences: ", end="")
    for diff in differences:
        print("{:.2f}".format(diff).ljust(8), end="  ")
    print()

    # Print accelerations
    print("Accelerations: ", end="")
    for acceleration in accelerations:
        print("{:.2f}".format(acceleration).ljust(8), end="  ")
    print()




def main():
    print("started")
    going_for_profit = False
    # Initialize API instances
    symbol = 'APT/USDT'
    timeframe = '1m'

    start_date = '2024-09-01 00:00:00'
    end_date = '2024-09-30 00:00:00'
    df = mdfc.get_ohlcv_data(symbol, start_date, end_date)

    prices = list()
    diffs = list()
    accs = list()
    long_detector = True
    short_detector = True
    total_profits = 0
    total_losses = 0

    for index, row in df.iterrows():
        open_price = row['close']
        long_closing_price = open_price
        short_closing_price = open_price
        going_for_profit = False

        for index, row in df.iterrows():
            live_price = row['close']
            prices.append(live_price)

            if len(prices) >= 3:
                difference = calculate_difference(prices)
                if difference is not None:
                    diffs.append(difference)
                    print("derivative ratio:{}".format(difference))

                    if len(diffs) >= 2:
                        acceleration = calculate_acceleration(diffs)
                        print("Current Acceleration:", acceleration)
                        accs.append(acceleration)

                        if acceleration >= 2 and not going_for_profit:
                            going_for_profit = True

                        if acceleration <= 0.5 and going_for_profit:
                            if short_detector and not long_detector:
                                short_closing_price = live_price
                                print("exiting")
                                break
                            elif long_detector and not short_detector:
                                long_closing_price = live_price
                                print("exiting")
                                break
                            elif long_detector and short_detector:
                                print("fail")

                        if acceleration > 1 and going_for_profit:
                            print("Closing short position and keeping long position")
                            short_detector = False
                            short_closing_price = live_price
                            going_for_profit = True

                        elif acceleration < 1 and going_for_profit:
                            print("Closing long position and keeping short position")
                            long_detector = True
                            long_closing_price = live_price
                            going_for_profit = False
                    else:
                        print("none acceleration")
                else:
                    print("none derivative")

            time.sleep(3)  # Sleep for half a second

        lpnl = (long_closing_price - open_price) / open_price * 100
        spnl = (short_closing_price - open_price) / open_price * 100
        print("Opened both at {}, long closed at {} with pnl {} and short at {} with pnl at {}".format(open_price,
                                                                                                       long_closing_price,
                                                                                                       lpnl,
                                                                                                       short_closing_price,
                                                                                                       spnl))

        if lpnl > 0:
            total_profits += lpnl
        else:
            total_losses += lpnl

        if spnl > 0:
            total_profits += spnl
        else:
            total_losses += spnl

    print("Total Profits: {}".format(total_profits))
    print("Total Losses: {}".format(total_losses))


if __name__ == "__main__":
    main()
