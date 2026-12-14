from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client_hosted
import time

bybit_api_giorgos = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
#TODO: eea returns is false!!!!!


def ENH_EEA_live(symbol, leverage):
    opened_hedge = False
    trading_amount = 5 #usdt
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
    # duration_hours = 1
    # duration_seconds = duration_hours * 60 * 60

    duration_minutes = 20
    duration_seconds = duration_minutes * 60

    # Run the loop
    while time.time() - start_time < duration_seconds:
        if opened_hedge == False:
            cases_counter += 1
            print("TOTAL PROFITS : {}".format(profits))
            open_price = float(bybit_api_giorgos.get_future_price(symbol))    # spy: ask / bid?

            long_amount = trading_amount / open_price #+1     # spy: qty
            temp = str(long_amount).split('.')
            long_amount = temp[0]

            short_amount = trading_amount / open_price +1     # spy: qty
            temp = str(short_amount).split('.')
            short_amount = temp[0]

            try:
                longPositionResponse = bybit_api_giorgos.open_futures_position(symbol, "long", long_amount)  # spy: qty
                print(longPositionResponse)
                bybit_api_giorgos.get_future_position_info(symbol)
            except Exception as e:
                    print(e)
                    print("error breaking -- failure at opening short (nestor) position")    # spy: giorgos
                    break

            try:
                shortPositionResponse = bybit_api_nestor.open_futures_position(symbol, "short", short_amount)
                print(shortPositionResponse)
                bybit_api_nestor.get_future_position_info(symbol)
            except Exception as e:
                print(e)
                print("error breaking -- failure at opening long (giorgos) position")   # spy: nestor
                break

            print("Opens long with : {} and short {}".format(long_amount,short_amount))

            ltp1 = False
            ltp2 = False
            ltp3 = False
            stp1 = False
            stp2 = False
            stp3 = False

            opened_hedge = True
            hedge_profit = 0
            print("NHs' Logs:\n")
            print("==============\n")
            print("open price: {}".format(open_price))     # spy: should display long & short position price
            print("fees realized")

        else:
            # get live price
            current_price = float(bybit_api_nestor.get_future_price(symbol))
            # calculate leveraged pnl
            pnl = (current_price - open_price) / open_price * 100 * leverage
            # optional : show pnl, for tests
            # print("pnl is : {}".format(pnl))


            if pnl > 0:

                if stp1 == True:  # if returning from an already winning short position, close
                    try:
                        closeShortResponse = bybit_api_nestor.open_futures_position(symbol,"long", short_amount)
                        print(closeShortResponse)
                    except Exception as e:
                        print(e)
                        print("failed at closing short (nestor) after returning to positive pnl after a won short position")
                        break
                    try:
                        closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                        print(closeLongResponse)
                    except Exception as e:
                        print(e)
                        print("failed at closing long (giorgos) after returning to positive pnl after a won short position")
                        break


                    print("\ncurrent price : {}".format(current_price))

                    print("both positions closed completely :)!!!")
                    # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    print("Hedge ended! \n")
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl < 5:
                    if ltp1 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 5% (2->1)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 5% (2->1)")
                            break


                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")


                        print("Hedge ended!\n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue

                if pnl > 5 and pnl < 10:  # register first target and check if second was achieved (eea close)
                    if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 5% (2->1)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 5% (2->1)")
                            break


                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")


                        print("Hedge ended!\n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue

                    if ltp1 == False:
                        ltp1 = True  # target hit
                        long_amount_to_realize = float(long_amount)/4

                        long_amount = float(long_amount)
                        long_amount = long_amount - long_amount_to_realize
                        long_amount = str(long_amount)
                        long_amount_to_realize = str(long_amount_to_realize)

                        # TODO: actually defies the logic as it fails (round up is not the /4 we want) to be checked later


                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount_to_realize)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing longs' /4 (giorgos) after hittting tp1")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 1")






                if pnl > 10 and pnl < 15:
                    if ltp3 == True:  # eea close

                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 10% (3->2)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 10% (3->2)")
                            break

                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue



                    if ltp2 == False:  # we hit second long tp
                        long_amount_to_realize = float(long_amount) / 3

                        long_amount = float(long_amount)
                        long_amount = long_amount - long_amount_to_realize
                        long_amount = str(long_amount)
                        long_amount_to_realize = str(long_amount_to_realize)


                        ltp2 = True  # target hit
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount_to_realize)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing longs' /3 (giorgos) after hittting tp2")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 2 hit ")
                        continue




                if pnl > 15 and pnl < 20:
                    if ltp3 == False:  # we hit third long tp
                        long_amount_to_realize = float(long_amount) / 2

                        long_amount = float(long_amount)
                        long_amount = long_amount - long_amount_to_realize
                        long_amount = str(long_amount)
                        long_amount_to_realize = str(long_amount_to_realize)

                        ltp3 = True  # target hit

                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount_to_realize)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing longs' /2 (giorgos) after hittting tp3")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Long target 3 hit ")
                        continue

                if pnl >= 20:  # worst case, f it we roll failled miserably
                    print("\ncurrent price : {}".format(current_price))
                    print("Worst case scenario!")
                    #we exit
                    try:
                        closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                        print(closeShortResponse)
                    except Exception as e:
                        print(e)
                        print(
                            "failed at closing short (nestor) closing worst case scenario")
                        break
                    try:
                        closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                        print(closeLongResponse)
                    except Exception as e:
                        print(e)
                        print(
                            "failed at closing long (giorgos) closing worst case scenario")
                        break

                    print("Hedge ended! \n")
                    print("==============\n")
                    opened_hedge = False
                    continue

            if pnl < 0:

                if ltp1 == True:  # position has wins from long and eea closes us
                    try:
                        closeShortResponse = bybit_api_nestor.open_futures_position(symbol,"long", short_amount)
                        print(closeShortResponse)
                    except Exception as e:
                        print(e)
                        print("failed at closing short (nestor) after returning to positive pnl after a won long position")
                        break
                    try:
                        closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                        print(closeLongResponse)
                    except Exception as e:
                        print(e)
                        print("failed at closing long (giorgos) after returning to positive pnl after a won long position")
                        break


                    print("\ncurrent price : {}".format(current_price))

                    print("both positions closed completely :)!!!")
                    # TODO: EEA attribute could perhaps allow long to go on while above entry price
                    print("Hedge ended! \n")
                    print("==============\n")

                    opened_hedge = False  # we are about to close this trade
                    continue

                if pnl >= -5:
                    if stp1 == True:  # eea close, means it had gotten further and returned to previous step
                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 5% (2->1)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 5% (2->1)")
                            break


                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue

                if pnl < -5 and pnl >= -10:

                    if stp2 == True:  # eea close

                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 10% (3->2)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 10% (2->1)")
                            break

                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue

                    if stp1 == False:
                        stp1 = True  # target hit
                        short_amount_to_realize = float(short_amount) / 4

                        short_amount = float(short_amount)
                        short_amount = short_amount - short_amount_to_realize
                        short_amount = str(short_amount)
                        short_amount_to_realize = str(short_amount_to_realize)

                        # TODO: actually defies the logic as it fails (round up is not the /4 we want) to be checked later

                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long",
                                                                                        short_amount_to_realize)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing shorts' /4 (nestor) after hitting tp1")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 1 hit")
                        continue



                if pnl < -10 and pnl > -15:
                    if stp2 == False:  # we hit third long tp
                        short_amount_to_realize = float(short_amount) / 3

                        short_amount = float(short_amount)
                        short_amount = short_amount - short_amount_to_realize
                        short_amount = str(short_amount)
                        short_amount_to_realize = str(short_amount_to_realize)

                        stp2 = True  # target hit

                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long",
                                                                                        short_amount_to_realize)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing shorts' /3 (nestor) after hitting tp3")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 2 hit ")
                        continue

                if pnl < -15 and pnl > -20:
                    if stp3 == True:  # eea close

                        # we exit
                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing short (nestor)  after returning to less than 10% (3->2)")
                            break
                        try:
                            closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                            print(closeLongResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing long (giorgos) after returning to less than 10% (3->2)")
                            break

                        print("\ncurrent price : {}".format(current_price))

                        print("both positions closed completely :)!!!")
                        print("Hedge ended! \n")
                        print("==============\n")
                        opened_hedge = False  # set it to false, as we closed and it needs to open anew
                        continue

                    if stp3 == False:  # we hit third long tp
                        short_amount_to_realize = float(short_amount) / 2

                        short_amount = float(short_amount)
                        short_amount = short_amount - short_amount_to_realize
                        short_amount = str(short_amount)
                        short_amount_to_realize = str(short_amount_to_realize)

                        stp3 = True  # target hit

                        try:
                            closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long",
                                                                                        short_amount_to_realize)
                            print(closeShortResponse)
                        except Exception as e:
                            print(e)
                            print(
                                "failed at closing shorts' /2 (nestor) after hitting tp3")
                            break

                        print("\ncurrent price : {}".format(current_price))
                        print("Short target 3 hit ")
                        continue

                if pnl <= -20:
                    print("\ncurrent price : {}".format(current_price))
                    print("Worst case scenario!")
                    # we exit
                    try:
                        closeShortResponse = bybit_api_nestor.open_futures_position(symbol, "long", short_amount)
                        print(closeShortResponse)
                    except Exception as e:
                        print(e)
                        print(
                            "failed at closing short (nestor) closing worst case scenario")
                        break
                    try:
                        closeLongResponse = bybit_api_giorgos.open_futures_position(symbol, "short", long_amount)
                        print(closeLongResponse)
                    except Exception as e:
                        print(e)
                        print(
                            "failed at closing long (giorgos) closing worst case scenario")
                        break

                    print("Hedge ended! \n")
                    print("==============\n")
                    opened_hedge = False
                    continue

    print("HEDGE ENDED")
    return None


ENH_EEA_live('AEVOUSDT', 17)  # try 'BOMEUSDT' 'AEVOUSDT' 'DOGEUSDT'
