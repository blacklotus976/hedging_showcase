from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import mexC_Client_old
from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import Mexc_Selenium_Client as handler
from Futures_Statistics.Services.MeiMeiLiveReport import  MeiMei_Informs as reporter
import time

from datetime import datetime
"""CLIENTS USED -- DON'T PAY ATTENTION HERE --BUT DON'T CHANGE ANYTHING!!!!"""
report = reporter(SECRETS["DISCORD_WEBHOOK_4"])
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
mexc_api_giorgos = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_SIBEN_API_KEY"], SECRETS["MEXC_SIBEN_SECRET_KEY"])
LEVERAGE = 30
QUANTITY = 1*LEVERAGE + 1

"""COMMENT: this one skips not-needed calculations, just checks for first target, isn;t representative"""
def siba_LIVE(api, symbol, symbol1, takeouts, leverage, fees, minD, minP, maxL, format, duration_hours = 2, lol=1):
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
            report.send_message(f"Total pnl till now (without fees) : {total_profit}")

            print("\n=====================================")
            print("total till now: {}".format(total_profit))
            print("calculating targets")
            targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m', leverage=leverage, minDistance= minD, minProfit=minP, maxLoss=minD ,hours_to_check=1)

            print("starting hedge indicator")
            print("waiting for direction...")

            handler.set_quantity(QUANTITY)

            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(f"Time ENH initiated:{current_time}")
            open_price = float(api.get_future_price(symbol))
            print(f"general open price --future stop-loss:{open_price}")
            general_prices = uiui.decomposeTargets(open_price, leverage, targets, format, 'LONG')
            long_open = general_prices[0] #- 0.0001
            general_prices = uiui.decomposeTargets(open_price,leverage,targets, format, 'SHORT')
            short_open = general_prices[0] #+ 0.0001
            print(f"to open long we must hit {long_open} and for short we must hit {short_open}")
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

            time.sleep(lol)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 30 secs")
                time.sleep(30)
                continue

            #pnl = (current_price - open_price) / open_price * 100 * leverage

            if current_price >= long_open and not opened:
                print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                handler.open_position_quantity_loaded('LONG')
                #handler.open_position(side='LONG', quantity=QUANTITY)
                print("-----------------------------------\nend of handlers' logs\n")


                prices_targets = uiui.decomposeTargets(open_price,leverage,targets, format, 'LONG')

                print("LONG signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                print(targets)
                print(prices_targets)

                entry_price = current_price
                sl_price = open_price
                long = True
                opened = True

                report.send_message(f"opened LONG at {current_price}")

                continue

            if current_price <= short_open and not opened:
                print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                #handler.open_position(side='SHORT', quantity=QUANTITY)
                handler.open_position_quantity_loaded('SHORT')
                print("-----------------------------------\nend of handlers' logs\n")

                prices_targets = uiui.decomposeTargets(open_price, leverage, targets, format,'SHORT')

                print("SHORT signal opening:")
                print(f"Entry price: {current_price}, Targets: ({prices_targets[1]}, {targets[1] - targets[0]}%), ({prices_targets[2]}, {targets[2] - targets[0]}%), ({prices_targets[3]}, {targets[3] - targets[0]}%), ({prices_targets[4]}, {targets[4] - targets[0]}%), StopLoss: ({open_price}, {-targets[0]}%)")
                print(targets)
                print(prices_targets)

                entry_price = current_price
                sl_price = open_price
                short = True
                opened = True

                report.send_message(f"opened SHORT at {current_price}")

                continue

            if opened:
                if long:
                    # if current_price < sl_price:\
                    if current_price < open_price:
                        #print(current_price)
                        # if sl_price >= entry_price:
                        #     print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        #     handler.close_all_positions()
                        #     print("-----------------------------------\nend of handlers' logs\n")
                        #
                        #     print("returns and closes")
                        #     now = datetime.now()
                        #     current_time = now.strftime("%H:%M:%S")
                        #     print(f"time associated with retracement:{current_time}")
                        #     print(pnl - targets[0])
                        #     realizing = trading_amount * (pnl - targets[0]) / 100
                        #     print(f"realizing left (if left): {realizing}")
                        #
                        #     report.send_message(f"Stop-Loss hit --LONG-- at {current_price}")
                        #
                        #     success +=1
                        # else:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            print("StopLoss hit, this trade was lost")
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(f"time associated with stoploss:{current_time}, price associated with sl hit:{current_price}")
                            pnl = (current_price - entry_price) / open_price * 100 * leverage
                            realizing = trading_amount * (pnl) / 100
                            print(f"realizing left: {realizing}")
                            fail +=1

                            report.send_message(f"Stop-Loss hit --LONG-- at {current_price}")

                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"total win in this position (without fees) {profit}")

                            opened = False
                            long = False
                            opened_hedge = False

                            continue


                    #check targets
                    if current_price > prices_targets[1]:
                        if not ltp1:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            ltp1 = True
                            print("closing because takeouts are all on first!")
                            print("Hit target!")
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(f"time associated with tp hit:{current_time}, price associated with tp hit:{current_price}")

                            pnl = (current_price - entry_price) / entry_price * 100 * leverage
                            realizing = takeouts[0] / 100 * trading_amount * (pnl) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")

                            opened = False
                            long = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")
                            total_profit = total_profit + profit

                            report.send_message(f"Closed Position after hitting TP --LONG-- at {current_price}")
                            continue






                if short:

                    #if current_price > sl_price:
                    if current_price > open_price:
                        #print(current_price)
                        # if sl_price <= entry_price:
                        #     print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        #     handler.close_all_positions()
                        #     print("-----------------------------------\nend of handlers' logs\n")
                        #
                        #     print("returns and closes")
                        #     now = datetime.now()
                        #     current_time = now.strftime("%H:%M:%S")
                        #     print(f"time associated with retracement:{current_time}")
                        #     print(-(pnl + targets[0]))
                        #     realizing = - trading_amount * (pnl + targets[0]) / 100
                        #     print(f"realizing left (if left): {realizing}")
                        #
                        #     success += 1
                        #     report.send_message(f"Stop-Loss hit --SHORT-- at {current_price}")
                        # else:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            print("StopLoss hit, this trade was lost")
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(f"time associated with stop-loss:{current_time}, price associated with sl hit:{current_price}")
                            pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                            realizing =  trading_amount * (pnl) / 100
                            print(f"realizing left: {realizing}")
                            fail += 1

                            report.send_message(f"Stop-Loss hit --SHORT-- at {current_price}")

                            profit = profit + realizing
                            total_profit = total_profit + profit
                            print(f"total win in this position (without fees) {profit}")

                            opened = False
                            short = False
                            opened_hedge = False

                            continue

                    # check targets
                    if current_price < prices_targets[1]:
                        if not stp1:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            stp1 = True
                            print("Hit first target!")
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            print(f"time associated with tp hit:{current_time}, price associated with tp hit:{current_price}")
                            pnl = -(current_price - entry_price) / entry_price * 100 * leverage
                            realizing =  takeouts[0] / 100 * trading_amount * (pnl) / 100
                            trading_amount = trading_amount - takeouts[0]
                            profit = profit + realizing
                            print(f"realized: {realizing}")
                            print("closing because takeouts are all on first!")

                            opened = False
                            short = False
                            opened_hedge = False
                            print(f"total win in this position (without fees) {profit}")

                            total_profit = total_profit + profit

                            report.send_message(f"Closed Position after hitting TP --SHORT-- at {current_price}")
                            continue


    # print(f"Total failed trades {fail}, Total successful trades {success}, both out of {counter}")
    # print(f"That means {success/counter*100}  success rate")
    print(f"Total GROSS PROFIT is {total_profit}")
    print(f"FEES, using fees {fees} (in that calculated leverage and x2) * total trades {counter} -> {fees*counter}")
    print(f"TOTAL NET CLEAN AFTER ALL -> {total_profit-fees*counter}")


def Siben_live(api, symbol, symbol1, leverage, fees, minP=3, minD=2, duration_hours=2, request_time=1):
    print("begann")
    # initializing lists for SIBA Visuals
    timestamps_for_plot_SIBA = list()
    cases_for_plot_SIBA = list()

    # initializing lists for ENH
    targets_for_plot = list()
    timestamps_for_plot = list()
    cases_for_plot = list()
    # GENERAL INITIALIZATIONS
    siba = False  # -> use to set it opened
    siba_dir = "not opened yet"  # / "LONG" / "SHORT"
    siba1 = False  # ->target1 --used for distinction
    siba2 = False  # ->target2 --used for distinction
    siba3 = False  # ->target3 --used for distinction
    siba4 = False  # ->target4 --used for distinction
    siba_entry = None  # -> keeps entry pnl
    siba_sl = None  # -> keeps sl pnl
    result = [0, 0, 0, 0, 0]  # -> binary form of result
    siba_profit = 0  # -> total profit of position
    siba_takeouts = [75, 25, 0, 0]  # -> takeouts used

    total_siba = 0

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
    i = 0

    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:
        #i +=1
        if not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break
        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            time.sleep(1)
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
            while abs(pnl) > targets[3]:
                time.sleep(0.5)
                try:
                    current_price = float(api.get_future_price(symbol))
                except:
                    print("error found, retrying in 3 mins")
                    time.sleep(1 * 60)
                    continue
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl) >= targets[4] + 5 and first_Target_flag == False:
                    first_Target_flag = True
                if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
                    second_Target_flag = True
                    break
            if oh_opened_hedge:
                if not first_Target_flag:
                    # print("THIS OH WON NOTHING")
                    oh_opened_hedge = False
                oh_opened_hedge = False

        if opened_hedge == False:

            if cases_counter % 1 == 0:
                string_modified_coin = symbol[:-4]
                string_modified_coin = string_modified_coin + '/USDT'
                # ENH PP2 TARGETS
                # targets, percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace2_minD_minP(string_modified_coin, '1m', leverage, minD=minD, minP=minP, hours_to_check= 3)
                targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m', leverage=leverage, minDistance=minD, minProfit=minP, maxLoss=minD, hours_to_check=1)  # SIBA TARGETS
                print("QUANTITY sent")
                handler.set_quantity(QUANTITY)

                print("new targets -> {}".format(targets))
                percentage_takeouts = [0, 0, 0, 0, 0, 0]
                takeouts = percentage_takeouts

            print(f"TOTAL SIBA TILL NOW: {total_siba}")
            siba_dir = "not opened yet"
            print("NEW POSITION -- restarting/resetting SIBA")
            print(f"SIBA DIRECTION: {siba_dir}")
            siba_trading_amount_left = 100
            siba = False

            siba1 = False
            siba2 = False
            siba3 = False
            siba4 = False
            siba_entry = None
            siba_sl = None
            result = [0, 0, 0, 0, 0]
            siba_profit = 0
            siba_takeouts = [100, 0, 0, 0]
            siba_takeouts_amount = 100

            now = datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            cases_counter += 1
            open_price = float(handler.get_future_price('BTC'))#float(api.get_future_price(symbol)) #
            print("opening price: {} --gonna use for future stop-loss".format(open_price))
            long_targets = uiui.decomposeTargets(open_price, leverage, targets, 4, 'LONG' )
            print("we shall open long at {}".format(long_targets[0]))
            short_targets = uiui.decomposeTargets(open_price, leverage, targets, 4, 'SHORT')
            print("we shall open short at {}".format(short_targets[0]))
            print(f"General long targets are {long_targets} and general short are {short_targets}")

            ltp1 = False
            ltp2 = False
            ltp3 = False
            ltp4 = False
            stp1 = False
            stp2 = False
            stp3 = False
            stp4 = False

            opened_hedge = True


        else:

            # get live price
            time.sleep(request_time)
            try:
                # if i%2==0:
                #current_price = float(api.get_future_price(symbol))
                current_price = float(handler.get_future_price('BTC'))
                # else:
                #     current_price = float(api1.get_future_price(symbol))
            except:
                print("error found, retrying in 1 mins")
                time.sleep(1 * 60)
                continue

            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl > 0:

                """Closing SHORT SIBA --stop-loss"""
                if siba and siba_dir == 'SHORT':

                    print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                    handler.close_all_positions()
                    print("-----------------------------------\nend of handlers' logs\n")

                    print(f"\nSIBA hits stop-loss, lost: {- (pnl + targets[0]) * siba_takeouts_amount / 100}")
                    siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts_amount / 100
                    print(f"SIBA CLOSED, lost: {siba_profit} %")
                    report.send_message(f"SHORT hit stop loss, lost {siba_profit}%")
                    total_siba = total_siba + siba_profit
                    siba = False
                    cases_for_plot_SIBA.append(0)

                if stp1 == True:
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print(current_time)
                    print("ENH LOGS: returning to long after a winning short position!")

                    targets_for_plot.append(targets[0])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(0)
                    print("==============\n")
                    returns_to_open_counter += 1
                    opened_hedge = False  # we are about to close this trade
                    continue

                if stp2 == True:
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print(current_time)
                    print("ENH LOGS: Short retraced to pre-previous target (2->0), EEA closes the hedge")

                    targets_for_plot.append(targets[1])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(1)
                    print("==============\n")
                    returns_to_open_counter += 1
                    opened_hedge = False  # set itto false, as we closed and it needs to open anew

                    continue

                if pnl < targets[0]:
                    """ CLOSING SIBA AFTER HITTING FIRST TARGET --retraces to open """
                    if siba and siba_dir == 'LONG' and siba1:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(1)
                        print("SIBA returns to open price after having hit first target")
                        siba = False
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        report.send_message(f"LONG retraced to open, won {siba_profit}%")
                        total_siba = total_siba + siba_profit

                    """CASE WHERE WE FORCE STOP IF ABOVE STATEMENT FAILED """
                    if ltp3 == True:
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print("\nENH LOGS: Long retraced to pre-previous target (3->1), EEA closes the hedge.")
                        if siba:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl + targets[0])}")

                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")
                            report.send_message(f"LONG wasn't closed right, realized remaining {force_realizing}%")
                            cases_for_plot_SIBA.append(2)

                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")
                        returns_to_1_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    """CLOSING SIBA AFTER HITTING SECOND` TARGET --retraces to first """
                    if siba and siba_dir == 'LONG' and siba2:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(2)
                        print("\nSIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(f"LONG retraced to first target, realized remaining {siba_profit}%")

                    """OPENING SIBA WITH LONG DIRECTION """
                    if siba == False and siba_dir == "not opened yet":
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.open_position_quantity_loaded('LONG')
                        print("-----------------------------------\nend of handlers' logs\n")
                        report.send_message(f"SIBA initiated/opened, long signal, price = {current_price}")
                        # initialize and print signal -> logging purposes
                        print(f"SIBA initiated/opened, long signal, price = {current_price}\n")
                        siba_dir = 'LONG'
                        siba = True
                        siba_sl = 0
                        siba_entry = targets[0]

                    """EEA CLOSES ENH, FORCE CLOSING SIBA IF STILL OPEN"""
                    if ltp4 == True:  # and pnl<=7.5:  # eea close
                        print("\nENH LOGS: RETURNS TO SECOND --LONG")
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        if siba:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")
                            print(f"\nforce closing SIBA --helper pnl->{pnl}")

                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100

                            report.send_message(f"Siba didn't close right, force closing, realizing {force_realizing}%")
                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")

                            cases_for_plot_SIBA.append(3)

                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")
                        returns_to_2_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print("\nENH LOGS: Hit first target")
                        continue

                if pnl > targets[1] and pnl < targets[2]:
                    """SIBA CLOSES AFTER RETURNING TO SECOND AFTER HITTING THIRD TARGET"""
                    if siba and siba_dir == 'LONG' and siba3:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to second target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(f"LONG retraces to 2nd after having hit 3rd, realizing {siba_trading_amount_left * (pnl - targets[0]) / 100}%")

                    """SIBA HITS TARGET"""
                    if siba and siba1 == False and siba_dir == 'LONG':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        siba1 = True
                        print(
                            f"SIBA --long-- hit first target, realized: {(pnl - targets[0]) * siba_takeouts[0] / 100} !, price associated = {current_price}")
                        siba_sl = targets[0]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[0] / 100
                        result[1] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                        report.send_message(
                            f"LONG hits first target, realizing all due to configuration: {(pnl - targets[0]) * siba_takeouts[0] / 100}%")

                    if ltp2 == False:  # we hit second long tp
                        print("\nENH LOGS: Hit second target")
                        if ltp1 == False:
                            ltp1 = True
                            ltp2 = True
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")

                            continue

                        else:
                            ltp2 = True  # target hit
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                if pnl > targets[2] and pnl < targets[3]:
                    """HITTING SIBA SECOND TARGET"""
                    if siba and siba2 == False and siba_dir == 'LONG':
                        siba2 = True
                        print(
                            f"SIBA --long-- hit second target, realized: {(pnl - targets[0]) * siba_takeouts[1] / 100} !, price associated = {current_price}")
                        report.send_message(
                            f"LONG hits second target, realizing none due to configuration")

                        siba_sl = targets[1]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[1] / 100
                        result[2] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]

                    if ltp3 == False:  # we hit third long tp
                        print("\nENH LOGS: Hit third target")
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2 = True
                                ltp1 = True
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                continue

                            else:
                                ltp2 = True
                                ltp3 = True
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                continue

                        else:

                            ltp3 = True  # target hit
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                if pnl >= targets[3] and pnl <= targets[4]:
                    """HITTING THIRD SIBA TARGET"""
                    if siba and siba3 == False and siba_dir == 'LONG':
                        report.send_message(
                            f"LONG hits third target, realizing none due to configuration")
                        siba3 = True
                        print(
                            f"SIBA --long-- hit third target, realized: {(pnl - targets[0]) * siba_takeouts[2] / 100} !, price associated = {current_price}")
                        siba_sl = targets[3]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[2] / 100
                        result[3] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]

                    if ltp4 == False:
                        print("\nENH LOGS: Hit fourth target")
                        ltp4 = True  # target hit
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        continue

                """SIBA ACING EVERYTHING"""
                if pnl >= targets[4]:  # worst case, f it we roll failled miserably
                    print("\nENH LOGS: EXTREME CASE")
                    if siba4 == False and siba_dir == 'LONG':
                        report.send_message(
                            f"LONG hits 4th target, realizing none due to configuration")
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --long-- hit fourth target --ACED--, realized: {(pnl - targets[0]) * siba_takeouts[3] / 100} !, price associated = {current_price}")
                        siba_sl = targets[4]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[3] / 100
                        result[4] = 1

                        siba = False
                        total_siba = total_siba + siba_profit

                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    targets_for_plot.append(targets[4])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(4)
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

            if pnl < 0:
                """SIBA LONG STOP-LOSS"""
                if siba and siba_dir == 'LONG':
                    print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                    handler.close_all_positions()
                    print("-----------------------------------\nend of handlers' logs\n")


                    cases_for_plot_SIBA.append(0)
                    print(f"SIBA hits stop-loss, lost: {(pnl - targets[0]) * siba_trading_amount_left / 100} , price associated = {current_price}")
                    siba_profit = siba_profit + (pnl - targets[0]) * siba_trading_amount_left / 100
                    print(f"SIBA CLOSED, lost: {siba_profit} %")
                    total_siba = total_siba + siba_profit
                    siba = False
                    report.send_message(f"SIBA hits stop-loss, lost: {(pnl - targets[0]) * siba_trading_amount_left / 100}")

                """SIBA SHORT RETRACING TO OPEN"""
                if pnl > -targets[0]:
                    if siba and siba_dir == 'SHORT' and siba1:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(1)
                        print("SIBA returns to open price after having hit first target")
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(
                            f"SHORT returns to open after having hit first target, won {siba_profit}")

                if ltp1 == True:  # position has wins from long and eea closes us
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    # print(current_time)
                    print("ENH LOGS: returning to short after a winning long position!")

                    targets_for_plot.append(targets[0])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(0)
                    print("==============\n")

                    returns_to_open_counter += 1
                    opened_hedge = False  # we are about to close this trade
                    continue

                if ltp2 == True:
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    print("ENH LOGS: returning to short after a winning long position --second target was hit!")

                    targets_for_plot.append(targets[1])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(1)
                    print("==============\n")

                    returns_to_open_counter += 1
                    opened_hedge = False  # set itto false, as we closed and it needs to open anew

                    continue

                """OPENING SIBA SHORT"""
                if pnl < -targets[0] and pnl > -targets[1]:
                    if siba == False and siba_dir == "not opened yet":
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.open_position_quantity_loaded('SHORT')
                        print("-----------------------------------\nend of handlers' logs\n")
                        report.send_message(
                            f"SHORT Siba initiated, price = {current_price}")

                        # initialize and print signal -> logging purposes
                        print(f"\nSIBA initiated/opened, SHORT signal at price = {current_price}")
                        siba_dir = 'SHORT'
                        siba_sl = 0
                        siba = True
                        siba_entry = targets[0]

                    """SIBA RETURNS TO FIRST TARGET --SHORT"""
                    if siba and siba_dir == 'SHORT' and siba2:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(2)

                        print("SIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * -(pnl + targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(
                            f"SHORT returns to first target, won  {siba_profit}%")

                    if stp3 == True:  # and pnl>=-7.5:  # eea close
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        # print(current_time)
                        print("ENH LOGS: Short retraced to pre-previous target (3->1), EEA closes the hedge.")
                        if siba:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")

                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl - targets[0])}")
                            report.send_message(
                                f"SHORT siba didn't close right, force closing : {force_realizing}")
                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")
                            cases_for_plot_SIBA.append(2)

                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_1_counter += 1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                if pnl < -targets[1] and pnl > -targets[2]:

                    """SIBA SHORT HITTING FIRST TARGET"""
                    if siba and siba1 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        siba1 = True
                        print(
                            f"SIBA --short-- hit first target, realized: {- (pnl + targets[0]) * siba_takeouts[0] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[0]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[0] / 100

                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                        result[1] = 1
                        report.send_message(
                            f"SHORT hits first target, realizing all due to configuration: {- (pnl + targets[0]) * siba_takeouts[0] / 100}%")

                    """SIBA RETRACING FROM THIRD TARGET TO SECOND"""
                    if siba and siba_dir == 'SHORT' and siba3:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to first target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * -(pnl + targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                        report.send_message(
                            f"SHORT retraces to first target, realizing none due to configuration: {siba_trading_amount_left * -(pnl + targets[0]) / 100}%")

                    if stp4 == True:
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")

                        print("\nENH LOGS: Short retraced to pre-previous target (4->2), EEA closes the hedge")
                        if siba:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")


                            siba = False
                            cases_for_plot_SIBA.append(3)
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl + targets[0])}")

                            total_siba = total_siba + force_realizing
                            report.send_message(
                                f"SIBA didn't close right, force closing {force_realizing}")
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")

                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")

                        returns_to_2_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                    if stp2 == False:
                        print("\nENH LOGS: hit second target --short")
                        if stp1 == False:
                            stp1 = True
                            stp2 = True
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                        else:
                            stp2 = True
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                if pnl < -targets[2] and pnl > -targets[3]:
                    """SIBA HITS SECOND TARGET --SHORT"""
                    if siba and siba2 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        siba2 = True
                        print(
                            f"SIBA --short-- hit second target, realized: {- (pnl + targets[0]) * siba_takeouts[1] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[1]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[1] / 100
                        result[2] = 1
                        report.send_message(
                            f"SHORT hits second target, realizing none due to configuration: {- (pnl + targets[0]) * siba_takeouts[1] / 100}%")
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]

                    if stp3 == False:  # we hit third long tp
                        print("\nENH LOGS: hit third target --SHORT")
                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                stp3 = True
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                continue

                            else:
                                stp2 = True
                                stp3 = True
                                now = datetime.now()
                                current_time = now.strftime("%H:%M:%S")
                                short_amount = short_amount - takeouts[2] - takeouts[
                                    1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                continue

                        else:

                            stp3 = True
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                if pnl <= - targets[3] and pnl >= -targets[4]:
                    """SIBA HITTING THIRD TARGET"""
                    if siba and siba3 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")

                        siba3 = True
                        print(
                            f"SIBA --short-- hit third target, realized: {- (pnl + targets[0]) * siba_takeouts[2] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[2]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[2] / 100
                        result[3] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]
                        report.send_message(
                            f"SHORT hit third target, realizing none due to configuration")

                    if stp4 == False:
                        print("\nENH LOGS: hit fourth target --SHORT")
                        stp4 = True
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        continue

                if pnl <= -targets[4]:
                    """SIBA ACES --SHORT"""


                    if siba and siba4 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --short-- hit fourth target --ACED--, realized: {- (pnl + targets[0]) * siba_takeouts[3] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[3]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[3] / 100
                        result[4] = 1
                        siba = False
                        total_siba = total_siba + siba_profit
                        report.send_message(
                            f"SHORT aced, realizing none due to configuration")

                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    # print(current_time)
                    targets_for_plot.append(targets[4])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(4)
                    extreme_cases_counter += 1
                    opened_hedge = False
                    oh_opened_hedge = True
                    continue

    print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter, cases_counter, (
            cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                 extreme_cases_counter / cases_counter * 100))

    print(
        f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, returns to 3rd tp {returns_to_3_counter}, extreme case: {extreme_cases_counter}")
    print(
        f"general cases %:\n returns to open: {returns_to_open_counter / cases_counter * 100}, return to first tp: {returns_to_1_counter / cases_counter * 100}, returns to second tp{returns_to_2_counter / cases_counter * 100}, returns to 3rd tp {returns_to_3_counter / cases_counter * 100},  extreme case: {extreme_cases_counter / cases_counter * 100}")

    print("after all: we got total profit of {}".format(profits))

    print("calculating total fees:\n")
    fee = fees * cases_counter
    print("total fees are: {}".format(fee))
    print("final profit = {}".format(profits - fee))

    print("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
    print("OH TOTAL FEES ARE: {}".format(oh_counter * fees))
    print("OH REAL TOTAL is {}".format(oh_total_profit - oh_counter * fees))
    print("and allat using targets {}".format(targets))
    print("\n\n")

    print(
        f"SIBA: TOTAL GROSS = {total_siba}, TOTAL NET AFTER {cases_counter} trades = {total_siba - fees * cases_counter}")
    report.send_message(
        f"All in all: SIBA: TOTAL GROSS = {total_siba}, TOTAL NET AFTER {cases_counter} trades = {total_siba - fees * cases_counter}")
    return profits - fees

"""This one should be enough"""

time.sleep(0) #available time to set browser]
print(mexc_api.get_future_price('AEVO_USDT'))
#siba_LIVE(mexc_api, 'MYRO_USDT', 'MYRO/USDT', [100,0,0,0], 30, 0.01*30*2, minD=5, minP=7, maxL=3, format='not used yet', duration_hours=4, lol=0.5)
Siben_live(mexc_api, 'YFI_USDT', 'YFI/USDT', LEVERAGE, LEVERAGE*2*0.01, 5, 3, 10, 0)
#TODO: see Siba_live taregets decomposals for the main. it's the correct one. make it work on others as well.
