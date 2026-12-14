from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import mexC_Client_old
from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Services import UiUiTheAnalyser as uiui, EFindsEntryPrices as eloras
from Futures_Statistics.Clients import Mexc_Selenium_Client as handler,  MXC_Client as client
from Futures_Statistics.Services.MeiMeiLiveReport import MeiMei_Informs as reporter
import time
api_key =  SECRETS["MEXC_SIBEN_API_KEY"]  #'<MEXC_OLD_API_KEY> '
secret_key = SECRETS["MEXC_SIBEN_SECRET_KEY"] #SECRETS["MEXC_OLD_SECRET_KEY"]
mexcOficialAPI = client.mexcClient(api_key, secret_key)

from datetime import datetime
"""CLIENTS USED -- DON'T PAY ATTENTION HERE --BUT DON'T CHANGE ANYTHING!!!!"""
report = reporter(SECRETS["DISCORD_WEBHOOK_4"])
mexc_api = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
mexc_api_giorgos = mexC_Client_old.MexCCLIENT_HOSTED(SECRETS["MEXC_SIBEN_API_KEY"], SECRETS["MEXC_SIBEN_SECRET_KEY"])
LEVERAGE = 10
QUANTITY = 1*LEVERAGE + 1

def Siben_live_prices(api, symbol, symbol1, leverage, fees, format, minP=3, minD=2,  duration_hours=2, request_time=1):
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
            if cases_counter!=0:
                coin, op, cl = mexcOficialAPI.history_positions()
                print(
                    f"actual results of last trade: opened at {op} closed at {cl} -> {(op - cl) / op * 100 * LEVERAGE}% if short or {(cl-op) / op * 100 * LEVERAGE}% if long")

            string_modified_coin = symbol[:-4]
            string_modified_coin = string_modified_coin + '/USDT'
            # ENH PP2 TARGETS
            # targets, percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace2_minD_minP(string_modified_coin, '1m', leverage, minD=minD, minP=minP, hours_to_check= 3)
            targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m', leverage=leverage, minDistance=minD, minProfit=minP, maxLoss=minD, hours_to_check=1)  # SIBA TARGETS
            #targets = gradientDescentApproach.trading_strategy(symbol1, '1m', leverage, 1, min_distance=minD, min_profit=minP,
                                                 # max_loss=50)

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

            """ADJUSTMENTS HAPPEN IN LONG/SHORT OPENING PRICES, ALWAYS ONE EARLIER AND EACH TARGET ONE LATER"""
            open_price = float(handler.get_future_price())#float(api.get_future_price(symbol)) #
            print("opening price: {} --gonna use for future stop-loss".format(open_price))
            long_targets_prices = uiui.decomposeTargets(open_price, leverage, targets, len(str(format))-2, 'LONG')
            long_open = long_targets_prices[0]
            long_theoretical = long_targets_prices[0]
            best_price, total_volume, safety_advice = eloras.find_best_price(symbol1, long_open, QUANTITY, 'buy')
            print(f"price altered")
            long_open = best_price

            # long_open = uiui.reformat_price(long_targets_prices[0] - format, len(str(format))-2)
            # print("we shall open long at {} (gets adjusted to {} by reducing by {})".format(long_targets_prices[0], long_open, format))
            short_targets_prices = uiui.decomposeTargets(open_price, leverage, targets, len(str(format))-2, 'SHORT')
            short_open = short_targets_prices[0]
            short_theoretical = short_targets_prices[0]
            best_price, total_volume, safety_advice = eloras.find_best_price(symbol1, short_open, QUANTITY, 'sell')
            print(f"price altered")
            short_open = best_price

            last_checked = time.time()

            # short_open = uiui.reformat_price(short_targets_prices[0] + format, len(str(format))-2)
            # print("we shall open short at {} (gets adjusted to {} by adding {})".format(short_targets_prices[0], short_open, format))

            print(f"General long targets are {long_targets_prices} and general short are {short_targets_prices}")
            #TODO: ??????
            # print("adjusting targets for the delay problem")
            # for i in range(len(long_targets_prices)):
            #     if i == 0:
            #         long_targets_prices[i] = long_open
            #     else:
            #         #print(f"we add to {long_targets_prices[i]} : {format} and get {long_targets_prices[i] + format}")
            #         long_targets_prices[i] = uiui.reformat_price(long_targets_prices[i] + format, len(str(format))-2)
            #
            # for i in range(1,len(short_targets_prices)):
            #     if i == 0:
            #         short_targets_prices[i] = short_open
            #     else:
            #         #print(f"we remove from {short_targets_prices[i]} : {format} and get {short_targets_prices[i] - format}")
            #         short_targets_prices[i] = uiui.reformat_price(short_targets_prices[i] - format, len(str(format))-2)
            #
            # print(f"ADJUSTED: General long targets are {long_targets_prices} and general short are {short_targets_prices}")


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


            start = time.time()


            if siba == False and siba_dir == "not opened yet":
                if time.time()-last_checked >= 10:
                    print("rearranging entry prices")
                    best_price, total_volume, safety_advice = eloras.find_best_price(symbol1, long_open, QUANTITY,
                                                                                     'buy')


                    long_open = best_price

                    best_price, total_volume, safety_advice = eloras.find_best_price(symbol1, short_open, QUANTITY,
                                                                                     'sell')


                    short_open = best_price
                    print(f"new long open {long_open} (original {long_theoretical} new short open {short_open} (original {short_theoretical}")
                    last_checked = time.time()

            #TODO: add times till actions
            # get live price
            #time.sleep(request_time)
            try:
                # if i%2==0:
                #current_price = float(api.get_future_price(symbol))
                current_price = float(handler.get_future_price())
                # else:
                #     current_price = float(api1.get_future_price(symbol))
            except:
                print("error found, retrying in 1 mins")
                time.sleep(1 * 60)
                continue



            """ABOVE ENH-ENTRY PRICE"""
            if current_price >= open_price:

                """Closing SHORT SIBA --stop-loss"""
                if siba and siba_dir == 'SHORT':

                    print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                    handler.close_all_positions()
                    print("-----------------------------------\nend of handlers' logs\n")
                    print(f"code reached after {time.time() - start} seconds")
                    late_price = float(handler.get_future_price())
                    print(f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price)/current_price*100} %")



                    pnl = - (current_price - short_open) / short_open * 100 * leverage

                    print(f"\nSIBA hits stop-loss, lost: {(pnl) * siba_takeouts_amount / 100}")
                    siba_profit = siba_profit + pnl * siba_takeouts_amount / 100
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

                if current_price < long_targets_prices[0]:
                    """ CLOSING SIBA AFTER HITTING FIRST TARGET --retraces to open """
                    if siba and siba_dir == 'LONG' and siba1:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        cases_for_plot_SIBA.append(1)
                        print("SIBA returns to open price after having hit first target")
                        siba = False
                        print(f"realizing all left {siba_trading_amount_left * pnl / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * pnl / 100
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
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")


                            siba = False
                            pnl = (current_price - long_open) / long_open * 100 * leverage
                            force_realizing = siba_trading_amount_left * (pnl) / 100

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

                if current_price > long_open and current_price < long_targets_prices[1]:  # register first target and check if second was achieved (eea close)
                    """CLOSING SIBA AFTER HITTING SECOND TARGET --retraces to first """
                    if siba and siba_dir == 'LONG' and siba2:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        cases_for_plot_SIBA.append(2)
                        print("\nSIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(f"LONG retraced to first target, realized remaining {siba_profit}%")
                        continue




                    """EEA CLOSES ENH, FORCE CLOSING SIBA IF STILL OPEN"""
                    if ltp4 == True:  # and pnl<=7.5:  # eea close
                        print("\nENH LOGS: RETURNS TO SECOND --LONG")
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        if siba:
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.close_all_positions()
                            print("-----------------------------------\nend of handlers' logs\n")
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")
                            print(f"\nforce closing SIBA --helper pnl->{pnl}")


                            siba = False
                            pnl = (current_price - long_open) / long_open * 100 * leverage
                            force_realizing = siba_trading_amount_left * (pnl) / 100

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
                        """OPENING SIBA WITH LONG DIRECTION """
                        if siba == False and siba_dir == "not opened yet":
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.open_position_quantity_loaded('LONG')
                            print("-----------------------------------\nend of handlers' logs\n")
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position opened at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")
                            report.send_message(f"SIBA initiated/opened, long signal, price = {current_price}")
                            # initialize and print signal -> logging purposes
                            print(f"SIBA initiated/opened, long signal, price = {current_price}\n")
                            siba_dir = 'LONG'
                            siba = True
                            siba_sl = 0
                            siba_entry = targets[0]



                        continue

                if current_price > long_targets_prices[1] and current_price < long_targets_prices[2]:
                    """SIBA CLOSES AFTER RETURNING TO SECOND AFTER HITTING THIRD TARGET"""
                    if siba and siba_dir == 'LONG' and siba3:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to second target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        report.send_message(f"LONG retraces to 2nd after having hit 3rd, realizing {siba_trading_amount_left * (pnl - targets[0]) / 100}%")

                    """SIBA HITS TARGET"""
                    if siba and siba1 == False and siba_dir == 'LONG':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        siba1 = True
                        print(
                            f"SIBA --long-- hit first target, realized: {(pnl) * siba_takeouts[0] / 100} !, price associated = {current_price}")
                        siba_sl = targets[0]
                        siba_profit = siba_profit + (pnl) * siba_takeouts[0] / 100
                        result[1] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                        report.send_message(
                            f"LONG hits first target, realizing all due to configuration: {(pnl) * siba_takeouts[0] / 100}%")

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

                if current_price > long_targets_prices[2] and current_price < long_targets_prices[3]:
                    """HITTING SIBA SECOND TARGET"""
                    if siba and siba2 == False and siba_dir == 'LONG':
                        siba2 = True

                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        print(
                            f"SIBA --long-- hit second target, realized: {(pnl) * siba_takeouts[1] / 100} !, price associated = {current_price}")
                        report.send_message(
                            f"LONG hits second target, realizing none due to configuration")

                        siba_sl = targets[1]
                        siba_profit = siba_profit + (pnl) * siba_takeouts[1] / 100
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

                if current_price >= long_targets_prices[3] and current_price <= long_targets_prices[4]:
                    """HITTING THIRD SIBA TARGET"""
                    if siba and siba3 == False and siba_dir == 'LONG':
                        pnl = (current_price - long_open) / long_open * 100 * leverage

                        report.send_message(
                            f"LONG hits third target, realizing none due to configuration")
                        siba3 = True
                        print(
                            f"SIBA --long-- hit third target, realized: {(pnl) * siba_takeouts[2] / 100} !, price associated = {current_price}")
                        siba_sl = targets[3]
                        siba_profit = siba_profit + (pnl) * siba_takeouts[2] / 100
                        result[3] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]

                    if ltp4 == False:
                        print("\nENH LOGS: Hit fourth target")
                        ltp4 = True  # target hit
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        continue

                """SIBA ACING EVERYTHING"""
                if current_price >= long_targets_prices[4]:  # worst case, f it we roll failled miserably
                    print("\nENH LOGS: EXTREME CASE")
                    pnl = (current_price - long_open) / long_open * 100 * leverage
                    if siba4 == False and siba_dir == 'LONG':
                        report.send_message(
                            f"LONG hits 4th target, realizing none due to configuration")
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --long-- hit fourth target --ACED--, realized: {(pnl) * siba_takeouts[3] / 100} !, price associated = {current_price}")
                        siba_sl = targets[4]
                        siba_profit = siba_profit + (pnl) * siba_takeouts[3] / 100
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

            if current_price <= open_price:
                """SIBA LONG STOP-LOSS"""
                if siba and siba_dir == 'LONG':
                    print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                    handler.close_all_positions()
                    print("-----------------------------------\nend of handlers' logs\n")
                    print(f"code reached after {time.time() - start} seconds")
                    late_price = float(handler.get_future_price())
                    print(
                        f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                    pnl = (current_price - long_open) / long_open * 100 * leverage

                    cases_for_plot_SIBA.append(0)
                    print(f"SIBA hits stop-loss, lost: {(pnl) * siba_trading_amount_left / 100} , price associated = {current_price}")
                    siba_profit = siba_profit + (pnl) * siba_trading_amount_left / 100
                    print(f"SIBA CLOSED, lost: {siba_profit} %")
                    total_siba = total_siba + siba_profit
                    siba = False
                    report.send_message(f"SIBA hits stop-loss, lost: {(pnl - targets[0]) * siba_trading_amount_left / 100}")

                """SIBA SHORT RETRACING TO OPEN"""
                if current_price < short_targets_prices[0]:
                    if siba and siba_dir == 'SHORT' and siba1:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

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
                if current_price < short_open and current_price > short_targets_prices[1]:

                    if stp1 == False:
                        stp1 = True  # target hit
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print("\nENH LOGS: Hit first target")
                        """OPENING SIBA WITH LONG DIRECTION """
                        if siba == False and siba_dir == "not opened yet":
                            print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                            handler.open_position_quantity_loaded('SHORT')
                            print("-----------------------------------\nend of handlers' logs\n")
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position opened at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")
                            report.send_message(
                                f"SHORT Siba initiated, price = {current_price}")

                            # initialize and print signal -> logging purposes
                            print(f"\nSIBA initiated/opened, SHORT signal at price = {current_price}")
                            siba_dir = 'SHORT'
                            siba_sl = 0
                            siba = True

                            siba_entry = targets[0]


                        continue


                    """SIBA RETURNS TO FIRST TARGET --SHORT"""
                    if siba and siba_dir == 'SHORT' and siba2:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        cases_for_plot_SIBA.append(2)
                        pnl = - (current_price - short_open) / short_open * 100 * leverage

                        print("SIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl) / 100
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
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                            siba = False
                            pnl = - (current_price - short_open) / short_open * 100 * leverage
                            force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                            print(f"force closing SIBA --helper pnl->{pnl}")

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

                if current_price < short_targets_prices[1] and current_price > short_targets_prices[2]:

                    """SIBA SHORT HITTING FIRST TARGET"""
                    if siba and siba1 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = - (current_price - short_open) / short_open * 100 * leverage

                        siba1 = True
                        print(
                            f"SIBA --short-- hit first target, realized: {(pnl) * siba_takeouts[0] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[0]
                        siba_profit = siba_profit + (pnl) * siba_takeouts[0] / 100

                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                        result[1] = 1
                        report.send_message(
                            f"SHORT hits first target, realizing all due to configuration: {(pnl) * siba_takeouts[0] / 100}%")

                    """SIBA RETRACING FROM THIRD TARGET TO SECOND"""
                    if siba and siba_dir == 'SHORT' and siba3:
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = - (current_price - short_open) / short_open * 100 * leverage

                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to first target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * pnl / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * pnl / 100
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
                            print(f"code reached after {time.time() - start} seconds")
                            late_price = float(handler.get_future_price())
                            print(
                                f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")


                            siba = False
                            cases_for_plot_SIBA.append(3)
                            pnl = - (current_price - short_open) / short_open * 100 * leverage
                            force_realizing = siba_trading_amount_left * (pnl) / 100
                            print(f"force closing SIBA --helper pnl->{pnl}")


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

                if current_price < short_targets_prices[2] and current_price > short_targets_prices[3]:
                    """SIBA HITS SECOND TARGET --SHORT"""
                    if siba and siba2 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = - (current_price - short_open) / short_open * 100 * leverage

                        siba2 = True
                        print(
                            f"SIBA --short-- hit second target, realized: {pnl * siba_takeouts[1] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[1]
                        siba_profit = siba_profit + pnl * siba_takeouts[1] / 100
                        result[2] = 1
                        report.send_message(
                            f"SHORT hits second target, realizing none due to configuration: {pnl * siba_takeouts[1] / 100}%")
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

                if current_price <= short_targets_prices[3] and current_price >= short_targets_prices[4]:
                    """SIBA HITTING THIRD TARGET"""
                    if siba and siba3 == False and siba_dir == 'SHORT':
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")

                        pnl = - (current_price - short_open) / short_open * 100 * leverage

                        siba3 = True
                        print(
                            f"SIBA --short-- hit third target, realized: {pnl * siba_takeouts[2] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[2]
                        siba_profit = siba_profit + pnl * siba_takeouts[2] / 100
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

                if current_price <= short_targets_prices[4]:
                    """SIBA ACES --SHORT"""


                    if siba and siba4 == False and siba_dir == 'SHORT':
                        pnl = - (current_price - short_open) / short_open * 100 * leverage
                        print("\n-----------------------------------\nhandlers' logs don't pay attention:")
                        handler.close_all_positions()
                        print("-----------------------------------\nend of handlers' logs\n")
                        print(f"code reached after {time.time() - start} seconds")
                        late_price = float(handler.get_future_price())
                        print(
                            f"position closed at {current_price} or {late_price}. Error of {abs(current_price - late_price)} or {abs(current_price - late_price) / current_price * 100} %")
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --short-- hit fourth target --ACED--, realized: {pnl * siba_takeouts[3] / 100} !, price associated = {current_price}")
                        siba_sl = -targets[3]
                        siba_profit = siba_profit + pnl * siba_takeouts[3] / 100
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

def runMe():
    x = compile("Siben_live_prices(mexc_api, 'AEVO_USDT', 'AEVO/USDT', leverage=LEVERAGE, fees=LEVERAGE*2*0.01, format=0.0001, minP=5, minD=3, duration_hours=4, request_time=0)", 'runMe', 'exec')
    exec(x)

def main():

    start = time.perf_counter()

    runMe()

    finsh = time.perf_counter()
    print(f'{finsh-start: 2f} seconds for multiprocessing ')
    print('=' * 20)

if __name__ == '__main__':
    main()