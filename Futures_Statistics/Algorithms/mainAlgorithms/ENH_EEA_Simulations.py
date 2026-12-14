from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client
from Futures_Statistics.Clients import mexC_Client_old
from Futures_Statistics.Clients import binance_Client
from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Services import shishuiCoinDropper
from Futures_Statistics.Services import giorgoulTheGraphPlotter as fwkia
import time
from datetime import datetime
"""CLIENTS USED -- DON'T PAY ATTENTION HERE --BUT DON'T CHANGE ANYTHING!!!!"""
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
mexc_api = mexC_Client_old.MexcPublic
binapi = binance_Client


"""___SIMULATOR___"""
"""LATEST DEVELOPED ENH EEA ALGO. AUTO GENERATES THE TARGETS ITS GONNA USE --USING ITACHI SERVER"""
def ENH_EEA_dynamic5(api, symbol, leverage, fees, duration_hours = 2):
    print("begann")
    targets_for_plot = list()
    timestamps_for_plot = list()
    cases_for_plot = list()
    first_time_itachi = True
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


    extreme_cases_counter = 0

    returns_to_open_counter = 0
    returns_to_1_counter = 0
    returns_to_2_counter = 0
    returns_to_3_counter = 0

    cases_counter = 0

    total_total_profit = 0
    profits = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    list_for_lev_testing = list()
    list_for_itachi = list()

    run = True

    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break
        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            time.sleep(0.5)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 3 mins")
                time.sleep(3 * 60)
                continue
            list_for_itachi.append(current_price)
            oh_amount = 100
            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > targets[3] :#+ (targets[4]-targets[3])*9/10:     #t3+(t4-t3)*9/10
                time.sleep(0.5)
                try:
                    current_price = float(api.get_future_price(symbol))
                except:
                    print("error found, retrying in 3 mins")
                    time.sleep(3 * 60)
                    continue
                list_for_itachi.append(current_price)
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=targets[4]+5 and first_Target_flag == False:
                    print("OH TARGET 1 ACQUIRED, SECURED: + {}".format((abs(pnl) -targets[4])*oh_amount/2/100))
                    # oh_opened_hedge = False
                    oh_amount=oh_amount/2
                    oh_total_profit = oh_total_profit + (abs(pnl) -targets[4])/2/100

                    profits = profits + (abs(pnl) -targets[4])*oh_amount/2/100
                    first_Target_flag = True
                if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
                    print("OH TARGET 2 ACQUIRED, SECURED: + {}".format((abs(pnl) - targets[4])*oh_amount/100))
                    # oh_opened_hedge = False
                    oh_total_profit = oh_total_profit + (abs(pnl) - targets[4])*oh_amount/100

                    profits = profits + (abs(pnl) - targets[4])*oh_amount/100
                    second_Target_flag = True
                    break
            if oh_opened_hedge:
                if not first_Target_flag:
                    print("THIS OH WON NOTHING")
                oh_opened_hedge = False







        if opened_hedge == False:

            if cases_counter%2==0:# and cases_counter>1:
            #if cases_counter % 1== 0 :#and cases_counter > 1:
                print("SPECIAL LOGS\ncalling Itachi to change targets, takeouts")
                #print(f"to calculate new tar-taks, {len(list_for_itachi)} prices are gonna get used")
                #targets,takeouts = itachiTheCombsCalculator.calc5_nologs(list_for_itachi)
                string_modified_coin = symbol[:-4]
                string_modified_coin = string_modified_coin + '/USDT'
                print("coin check, using {} and converting to {} for next checks".format(symbol, string_modified_coin))
                #targets, freq, takeouts = itachiTheCombsCalculator.calc5_retrace(string_modified_coin, '1m', leverage, 1)
                targets,percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace(string_modified_coin, '1m', leverage, 3)
                print("new targets -> {}".format(targets))
                #print("new takeouts -> {} based on frequency {}".format(takeouts, freq))
                #takeouts = [40, 15, 15, 15, 15]l
                print("new (percentage) takeouts -> {} ".format(percentage_takeouts))
                # print("but gonna use 30,20,20,20,10")
                takeouts = percentage_takeouts
                # takeouts = [30,20,20,20,10]



                # if first_time_itachi:
                #     if len(list_for_itachi)>1000:
                #         first_time_itachi = False
                #         print(f"we are reducing old prices by {round(20*len(list_for_itachi)/100)}")
                #         list_for_itachi = list_for_itachi[round(20*len(list_for_itachi)/100):]
                #         length = len(list_for_itachi)
                #
                # else:
                #     if len(list_for_itachi) > 1.2 * length :
                #         first_time_itachi = False
                #         print(f"we are reducing old prices by {round(20 * len(list_for_itachi) / 100)}")
                #         list_for_itachi = list_for_itachi[round(20 * len(list_for_itachi) / 100):]
                #         length = len(list_for_itachi)



            print("\nNEW POSITION\n")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            #print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(api.get_future_price(symbol))
            print("opening price: {}".format(open_price))
            list_for_itachi.append(open_price)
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
            time.sleep(0.5)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 1 mins")
                time.sleep(1*60)
                continue
            #print(current_price)
            #list_for_itachi.append(current_price)
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                    long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                    print("\ncurrent price : {}".format(current_price))
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print(current_time)
                    print(
                        "returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    targets_for_plot.append(targets[0])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(0)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[1])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(1)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (pnl / 100) * takeouts[0]  # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")

                        returns_to_3_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > targets[1] and pnl < targets[2]:




                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (pnl / 100)  * (takeouts[1] + takeouts[0])
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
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
                            long_realizing = (pnl / 100)  * takeouts[1]
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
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
                                long_realizing = (pnl / 100) *( takeouts[2] + takeouts[1] + takeouts[0] )
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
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
                                long_realizing = (pnl / 100) * (
                                            takeouts[2] + takeouts[1])
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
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
                            long_realizing = (pnl / 100) * takeouts[2]
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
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
                        long_realizing = (pnl / 100) * takeouts[3]   # removing 30 from 100
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print("Long target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[3]))
                        long_amount = long_amount - takeouts[
                            3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + long_realizing
                        hedge_profit = hedge_profit + long_realizing

                        continue

                if pnl >= targets[4]:  # worst case, f it we roll failled miserably

                    print("\nWorst case scenario!")
                    print("current price : {}".format(current_price))
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    targets_for_plot.append(targets[4])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(4)
                    print(current_time)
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
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print(current_time)
                    print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    profits = profits + short_realizing + long_realizing  # log them
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    targets_for_plot.append(targets[0])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(0)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[1])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(1)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = - (pnl / 100) * takeouts[0]
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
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
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print(
                            "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")

                        returns_to_3_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue
                if pnl < -targets[1] and pnl > -targets[2]:

                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = -(pnl / 100) * (takeouts[1]  + takeouts[0])

                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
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
                            short_realizing = -(pnl / 100) * takeouts[1]

                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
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
                                short_realizing = - (pnl / 100) * (takeouts[2] +takeouts[1] + takeouts[0])
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        -pnl,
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
                                short_realizing = - (pnl / 100) * (
                                            takeouts[2] + takeouts[1] )
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        -pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2] - takeouts[1] ))
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = - (pnl / 100) * takeouts[2]
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                -pnl,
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
                        short_realizing = - (pnl / 100) * takeouts[3]
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
                        print("Short target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[3]))
                        short_amount = short_amount - takeouts[3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        profits = profits + short_realizing
                        hedge_profit = hedge_profit + short_realizing
                        continue
                if pnl <= -targets[4]:
                    print("\nWorst case scenario!")
                    print("current price : {}".format(current_price))
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print(current_time)
                    targets_for_plot.append(targets[4])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(4)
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
    fwkia.plot_cases(timestamps_for_plot, cases_for_plot)
    fwkia.plot_cases_with_targets(timestamps_for_plot, cases_for_plot, targets_for_plot)
    return profits - fees


"""___SIMULATOR___"""
""" VTVC (VERSCHIEDENE TRADES VERSCHIEDENEN  COINS) OPENS ONLY ONE TRADE ON A COIN (SELECTED 'CAUSE IT FITS CRITERIA) AND REDOES THE TASK FOR SOME PREDETERMINED TIME"""
def VTVC(api, hours = 2, coin_list =  ['AEVO/USDT', 'MYRO/USDT', 'BOME/USDT', 'PEPE/USDT', 'ICP/USDT']):
    total_profit = 0
    start_time = time.time()

    duration_seconds = hours * 60 * 60
    targets_used = list()
    cases = list()
    timestamps = list()
    total_profits = 0
    while time.time() - start_time < duration_seconds:
        coin, max, status, avg_up, avg_down = shishuiCoinDropper.select_coin(coin_list, '1m', 1)
        print(
            f"selected {coin} of score {max} and characteristics : {status} - avg up: {avg_up} - avg down : {avg_down}")
        coin = coin.replace('/', '')
        total, case, targets_in_pos, time_end = one_trade_ENH_EEA_dyn5(coin, 20, api)
        total_profits = total_profits + total
        targets_used.append(targets_in_pos)
        cases.append(case)
        timestamps.append(time_end)

        print("\n\ncontinuing...\n\n")

    print("total overall with fees: {}".format(total_profits))
    print("cases: {}".format(cases))
    fwkia.plot_cases(timestamps, cases)
    fwkia.plot_cases_with_targets(timestamps, cases, targets_used)
    print("program exited")
    # TODO, fix strip usdt


"""___SIMULATOR___"""
"""THE BASIC FUNCTION THAT THE VTVC CALLS. DOES ONE TRADE ON A COIN, RETURNS THE PROFIT (-FEES, FEES ACCOUNTED), THE CASE AND THE TIMESTAMP THAT THE POSITION ENDED"""
def one_trade_ENH_EEA_dyn5(symbol, leverage, api, fees = 20*0.01 * 2):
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

        cases_counter = 0

        total_total_profit = 0
        profits = 0

        run = True

        # Run the loop
        # while time.time() - start_time < duration_seconds :
        while run:
            if oh_opened_hedge == True:
                oh_counter = oh_counter + 1
                time.sleep(0.5)
                try:
                    current_price = float(api.get_future_price(symbol))
                except:
                    print("error found, retrying in 3 mins")
                    time.sleep(3 * 60)
                    continue
                oh_amount = 100
                pnl = (current_price - open_price) / open_price * 100 * leverage
                first_Target_flag = False
                second_Target_flag = False
                while abs(pnl) > targets[3]:  # + (targets[4]-targets[3])*9/10:     #t3+(t4-t3)*9/10
                    time.sleep(0.5)
                    try:
                        current_price = float(api.get_future_price(symbol))
                    except:
                        print("error found, retrying in 3 mins")
                        time.sleep(3 * 60)
                        continue
                    pnl = (current_price - open_price) / open_price * 100 * leverage
                    if abs(pnl) >= targets[4] + 5 and first_Target_flag == False:
                        print(
                            "OH TARGET 1 ACQUIRED, SECURED: + {}".format((abs(pnl) - targets[4]) * oh_amount / 2 / 100))
                        # oh_opened_hedge = False
                        oh_amount = oh_amount / 2
                        oh_total_profit = oh_total_profit + (abs(pnl) - targets[4]) / 2 / 100

                        profits = profits + (abs(pnl) - targets[4]) * oh_amount / 2 / 100
                        first_Target_flag = True
                    if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
                        print("OH TARGET 2 ACQUIRED, SECURED: + {}".format((abs(pnl) - targets[4]) * oh_amount / 100))
                        # oh_opened_hedge = False
                        oh_total_profit = oh_total_profit + (abs(pnl) - targets[4]) * oh_amount / 100

                        profits = profits + (abs(pnl) - targets[4]) * oh_amount / 100
                        second_Target_flag = True
                        break
                if oh_opened_hedge:
                    if not first_Target_flag:
                        print("THIS OH WON NOTHING")
                        return profits - 2*fees, 4, lolaki_target, lolaki_cuurent_time
                        run = False
                    else:
                        return profits - 2*fees, 4, lolaki_target, lolaki_cuurent_time
                    oh_opened_hedge = False

                    run = False
                else:
                    run = False

            if opened_hedge == False:

                if cases_counter % 2 == 0:  # and cases_counter>1:
                    # if cases_counter % 1== 0 :#and cases_counter > 1:
                    print("SPECIAL LOGS\ncalling Itachi to change targets, takeouts")
                    string_modified_coin =  symbol[:-4]
                    string_modified_coin = string_modified_coin+'/USDT'
                    print("coin check, using {} and converting to {} for next checks".format(symbol,
                                                                                             string_modified_coin))
                    # targets, freq, takeouts = itachiTheCombsCalculator.calc5_retrace(string_modified_coin, '1m', leverage, 1)
                    targets, percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace(
                        string_modified_coin, '1m', leverage, 3)
                    print("new targets -> {}".format(targets))
                    # print("new takeouts -> {} based on frequency {}".format(takeouts, freq))
                    # takeouts = [40, 15, 15, 15, 15]l
                    print("new (percentage) takeouts -> {} ".format(percentage_takeouts))
                    # print("but gonna use 30,20,20,20,10")
                    takeouts = percentage_takeouts
                    # takeouts = [30,20,20,20,10]

                    # if first_time_itachi:
                    #     if len(list_for_itachi)>1000:
                    #         first_time_itachi = False
                    #         print(f"we are reducing old prices by {round(20*len(list_for_itachi)/100)}")
                    #         list_for_itachi = list_for_itachi[round(20*len(list_for_itachi)/100):]
                    #         length = len(list_for_itachi)
                    #
                    # else:
                    #     if len(list_for_itachi) > 1.2 * length :
                    #         first_time_itachi = False
                    #         print(f"we are reducing old prices by {round(20 * len(list_for_itachi) / 100)}")
                    #         list_for_itachi = list_for_itachi[round(20 * len(list_for_itachi) / 100):]
                    #         length = len(list_for_itachi)

                print("\nNEW POSITION\n")
                now = datetime.now()
                current_time = now.strftime("%H:%M:%S")
                print(current_time)
                # print("fees realized")
                # profits=profits-0.6
                # print('fees not realized, in the end')
                cases_counter += 1
                open_price = float(api.get_future_price(symbol))
                print("opening price: {}".format(open_price))
                # print(open_price)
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
                time.sleep(1)
                try:
                    current_price = float(api.get_future_price(symbol))
                except:
                    print("error found, retrying in 1 mins")
                    time.sleep(1 * 60)
                    continue
                # print(current_price)
                # list_for_itachi.append(current_price)
                # calculate leveraged pnl
                pnl = (current_price - open_price) / open_price * 100 * leverage
                # optional : show pnl, for tests
                # print("pnl is : {}".format(pnl))

                if pnl > 0:

                    if stp1 == True:  # if returning from aan already winning short position, close
                        short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                        long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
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
                        return profits - fees, 0, targets[0], current_time


                    if pnl <= targets[0]:
                        if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 1, targets[1], current_time

                    if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                        if ltp3 == True:  # and pnl<=7.5:  # eea close

                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 2, targets, current_time


                        if ltp1 == False:
                            ltp1 = True  # target hit
                            long_realizing = (pnl / 100) * takeouts[0]  # removing 30 from 100
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print("Long target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[0]))
                            long_amount = long_amount - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if pnl > targets[1] and pnl < (targets[2] + targets[1]) / 2:

                        if ltp4 == True:  # and pnl<=7.5:  # eea close

                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 3, targets[3], current_time


                    if pnl > targets[1] and pnl < targets[2]:

                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                long_realizing = (pnl / 100) * (takeouts[1] + takeouts[0])
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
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
                                long_realizing = (pnl / 100) * takeouts[1]
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Long target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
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
                        if ltp3 == False:  # we hit third long tp
                            if ltp2 == False:
                                if ltp1 == False:
                                    ltp3 = True  # target hit
                                    ltp2 = True
                                    ltp1 = True
                                    long_realizing = (pnl / 100) * (takeouts[2] + takeouts[1] + takeouts[0])
                                    print("\ncurrent price : {}".format(current_price))
                                    now = datetime.now()
                                    current_time = now.strftime("%H:%M:%S")
                                    print(current_time)
                                    print(
                                        "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                            pnl,
                                            long_realizing,
                                            long_amount * pnl / 100,
                                            long_amount - takeouts[2] - takeouts[1] - takeouts[0]))
                                    long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[
                                        0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing

                                    continue
                                else:
                                    ltp2 = True
                                    ltp3 = True
                                    long_realizing = (pnl / 100) * (
                                            takeouts[2] + takeouts[1])
                                    print("\ncurrent price : {}".format(current_price))
                                    now = datetime.now()
                                    current_time = now.strftime("%H:%M:%S")
                                    print(current_time)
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
                                long_realizing = (pnl / 100) * takeouts[2]
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Long target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        pnl,
                                        long_realizing,
                                        long_amount * pnl / 100,
                                        long_amount - takeouts[2]))
                                long_amount = long_amount - takeouts[
                                    2]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                    if pnl >= targets[3] and pnl <= targets[4]:
                        if ltp4 == False:
                            ltp4 = True  # target hit
                            long_realizing = (pnl / 100) * takeouts[3]  # removing 30 from 100
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print("Long target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                pnl, long_realizing, long_amount * pnl / 100, long_amount - takeouts[3]))
                            long_amount = long_amount - takeouts[
                                3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                    if pnl >= targets[4]:  # worst case, f it we roll failled miserably

                        print("\nWorst case scenario!")
                        print("current price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        lolaki_cuurent_time = current_time
                        lolaki_target = targets[4]
                        print(current_time)
                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        profits = profits + long_realizing + short_realizing
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue

                if pnl < 0:

                    if ltp1 == True:  # position has wins from long and eea closes us
                        short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                        long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                        print("\ncurrent price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print(current_time)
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
                        return profits - fees, 0, targets[0], current_time

                    if pnl >= -targets[0]:
                        if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 1, targets[1], current_time

                    if pnl < -targets[0] and pnl > -targets[1]:

                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 2, targets[2], current_time

                        if stp1 == False:
                            stp1 = True  # target hit
                            short_realizing = - (pnl / 100) * takeouts[0]
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Short target 1 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[0]))
                            short_amount = short_amount - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                    if pnl < -targets[1] and pnl > (-targets[2] - targets[1]) / 2:

                        if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            print("Hedge ended! stats:\n")
                            print("total: {}".format(hedge_profit))
                            print("TOTAL TILL NOW: {}".format(profits))
                            print("==============\n")
                            return profits - fees, 3, targets[3], current_time

                    if pnl < -targets[1] and pnl > -targets[2]:

                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                short_realizing = -(pnl / 100) * (takeouts[1] + takeouts[0])

                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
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
                                short_realizing = -(pnl / 100) * takeouts[1]

                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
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
                        if stp3 == False:  # we hit third long tp
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = - (pnl / 100) * (takeouts[2] + takeouts[1] + takeouts[0])
                                    print("\ncurrent price : {}".format(current_price))
                                    now = datetime.now()
                                    current_time = now.strftime("%H:%M:%S")
                                    print(current_time)
                                    print(
                                        "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                            -pnl,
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
                                    short_realizing = - (pnl / 100) * (
                                            takeouts[2] + takeouts[1])
                                    print("\ncurrent price : {}".format(current_price))
                                    now = datetime.now()
                                    current_time = now.strftime("%H:%M:%S")
                                    print(current_time)
                                    print(
                                        "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                            -pnl,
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

                                short_realizing = - (pnl / 100) * takeouts[2]
                                print("\ncurrent price : {}".format(current_price))
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                print(current_time)
                                print(
                                    "Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        -pnl,
                                        short_realizing,
                                        short_amount * pnl / 100,
                                        short_amount - takeouts[2]))
                                short_amount = short_amount - takeouts[
                                    2]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue

                    if pnl <= - targets[3] and pnl >= -targets[4]:
                        if stp4 == False:
                            stp4 = True  # target hit
                            short_realizing = - (pnl / 100) * takeouts[3]
                            print("\ncurrent price : {}".format(current_price))
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(current_time)
                            print(
                                "Short target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                    -pnl, short_realizing, short_amount * -pnl / 100, short_amount - takeouts[3]))
                            short_amount = short_amount - takeouts[
                                3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue
                    if pnl <= -targets[4]:
                        print("\nWorst case scenario!")
                        print("current price : {}".format(current_price))
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        lolaki_cuurent_time = current_time
                        lolaki_target = targets[4]
                        print(current_time)
                        targets_in_pos = targets[4]
                        timestamps = current_time
                        case = 4
                        short_realizing = -(pnl / 100) * short_amount
                        long_realizing = (pnl / 100) * long_amount
                        print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        profits = profits + long_realizing + short_realizing
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue


        # fwkia.plot_cases(timestamps_for_plot, cases_for_plot)
        # fwkia.plot_cases_with_targets(timestamps_for_plot, cases_for_plot, targets_for_plot)
        return profits - fees

