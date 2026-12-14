import time
from datetime import datetime
from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Services.EVA01.mathematical_approaches import gradientDescentApproach as grand_desc, \
    geneticApproach as genetic
from Futures_Statistics.Services.EVA01.predictive_approaches import MC_GBM_HANDLER as gbm


#TODO : CLOSE SIBA WHEN ENH CLOSES
def SIBEN(api, symbol, symbol1, leverage, fees, target_calculation='custom', minP=3, minD=2, duration_hours=2, request_time=1):
    print("begann")
    #initializing lists for SIBA Visuals
    timestamps_for_plot_SIBA = list()
    cases_for_plot_SIBA = list()

    #initializing lists for ENH
    targets_for_plot = list()
    timestamps_for_plot = list()
    cases_for_plot = list()
    #GENERAL INITIALIZATIONS
    siba = False #-> use to set it opened
    siba_dir = "not opened yet" #/ "LONG" / "SHORT"
    siba1 = False #->target1 --used for distinction
    siba2 = False #->target2 --used for distinction
    siba3 = False #->target3 --used for distinction
    siba4 = False #->target4 --used for distinction
    siba_entry = None #-> keeps entry pnl
    siba_sl = None #-> keeps sl pnl
    result = [0, 0, 0, 0, 0] #-> binary form of result
    siba_profit = 0 #-> total profit of position
    siba_takeouts = [100, 0, 0, 0] #-> takeouts used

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

    # Run the loop
    # while time.time() - start_time < duration_seconds :
    while run:

        if  not (time.time() - start_time < duration_seconds) and not opened_hedge:
            run = False
            break
        if oh_opened_hedge == True:
            oh_counter = oh_counter + 1
            time.sleep(request_time)
            try:
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 3 mins")
                time.sleep(3 * 60)
                continue
            oh_amount = 100
            pnl = (current_price - open_price) / open_price * 100 * leverage
            first_Target_flag = False
            second_Target_flag=False
            while abs(pnl) > targets[3]:
                time.sleep(0.5)
                try:
                    current_price = float(api.get_future_price(symbol))
                except:
                    print("error found, retrying in 3 mins")
                    time.sleep(3 * 60)
                    continue
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if abs(pnl)>=targets[4]+5 and first_Target_flag == False:
                    first_Target_flag = True
                if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
                    second_Target_flag = True
                    break
            if oh_opened_hedge:
                if not first_Target_flag:
                    #print("THIS OH WON NOTHING")
                    oh_opened_hedge = False
                oh_opened_hedge = False


        if opened_hedge == False:

            if cases_counter%1==0:
                string_modified_coin = symbol[:-4]
                string_modified_coin = string_modified_coin + '/USDT'
                #ENH PP2 TARGETS
                #targets, percentage_takeouts, suggested_takeouts = itachiTheCombsCalculator.calc5_retrace2_minD_minP(string_modified_coin, '1m', leverage, minD=minD, minP=minP, hours_to_check= 3)
                if target_calculation=='custom':
                    targets = itachiTheCombsCalculator.calc5_retrace_signalIndex(symbol=symbol1, timeframe='1m',
                                                                             leverage=leverage, minDistance=minD,
                                                                             minProfit=minP, maxLoss=minD,
                                                                             hours_to_check=1)#SIBA TARGETS
                elif target_calculation=='genetic':
                    targets = genetic.trading_strategy(symbol1, '1m', leverage, 1, population_size=50, generations=100,
                                                    mutation_rate=0.01, min_distance=minD, min_profit=minP, max_loss=50)
                elif target_calculation=='grad_desc':
                    targets = grand_desc.trading_strategy(symbol1, '1m', leverage, 1, min_distance=minD, min_profit=minP, max_loss=50)
                elif target_calculation=='ENH_normal':
                    targets, freq, best_freq = itachiTheCombsCalculator.calc5_retrace2(symbol=symbol1, timeframe='1m',
                                                                                 leverage=leverage, hours_to_check=1)
                elif target_calculation == 'gbm':
                    targets = gbm.caller(api, symbol, symbol1, minD, minP, leverage, '1m', mode='gbm',
                                         target_calculation='SIBEN')

                elif target_calculation == 'monteCarlo':
                    targets = gbm.caller(api, symbol,symbol1, minD,minP, leverage, '1m', mode='monteCarlo', target_calculation='SIBEN')
                else:
                    exit("bad target calculation request")

                print("new targets -> {}".format(targets))
                percentage_takeouts = [0,0,0,0,0,0]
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
            siba_takeouts = [75, 25, 0, 0]
            siba_takeouts_amount = 100

            now=datetime.now()
            current_time = now.strftime("%H:%M:%S")
            print(current_time)
            cases_counter += 1
            open_price = float(api.get_future_price(symbol))
            print("opening price: {}".format(open_price))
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
                current_price = float(api.get_future_price(symbol))
            except:
                print("error found, retrying in 1 mins")
                time.sleep(1*60)
                continue

            pnl = (current_price - open_price) / open_price * 100 * leverage

            if pnl > 0:


                """Closing SHORT SIBA --stop-loss"""
                if siba and siba_dir == 'SHORT':
                    print(f"\nSIBA hits stop-loss, lost: {- (pnl + targets[0]) * siba_takeouts_amount / 100}")
                    siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts_amount / 100
                    print(f"SIBA CLOSED, lost: {siba_profit} %")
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
                    returns_to_open_counter +=1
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


                if pnl< targets[0]:
                    """ CLOSING SIBA AFTER HITTING FIRST TARGET --retraces to open """
                    if siba and siba_dir == 'LONG' and siba1:
                        cases_for_plot_SIBA.append(1)
                        print("SIBA returns to open price after having hit first target")
                        siba = False
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                    """CASE WHERE WE FORCE STOP IF ABOVE STATEMENT FAILED """
                    if ltp3 == True :
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        print("\nENH LOGS: Long retraced to pre-previous target (3->1), EEA closes the hedge.")
                        if siba:

                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl + targets[0])}")

                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")
                            cases_for_plot_SIBA.append(2)

                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")
                        returns_to_1_counter +=1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue
                        
                        
                        
            
                if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                    """CLOSING SIBA AFTER HITTING SECOND` TARGET --retraces to first """
                    if siba and siba_dir == 'LONG' and siba2:
                        cases_for_plot_SIBA.append(2)
                        print("\nSIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                    """OPENING SIBA WITH LONG DIRECTION """
                    if siba == False and siba_dir == "not opened yet":
                        # initialize and print signal -> logging purposes
                        print("SIBA initiated/opened, long signal")
                        siba_dir = 'LONG'
                        siba = True
                        siba_sl = 0
                        siba_entry = targets[0]


                    """EEA CLOSES ENH, FORCE CLOSING SIBA IF STILL OPEN"""
                    if ltp4 == True :#and pnl<=7.5:  # eea close
                        print("\nENH LOGS: RETURNS TO SECOND --LONG")
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        if siba:
                            print(f"\nforce closing SIBA --helper pnl->{pnl}")
                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100

                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")

                            cases_for_plot_SIBA.append(3)

                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")
                        returns_to_2_counter +=1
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
                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to second target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * (pnl - targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                    """SIBA HITS TARGET"""
                    if siba and siba1 == False and siba_dir == 'LONG':
                        siba1 = True
                        print(
                            f"SIBA --long-- hit first target, realized: {(pnl - targets[0]) * siba_takeouts[0] / 100} !")
                        siba_sl = targets[0]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[0] / 100
                        result[1] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]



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
                    if siba and  siba2 == False and siba_dir == 'LONG':
                        siba2 = True
                        print(
                            f"SIBA --long-- hit second target, realized: {(pnl - targets[0]) * siba_takeouts[1] / 100} !")
                        siba_sl = targets[1]
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[1] / 100
                        result[2] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]




                    if ltp3 == False:  # we hit third long tp
                        print("\nENH LOGS: Hit third target")
                        if ltp2 == False:
                            if ltp1 == False:
                                ltp3 = True  # target hit
                                ltp2= True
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

                if pnl>=targets[3] and pnl <=targets[4]:
                    """HITTING THIRD SIBA TARGET"""
                    if siba and siba3 == False and siba_dir == 'LONG':
                        siba3 = True
                        print(
                            f"SIBA --long-- hit third target, realized: {(pnl - targets[0]) * siba_takeouts[2] / 100} !")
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
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --long-- hit fourth target --ACED--, realized: {(pnl - targets[0]) * siba_takeouts[3] / 100} !")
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
                        cases_for_plot_SIBA.append(0)
                        print(f"SIBA hits stop-loss, lost: {(pnl - targets[0]) * siba_trading_amount_left/ 100}")
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_trading_amount_left / 100
                        print(f"SIBA CLOSED, lost: {siba_profit} %")
                        total_siba = total_siba + siba_profit
                        siba = False

                """SIBA SHORT RETRACING TO OPEN"""
                if pnl > -targets[0]:
                    if siba and siba_dir == 'SHORT' and siba1:
                        cases_for_plot_SIBA.append(1)
                        print("SIBA returns to open price after having hit first target")
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                if ltp1 == True:  # position has wins from long and eea closes us
                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    # print(current_time)
                    print("ENH LOGS: returning to short after a winning long position!")

                    targets_for_plot.append(targets[0])
                    timestamps_for_plot.append(current_time)
                    cases_for_plot.append(0)
                    print("==============\n")

                    returns_to_open_counter +=1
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
                        # initialize and print signal -> logging purposes
                        print("\nSIBA initiated/opened, SHORT signal")
                        siba_dir = 'SHORT'
                        siba_sl = 0
                        siba = True
                        siba_entry = targets[0]

                    """SIBA RETURNS TO FIRST TARGET --SHORT"""
                    if siba and siba_dir == 'SHORT' and siba2:
                        cases_for_plot_SIBA.append(2)
                        print("SIBA returns to first target after having hit second target")
                        print(f"realizing all left {siba_trading_amount_left * -(pnl + targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit




                    if stp3 == True :#and pnl>=-7.5:  # eea close
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        # print(current_time)
                        print("ENH LOGS: Short retraced to pre-previous target (3->1), EEA closes the hedge.")
                        if siba:
                            siba = False
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl - targets[0])}")

                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")
                            cases_for_plot_SIBA.append(2)

                        targets_for_plot.append(targets[2])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(2)
                        print("==============\n")

                        returns_to_1_counter +=1

                        opened_hedge = False  # set itto false, as we closed and it needs to open anew


                        continue

                if pnl < -targets[1] and pnl > -targets[2]:

                    """SIBA SHORT HITTING FIRST TARGET"""
                    if siba and siba1 == False and siba_dir == 'SHORT':
                        siba1 = True
                        print(
                            f"SIBA --short-- hit first target, realized: {- (pnl + targets[0]) * siba_takeouts[0] / 100} !")
                        siba_sl = -targets[0]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[0] / 100

                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                        result[1] = 1

                    """SIBA RETRACING FROM THIRD TARGET TO SECOND"""
                    if siba and siba_dir == 'SHORT' and siba3:
                        cases_for_plot_SIBA.append(3)
                        print("SIBA returns to first target after having hit third target")
                        print(f"realizing all left {siba_trading_amount_left * -(pnl + targets[0]) / 100} !")
                        siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                        siba = False
                        print(f"SIBA CLOSED, won: {siba_profit} %")
                        total_siba = total_siba + siba_profit

                    if stp4 == True:
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")

                        print("\nENH LOGS: Short retraced to pre-previous target (4->2), EEA closes the hedge")
                        if siba:
                            siba = False
                            cases_for_plot_SIBA.append(3)
                            if pnl > 0:
                                force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{pnl - targets[0]}")
                            else:
                                force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                print(f"force closing SIBA --helper pnl->{-(pnl + targets[0])}")

                            total_siba = total_siba + force_realizing
                            print(f"SIBA FORCE CLOSES... realizing {force_realizing}")



                        targets_for_plot.append(targets[3])
                        timestamps_for_plot.append(current_time)
                        cases_for_plot.append(3)
                        print("==============\n")

                        returns_to_2_counter +=1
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
                        siba2 = True
                        print(
                            f"SIBA --short-- hit second target, realized: {- (pnl + targets[0]) * siba_takeouts[1] / 100} !")
                        siba_sl = -targets[1]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[1] / 100
                        result[2] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]


                    if stp3 == False:  # we hit third long tp
                        print("\nENH LOGS: hit third target --SHORT")
                        if stp2 == False:
                            if stp1 == False:
                                stp1= True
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
                                short_amount = short_amount - takeouts[2] - takeouts[1]   # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                continue

                        else:

                            stp3 = True
                            now = datetime.now()
                            current_time = now.strftime("%H:%M:%S")
                            continue

                if pnl <= - targets[3] and pnl >= -targets[4]:
                    """SIBA HITTING THIRD TARGET"""
                    if siba and siba3 == False and siba_dir == 'SHORT':
                        siba3 = True
                        print(
                            f"SIBA --short-- hit third target, realized: {- (pnl + targets[0]) * siba_takeouts[2] / 100} !")
                        siba_sl = -targets[2]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[2] / 100
                        result[3] = 1
                        siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]

                    if stp4 == False:
                        print("\nENH LOGS: hit fourth target --SHORT")
                        stp4 = True
                        now = datetime.now()
                        current_time = now.strftime("%H:%M:%S")
                        continue

                if pnl <= -targets[4]:
                    """SIBA ACES --SHORT"""
                    if siba and siba4 == False and siba_dir == 'SHORT':
                        siba4 = True
                        cases_for_plot_SIBA.append(4)
                        print(
                            f"SIBA --short-- hit fourth target --ACED--, realized: {- (pnl + targets[0]) * siba_takeouts[3] / 100} !")
                        siba_sl = -targets[3]
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[3] / 100
                        result[4] = 1
                        siba = False
                        total_siba = total_siba + siba_profit

                    now = datetime.now()
                    current_time = now.strftime("%H:%M:%S")
                    #print(current_time)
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
    print("\n\n")

    print(f"SIBA: TOTAL GROSS = {total_siba}, TOTAL NET AFTER {cases_counter} trades = {total_siba-fees*cases_counter}")
    # fwkia.plot_cases(timestamps_for_plot, cases_for_plot)
    # fwkia.plot_cases_with_targets(timestamps_for_plot, cases_for_plot, targets_for_plot)
    # fwkia.plot_cases_SIBA(timestamps_for_plot_SIBA, cases_for_plot_SIBA)

    print(f"\n\nusing {target_calculation} as target calculation method\n")

    return profits - fees