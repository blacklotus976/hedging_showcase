from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client_hosted
from Futures_Statistics.Clients import mexC_Client_old
from Futures_Statistics.Clients import binance_Client
from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Services import shishuiCoinDropper
from Futures_Statistics.Services import giorgoulTheGraphPlotter as fwkia
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Services import HomelanderDoesStuff  as homelander
import time
from datetime import datetime

"""CLIENTS USED -- DON'T PAY ATTENTION HERE --BUT DON'T CHANGE ANYTHING!!!!"""
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
mexc_api = mexC_Client_old.MexcPublic
#binapi = binance_Client

#TODO: ANH_BACKTESTING_SERVICE IS A NEWER VERISON AND ALL OF THEES STUFF NEED TO BE MIGRATED THERE
"""___SIMULATOR___"""
"""LATEST DEVELOPED ENH EEA ALGO. AUTO GENERATES THE TARGETS ITS GONNA USE --USING ITACHI SERVER"""
def ENH_EEA_dynamic5(df, fees, leverage=1, oh_level=[5,10], oh_takeouts=[50,50], switch_targets_after=2, tvp=4, minutes_to_look_back=60, print_statements=False, use_frequency_as_takeouts=False):
    if print_statements:print("begann")
    if print_statements: print(f"Parameters Used: LEVERAGE={leverage}, OH_LEVEL={oh_level}, OH_TAKEOUTS={oh_takeouts}, SWITCH_TARGETS_AFTER={switch_targets_after}, TVP={tvp}, MINUTES_TO_LOOK_BACK={minutes_to_look_back}, PRINT_STATEMENTS={print_statements}, USE_FREQUENCY_AS_TAKEOUTS={use_frequency_as_takeouts}")
    close_prices = df['close'].tolist()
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

    profits = 0




    for i in range(minutes_to_look_back,len(df)):

        if i == len(df) - 1:
            if print_statements: print("\tOut of prices, last trade isn't getting counted...")
            break
        current_price = df['close'].iloc[i]



        #TODO:   short_oh_target_price
        if opened_hedge == False:

            if cases_counter%switch_targets_after==0:
                list_for_itachi = close_prices[i-minutes_to_look_back:i]
                if print_statements: print("SPECIAL LOGS\ncalling Itachi to change targets, takeouts")
                start=time.time()
                targets, takeouts = itachiTheCombsCalculator.ENH_EEA_DYN5_CALCUALTE_TARGETS_TRADITIONAL(list_for_itachi, use_frequency_as_takeouts=use_frequency_as_takeouts)
                if print_statements: print(f"Itachi responded after {time.time()-start} seconds...")
                if print_statements: print("new targets -> {}".format(targets))
                if print_statements: print("new (percentage) takeouts -> {} ".format(takeouts))


            if cases_counter>0:
                if print_statements: print("TOTAL TILL NOW: {}".format(profits))
            open_price = current_price
            open_time = datetime.utcfromtimestamp(df['timestamp'].iloc[i] / 1000)

            long_price_targets = list()
            short_price_targets = list()
            for target in targets:
                long_price_targets.append(open_price + target * open_price / 100)
                short_price_targets.append(open_price - target * open_price / 100)
            long_tvp = long_price_targets[4] - tvp / 100 * long_price_targets[4]
            long_oh_levels = [long_price_targets[0] + oh_level[0] / 100 * long_price_targets[0], long_price_targets[1] + oh_level[1] / 100 * long_price_targets[1]]
            short_oh_levels = [short_price_targets[0] - oh_level[0] / 100 * short_price_targets[0], short_price_targets[1] - oh_level[1] / 100 * short_price_targets[1]]
            short_tvp = short_price_targets[4] + tvp / 100 * short_price_targets[4]

            if print_statements: print("\nOPENED HEDGE")

            if print_statements: print('\tTargets Configured with open price [{open_price}]'), print(f'\t[LONG] {long_price_targets}'), print(f'\t[SHORT] {short_price_targets}')
            if print_statements: print(f'\t[LONG] TVP: {long_tvp}'), print(f'\t[SHORT] TVP: {short_tvp}')
            if print_statements: print(f'\t[LONG] OH LEVELS: {long_oh_levels}'), print(f'\t[SHORT] OH LEVELS: {short_oh_levels}')

            cases_counter += 1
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

            if oh_opened_hedge == True:
                if current_price < open_price:  # short extreme

                    if current_price > short_tvp:  # closing due to retrace
                        oh_opened_hedge = False
                        if not (first_Target_flag or second_Target_flag):
                            outer_hedge_loss = (short_price_targets[4] - current_price) / short_price_targets[
                                4] * leverage * 100
                            if print_statements: print(f"Outer Hedge lost: {outer_hedge_loss}")
                            oh_profit = outer_hedge_loss
                            hedge_profit += oh_profit
                            if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                            profits += oh_profit
                            continue

                    if current_price >= short_price_targets[4] and first_Target_flag:
                        if print_statements: print(
                            f"Oh closes after returning to open having secured one target, profit: {oh_profit}")
                        hedge_profit += oh_profit
                        if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                        oh_opened_hedge = False
                        profits += oh_profit
                        continue

                    if current_price <= short_oh_levels[0] and first_Target_flag == False:
                        oh_profit += (short_price_targets[4] - current_price) / short_price_targets[
                            4] * leverage * 100 * oh_takeouts[0] / 100
                        if print_statements: print(f"OH target 1 acquired, profit: {oh_profit}")
                        first_Target_flag = True
                        continue

                    if current_price <= short_oh_levels[1] and second_Target_flag == False:
                        oh_profit += (short_price_targets[4] - current_price) / short_price_targets[
                            4] * leverage * 100 * oh_takeouts[1] / 100
                        if print_statements: print(f"OH target 2 acquired, profit: {oh_profit}")
                        second_Target_flag = True
                        if print_statements: print(f"OH closes after acquiring both targets, profit: {oh_profit}")
                        oh_opened_hedge = False
                        hedge_profit += oh_profit
                        if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                        profits += oh_profit
                        continue

                if current_price > open_price:  # short extreme

                    if current_price < long_tvp:  # closing due to retrace
                        oh_opened_hedge = False
                        if not (first_Target_flag or second_Target_flag):
                            outer_hedge_loss = (current_price - long_price_targets[4]) / long_price_targets[4] * leverage * 100
                            if print_statements: print(f"Outer Hedge lost: {outer_hedge_loss}")
                            oh_profit = outer_hedge_loss
                            hedge_profit += oh_profit
                            if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                            profits += oh_profit
                            continue

                    if current_price <= long_price_targets[4] and first_Target_flag:
                        if print_statements: print(
                            f"Oh closes after returning to open having secured one target, profit: {oh_profit}")
                        hedge_profit += oh_profit
                        if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                        oh_opened_hedge = False
                        profits += oh_profit
                        continue

                    if current_price >= long_oh_levels[0] and first_Target_flag == False:
                        oh_profit += (current_price - long_price_targets[4]) / long_price_targets[4] * leverage * 100 * oh_takeouts[0] / 100
                        if print_statements: print(f"OH target 1 acquired, profit: {oh_profit}")
                        first_Target_flag = True
                        continue

                    if current_price >= long_oh_levels[1] and second_Target_flag == False:
                        oh_profit += (current_price - long_price_targets[4]) / long_price_targets[4] * leverage * 100 * oh_takeouts[1] / 100
                        if print_statements: print(f"OH target 2 acquired, profit: {oh_profit}")
                        second_Target_flag = True
                        if print_statements: print(f"OH closes after acquiring both targets, profit: {oh_profit}")
                        oh_opened_hedge = False
                        hedge_profit += oh_profit
                        if print_statements: print(f"Total Hedge Profit, profit: {hedge_profit}")
                        profits += oh_profit
                        continue

                continue


            if current_price > open_price:

                if stp1 == True:  # if returning from aan already winning short position, close
                    short_realizing = (open_price - current_price) / open_price * 100 * short_amount/100
                    long_realizing =  (current_price - open_price) / open_price * 100 * long_amount/100
                    if print_statements: print(f"Returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(short_realizing, long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                    hedge_profit += short_realizing + long_realizing  # log them
                    if print_statements:print("Hedge ended! total: {}".format(hedge_profit))
                    if print_statements:print("total: {}".format(hedge_profit))
                    if print_statements:print("==============\n")

                    returns_to_open_counter +=1

                    opened_hedge = False  # we are about to close this trade
                    profits += hedge_profit
                    continue

                if current_price <= long_price_targets[0]:
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100

                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them


                        if print_statements: print("Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements:print("Hedge ended! stats:\n")
                        if print_statements:print("total: {}".format(hedge_profit))

                        if print_statements:print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits += hedge_profit
                        continue

                if current_price > long_price_targets[0] and current_price < long_price_targets[1]:  # register first target and check if second was achieved (eea close)
                    if ltp3 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                        if print_statements : print("Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(long_realizing, short_realizing))

                        if print_statements:print("Hedge ended! stats:\n")
                        if print_statements:print("total: {}".format(hedge_profit))

                        if print_statements:print("==============\n")

                        returns_to_2_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits +=hedge_profit

                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_realizing = (current_price - open_price) / open_price * 100 * takeouts[0] / 100
                        long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                        if print_statements:print("Long target 1 hit with pnl {}, realized {} and continued with {}".format((current_price-open_price)/open_price*100, long_realizing, long_amount))
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if current_price > long_price_targets[1] and current_price < (long_price_targets[2] + long_price_targets[1]) / 2:

                    if ltp4 == True :#and pnl<=7.5:  # eea close

                        # we exit
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100

                        if print_statements: print("Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements:print("Hedge ended! stats:\n")
                        if print_statements:print("total: {}".format(hedge_profit))
                        if print_statements:print("==============\n")

                        returns_to_3_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits += hedge_profit
                        continue

                if current_price > long_price_targets[1] and current_price < long_price_targets[2]:
                    if ltp2 == False:  # we hit second long tp
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[0]+takeouts[1]) / 100
                            long_amount = long_amount - takeouts[1] - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            if print_statements:print("Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                (current_price-open_price)/open_price*100,
                                long_realizing,
                                long_amount))

                            hedge_profit = hedge_profit + long_realizing
                            continue

                        else:
                            ltp2 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[1]) / 100

                            long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            if print_statements:print("Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                (current_price-open_price)/open_price*100,
                                long_realizing,

                                long_amount))

                            hedge_profit = hedge_profit + long_realizing
                            continue

                if current_price > long_price_targets[2] and current_price < long_price_targets[3]:
                    if ltp3 == False:  # we hit third long tp
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
                                ltp1 = True
                                long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[0]+takeouts[1]+takeouts[2]) / 100
                                long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[0]
                                if print_statements: print(
                                    "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount ))

                                hedge_profit = hedge_profit + long_realizing

                                continue
                            else:
                                ltp2 = True
                                ltp3 = True
                                long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[1] + takeouts[2]) / 100
                                long_amount = long_amount - takeouts[2] - takeouts[1]
                                if print_statements: print(
                                    "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing

                                continue

                        else:

                            ltp3 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[2]) / 100
                            long_amount = long_amount - takeouts[2]

                            if print_statements: print(
                                "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100,
                                    long_realizing,
                                    long_amount))
                            hedge_profit = hedge_profit + long_realizing
                            continue




                if current_price>=long_price_targets[3] and current_price <=long_price_targets[4]:
                    if ltp4 == False:
                        ltp4 = True  # target hit
                        long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[3]) / 100
                        long_amount = long_amount - takeouts[3]
                        if print_statements: print("Long target 4 hit with pnl {}, realized {} and continued with {}".format(
                            (current_price-open_price)/open_price*100, long_realizing, long_amount))
                        hedge_profit = hedge_profit + long_realizing
                        continue

                if current_price >= long_price_targets[4]:  # worst case, f it we roll failled miserably

                    if print_statements: print("\nWorst case scenario!")
                    long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                    short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100


                    if print_statements: print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing

                    if print_statements: print("Hedge ended! total: {}\n".format(hedge_profit))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    profits = profits + long_realizing + short_realizing
                    continue

            if current_price < open_price:

                if ltp1 == True:  # position has wins from long and eea closes us
                    long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                    short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                    if print_statements: print(
                        "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                            short_realizing,
                            long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    if print_statements:print("Hedge ended! total: {}".format(hedge_profit))

                    if print_statements : print("==============\n")

                    returns_to_open_counter +=1
                    profits += hedge_profit
                    opened_hedge = False  # we are about to close this trade
                    continue

                if current_price<=short_price_targets[0]:
                    if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        if print_statements: print(
                            "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements: print("Hedge ended! total: {}".format(hedge_profit))

                        if print_statements: print("==============\n")

                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits += hedge_profit
                        continue

                if current_price < short_price_targets[0] and current_price > short_price_targets[1]:
                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        # we exit
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        if print_statements: print(
                            "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements: print("Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")
                        returns_to_2_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits += hedge_profit
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_realizing = (open_price - current_price) / open_price * 100 * takeouts[0] / 100
                        short_amount = short_amount - takeouts[0]
                        if print_statements: print("Short target 1 hit with pnl {}, realized {} and continued with {}".format(
                            (open_price-current_price)/open_price*100, short_realizing, short_amount))
                        hedge_profit = hedge_profit + short_realizing
                        continue


                if current_price < short_price_targets[1] and current_price > (short_price_targets[2] + short_price_targets[1])/2 :

                    if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        if print_statements: print(
                            "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")

                        returns_to_3_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        profits += hedge_profit
                        continue

                if current_price < short_price_targets[1] and current_price > short_price_targets[2]:

                    if stp2 == False:
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[0]+takeouts[1]) / 100
                            short_amount = short_amount - takeouts[1] - takeouts[0]
                            if print_statements: print(
                                "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                    (open_price - current_price)/open_price*100,
                                    short_realizing,
                                    short_amount))
                            hedge_profit = hedge_profit + short_realizing
                            continue

                        else:
                            stp2 = True
                            short_realizing = (open_price - current_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100

                            short_amount = short_amount - takeouts[1]
                            if print_statements: print("Short target 2 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                (open_price - current_price) / open_price * 100,
                                short_realizing,
                                short_amount))

                            hedge_profit = hedge_profit + short_realizing
                            continue



                if current_price < short_price_targets[2] and current_price > short_price_targets[3]:
                    if stp3 == False:  # we hit third long tp
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[
                                    0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                if print_statements: print(
                                    "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue

                            else:
                                stp2 = True
                                stp3 = True  # target hit
                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                             takeouts[1] + takeouts[2]) / 100
                                short_amount = short_amount - takeouts[2] - takeouts[1]
                                if print_statements: print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount ))
                                hedge_profit = hedge_profit + short_realizing
                                continue
                        else:

                            stp3 = True  # target hit

                            short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[2]) / 100
                            short_amount = short_amount - takeouts[2]
                            if print_statements:print("Short target 3 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                                (open_price - current_price) / open_price * 100,
                                short_realizing,
                                short_amount))
                            hedge_profit = hedge_profit + short_realizing
                            continue

                if current_price <= short_price_targets[3] and current_price >= short_price_targets[4]:
                    if stp4 == False:
                        stp4 = True  # target hit
                        short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[3]) / 100
                        short_amount = short_amount - takeouts[3]
                        if print_statements: print("Short target 4 hit with pnl {}, realized {} from roi {} and continued with {}".format(
                            (open_price - current_price)/open_price*100, short_realizing,, short_amount))
                        short_amount = short_amount - takeouts[3]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                        hedge_profit = hedge_profit + short_realizing
                        continue
                if current_price <= short_price_targets[4]:
                    if print_statements: print("\nWorst case scenario!")
                    long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                    short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100


                    if print_statements: print("fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                    hedge_profit = hedge_profit + long_realizing + short_realizing

                    if print_statements: print("Hedge ended! total: {}\n".format(hedge_profit))
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    profits = profits + long_realizing + short_realizing
                    continue

    if print_statements:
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

    gross = profits
    net = profits - fees
    avg_profit_per_trade = profits / cases_counter
    avg_trade_duration = 0
    win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
    statistics = {
        "cases": cases_counter,
        "extreme_cases": extreme_cases_counter,
        "returns_to_open": returns_to_open_counter,
        "returns_to_1": returns_to_1_counter,
        "returns_to_2": returns_to_2_counter,
        "returns_to_3": returns_to_3_counter,
        "profit": profits,
        "fees": fees,
        "net_profit": profits - fees,
        "avg_profit_per_trade": profits / cases_counter,
        "avg_trade_duration": avg_trade_duration,
        "win_rate": win_rate
    }
    return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics



"""SAME AS ABOVE, BUT SESSION CLOSES AFTER 25% UP. then restarts"""
def ENH_EEA_dynamic5_session(api, symbol, leverage, fees, duration_hours = 2):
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
        if profits >25 and opened_hedge == False:
            print("==========================================\nSESSION SUCCESSFULLY REACHED 25% UP, SESSION CLOSES AND IF TIME ALLOWS, WE SHALL REOPEN SESSION\n==========================================\n")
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
    return profits - fees

def handle_other_streng():
    """handle other but just closing the other with loss, but sooner, less loss"""
    return None


def handle_other(symbol, side, upper_limit, open_price, targets, takeouts, api, leverage, tolerance):
    print("Handling opposite {} position".format(side))
    returned_to_open = False
    tp1 = False
    tp2 = False
    tp3 = False
    tp4 = False
    tp5 = False
    profit = 0

    if side == 'LONG':
        price = float(api.get_future_price(symbol))
        roi = (price - open_price) / open_price * 100 * leverage
        print("Currently losing {}".format(roi))
        while roi > - upper_limit - tolerance:
            time.sleep(0.5)
            price = float(api.get_future_price(symbol))
            roi = (price - open_price) / open_price * 100 * leverage

            if roi < -upper_limit - tolerance:
                print("Won nothing")
                return 0, False
            if roi < 0 and returned_to_open:
                print("Closing with no loss!!!")
                profit = 0
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[0] and tp1:

                print("Retracing under first and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[1] and tp2:
                print("Retracing under second and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[2] and tp3:
                print("Retracing under third and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[3] and tp4:
                print("Retracing under fourth and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100

            if roi > 0 and not returned_to_open:
                returned_to_open = True
                print("Returned to open!!!")
                continue
            elif roi > targets[0] and not tp1:
                print("First TP of opposite secured")
                temp = targets[0] * takeouts[0] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp1 = True
                continue
            elif roi > targets[1] and not tp2:
                print("Second TP of opposite secured")
                temp = targets[1] * takeouts[1] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp2 = True
                continue
            elif roi > targets[2] and not tp3:
                print("Third TP of opposite secured")
                temp = targets[2] * takeouts[2] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp3 = True
                continue
            elif roi > targets[3] and not tp4:
                print("Fourth TP of opposite secured")
                temp = targets[3] * takeouts[3] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp4 = True
                continue
            elif roi > targets[4] and not tp5:
                print("Opposite position aced")
                temp = targets[4] * takeouts[4] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp5 = True
                print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage / 100

        print("Didn't retrace, closing...")
        return 0, False


    else:  # SHORT position
        price = float(api.get_future_price(symbol))
        roi = -(price - open_price) / open_price * 100 * leverage
        print("Currently losing {}".format(roi))
        while roi < upper_limit + tolerance:
            time.sleep(0.5)
            price = float(api.get_future_price(symbol))
            roi = -(price - open_price) / open_price * 100 * leverage

            if roi > -upper_limit - tolerance:
                print("Won nothing")
                return 0, False
            if roi < 0 and returned_to_open:
                print("Closing with no loss!!!")
                profit = 0
                print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True #+ abs(upper_limit - open_price) / open_price * 100 * leverage
            if roi < targets[0] and tp1:
                print("Retracing over first and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True # + abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[1] and tp2:
                print("Retracing over second and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True # + abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[2] and tp3:
                print("Retracing over third and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True # + abs(upper_limit - open_price) / open_price * 100 * leverage / 100
            if roi < targets[3] and tp4:
                print("Retracing over fourth and closing")
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True # + abs(upper_limit - open_price) / open_price * 100 * leverage /100

            if roi > 0 and not returned_to_open:
                returned_to_open = True
                print("Returned to open!!!")
                continue
            elif roi > targets[0] and not tp1:
                temp = targets[0] * takeouts[0] / 100
                print("First TP of opposite secured")

                profit = profit + temp
                print("Secured {}".format(temp))
                tp1 = True
                continue
            elif roi > targets[1] and not tp2:
                print("Second TP of opposite secured")
                temp = targets[1] * takeouts[1] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp2 = True
                continue
            elif roi > targets[2] and not tp3:
                print("Third TP of opposite secured")
                temp = targets[2] * takeouts[2] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp3 = True
                continue
            elif roi > targets[3] and not tp4:
                print("Fourth TP of opposite secured")
                temp = targets[3] * takeouts[3] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp4 = True
                continue
            elif roi > targets[4] and not tp5:
                print("Opposite position aced")
                temp = targets[4] * takeouts[4] / 100
                profit = profit + temp
                print("Secured {}".format(temp))
                tp5 = True
                #print("served {}".format(abs(upper_limit - open_price) / open_price * 100 * leverage))
                return profit, True # + abs(upper_limit - open_price) / open_price * 100 * leverage / 100


        print("Didn't retrace, closing...")
        return 0, False


def ENH_EEA_dynamic5_updated(api, symbol, leverage, fees, duration_hours = 2):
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
        # if profits >25 and opened_hedge == False:
        #     print("==========================================\nSESSION SUCCESSFULLY REACHED 25% UP, SESSION CLOSES AND IF TIME ALLOWS, WE SHALL REOPEN SESSION\n==========================================\n")
        #     run = False
        #     break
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


                    add, flag = handle_other(symbol, 'SHORT', 0, open_price, targets, takeouts, api, leverage, 5)
                    if flag:
                        short_realizing = 0
                    else:
                        short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left

                    short_realizing = short_realizing + add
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
                        add, flag =  handle_other(symbol, 'SHORT', targets[0], open_price,
                                                                         targets, takeouts, api, leverage, 5)
                        if flag:
                            short_realizing = 0
                        else:
                            short_realizing = -(pnl / 100) * short_amount
                        short_realizing =short_realizing+add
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
                        add, flag = handle_other(symbol, 'SHORT', targets[1], open_price,
                                                                         targets, takeouts, api, leverage, 5)
                        if flag:
                            short_realizing =0
                        else:
                            short_realizing = -(pnl / 100) * short_amount
                        short_realizing = short_realizing + add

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
                        add, flag =handle_other(symbol, 'SHORT', (targets[2] + targets[1]) / 2, open_price,
                                                                         targets, takeouts, api, leverage, 5)
                        if flag:
                            short_realizing = 0
                        else:
                            short_realizing = -(pnl / 100) * short_amount
                        short_realizing = short_realizing + add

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
                    add, flag = handle_other(symbol, 'LONG', 0, open_price, targets,
                                                                     takeouts, api, leverage, 5)
                    if flag:
                        long_realizing = 0
                    else:
                        long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left
                    long_realizing = long_realizing + add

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
                        add, flag =handle_other(symbol, 'LONG', targets[0], open_price, targets,
                                                                       takeouts, api, leverage, 5)
                        if flag :
                            long_realizing = 0
                        else:
                            long_realizing = (pnl / 100) * long_amount
                        long_realizing = long_realizing + add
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
                        add, flag =handle_other(symbol, 'LONG', targets[1], open_price, targets,
                                                                       takeouts, api, leverage, 5)
                        if flag:
                            long_realizing  = 0
                        else:
                            long_realizing = (pnl / 100) * long_amount
                        long_realizing = long_realizing + add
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
                        add, flag =handle_other(symbol, 'LONG', (-targets[2] - targets[1])/2, open_price, targets,
                                                                       takeouts, api, leverage, 5)
                        if flag :
                             long_realizing = 0
                        else:
                            long_realizing = (pnl / 100) * long_amount
                        long_realizing = long_realizing + add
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




def ENH(api, symbol, targets, leverage, fees, duration_hours = 2):
    print("begann")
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

    trade_counter = 0
    total_profit = 0




    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60


    run = True

    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break
        # if profits >25 and opened_hedge == False:
        #     print("==========================================\nSESSION SUCCESSFULLY REACHED 25% UP, SESSION CLOSES AND IF TIME ALLOWS, WE SHALL REOPEN SESSION\n==========================================\n")
        #     run = False
        #     break
        if opened_hedge == False:
            long = True
            short = True
            print("\nNEW POSITION\n")
            trade_counter +=1
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            #print("fees realized")
            #profits=profits-0.6
            #print('fees not realized, in the end')
            cases_counter += 1
            open_price = float(api.get_future_price(symbol))
            print("opening price: {}".format(open_price))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            ltp5 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False
            stp5 = False
            long_amount = trading_amount
            short_amount = trading_amount
            opened_hedge = True
            hedge_profit = 0

        else:

            if not (long and short):
                opened_hedge = False
                #handle logs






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

            if long:
                #close long
                if pnl < targets[0] and ltp1:
                    long = False
                    continue
                if pnl < targets[1] and ltp2:
                    long = False
                    continue
                if pnl < targets[2] and ltp3:
                    long = False
                    continue
                if pnl < targets[3] and ltp4:
                    long = False
                    continue

                if pnl < targets[3]:
                    long = False
                    continue
                    print("worst")




                #check targets
                if pnl>target[0] and pnl < target[1]:
                    if not ltp1:
                        ltp1 = True
                        continue

                if pnl > target[1] and pnl < target[2]:
                    if not ltp2:
                        ltp2 = True
                        continue

                if pnl > target[2] and pnl < target[3]:
                    if not ltp3:
                        ltp3 = True
                        continue
                if pnl > target[3] and pnl < target[4]:
                    if not ltp4:
                        ltp4 = True
                        continue
                if pnl > targets[4]:
                    if not ltp5:
                        long = True
                        ltp5 = True
                        continue

            if short:
                # close long
                if pnl > -targets[0] and stp1:
                    short = False
                    continue
                if pnl > -targets[1] and stp2:
                    short = False
                    continue
                if pnl > -targets[2] and stp3:
                    short = False
                    continue
                if pnl > -targets[3] and stp4:
                    short = False
                    continue

                if pnl > -targets[3]:
                    short = False
                    continue
                    print("worst")

                # check targets
                if pnl < -target[0] and pnl > -target[1]:
                    if not stp1:
                        stp1 = True
                        continue

                if pnl < -target[1] and pnl > -target[2]:
                    if not stp2:
                        lsp2 = True
                        continue

                if pnl < -target[2] and pnl > -target[3]:
                    if not stp3:
                        stp3 = True
                        continue
                if pnl < -target[3] and pnl > -target[4]:
                    if not stp4:
                        stp4 = True
                        continue
                if pnl < -targets[4]:
                    if not stp5:
                        short = True
                        stp5 = True
                        continue

"""to be added in Ui Ui"""


def ANH_signalIndicator(api, symbol, symbol1, takeouts, leverage, fees, minD, minP, maxL, duration_hours = 2, lol=1):
    print("begann")
    # TODO : signal trading based on ENH INDEX! -- pnl corresponds? (signal pnl), - for shorts

    trading_amount = 100

    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False

    total_profit = 0


    success = 0
    fail = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    opened_hedge = False
    run = True
    counter = 0
    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break


        if opened_hedge == False:
            print("\n=====================================")
            print("total till now: {}".format(total_profit))
            print("calculating targets")
            # x, y = homelander.calculateMinDistance(symbol1, leverage, 3)
            # minD = min(x,y)
            # minP = minD
            targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m', leverage=leverage, minDistance= minD, minProfit=minP, maxLoss=minD ,hours_to_check=1)

            #targets, x,y = itachiTheCombsCalculator.calc5_retrace2(symbol, '1m', 20, 1)
            print("starting hedge indicator")
            print("waiting for direction...")

            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            open_price = float(api.get_future_price(symbol))
            # print("helping nestor so he can have better aim, he caint iam s so we use wall hack for him:")
            # print("either enter long: {} or short {} fair price".format(
            #     uiui.decomposeTarget(open_price, leverage, targets[0], 'LONG'),
            #     uiui.decomposeTarget(open_price, leverage, targets[0], 'SHORT')))
            trading_amount = 100
            # print("helping nestor so he can have better aim, he cain't iam s so we use wall hack for him:")
            # print("either enter long: {} or short {} fair price".format(uiui.decomposeTarget(open_price, leverage, targets[0], 'LONG' ), uiui.decomposeTarget(open_price, leverage, targets[0], 'SHORT' )))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False

            opened = False
            opened_hedge = True
            counter +=1

            long = False
            short = False
            profit = 0

        else:

            time.sleep(lol)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 30 secs")
                time.sleep(30)
                continue

            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl > targets[0] and not opened:
                prices_targets = uiui.decomposeTargets(open_price,leverage,targets, 'LONG')
                print("anh indicator indicated:")
                print("LONG signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                long = True
                opened = True
                continue
            if pnl< -targets[0] and not opened:
                print("anh indicator indicated:")
                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, 'SHORT')
                print("SHORT signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                short = True
                opened = True
                continue

            if opened:
                if long:

                    if current_price < sl_price:
                        print(current_price)
                        if sl_price >= entry_price:
                            print("returns and closes")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success +=1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail +=1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        long = False
                        opened_hedge = False

                        continue


                    #check targets
                    if pnl >= targets[1] and pnl < targets[2]:
                        if not ltp1:
                            ltp1 = True
                            print("Hit first target!")
                            print(pnl - targets[0])
                            realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl >= targets[2] and pnl < targets[3]:
                        if not ltp2:
                            ltp2 = True
                            if not ltp1:
                                ltp1 = True
                                print("Hit second target --realizing also from first!")
                                print(pnl - targets[0])
                                realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]- takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue

                            print("Hit second target!")
                            print(pnl - targets[0])
                            realizing = takeouts[1] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue


                    if pnl >= targets[3] and pnl < targets[4]:
                        if not ltp3:
                            ltp3 = True
                            print("Hit third target!")
                            print(pnl - targets[0])
                            realizing = takeouts[2] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing
                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue


                    if pnl >= targets[4]:
                        if not ltp4:
                            ltp4 = True
                            print("Hit fourth target -- aced!")
                            print(pnl - targets[0])
                            realizing = takeouts[3] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit+ profit
                            print("realized: {}".format(realizing))

                            opened = False
                            long = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


                if short:

                    if current_price > sl_price:
                        print(current_price)
                        if sl_price <= entry_price:
                            print("returns and closes")
                            print(-(pnl + targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success += 1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(-( pnl+ targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        short = False
                        opened_hedge = False

                        continue

                    # check targets
                    if pnl <= -targets[1] and pnl > -targets[2]:
                        if not stp1:
                            stp1 = True
                            print("Hit first target!")
                            print(-(pnl + targets[0]))
                            realizing = - takeouts[0] / 100 * trading_amount *  (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl <= -targets[2] and pnl > -targets[3]:
                        if not stp2:
                            stp2=True
                            if not stp1:
                                stp1 = True
                                print("Hit second target! -- without first")
                                print(-(pnl + targets[0]))
                                realizing =-( takeouts[1]-takeouts[2]) / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue
                            stp2 = True
                            print("Hit second target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue

                    if pnl <= -targets[3] and pnl < -targets[4]:
                        if not stp3:
                            stp3 = True
                            print("Hit third target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing

                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue

                    if pnl <= -targets[4]:
                        if not stp4:
                            stp4 = True
                            print("Hit fourth target -- aced!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print("realized:{}".format(realizing))
                            opened = False
                            short = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


    # print(f"Total failed trades {fail}, Total successful trades {success}, both out of {counter}")
    # print(f"That means {success/counter*100}  success rate")
    print(f"Total GROSS PROFIT is {total_profit}")
    print(f"FEES, using fees {fees} (in that calculated leverage and x2) * total trades {counter} -> {fees*counter}")
    print(f"TOTAL NET CLEAN AFTER ALL -> {total_profit-fees*counter}")

def ANH_signalIndicator_sessions(api, symbol, symbol1, takeouts, leverage, fees, minD, minP, maxL):
    print("begann")
    # TODO : signal trading based on ENH INDEX! -- pnl corresponds? (signal pnl), - for shorts

    trading_amount = 100

    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False

    total_profit = 0


    success = 0
    fail = 0

    start_time = time.time()



    opened_hedge = False
    run = True
    counter = 0
    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  total_profit >=10:
            run = False
            break


        if opened_hedge == False:
            print("\n=====================================")
            print("total till now: {}".format(total_profit))
            print("calculating targets")
            targets , x,y = itachiTheCombsCalculator.calc5_retrace2_minD_minP(symbol1, '1m', leverage,  minD, minP, hours_to_check=1)
            #targets, x,y = itachiTheCombsCalculator.calc5_retrace2(symbol, '1m', 20, 1)
            print("starting hedge indicator")
            print("waiting for direction...")
            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            open_price = float(api.get_future_price(symbol))
            trading_amount = 100
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False

            opened = False
            opened_hedge = True
            counter +=1

            long = False
            short = False
            profit = 0

        else:

            time.sleep(1)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 30 secs")
                time.sleep(30)
                continue

            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl> targets[0] and not opened:
                prices_targets = uiui.decomposeTargets(open_price,leverage,targets, 'LONG')
                print("anh indicator indicated:")
                print("LONG signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                long = True
                opened = True
                continue
            if pnl< -targets[0] and not opened:
                print("anh indicator indicated:")
                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, 'SHORT')
                print("SHORT signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                short = True
                opened = True
                continue

            if opened:
                if long:

                    if current_price < sl_price:

                        if sl_price >= entry_price:
                            print("returns and closes")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success +=1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail +=1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        long = False
                        opened_hedge = False

                        continue


                    #check targets
                    if pnl >= targets[1] and pnl < targets[2]:
                        if not ltp1:
                            ltp1 = True
                            print("Hit first target!")
                            print(pnl - targets[0])
                            realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl >= targets[2] and pnl < targets[3]:
                        if not ltp2:
                            ltp2 = True
                            if not ltp1:
                                ltp1 = True
                                print("Hit second target --realizing also from first!")
                                print(pnl - targets[0])
                                realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]- takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue

                            print("Hit second target!")
                            print(pnl - targets[0])
                            realizing = takeouts[1] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue


                    if pnl >= targets[3] and pnl < targets[4]:
                        if not ltp3:
                            ltp3 = True
                            print("Hit third target!")
                            print(pnl - targets[0])
                            realizing = takeouts[2] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing
                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue


                    if pnl >= targets[4]:
                        if not ltp4:
                            ltp4 = True
                            print("Hit fourth target -- aced!")
                            print(pnl - targets[0])
                            realizing = takeouts[3] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit+ profit
                            print("realized: {}".format(realizing))

                            opened = False
                            long = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


                if short:

                    if current_price > sl_price:

                        if sl_price <= entry_price:
                            print("returns and closes")
                            print(-(-pnl + targets[0]))
                            realizing = - trading_amount * (-pnl + targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success += 1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(-(-pnl + targets[0]))
                            realizing = - trading_amount * (-pnl + targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        short = False
                        opened_hedge = False

                        continue

                    # check targets
                    if pnl <= -targets[1] and pnl > -targets[2]:
                        if not stp1:
                            stp1 = True
                            print("Hit first target!")
                            print(-(-pnl + targets[0]))
                            realizing =  takeouts[0] / 100 * trading_amount *  (-pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl <= -targets[2] and pnl > -targets[3]:
                        if not stp2:
                            stp2=True
                            if not stp1:
                                stp1 = True
                                print("Hit second target! -- without first")
                                print(-(-pnl + targets[0]))
                                realizing =( takeouts[1]-takeouts[2]) / 100 * trading_amount * (-pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue
                            stp2 = True
                            print("Hit second target!")
                            print(-(-pnl + targets[0]))
                            realizing = takeouts[1] / 100 * trading_amount * (-pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue

                    if pnl <= -targets[3] and pnl < -targets[4]:
                        if not stp3:
                            stp3 = True
                            print("Hit third target!")
                            print(-(-pnl + targets[0]))
                            realizing = takeouts[2] / 100 * trading_amount * (-pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing

                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue

                    if pnl <= -targets[4]:
                        if not stp4:
                            stp4 = True
                            print("Hit fourth target -- aced!")
                            print(-(-pnl + targets[0]))
                            realizing = takeouts[3] / 100 * trading_amount * (-pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print("realized:{}".format(realizing))
                            opened = False
                            short = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


    # print(f"Total failed trades {fail}, Total successful trades {success}, both out of {counter}")
    # print(f"That means {success/counter*100}  success rate")
    print(f"Total GROSS PROFIT is {total_profit}")
    print(f"FEES, using fees {fees} (in that calculated leverage and x2) * total trades {counter} -> {fees*counter}")
    print(f"TOTAL NET CLEAN AFTER ALL -> {total_profit-fees*counter}")
    print(f"session lasted from {start_time} till {time.time()}")
    print("\n\nchanging session\n\n")
def ANH_signalIndicator_oneTrade(api, symbol, takeouts, leverage, fees, minD, minP, maxL, duration_hours=2, lol =1):
    print("begann")
    # TODO : signal trading based on ENH INDEX! -- pnl corresponds? (signal pnl), - for shorts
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

    total_profit = 0

    success = 0
    fail = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    opened_hedge = False
    run = True
    counter = 0
    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break
        if counter>=1 and not opened_hedge:
            break
        if opened_hedge == False:
            print("total till now: {}".format(total_profit))
            print("calculating targets")
            targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol, '1m', leverage, minD, minP,
                                                                         maxLoss=maxL, hours_to_check=3)
            print("starting hedge indicator")
            print("waiting for direction...")
            now = datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            open_price = float(api.get_future_price(symbol))
            trading_amount = 100
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False

            opened = False
            opened_hedge = True
            counter += 1

            long = False
            short = False
            profit = 0

        else:

            time.sleep(lol)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 1 mins")
                time.sleep(1 * 60)
                continue

            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl > targets[0] and not opened:
                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, 'LONG')
                print("anh indicator indicated:")
                print("LONG signal opening:")
                print(
                    f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                long = True
                opened = True
                continue
            if pnl < -targets[0] and not opened:
                print("anh indicator indicated:")
                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, 'SHORT')
                print("SHORT signal opening:")
                print(
                    f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                short = True
                opened = True
                continue

            if opened:
                if long:

                    if current_price < sl_price:

                        if sl_price >= entry_price:
                            print("returns and closes")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success += 1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        long = False
                        opened_hedge = False

                        continue

                    # check targets
                    if pnl >= targets[1] and pnl < targets[2]:
                        if not ltp1:
                            ltp1 = True
                            print("Hit first target!")
                            print(pnl - targets[0])
                            realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl >= targets[2] and pnl < targets[3]:
                        if not ltp2:
                            ltp2 = True
                            print("Hit second target!")
                            print(pnl - targets[0])
                            realizing = takeouts[1] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue

                    if pnl >= targets[3] and pnl < targets[4]:
                        if not ltp3:
                            ltp3 = True
                            print("Hit third target!")
                            print(pnl - targets[0])
                            realizing = takeouts[2] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue

                    if pnl >= targets[4]:
                        if not ltp4:
                            ltp4 = True
                            print("Hit fourth target -- aced!")
                            print(pnl - targets[0])
                            realizing = takeouts[3] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print("realized:")
                            opened = False
                            long = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue

                if short:

                    if current_price > sl_price:

                        if sl_price <= entry_price:
                            print("returns and closes")
                            print(-(pnl + targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success += 1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(-(pnl + targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        short = False
                        opened_hedge = False

                        continue

                    # check targets
                    if pnl <= -targets[1] and pnl > -targets[2]:
                        if not stp1:
                            stp1 = True
                            print("Hit first target!")
                            print(-(pnl + targets[0]))
                            realizing = - takeouts[0] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl <= -targets[2] and pnl > -targets[3]:
                        if not stp2:
                            stp2 = True
                            print("Hit second target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue

                    if pnl <= -targets[3] and pnl < -targets[4]:
                        if not stp3:
                            stp3 = True
                            print("Hit third target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue

                    if pnl <= -targets[4]:
                        if not stp4:
                            stp4 = True
                            print("Hit fourth target -- aced!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print("realized:")
                            opened = False
                            short = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue

    print(f"Total failed trades {fail}, Total successful trades {success}, both out of {counter}")
    print(f"That means {success / counter * 100}  success rate")
    print(f"Total GROSS PROFIT is {total_profit}")
    print(f"FEES, using fees {fees} (in that calculated leverage and x2) * total trades {counter} -> {fees * counter}")
    print(f"TOTAL NET CLEAN AFTER ALL -> {total_profit - fees * counter}")

def ENH_EEA_dynamic5_retrace2(api, symbol, leverage, fees, duration_hours = 2):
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
                targets,percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace2(string_modified_coin, '1m', leverage, 3)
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
                        "Short retraced to pre-previous target (2->0), EEA closes the hedge. Realized {} from long and {} from short".format(
                            long_realizing, short_realizing))
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    targets_for_plot.append(targets[1])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(1)
                    print("==============\n")

                    returns_to_open_counter += 1
                    opened_hedge = False  # set itto false, as we closed and it needs to open anew

                    continue


                if pnl< targets[0]:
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
                            "Long retraced to pre-previous target (3->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_1_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue
                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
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
                            "Long retraced to pre-previous target (4->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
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
                        "Long retraced to pre-previous target (2->0), EEA closes the hedge. Realized {} from long and {} from short".format(
                            long_realizing, short_realizing))
                    hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                    print("Hedge ended! stats:\n")
                    print("total: {}".format(hedge_profit))
                    print("TOTAL TILL NOW: {}".format(profits))
                    targets_for_plot.append(targets[1])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(1)
                    print("==============\n")

                    returns_to_open_counter += 1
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
                            "Short retraced to pre-previous target (3->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_1_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue







                if pnl < -targets[1] and pnl > -targets[2]:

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
                            "Short retraced to pre-previous target (4->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                long_realizing, short_realizing))
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        print("Hedge ended! stats:\n")
                        print("total: {}".format(hedge_profit))
                        print("TOTAL TILL NOW: {}".format(profits))
                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")

                        returns_to_2_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue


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


def ANH_signalIndicator_customCandles(api, symbol, symbol1, takeouts, leverage, fees, minD, minP, duration_hours = 2, candle_capacity=60):
    print("begann")
    # TODO : signal trading based on ENH INDEX! -- pnl corresponds? (signal pnl), - for shorts
    candle = list()
    candle_initiated = False
    trading_amount = 100

    ltp1 = False
    ltp2 = False
    ltp3 = False
    ltp4 = False
    stp1 = False
    stp2 = False
    stp3 = False
    stp4 = False

    total_profit = 0


    success = 0
    fail = 0

    start_time = time.time()

    duration_seconds = duration_hours * 60 * 60

    opened_hedge = False
    run = True
    counter = 0
    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break


        if opened_hedge == False:
            print("\n=====================================")
            print("total till now: {}".format(total_profit))
            print("calculating targets")
            targets  = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m', leverage=leverage, minDistance= minD, minProfit=minP, maxLoss=minD ,hours_to_check=1)
            #targets, x,y = itachiTheCombsCalculator.calc5_retrace2(symbol, '1m', 20, 1)
            print("starting hedge indicator")
            print("waiting for direction...")

            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            open_price = float(api.get_future_price(symbol))
            # print("helping nestor so he can have better aim, he caint iam s so we use wall hack for him:")
            # print("either enter long: {} or short {} fair price".format(
            #     uiui.decomposeTarget(open_price, leverage, targets[0], 'LONG'),
            #     uiui.decomposeTarget(open_price, leverage, targets[0], 'SHORT')))
            trading_amount = 100
            # print("helping nestor so he can have better aim, he caint iam s so we use wall hack for him:")
            # print("either enter long: {} or short {} fair price".format(uiui.decomposeTarget(open_price, leverage, targets[0], 'LONG' ), uiui.decomposeTarget(open_price, leverage, targets[0], 'SHORT' )))
            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False

            opened = False
            opened_hedge = True
            counter +=1

            long = False
            short = False
            profit = 0

        else:

            time.sleep(0.5)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 30 secs")
                time.sleep(30)
                continue

            if candle_initiated:
                if len(candle)==candle_capacity:
                    candle_initiated = False
                    o = candle[0]
                    c = candle[candle_capacity-1]
                    h = max(candle)
                    l = min(candle)
                    candle.clear()
                else:
                    candle.append(current_price)
                    continue

            else:
                candle_initiated = False
                candle.clear()
                candle = list()
                continue


            pnl_comparison = ((o + c)/2 - open_price) / open_price * 100 * leverage
            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl_comparison > targets[0] and not opened:
                prices_targets = uiui.decomposeTargets(open_price,leverage,targets, 'LONG')
                print("anh indicator indicated:")
                print("LONG signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                long = True
                opened = True
                continue
            if pnl_comparison < -targets[0] and not opened:
                print("anh indicator indicated:")
                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, 'SHORT')
                print("SHORT signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                entry_price = current_price
                sl_price = open_price
                short = True
                opened = True
                continue

            if opened:
                if long:

                    if current_price < sl_price:
                        print(current_price)
                        if sl_price >= entry_price:
                            print("returns and closes")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success +=1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(pnl - targets[0])
                            realizing = trading_amount * (pnl - targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail +=1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        long = False
                        opened_hedge = False

                        continue


                    #check targets
                    if pnl_comparison >= targets[1] and pnl_comparison < targets[2]:
                        if not ltp1:
                            ltp1 = True
                            print("Hit first target!")
                            print(pnl - targets[0])
                            realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl_comparison >= targets[2] and pnl_comparison < targets[3]:
                        if not ltp2:
                            ltp2 = True
                            if not ltp1:
                                ltp1 = True
                                print("Hit second target --realizing also from first!")
                                print(pnl - targets[0])
                                realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]- takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue

                            print("Hit second target!")
                            print(pnl - targets[0])
                            realizing = takeouts[1] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue


                    if pnl_comparison >= targets[3] and pnl_comparison < targets[4]:
                        if not ltp3:
                            ltp3 = True
                            print("Hit third target!")
                            print(pnl - targets[0])
                            realizing = takeouts[2] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing
                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue


                    if pnl_comparison >= targets[4]:
                        if not ltp4:
                            ltp4 = True
                            print("Hit fourth target -- aced!")
                            print(pnl - targets[0])
                            realizing = takeouts[3] / 100 * trading_amount *  (pnl - targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit+ profit
                            print("realized: {}".format(realizing))

                            opened = False
                            long = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


                if short:

                    if current_price > sl_price:
                        print(current_price)
                        if sl_price <= entry_price:
                            print("returns and closes")
                            print(-(pnl + targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left (if left): {realizing}")

                            success += 1
                        else:
                            print("StopLoss hit, this trade was lost")
                            print(-( pnl+ targets[0]))
                            realizing = - trading_amount * (pnl + targets[0]) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                        profit = profit + realizing
                        total_profit = total_profit + profit
                        print(f"total win in this position (without fees) {profit}")

                        opened = False
                        short = False
                        opened_hedge = False

                        continue

                    # check targets
                    if pnl_comparison <= -targets[1] and pnl_comparison > -targets[2]:
                        if not stp1:
                            stp1 = True
                            print("Hit first target!")
                            print(-(pnl + targets[0]))
                            realizing = - takeouts[0] / 100 * trading_amount *  (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to entry price -> {entry_price}!!!")
                            sl_price = entry_price
                            continue

                    if pnl_comparison <= -targets[2] and pnl_comparison > -targets[3]:
                        if not stp2:
                            stp2=True
                            if not stp1:
                                stp1 = True
                                print("Hit second target! -- without first")
                                print(-(pnl + targets[0]))
                                realizing =-( takeouts[1]-takeouts[2]) / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                profit = profit + realizing
                                print(f"realized: {realizing}")
                                print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                                sl_price = prices_targets[1]
                                continue
                            stp2 = True
                            print("Hit second target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[1]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print(f"moving sl to previous (1st) target price -> {prices_targets[1]}!!!")
                            sl_price = prices_targets[1]
                            continue

                    if pnl_comparison <= -targets[3] and pnl_comparison < -targets[4]:
                        if not stp3:
                            stp3 = True
                            print("Hit third target!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[2]
                            profit = profit + realizing

                            print(f"frealized: {realizing}")
                            print(f"moving sl to previous (2nd) target price -> {prices_targets[2]}!!!")
                            sl_price = prices_targets[2]
                            continue

                    if pnl_comparison <= -targets[4]:
                        if not stp4:
                            stp4 = True
                            print("Hit fourth target -- aced!")
                            print(-(pnl + targets[0]))
                            realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                            trading_amount = trading_amount - takeouts[3]
                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print("realized:{}".format(realizing))
                            opened = False
                            short = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            continue


    # print(f"Total failed trades {fail}, Total successful trades {success}, both out of {counter}")
    # print(f"That means {success/counter*100}  success rate")
    print(f"Total GROSS PROFIT is {total_profit}")
    print(f"FEES, using fees {fees} (in that calculated leverage and x2) * total trades {counter} -> {fees*counter}")
    print(f"TOTAL NET CLEAN AFTER ALL -> {total_profit-fees*counter}")

