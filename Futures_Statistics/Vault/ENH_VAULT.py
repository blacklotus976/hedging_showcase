from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import binance_Client
from Futures_Statistics.Tests import weighted_combs
import matplotlib.pyplot as plt
import time
from datetime import datetime
from Futures_Statistics.Tests import baackTestingForLevSet
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
mexc_api = mexC_Client.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
mexc_api = mexC_Client.MexcPublic
binapi = binance_Client


def ENH_EEA(symbol, leverage,    duration_hours = 3):
    # TODO : basic Initial ENH EEA, no extra attributes
    #parameters for plots


    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    extreme_cases_counter = 0
    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60



    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            print("fees realized")
            profits=profits-0.6
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))

                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))

                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 4
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - 25))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        ltp2 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 3
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        ltp3 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 2
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing

                        continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount / 4
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - 25))
                        short_amount = short_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        stp2 = True
                        short_realizing = -(pnl / 100) * short_amount / 3
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl,
                            short_realizing,
                            -short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        stp3 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount / 2
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            short_realizing,
                            short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None
def ENH_EEA_leveraged(symbol, leverage,    duration_hours = 3):
    # TODO : basic Initial ENH EEA, no extra attributes
    takeouts = [25,25,25,25]
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    extreme_cases_counter = 0
    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            if cases_counter % 5 == 0 and cases_counter != 0:

                max = - 100
                index = leverage
                print("done {} trades, changing lev".format(cases_counter))
                print("\nlev changing logs:\n")
                print("=========================================")
                for i in range(40):
                    test = baackTestingForLevSet.ENH_EEA_backTesting(list_for_lev_testing, i, takeouts)
                    if test > max:
                        max = test
                        index = i
                # list_for_lev_testing.clear()
                print("lev changing logs:\n")
                print("changing lev from {} to {}".format(leverage, index))
                leverage = index
                print("=========================================\n")
            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            print("fees realized")
            profits=profits-0.6
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 4
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - 25))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        ltp2 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 3
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        ltp3 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * 2 /3 #TDO REVERT /2
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing

                        continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount / 4
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - 25))
                        short_amount = short_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        stp2 = True
                        short_realizing = -(pnl / 100) * short_amount / 3
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl,
                            short_realizing,
                            -short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        stp3 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * 2 /3 #todo revert /2
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            short_realizing,
                            short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None

def ENH_EEA_STC(symbol, leverage, duration_hours = 2):

    #TODO: THIS USES SKIPPED TARGET CONTROL
            print("Logs for {} using LEV: {}\n".format(symbol,leverage))
            opened_hedge = False
            trading_amount = 100
            ltp1 = False
            ltp2 = False
            ltp3 = False
            stp1 = False
            stp2 = False
            stp3 = False
            extreme_cases_counter = 0
            cases_counter = 0
            profits = 0
            start_time = time.time() #time at now

            duration_seconds = duration_hours * 60 * 60
            list_for_lev_testing = list()
            # Run the loop
            while time.time() - start_time < duration_seconds:
                if opened_hedge == False:
                    print("fees realized")
                    profits=profits - 0.6
                    cases_counter += 1
                    print("TOTAL PROFITS : {}".format(profits))
                    open_price = float(bybit_api.get_future_price(symbol))
                    ltp1 = False
                    ltp2 = False
                    ltp3 = False
                    stp1 = False
                    stp2 = False
                    stp3 = False
                    long_amount = trading_amount
                    short_amount = trading_amount
                    opened_hedge = True
                    hedge_profit = 0
                    print("NHs' Logs:\n")
                    print("==============\n")
                    profits=profits-0.6
                    now = datetime.now()

                    current_time = now.strftime("%H:%M:%S")
                    print("open time = {}".format(current_time))
                    print("open price: {}".format(open_price))
                    print("fees realized")

                else:
                    # get live price
                    current_price = float(bybit_api.get_future_price(symbol))
                    # calculate leveraged pnl
                    pnl = (current_price - open_price) / open_price * 100 * leverage
                    # optional : show pnl, for tests
                    # print("pnl is : {}".format(pnl))


                    if pnl > 0:

                        if stp1 == True:  # if returning from an already winning short position, close
                            short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                            long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                    short_realizing,
                                    long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                            profits = profits + short_realizing + long_realizing  # log them
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("==============\n")

                            opened_hedge = False  # we are about to close this trade
                            continue
                        if pnl < 5:
                            if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing

                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                        long_realizing, short_realizing))
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                                print("Hedge ended! stats:\n")
                                print("total: {}".format(hedge_profit))
                                print("==============\n")

                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue
                        if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                            if ltp3 == True:  # eea close

                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                        long_realizing, short_realizing))
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                                print("Hedge ended! stats:\n")
                                print("total: {}".format(hedge_profit))
                                print("==============\n")
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                            if ltp1 == False:
                                ltp1 = True  # target hit
                                long_realizing = (pnl / 100) * long_amount / 4
                                print("\ncurrent price : {}".format(current_price))
                                print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    pnl, long_realizing, long_amount * pnl / 100, long_amount - 25))
                                long_amount = long_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing
                                continue

                        if pnl > 10 and pnl < 15:

                            if ltp2 == False:  # we hit second long tp
                                if ltp1 == False:
                                    ltp1 = True
                                    ltp2 = True  # target hit
                                    long_realizing = (pnl / 100) * long_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print(
                                        "Long target 2 hit without previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                            pnl,
                                            long_realizing,
                                            long_amount * pnl / 100,
                                            long_amount-50))
                                    long_amount = long_amount - 50  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing
                                    continue
                                else:
                                    ltp2 = True  # target hit
                                    long_realizing = (pnl / 100) * long_amount / 3
                                    print("\ncurrent price : {}".format(current_price))
                                    print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount))
                                    long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing
                                    continue




                        if pnl > 15 and pnl < 20:
                            if ltp3 == False:  # we hit third long tp
                                if ltp2 == False:
                                    if ltp1 == False:
                                        ltp2 = True
                                        ltp1 = True
                                        ltp3 = True  # target hit
                                        long_realizing = (pnl / 100) * long_amount * 3 /4
                                        print("\ncurrent price : {}".format(current_price))
                                        print(
                                            "Long target 3 hit without any previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                                pnl,
                                                long_realizing,
                                                long_amount * pnl / 100,
                                                long_amount-75))
                                        long_amount = long_amount - 75  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + long_realizing
                                        hedge_profit = hedge_profit + long_realizing
                                        continue
                                    else:
                                        ltp2 = True
                                        ltp1 = True
                                        ltp3 = True  # target hit
                                        long_realizing = (pnl / 100) * long_amount * 2 / 3
                                        print("\ncurrent price : {}".format(current_price))
                                        print(
                                            "Long target 3 hit without previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                                pnl,
                                                long_realizing,
                                                long_amount * pnl / 100,
                                                long_amount - 50))
                                        long_amount = long_amount - 50  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + long_realizing
                                        hedge_profit = hedge_profit + long_realizing
                                        continue
                                else:
                                    ltp3 = True  # target hit
                                    long_realizing = (pnl / 100) * long_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount))
                                    long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing
                                    continue

                        if pnl >= 20:  # worst case, f it we roll failled miserably
                            print("\ncurrent price : {}".format(current_price))
                            print("Worst case scenario!")
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                            hedge_profit = hedge_profit + long_realizing + short_realizing
                            profits = profits + long_realizing + short_realizing
                            extreme_cases_counter += 1
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("==============\n")
                            opened_hedge = False
                            continue

                    if pnl < 0:

                        if ltp1 == True:  # position has wins from long and eea closes us
                            short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                            long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                    short_realizing,
                                    long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                            profits = profits + short_realizing + long_realizing  # log them
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("==============\n")

                            opened_hedge = False  # we are about to close this trade
                            continue

                        if pnl > -5:
                            if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = - (pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                        long_realizing, short_realizing))
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                                print("Hedge ended! stats:\n")
                                print("total: {}".format(hedge_profit))
                                print("==============\n")

                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue



                        if pnl < -5 and pnl >= -10:
                            if stp3 == True:  # eea close
                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                        long_realizing, short_realizing))
                                hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                                print("Hedge ended! stats:\n")
                                print("total: {}".format(hedge_profit))
                                print("==============\n")

                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                            if stp1 == False:
                                stp1 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount / 4
                                print("\ncurrent price : {}".format(current_price))
                                print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl, short_realizing, short_amount * -pnl / 100, short_amount - 25))
                                short_amount = short_amount - 25  # reMoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue


                        if pnl < -10 and pnl > -15:


                            if stp2 == False:
                                if stp1 == False:
                                    stp1=True
                                    stp2 = True
                                    short_realizing = -(pnl / 100) * short_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print(
                                        "Short target 2 hit without previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                            -pnl,
                                            short_realizing,
                                            -short_amount * pnl / 100,
                                            short_amount - 50))
                                    short_amount = short_amount - 50  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                                else:
                                    stp2 = True
                                    short_realizing = -(pnl / 100) * short_amount / 3
                                    print("\ncurrent price : {}".format(current_price))
                                    print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        -pnl,
                                        short_realizing,
                                        -short_amount * pnl / 100,
                                        short_amount - 25))
                                    short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                        if pnl < -15 and pnl > -20:
                            if stp3 == False:  # we hit third SHORT tp
                                if stp2 == False:
                                    if stp1 == False:
                                        stp2= True
                                        stp1 = True
                                        stp3 = True  # target hit
                                        short_realizing = - (pnl / 100) * short_amount * 3 / 4
                                        print("\ncurrent price : {}".format(current_price))
                                        print(
                                            "Short target 3 hit without any previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                                -pnl,
                                                short_realizing,
                                                short_amount * pnl / 100,
                                                short_amount - 75))
                                        short_amount = short_amount - 75  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + short_realizing
                                        hedge_profit = hedge_profit + short_realizing
                                        continue

                                    else:
                                        stp2 = True
                                        stp3 = True  # target hit
                                        short_realizing = - (pnl / 100) * short_amount * 2 / 3
                                        print("\ncurrent price : {}".format(current_price))
                                        print(
                                            "Short target 3 hit without previous with pnl {}, realized {} from roi {} and continued with {}".format(
                                                -pnl,
                                                short_realizing,
                                                short_amount * pnl / 100,
                                                short_amount - 50))
                                        short_amount = short_amount - 50  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                        profits = profits + short_realizing
                                        hedge_profit = hedge_profit + short_realizing
                                        continue

                                else:
                                    stp3 = True  # target hit
                                    short_realizing = - (pnl / 100) * short_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        -pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - 25))
                                    short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                        if pnl <= -20:
                            print("\ncurrent price : {}".format(current_price))
                            print("Worst case scenario!")
                            short_realizing = -(pnl / 100) * short_amount
                            long_realizing = (pnl / 100) * long_amount
                            print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                            hedge_profit = hedge_profit + long_realizing + short_realizing
                            profits = profits + long_realizing + short_realizing
                            extreme_cases_counter += 1
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("==============\n")
                            opened_hedge = False
                            continue

            print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
                    cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                         extreme_cases_counter / cases_counter * 100))
            print("after all: we got total profit of {}".format(profits))
            return None



def ENH_EEA_custom_takeouts_no_lev(symbol, leverage,  takeouts,  duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    extreme_cases_counter = 0
    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            if cases_counter % 2 == 0 and cases_counter != 0:

                max = - 100
                index = leverage
                print("done {} trades, changing lev".format(cases_counter))
                print("\nlev changing logs:\n")
                print("=========================================")
                # for i in range(40):
                #     test = baackTestingForLevSet.ENH_EEA_backTesting(list_for_lev_testing, i, takeouts)
                #     if test > max:
                #         max = test
                #         index = i
                # # list_for_lev_testing.clear()
                # print("lev changing logs:\n")
                # print("changing lev from {} to {}".format(leverage, index))
                # leverage = index
                # print("=========================================\n")
            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            print("fees realized")
            profits=profits-0.6
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None
def ENH_EEA_leveraged_custom_takeouts_btpc(symbol, leverage,  takeouts,  duration_hours = 3):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    extreme_cases_counter = 0
    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            if cases_counter % 2 == 0 and cases_counter != 0:

                max = - 100
                index = leverage
                print("done {} trades, changing lev".format(cases_counter))
                print("\nlev changing logs:\n")
                print("=========================================")
                for i in range(40):
                    test = baackTestingForLevSet.ENH_EEA_backTesting(list_for_lev_testing, i, takeouts)
                    if test > max:
                        max = test
                        index = i
                # list_for_lev_testing.clear()
                print("lev changing logs:\n")
                print("changing lev from {} to {}".format(leverage, index))
                leverage = index
                print("=========================================\n")
            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            print("fees realized")
            profits=profits-0.6
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None

def ENH_EEA_custom_takeouts_no_lev(symbol, leverage,  takeouts,  duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    extreme_cases_counter = 0
    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            if cases_counter % 2 == 0 and cases_counter != 0:

                max = - 100
                index = leverage
                print("done {} trades, changing lev".format(cases_counter))
                print("\nlev changing logs:\n")
                print("=========================================")
                # for i in range(40):
                #     test = baackTestingForLevSet.ENH_EEA_backTesting(list_for_lev_testing, i, takeouts)
                #     if test > max:
                #         max = test
                #         index = i
                # # list_for_lev_testing.clear()
                # print("lev changing logs:\n")
                # print("changing lev from {} to {}".format(leverage, index))
                # leverage = index
                # print("=========================================\n")
            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            print("fees realized")
            profits=profits-0.6
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None


def ENH_EEA_custom_takeouts_changable_no_lev(symbol, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:

        if opened_hedge == False:
            if cases_counter >= 10:
                if cases_counter % 3 == 0 and cases_counter != 0:
                    starting_weights[0] = returns_to_open_counter/cases_counter * 10
                    starting_weights[1] = returns_to_1_counter/cases_counter * 10
                    starting_weights[2] = returns_to_2_counter/cases_counter * 10
                    starting_weights[3] = extreme_cases_counter/cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    max = - 100
                    index = leverage
                    print("done {} trades, changing takeouts".format(cases_counter))
                    print("\ntakeouts changing logs:\n")
                    print("=========================================")
                    takeouts = weighted_combs.reverse_combs(starting_weights)


            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(mexc_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(mexc_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 10 and pnl < 15:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl > -10:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -20:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(total_total_profit - fee))
    return None

def ENH_EEA_custom_takeouts_changable_no_lev_experimental(symbol, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()



    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    trading_amount = 100
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:

        if opened_hedge == False:
            if cases_counter >= 10:
                if cases_counter % 3 == 0 and cases_counter != 0:
                    starting_weights[0] = returns_to_open_counter/cases_counter * 10
                    starting_weights[1] = returns_to_1_counter/cases_counter * 10
                    starting_weights[2] = returns_to_2_counter/cases_counter * 10
                    starting_weights[3] = extreme_cases_counter/cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    max = - 100
                    index = leverage
                    print("done {} trades, changing takeouts".format(cases_counter))
                    print("\ntakeouts changing logs:\n")
                    print("=========================================")
                    takeouts = weighted_combs.reverse_combs(starting_weights)


            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl <= 7.5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > 7.5 and pnl < 15:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 15 and pnl < 20:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 20 and pnl < 25:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 25:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False

                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-7.5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl < -7.5 and pnl > -15:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -15 and pnl > -20:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -20 and pnl > -25:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -25:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))
    return None

def ENH_EEA_custom_takeouts_changable_no_lev_experimental_oh(symbol, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:


        if oh_opened_hedge == True:

            current_price = float(mexc_api.get_future_price(symbol))
            pnl = (current_price - open_price) / open_price * 100 * leverage
            while abs(pnl) > 25:
                current_price = float(mexc_api.get_future_price(symbol))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=30:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl)-25))
                    oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + abs(pnl) -25
                    oh_counter = oh_counter + 1
                    profits = profits + abs(pnl) -25
                    break
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False




        if opened_hedge == False:
            if cases_counter >= 10:
                if cases_counter % 3 == 0 and cases_counter != 0:
                    starting_weights[0] = returns_to_open_counter/cases_counter * 10
                    starting_weights[1] = returns_to_1_counter/cases_counter * 10
                    starting_weights[2] = returns_to_2_counter/cases_counter * 10
                    starting_weights[3] = extreme_cases_counter/cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    max = - 100
                    index = leverage
                    print("done {} trades, changing takeouts".format(cases_counter))
                    print("\ntakeouts changing logs:\n")
                    print("=========================================")
                    takeouts = weighted_combs.reverse_combs(starting_weights)


            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(mexc_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(mexc_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= 7.5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > 7.5 and pnl < 15:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > 15 and pnl < 20:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > 20 and pnl < 25:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= 25:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-7.5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -7.5 and pnl > -15:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -15 and pnl > -20:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -20 and pnl > -25:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -25:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(total_total_profit - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter*fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit-oh_counter*fees ))
    return None


def ENH_EEA_custom_takeouts_changable_no_lev_experimental_oh_custom_targetes(symbol, targets, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:


        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            current_price = float(bybit_api.get_future_price(symbol))
            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > targets[3]:
                time.sleep(1)
                current_price = float(bybit_api.get_future_price(symbol))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=targets[3]+5 and first_Target_flag == False:
                    #print("OH TOTAL PROFIT + {}".format(abs(pnl)-targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) -targets[3])/2

                    profits = profits + (abs(pnl) -targets[3])/2
                    first_Target_flag = True
                if abs(pnl) >= targets[3] + 10 and second_Target_flag == False:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[3])*3 /4

                    profits = profits + (abs(pnl) - targets[3]) *3 /4
                    second_Target_flag = True
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False
            else:
                if first_Target_flag:
                    if second_Target_flag:
                        print("oh hit both targets")
                    else:
                        print("oh hit only first target")






        if opened_hedge == False:
            if cases_counter >= 10:
                if cases_counter % 3 == 0 and cases_counter != 0:
                    starting_weights[0] = returns_to_open_counter/cases_counter * 10
                    starting_weights[1] = returns_to_1_counter/cases_counter * 10
                    starting_weights[2] = returns_to_2_counter/cases_counter * 10
                    starting_weights[3] = extreme_cases_counter/cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    max = - 100
                    index = leverage
                    print("done {} trades, changing takeouts".format(cases_counter))
                    print("\ntakeouts changing logs:\n")
                    print("=========================================")
                    takeouts = weighted_combs.reverse_combs(starting_weights)


            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(bybit_api.get_future_price(symbol))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > targets[1] and pnl < targets[2]:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= targets[3]:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[0] and pnl > -targets[1]:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -targets[1] and pnl > -targets[2]:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -targets[2] and pnl > -targets[3]:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -targets[3]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter*fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit-oh_counter*fees ))
    print("and allat using targets {}".format(targets))
    return None

def ENH_EEA_custom_takeouts_STATIC_oh_custom_targetes(symbol, targets, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    print("begann")
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:


        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            current_price = float(bybit_api.get_future_price(symbol))

            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > targets[3]:
                time.sleep(1)
                current_price = float(bybit_api.get_future_price(symbol))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=targets[3]+5 and first_Target_flag == False:
                    #print("OH TOTAL PROFIT + {}".format(abs(pnl)-targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) -targets[3])/2

                    profits = profits + (abs(pnl) -targets[3])/2
                    first_Target_flag = True
                if abs(pnl) >= targets[3] + 10 and second_Target_flag == False:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[3])*3 /4

                    profits = profits + (abs(pnl) - targets[3]) *3 /4
                    second_Target_flag = True
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False
            else:
                if first_Target_flag:
                    if second_Target_flag:
                        print("oh hit both targets")
                    else:
                        print("oh hit only first target")






        if opened_hedge == False:



            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            #print(open_price)
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:

            # get live price
            time.sleep(0.1)
            current_price = float(bybit_api.get_future_price(symbol))
            #print(current_price)
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > targets[1] and pnl < targets[2]:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= targets[3]:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[0] and pnl > -targets[1]:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -targets[1] and pnl > -targets[2]:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -targets[2] and pnl > -targets[3]:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -targets[3]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter*fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit-oh_counter*fees ))
    print("and allat using targets {}".format(targets))
    return None

def ENH_EEA_custom_takeouts_STATIC_oh_custom_targetes5(symbol, targets, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    print("begann")
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] +takeouts[4] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] +initializers[4] !=100:
        print("error in initializers")
        exit()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[4]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]
    returns_to_3_counter = initializers[3]

    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:


        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            current_price = float(bybit_api.get_future_price(symbol))

            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > targets[3]:
                time.sleep(1)
                current_price = float(bybit_api.get_future_price(symbol))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=targets[3]+5 and first_Target_flag == False:
                    #print("OH TOTAL PROFIT + {}".format(abs(pnl)-targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) -targets[3])/2

                    profits = profits + (abs(pnl) -targets[3])/2
                    first_Target_flag = True
                if abs(pnl) >= targets[3] + 10 and second_Target_flag == False:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[3])*3 /4

                    profits = profits + (abs(pnl) - targets[3]) *3 /4
                    second_Target_flag = True
                    break
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False
            else:
                if first_Target_flag:
                    if second_Target_flag:
                        print("oh hit both targets")
                    else:
                        print("oh hit only first target")






        if opened_hedge == False:



            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(bybit_api.get_future_price(symbol))
            #print(open_price)
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:

            # get live price
            time.sleep(0.1)
            current_price = float(bybit_api.get_future_price(symbol))
            #print(current_price)
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl > targets[1] and pnl < (targets[2] + targets[1]) / 2:

                    if ltp4 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_3_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                if pnl > targets[1] and pnl < targets[2]:




                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue




                if pnl>=targets[3] and pnl <=targets[4]:
                    if ltp4 == False:
                        ltp4 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[3] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[3]))
                        long_amount = long_amount - takeouts[
                            3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl >= targets[4]:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[0] and pnl > -targets[1]:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue





                if pnl < -targets[1] and pnl > (-targets[2] - targets[1])/2 :

                    if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_3_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                if pnl < -targets[1] and pnl > -targets[2]:

                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -targets[2] and pnl > -targets[3]:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= - targets[3] and pnl >= -targets[4]:
                    if stp4 == False:
                        stp4 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[3] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[3]))
                        short_amount = short_amount - takeouts[3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue
                if pnl <= -targets[4]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[4]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]
    returns_to_3_counter = returns_to_3_counter - initializers[3]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, returns to 3rd tp {returns_to_3_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, returns to 3rd tp {returns_to_3_counter/cases_counter*100},  extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter*fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit-oh_counter*fees ))
    print("and allat using targets {}".format(targets))
    return None

def ENH_EEA_custom_takeouts_changable_no_lev_experimental_oh_custom_targeteschangable(symbol, targets, leverage, takeouts, starting_weights, initializers, fees, duration_hours = 2):
    if takeouts[0] +takeouts[1] + takeouts[2] +takeouts[3] !=100:
        print("error in takeouts")
        exit()
    if initializers[0] +initializers[1] + initializers[2] +initializers[3] !=100:
        print("error in initializers")
        exit()
    price_list = list()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False


    extreme_cases_counter = initializers[3]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]
    prices_to_show = list()
    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:


        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            current_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((current_price))
            price_list.append((current_price))
            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > abs(targets[3]):
                current_price = float(binapi.get_future_price(symbol))
                price_list.append((current_price))
                prices_to_show.append((current_price))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=abs(targets[3])+5 and first_Target_flag == False:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl)-targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) -targets[3])/2

                    profits = profits + (abs(pnl) -targets[3])/2
                    first_Target_flag = True
                if abs(pnl) >= abs(targets[3]) + 10 and second_Target_flag == False:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[3]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[3])*3 /4

                    profits = profits + (abs(pnl) - targets[3]) *3 /4
                    second_Target_flag = True
                time.sleep(1)
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False
            else:
                if first_Target_flag:
                    if second_Target_flag:
                        print("oh hit both targets")
                    else:
                        print("oh hit only first target")






        if opened_hedge == False:

            if cases_counter>=101:
                if ltp1 ==True:
                    print("\n============EXTRA LOGS: SHOWING PREVIOUS TRADES PRICE WAVE\nDON'T PAY ANY ATTENTION HERE\n============\n")
                    plt.plot(prices_to_show)
                    plt.xlabel('Time')
                    plt.ylabel('Price')
                    plt.title('Price Wave')
                    plt.grid(True)
                    target_prices = list()
                    for target in targets:
                        target_prices.append((target*open_price)/(100*leverage) +open_price)
                    target_prices.append((((target + 5) * open_price) / (100 * leverage) + open_price))
                    target_prices.append((((target + 10) * open_price) / (100 * leverage) + open_price))

                    # Draw horizontal lines at target price levels
                    for target_price in target_prices:
                        plt.axhline(y=target_price, color='r', linestyle='--')

                    #plt.show()
                    target_prices.clear()
                if stp1==True:
                    if ltp1 == True:
                        print(
                            "\n============EXTRA LOGS: SHOWING PREVIOUS TRADES PRICE WAVE\nDON'T PAY ANY ATTENTION HERE\n============\n")
                        plt.plot(prices_to_show)
                        plt.xlabel('Time')
                        plt.ylabel('Price')
                        plt.title('Price Wave')
                        plt.grid(True)
                        target_prices = list()
                        for target in targets:
                            target_prices.append(-((target * open_price) / (100 * leverage) + open_price))
                        target_prices.append(-(((target + 5 )* open_price) / (100 * leverage) + open_price))
                        target_prices.append(-(((target + 10) * open_price) / (100 * leverage) + open_price))

                        # Draw horizontal lines at target price levels
                        for target_price in target_prices:
                            plt.axhline(y=target_price, color='r', linestyle='--')

                        #plt.show()
                        target_prices.clear()

            if cases_counter >= 110:
                if cases_counter % 3 == 0 and cases_counter != 100:
                    starting_weights[0] = returns_to_open_counter/cases_counter * 10
                    starting_weights[1] = returns_to_1_counter/cases_counter * 10
                    starting_weights[2] = returns_to_2_counter/cases_counter * 10
                    starting_weights[3] = extreme_cases_counter/cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    max = - 100
                    index = leverage
                    print("done {} trades, changing takeouts".format(cases_counter))
                    print("\ntakeouts changing logs:\n")
                    print("=========================================")
                    takeouts = weighted_combs.reverse_combs(starting_weights)
                  #TODO: SOSARA
                # if len(price_list) >= 1000: #thenchange targeets
                #     starting_weights[0] = returns_to_open_counter / cases_counter * 10
                #     starting_weights[1] = returns_to_1_counter / cases_counter * 10
                #     starting_weights[2] = returns_to_2_counter / cases_counter * 10
                #     starting_weights[3] = extreme_cases_counter / cases_counter * 10
                #     print("current frequency of targets is : {}".format(starting_weights))
                #     print("done {} trades, changing takeouts and targets".format(cases_counter))
                #     print("\ntakeouts/targets changing logs:\n")
                #     print("=========================================")
                #     takeouts, targets = weighted_combs.calculate_target_and_takeouts_comb_no_logs(price_list,
                #                                                                                   starting_weights,
                #                                                                                   leverage)
                #     print("continuing using {} targets and {} takeouts !".format(targets, takeouts))
                #     price_list.clear()

                if cases_counter % 5 ==0 and cases_counter != 100 :
                #if len(price_list)>=600:
                    starting_weights[0] = returns_to_open_counter / cases_counter * 10
                    starting_weights[1] = returns_to_1_counter / cases_counter * 10
                    starting_weights[2] = returns_to_2_counter / cases_counter * 10
                    starting_weights[3] = extreme_cases_counter / cases_counter * 10
                    print("current frequency of targets is : {}".format(starting_weights))
                    print("done {} trades, changing takeouts and targets".format(cases_counter))
                    print("\ntakeouts/targets changing logs:\n")
                    print("=========================================")
                    takeouts, targets = weighted_combs.calculate_target_and_takeouts_comb(price_list, starting_weights, leverage)
                    print("continuing using {} targets and {} takeouts !".format(targets, takeouts))
                    price_list.clear()


            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((open_price))
            price_list.append((open_price))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((current_price))
            price_list.append((current_price))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0]/long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl > targets[1] and pnl < targets[2]:



                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0])/ long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]-takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[1]))
                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (pnl / 100) * long_amount *( takeouts[2] + takeouts[1] + takeouts[0] )/ long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                long_amount = long_amount - takeouts[2]  - takeouts[1] - takeouts[0]# reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (pnl / 100) * long_amount * (
                                            takeouts[2] + takeouts[1]) / long_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2] - takeouts[1]))
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[2]/long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount-takeouts[2]))
                            long_amount = long_amount - takeouts[2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                if pnl >= targets[3]:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter +=1


                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl>=-targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[0] and pnl > -targets[1]:

                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue



                if pnl < -targets[1] and pnl > -targets[2]:
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1]  + takeouts[0])/ short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]- takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount *takeouts[1]/short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
                                short_realizing,
                                -short_amount * pnl / 100,
                                short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue



                if pnl < -targets[2] and pnl > -targets[3]:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (takeouts[2] +takeouts[1] + takeouts[0])/ short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] ) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2]/short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= -targets[3]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[3]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]

    cases_counter = returns_to_2_counter+returns_to_1_counter+returns_to_open_counter+extreme_cases_counter



    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter/cases_counter * 100}, return to first tp: {returns_to_1_counter/ cases_counter * 100}, returns to second tp{returns_to_2_counter/ cases_counter * 100}, extreme case: {extreme_cases_counter/ cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter*fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit-oh_counter*fees))
    print("and allat using targets {}".format(targets))
    plt.show()
    return None

def ENH_EEA_autistic_dyn_7TAR_TAK(symbol,  targets,leverage,takeouts, starting_weights, initializers, fees, duration_hours=2):
    if takeouts[0] + takeouts[1] + takeouts[2] + takeouts[3] + takeouts[4] +takeouts[5] + takeouts[6] != 100:
        print("error in takeouts")
        exit()
    if initializers[0] + initializers[1] + initializers[2] + initializers[3] + initializers[4] + initializers[5] + initializers[6]!= 100:
        print("error in initializers")
        exit()
    price_list = list()
    # TODO : basic Initial ENH EEA, no extra attributes
    opened_hedge = False
    oh_opened_hedge = False
    oh_total_profit = 0
    trading_amount = 100
    oh_counter = 0
    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    ltp5 = False
    ltp6 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False
    stp5 = False
    stp6 = False
    extreme_cases_counter = initializers[6]

    returns_to_open_counter = initializers[0]
    returns_to_1_counter = initializers[1]
    returns_to_2_counter = initializers[2]
    returns_to_3_counter =initializers[3]
    returns_to_4_counter= initializers[4]
    returns_to_5_counter = initializers[5]
    prices_to_show = list()
    cases_counter = 100

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()

    # Run the loop
    while time.time() - start_time < duration_seconds:

        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            current_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((current_price))
            price_list.append((current_price))
            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag = False
            while abs(pnl) > abs(targets[6]):
                current_price = float(binapi.get_future_price(symbol))
                price_list.append((current_price))
                prices_to_show.append((current_price))
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl) >= abs(targets[6]) + 5:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[6]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[6]) / 2

                    profits = profits + (abs(pnl) - targets[6]) / 2
                    first_Target_flag = True
                if abs(pnl) >= abs(targets[3]) + 10:
                    print("OH TOTAL PROFIT + {}".format(abs(pnl) - targets[6]))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[6]) * 3 / 4

                    profits = profits + (abs(pnl) - targets[6]) * 3 / 4
                    second_Target_flag = True
                time.sleep(1)
            if oh_opened_hedge:
                print("THIS OH WON NOTHING")
                oh_opened_hedge = False
            else:
                if first_Target_flag:
                    if second_Target_flag:
                        print("oh hit both targets")
                    else:
                        print("oh hit only first target")

        if opened_hedge == False:



            if cases_counter >= 110:
                if cases_counter % 3 == 0 and cases_counter != 100:
                    starting_weights[0] = returns_to_open_counter / cases_counter * 10
                    starting_weights[1] = returns_to_1_counter / cases_counter * 10
                    starting_weights[2] = returns_to_2_counter / cases_counter * 10
                    starting_weights[3] = returns_to_3_counter / cases_counter * 10
                    starting_weights[4] = returns_to_4_counter / cases_counter * 10
                    starting_weights[5] = returns_to_5_counter / cases_counter * 10
                    starting_weights[6] = extreme_cases_counter / cases_counter * 10

                    print("current frequency of targets is : {}".format(starting_weights))

                    # max = - 100
                    # index = leverage
                    # print("done {} trades, changing takeouts".format(cases_counter))
                    # print("\ntakeouts changing logs:\n")
                    # print("=========================================")
                    # takeouts = weighted_combs.reverse_combs7(starting_weights, targets)
                # TODO: SOSARA
                # if len(price_list) >= 1000: #thenchange targeets
                #     starting_weights[0] = returns_to_open_counter / cases_counter * 10
                #     starting_weights[1] = returns_to_1_counter / cases_counter * 10
                #     starting_weights[2] = returns_to_2_counter / cases_counter * 10
                #     starting_weights[3] = extreme_cases_counter / cases_counter * 10
                #     print("current frequency of targets is : {}".format(starting_weights))
                #     print("done {} trades, changing takeouts and targets".format(cases_counter))
                #     print("\ntakeouts/targets changing logs:\n")
                #     print("=========================================")
                #     takeouts, targets = weighted_combs.calculate_target_and_takeouts_comb_no_logs(price_list,
                #                                                                                   starting_weights,
                #                                                                                   leverage)
                #     print("continuing using {} targets and {} takeouts !".format(targets, takeouts))
                #     price_list.clear()

                # if cases_counter % 5 == 0 and cases_counter != 100:
                #     # if len(price_list)>=600:
                #     starting_weights[0] = returns_to_open_counter / cases_counter * 10
                #     starting_weights[1] = returns_to_1_counter / cases_counter * 10
                #     starting_weights[2] = returns_to_2_counter / cases_counter * 10
                #     starting_weights[3] = extreme_cases_counter / cases_counter * 10
                #     print("current frequency of targets is : {}".format(starting_weights))
                #     print("done {} trades, changing takeouts and targets".format(cases_counter))
                #     print("\ntakeouts/targets changing logs:\n")
                #     print("=========================================")
                #     takeouts, targets = weighted_combs.calculate_target_and_takeouts_comb(price_list, starting_weights,
                #                                                                           leverage)
                #     print("continuing using {} targets and {} takeouts !".format(targets, takeouts))
                #     price_list.clear()

            print("\nNEW POSITION\n")
            now = datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            # print("fees realized")
            # profits=profits-0.6
            print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((open_price))
            price_list.append((open_price))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            ltp5 = False
            ltp6 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            stp5 = False
            stp6 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:
            # get live price
            current_price = float(binapi.get_future_price(symbol))
            prices_to_show.append((current_price))
            price_list.append((current_price))
            list_for_lev_testing.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))

            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter += 1

                    opened_hedge = False  # we are about to close this trade

                    continue

                if pnl <= targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True:  # and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[0] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                        long_amount = long_amount - takeouts[
                            0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl > targets[1] and pnl < targets[2]:
                    if ltp4 == True:

                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")

                            returns_to_3_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue
                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100) * long_amount * (takeouts[1] + takeouts[0]) / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1] - takeouts[0]))
                            long_amount = long_amount - takeouts[1] - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (pnl / 100) * long_amount * takeouts[1] / long_amount
                            print("\ncurrent price : {}".format(current_price))
                            print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                long_realizing,
                                long_amount * pnl / 100,
                                long_amount - takeouts[1]))
                            long_amount = long_amount - takeouts[
                                1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    if ltp5 == True:  # and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (5->4), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                    if ltp3 == False:  # we hit third long tp
                        ltp3 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[2] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[2]))
                        long_amount = long_amount - takeouts[
                            2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl >= targets[3] and pnl<= targets[4]:
                    if ltp6 == True:  # and pnl<=7.5:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Long retraced to previous target (6->5), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                    if ltp4 == False:  # we hit third long tp
                        ltp4 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[3] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[3]))
                        long_amount = long_amount - takeouts[
                            3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue


                if pnl >= targets[4] and pnl<= targets[5]:

                    if ltp5 == False:
                        ltp5 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[4] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 5 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[4]))
                        long_amount = long_amount - takeouts[
                            4]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if pnl>=targets[5] and pnl<=targets[6]:

                    if ltp6 == False:
                        ltp6 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount * takeouts[5] / long_amount  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 6 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[5]))
                        long_amount = long_amount - takeouts[
                            5]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing
                        continue
                if pnl> targets[6]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue













            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    print("\ncurrent price : {}".format(current_price))
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    print("==============\n")

                    returns_to_open_counter += 1

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl >= -targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_1_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[0] and pnl > -targets[1]:

                    if stp3 == True:  # and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount * takeouts[0] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                        short_amount = short_amount - takeouts[
                            0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl < -targets[1] and pnl > -targets[2]:
                    if stp4 == True:  # and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_3_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * (takeouts[1] + takeouts[0]) / short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1] - takeouts[0]))
                            short_amount = short_amount - takeouts[1] - takeouts[
                                0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = -(pnl / 100) * short_amount * takeouts[1] / short_amount

                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl,
                                    short_realizing,
                                    -short_amount * pnl / 100,
                                    short_amount - takeouts[1]))
                            short_amount = short_amount - takeouts[
                                1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl < -targets[2] and pnl > -targets[3]:
                    if stp5 == True:  # and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (5->4), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                            takeouts[2] + takeouts[1] + takeouts[0]) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[
                                    0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = - (pnl / 100) * short_amount * (
                                        takeouts[2] + takeouts[1]) / short_amount
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1]))
                                short_amount = short_amount - takeouts[2] - takeouts[
                                    1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * short_amount * takeouts[2] / short_amount
                            print("\ncurrent price : {}".format(current_price))
                            print(
                                "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    pnl,
                                    short_realizing,
                                    short_amount * pnl / 100,
                                    short_amount - takeouts[2]))
                            short_amount = short_amount - takeouts[
                                2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if pnl <= - targets[3] and pnl>=-targets[4]:
                    if stp6 == True:  # and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short retraced to previous target (6->5), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        print("==============\n")

                        returns_to_2_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                    if stp4==False:
                        stp4 = True  # target hit

                        short_realizing = - (pnl / 100) * short_amount * takeouts[3] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[3]))
                        short_amount = short_amount - takeouts[
                            3]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl <=-targets[4] and pnl>= -targets[5]:
                    if stp5 == False:
                        stp5 = True  # target hit

                        short_realizing = - (pnl / 100) * short_amount * takeouts[4] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short target 5 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[3]))
                        short_amount = short_amount - takeouts[
                            4]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl <=-targets[5] and pnl>= -targets[6]:
                    if stp6 == False:
                        stp6 = True  # target hit

                        short_realizing = - (pnl / 100) * short_amount * takeouts[5] / short_amount
                        print("\ncurrent price : {}".format(current_price))
                        print(
                            "Short target 6 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl,
                                short_realizing,
                                short_amount * pnl / 100,
                                short_amount - takeouts[3]))
                        short_amount = short_amount - takeouts[
                            5]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue

                if pnl <= -targets[6]:
                    print("Worst case scenario!")
                    print("\ncurrent price : {}".format(current_price))
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    extreme_cases_counter = extreme_cases_counter - initializers[6]

    returns_to_open_counter = returns_to_open_counter - initializers[0]
    returns_to_1_counter = returns_to_1_counter - initializers[1]
    returns_to_2_counter = returns_to_2_counter - initializers[2]
    returns_to_3_counter = returns_to_3_counter - initializers[3]
    returns_to_4_counter = returns_to_4_counter - initializers[4]
    returns_to_5_counter = returns_to_5_counter - initializers[5]

    cases_counter = returns_to_2_counter + returns_to_1_counter + returns_to_open_counter + extreme_cases_counter

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print("CASES:\n")
    for i in range(7):
        cases_counter = cases_counter-initializers[i]

    print(f"returns to open {(returns_to_open_counter-initializers[0])/cases_counter *100}")
    print(f"returns to 1st {(returns_to_1_counter-initializers[1])/cases_counter *100}")
    print(f"returns to 2nd {(returns_to_2_counter-initializers[2])/cases_counter *100}")
    print(f"returns to 3rd {(returns_to_3_counter-initializers[3])/cases_counter *100}")
    print(f"returns to 4th {(returns_to_4_counter-initializers[4])/cases_counter *100}")
    print(f"returns to 5th {(returns_to_5_counter-initializers[5])/cases_counter *100}")
    print(f"extreme {(extreme_cases_counter-initializers[6])/cases_counter*100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter * fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit - oh_counter * fees))
    print("and allat using targets {}".format(targets))
    plt.show()
    return None