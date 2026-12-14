from Futures_Statistics.secrets_config import SECRETS
import threading
from datetime import datetime

# bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
import time

def ENH_EEA(symbol, leverage):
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
    duration_hours = 5
    duration_seconds = duration_hours * 60 * 60

    duration_minutes = 70
    duration_seconds = duration_minutes * 60

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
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

            # TODO : set algorithms correctly --Review code
            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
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
                if pnl <=5:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing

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
                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 4
                        print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - 25))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing



                if pnl > 10 and pnl < 15:

                    if ltp3 == True:  # eea close

                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing

                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp2 == False:  # we hit second long tp
                        ltp2 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 3
                        print("Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing



                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        ltp3 = True  # target hit
                        long_realizing = (pnl / 100) * long_amount / 2
                        print("Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            long_realizing,
                            long_amount * pnl / 100,
                            long_amount))
                        long_amount = long_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("Worst case scenario!")
                    long_realizing = (pnl / 100) * long_amount
                    short_realizing = - (pnl / 100) * short_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                    long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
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

                if pnl>=-5:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing

                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("==============\n")

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue
                if pnl < -5 and pnl > -10:

                    if stp3 == True:  # eea close
                        # we exit
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = -(pnl / 100) * short_amount
                        profits = profits + long_realizing + short_realizing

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
                        print("Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - 25))
                        short_amount = short_amount - 25  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing



                if pnl < -10 and pnl > -15:



                    if stp2 == False:
                        stp2 = True
                        short_realizing = -(pnl / 100) * short_amount / 3
                        print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl,
                            short_realizing,
                            -short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing



                if pnl < -15 and pnl > -20:
                    if stp3 == False:  # we hit third long tp
                        stp3 = True  # target hit
                        short_realizing = - (pnl / 100) * short_amount / 2
                        print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl,
                            short_realizing,
                            short_amount * pnl / 100,
                            short_amount - 25))
                        short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing

                if pnl <= -20:
                    print("Worst case scenario!")
                    short_realizing = -(pnl / 100) * short_amount
                    long_realizing = (pnl / 100) * long_amount
                    print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing
                    profits = profits + long_realizing + short_realizing
                    extreme_cases_counter += 1
                    opened_hedge = False
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))
    print("after all: we got total profit of {}".format(profits))
    return None

def ENH_EEA_live(symbol, leverage,output_file='empty',lock = threading.Lock):

    # with lock:
    #     # Write the data to the output file
    #     with open(output_file, "w") as output_file:
    #     #     # Redirect the standard output to the file
    #         sys.stdout = output_file
            print("Logs for {} using LEV: {}\n".format(symbol,leverage))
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


            profits = 0

            start_time = time.time() #time at now
            duration_hours = 2
            duration_seconds = duration_hours * 60 * 60

            duration_minutes = 7

            #duration_seconds = duration_minutes * 60
            list_for_lev_testing = list()

            # Run the loop
            while time.time() - start_time < duration_seconds:
                if opened_hedge == False:
                    cases_counter += 1
                    print("TOTAL PROFITS : {}".format(profits))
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

                            if ltp3 == True:  # eea close

                                # we exit
                                long_realizing = (pnl / 100) * long_amount
                                short_realizing = -(pnl / 100) * short_amount
                                profits = profits + long_realizing + short_realizing
                                print("\ncurrent price : {}".format(current_price))
                                print(
                                    "Long retraced to previous target (3->1), EEA closes the hedge. Realized {} from long and {} from short".format(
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

                            if ltp2 == False: # we hit second long tp
                                if ltp1 == False:
                                    ltp2 = True  # target hit
                                    ltp1 = True
                                    long_realizing = (pnl / 100) * long_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print(
                                        "Long target 2 hit before target 1 so we close here for both with pnl {}, realized {} from roi {} and continued with {}".format(
                                            pnl,
                                            long_realizing,
                                            long_amount * pnl / 100,
                                            long_amount- 50))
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
                            # realize all left:
                            if ltp3 == False:
                                long_realizing = (pnl / 100) * long_amount
                                hedge_profit = hedge_profit + short_realizing
                                profits = profits + long_realizing
                                long_amount = 0
                                print("long target profit 3 hit, realizing everything left : {} in pnl :{}".format(
                                    long_realizing, pnl))
                                ltp1 = True
                                ltp2 = True
                                ltp3 = True
                                continue

                        if pnl >= 20:  # worst case, f it we roll failled miserably
                            print("\ncurrent price : {}".format(current_price))
                            print("Worst case scenario!")
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            print("fast realizingfrom short {}".format(short_realizing))
                            hedge_profit = hedge_profit + short_realizing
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
                                    stp1 = True
                                    stp2 = True
                                    short_realizing = -(pnl / 100) * short_amount / 2
                                    print("\ncurrent price : {}".format(current_price))
                                    print("Short target 2 without previous so we close 50 hit with pnl {}, realized {} from roi {} and continued with {}".format(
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
                                    print(
                                        "Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                            -pnl,
                                            short_realizing,
                                            -short_amount * pnl / 100,
                                            short_amount - 25))
                                    short_amount = short_amount - 25  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue


                        if pnl < -15 and pnl > -20:
                            #realize all left:
                            if stp3 == False:
                                short_realizing = -( pnl / 100 ) * short_amount
                                hedge_profit = hedge_profit + short_realizing
                                profits = profits + short_realizing
                                short_amount = 0
                                print("short target profit 3 hit, realizing everything left : {} in pnl :{}".format(short_realizing,pnl))
                                stp1 = True
                                stp2 = True
                                stp3 = True
                                continue
                        if pnl <= -20:
                            print("\ncurrent price : {}".format(current_price))
                            print("Worst case scenario!")
                            short_realizing = -(pnl / 100) * short_amount
                            long_realizing = (pnl / 100) * long_amount
                            print("fast realizing loss from long {} ".format(long_realizing))
                            hedge_profit = hedge_profit + long_realizing
                            profits = profits + long_realizing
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


