from Futures_Statistics.secrets_config import SECRETS
import uuid
from datetime import datetime

import ccxt
import time
import pandas as pd
from Futures_Statistics.Wrappers import printf
from Futures_Statistics.Clients import MXC_Client, bybit_Client_hosted, MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import MeiMeiLiveReport as meimei


logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_1"])
class ANH_liveSimualator:
    def __init__(self, minProfit=None, minDistance=None, exchange=None, priceConfig='default', fees=0.01): #running on default mexc futures fees, default price = close
        self.priceConfig = priceConfig
        self.fees =fees
        self.minProfit = minProfit
        self.minDistance = minDistance

        self.exchange = exchange
        if self.exchange is None:
            print("Exchange not provided. If you run functions that depend on it, it will break down...")
        else:
            if type(exchange) == type(str):
                exchange_class = getattr(ccxt, self.exchange)
                self.exchange = exchange_class({
                    'enableRateLimit': True,  # required by the Manual
                })
        #self.evalService = eval.targetEvaluationlgorithmsCollection(self.exchange, self.symbol, self.leverage, self.priceConfig)

    def ENH_static_5_without_OH(self):
        return NotImplemented


    #TODO: FIX THE VOLUME PARAMETERS ASND HEDGE OPEN, FOR FUTURE TESTS--SOS
    """[NOTE]: HELPER FUNCTION, HOPE IT WORKS..."""
    def cache_enh_static_5(self, params, simex_id, unique_key, leverage, hedge_profit):
        # -+-+-+-+-+-+-+-+-+-+-+-+LOGGING TO DB-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

        if simex_id and (unique_key is None):
            mode = 'try'
            trade_unique_key = f"{simex_id} {uuid.uuid4()}"
        elif unique_key and (simex_id is None):
            mode = 'full_cache'
            trade_unique_key = f"{unique_key} {uuid.uuid4()}"




        if simex_id:  #try insert trade
            trade_id = mdfc.insert_simex_trade_with_retry(simex_id=simex_id,
                                                          pnl_without_fee=hedge_profit,
                                                          fee_applied=self.fees * 2 * 2 * leverage,
                                                          algorithm='simex_caches/f_enh_static_5',
                                                          trade_type='hedge',
                                                          simex_unique_key=simex_id,
                                                          trade_uniqie_key=trade_unique_key)

            if trade_id:  # trade inserted successfully, going for the params
                print("trade logged successfully")
                # we try to insert parameters with the trade id since the trade was logged succesfully
                mdfc.insert_simex_trade_parameters_with_retry(simex_trade_id=trade_id,
                                                              parameters=params, simex_unique_key=simex_id, trade_unique_key=trade_id) #trade id because trade log was scucessful
            else:
                print("trade failed to log")
                print("caching parameters")
                mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5', insert_type='insert_simex_trade_parameters', data={
                    'parameters': params,
                    'simex_unique_key': simex_id,
                    'trade_unique_key': trade_unique_key
                })
        else:  # shouldnt happen that often...but if it does, we cache the trade and the parameters (and whole simulation will be cached so lets avoid this okey?)
            if unique_key: #always true
                print("caching trade-simex cached")
                mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5', insert_type='insert_simex_trade', data={
                    'pnl_without_fee': hedge_profit,
                    'fee_applied': self.fees * 2 * 2 * leverage,
                    'trade_type': 'hedge',
                    'simex_unique_key': unique_key,
                    'trade_unique_key': trade_unique_key
                })
                print("caching parameters-simex cached")
                mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5',
                                            insert_type='insert_simex_trade_parameters', data={
                        'parameters': params,
                        'simex_unique_key': unique_key,
                        'trade_unique_key': trade_unique_key
                    })
            else:
                raise ValueError(
                    "Future_Statistics/Tests/ForwardTesting/ANH_COLLECTION/F_ANH_COLLECTION/ANH_liveSimulator/ENH_static_5 : Can't have both unique id and simex id None")
        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+


    def ENH_static_5(self, coin, api, duration_in_hours, targets, takeouts, leverage=1, tvp=2, volume_spike=None, volume_window=None, candles_required_volume=None, print_statements=False, log_statements=True, log_database=True, simex_id=None, unique_key=None, description=None, request_time = 1):
        """NOTE: this is an algorithm with static parameters, so the params to be logged for each trade are defined here and used each time. Please don't take it for the correct approach, in any dynamic algorithm (example:target,takeouts change) the dev is responsible for keeping track of the changing parameters """
        """General form of parameters"""
        params = {
            "Coin": coin, #static anyway
            "Targets": targets, #static anyway
            "Takeouts": takeouts, #static anyway
            "Leverage": leverage, #static anyway
            "TerminationValueDividor": f"/{tvp}", #static anyway
        }



        if simex_id and (unique_key is None):
            key_to_use = simex_id
        elif unique_key and (simex_id is None):
            key_to_use = unique_key


        if log_statements and print_statements:
            printf("Logging service is set ON for BOTH Discord and Console. Note that they show same statements. DO you really want to continue with both? [y/n]")
            response = input()
            if response == 'n' or response == 'N' or response == 'no' or response == 'NO':
                printf("Wonna deactivate logging on Discrod, Console or Both? [d/c/b]")
                response = input()
                if response == 'd' or response == 'D':
                    log_statements = False
                elif response == 'c' or response == 'C':
                    print_statements = False
                elif response == 'b' or response == 'B':
                    log_statements = False
                    print_statements = False
                printf("Log Configuration changed, continuing with simulation...")

        #GENERAL INFORMATION
        price_request_counter = 0

        if takeouts is None or targets is None or duration_in_hours is None or api is None: exit("takeouts and targets must be provided")
        if log_statements: logger.send_message(f"+-+-+-+\nStarting new Live Simulation:\n\tAttributes:\n\t\t[COIN] {coin} \n\t\t[TARGETS] {targets} \n\t\t[TAKEOUTS] {takeouts} \n\t\t[LEVERAGE] {leverage} \n\t\t[PRINT STATEMENTS] {print_statements} \n\t\t[LOG STATEMENTS] {log_statements}")
        if volume_spike:
            if log_statements: logger.send_message(f"\n\t\t[VOLUME SPIKE] {volume_spike} \n\t\t[VOLUME WINDOW] {volume_window} \n\t\t[CANDLES REQUIRED VOLUME] {candles_required_volume} ")
        if log_statements: logger.send_message(f"\n+-+-+-+")

        if log_statements: logger.send_message(f"SIMULATION BEGIN:\n+-+-+-+\n")
        if print_statements: print(f"SIMULATION BEGIN:\n+-+-+-+\n")

        if print_statements: print(f"+-+-+-+\nStarting new Live Simulation:\n\tAttributes:\n\t\t[COIN] {coin} \n\t\t[TARGETS] {targets} \n\t\t[TAKEOUTS] {takeouts} \n\t\t[LEVERAGE] {leverage} \n\t\t[PRINT STATEMENTS] {print_statements} \n\t\t[LOG STATEMENTS] {log_statements}")
        if volume_spike:
            if print_statements: print(f"\n\t\t[VOLUME SPIKE] {volume_spike} \n\t\t[VOLUME WINDOW] {volume_window} \n\t\t[CANDLES REQUIRED VOLUME] {candles_required_volume} ")
        if print_statements: print(f"\n+-+-+-+\n")



        start_time = time.time()
        duration_seconds = duration_in_hours * 60 * 60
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
        good_extreme_cases_counter = 0
        returns_to_open_from_long = 0
        returns_to_open_from_short = 0

        cases_counter = 0
        total_trade_duration = 0

        profits = 0

        run = True
        while run:

            if not (time.time() - start_time < duration_seconds) and not opened_hedge:
                run = False
                if log_statements: logger. send_message(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                if print_statements: print(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+\n")
                break


            try:
                time.sleep(request_time)
                current_price = float(api.get_future_price(coin))
            except Exception as e:
                if price_request_counter>5:
                    time.sleep(30)
                    price_request_counter = 0
                else:
                    price_request_counter += 1
                    time.sleep(1)
                continue


            if opened_hedge == False:

                #new trade---SOSOSOSOSOSOSOSOSOSOSOSOSOSOSOSOSOSOOSOSOS




                #run with volume attributes codeblock
                # if volume_window is not None and volume_spike is not None and candles_required_volume is not None:
                #     if i >= volume_window + 5:
                #         # Calculate rolling average and standard deviation for the last 'volume_window' bars
                #         avg_volume = df['volume'].iloc[i - volume_window:i].mean()
                #         std_volume = df['volume'].iloc[i - volume_window:i].std()
                #
                #         # Check for a cluster of volume spikes in the last 5 bars
                #         recent_volumes = df['volume'].iloc[i - 5:i]
                #         spike_count = (recent_volumes > (avg_volume * volume_spike)).sum()
                #
                #         # Only open the hedge if we detect at least 'min_consecutive_spikes' volume spikes
                #         if spike_count < candles_required_volume:
                #             continue


                cases_counter += 1
                open_price = current_price
                open_time = time.time()
                open_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target*open_price/100)
                    short_price_targets.append(open_price - target*open_price/100)

                if log_statements: logger.send_message(f"\tOPENED HEDGE")
                if print_statements: printf("\tOPENED HEDGE")
                if log_statements: logger.send_message(f"\tTargets Configured with open price [{open_price}]"), logger.send_message(f"\t[LONG] {long_price_targets}"), logger.send_message(f"\t[SHORT] {short_price_targets}")
                if print_statements: printf('\tTargets Configured with open price [{open_price}]'), printf('\t[LONG] {long_price_targets}'), printf('\t[SHORT] {short_price_targets}')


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

                long_closed = False
                short_closed = False
                opened_hedge = True
                MangoMangoMango = targets[0] / tvp
                termination_value_long = open_price + MangoMangoMango * open_price / 100
                termination_value_short = open_price - MangoMangoMango * open_price / 100
                hedge_profit = 0
                if log_statements: logger.send_message(f"\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")
                if print_statements:printf("\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")

                """General form of parameters"""
                params.clear()
                params = {
                    "Coin": coin,  # static anyway
                    "Targets": targets,  # static anyway
                    "Takeouts": takeouts,  # static anyway
                    "Leverage": leverage,  # static anyway
                    "TerminationValueDividor": f"/{tvp}",  # static anyway
                }
            else:

                if short_closed: #short has closed, we are waiting for long to close
                    if current_price < termination_value_short:  #short starts gaining again..., we close positions
                        opened_hedge = False
                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")

                        long_realising = long_amount/100 * (current_price-open_price) / open_price * leverage * 100
                        short_realising = short_amount/100 * (open_price-current_price) / open_price * leverage * 100
                        if log_statements:logger.send_message(f"\tLongTerminationPoint [{termination_value_short}] reached, positions closed")
                        if log_statements:logger.send_message(f"\t\tLong Realising: [{long_realising}]")
                        if log_statements:logger.send_message(f"\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")


                        if print_statements:printf("\tLongTerminationPoint [{termination_value_short}] reached, positions closed")
                        if print_statements:printf("\t\tLong Realising: [{long_realising}]")
                        if print_statements:printf("\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")

                        hedge_profit += long_realising + short_realising
                        if print_statements:printf("\tTotal Hedge Profit: [{hedge_profit}]")
                        if log_statements: logger.send_message(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_short +=1

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["LongClosesAtTVP"] = current_price
                        params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["LongClosesAtTVPRealising"] = long_realising
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        if log_database: self.cache_enh_static_5(params, simex_id, unique_key, leverage, hedge_profit)

                        continue

                if long_closed: #long has closed, we are waiting for short to close
                    if current_price > termination_value_long:  #long starts gaining again..., we close positions
                        opened_hedge = False
                        long_realising = long_amount/100 * (current_price-open_price) / open_price * leverage * 100
                        short_realising = short_amount/100 * (open_price-current_price) / open_price * leverage * 100
                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        if print_statements:printf("\tShortTerminationPoint [{termination_value_long}] reached, positions closed")
                        if print_statements:printf("\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        if print_statements:printf("\t\tShort Realising: [{short_realising}]")

                        if log_statements:logger.send_message(f"\tShortTerminationPoint [{termination_value_long}] reached, positions closed")
                        if log_statements:logger.send_message(f"\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        if log_statements:logger.send_message(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        if print_statements:printf("\tTotal Hedge Profit: [{hedge_profit}]")
                        if log_statements: logger.send_message(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_long +=1

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        params["ShortClosesAtTVP"] = current_price
                        params["ShortClosesAtTVPRealising"] = short_realising
                        params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        if log_database: self.cache_enh_static_5(params, simex_id, unique_key, leverage, hedge_profit)

                        continue

                if current_price > open_price: #long is winning
                    if stp1 and not short_closed: #we close short after having hit target
                            if print_statements:printf("\tPosition switched to LONG after successful SHORT. Closing SHORT...")
                            if log_statements: logger.send_message("\tPosition switched to LONG after successful SHORT. Closing SHORT...")
                            short_amount = 0
                            short_closed = True
                            params["ShortClosesPrice"] = current_price
                            params["ShortClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            continue

                    if current_price > long_price_targets[0] and not ltp1 : #first target achieved
                        ltp1 = True
                        long_realising = takeouts[0]/100 * (long_price_targets[0] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[0] #remove the takeout from total remaining
                        if print_statements:printf("\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if log_statements: logger.send_message(f"\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if print_statements:printf("\t\tRemaining Long Amount: [{long_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["FirstLongTargetPrice"] = current_price
                        params["FristLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstLongTargetRealising"] = long_realising
                        continue

                    if current_price > long_price_targets[1] and not ltp2 : #second target achieved
                        ltp2 = True
                        long_realising = takeouts[1]/100 * (long_price_targets[1] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[1]  # remove the takeout from total remaining
                        if print_statements:printf("\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if log_statements: logger.send_message(f"\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if print_statements:printf("\t\tRemaining Long Amount: [{long_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["SecondLongTargetPrice"] = current_price
                        params["SecondLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[2] and not ltp3 : #third target achieved
                        ltp3 = True
                        long_realising = takeouts[2]/100 * (long_price_targets[3] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        if print_statements:printf("\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if log_statements: logger.send_message(f"\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if print_statements:printf("\t\tRemaining Long Amount: [{long_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["ThirdLongTargetPrice"] = current_price
                        params["ThirdLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[3] and not ltp4 : #fourth target achieved
                        ltp4 = True
                        long_realising = takeouts[3]/100 * (long_price_targets[3] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        if print_statements:printf("\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if log_statements: logger.send_message(f"\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if print_statements:printf("\t\tRemaining Long Amount: [{long_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["FourthLongTargetPrice"] = current_price
                        params["FourthLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FourthLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[4]: #worst case, close all, end trade
                        if print_statements:printf("\tEXTREME CASE")
                        if log_statements: logger.send_message(f"\tEXTREME CASE")


                        long_realising = takeouts[4]/100 * (long_price_targets[4] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[4]  # remove the takeout from total remaining
                        if print_statements:printf("\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if log_statements: logger.send_message(f"\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        if print_statements:printf("\t\tRemaining Long Amount: [{long_amount}] (should be zero)")
                        if log_statements: logger.send_message(f"\t\tRemaining Long Amount: [{long_amount}] (should be zero)")

                        short_realising = short_amount/100 * (open_price - current_price) / open_price * leverage * 100

                        if short_closed:
                            good_extreme_cases_counter += 1
                            if print_statements:printf("\t\tShort was already closed, good case (short realizing in logs below should be zero")
                            if log_statements: logger.send_message(f"\t\tShort was already closed, good case (short realizing in logs below should be zero")

                        else:
                            extreme_cases_counter += 1
                            if print_statements:printf("\t\tShort was not closed, extreme case")
                            if log_statements: logger.send_message(f"\t\tShort was not closed, extreme case")

                        # print(f"Extra debug statements: short amount : {short_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        if print_statements:printf("\t\tShort Realising: [{short_realising}]")
                        if log_statements: logger.send_message(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                        if log_statements: logger.send_message(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        if print_statements: printf("CLOSING HEDGE")
                        if log_statements: logger.send_message("CLOSING HEDGE")
                        opened_hedge = False

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthLongTargetPrice"] = current_price
                        params["FifthLongTargetRealising"] = long_realising
                        params["LongExtremedShortForceClosing"] = short_realising
                        if log_database : self.cache_enh_static_5(params, simex_id, unique_key, leverage, hedge_profit)

                        continue

#=======================================================================================================================#

                if current_price < short_price_targets[0]:  # short is winning

                    if ltp1 and not long_closed:  # we close long after having hit target
                        if print_statements: printf("\tPosition switched to SHORT after successful LONG. Closing LONG...")
                        if log_statements: logger.send_message("\tPosition switched to SHORT after successful LONG. Closing LONG...")
                        long_closed = True
                        long_amount = 0

                        params["LongClosesPrice"] = current_price
                        params["LongClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


                        continue


                    if current_price < short_price_targets[0] and not stp1:  # first target achieved
                        stp1 = True
                        short_realising = takeouts[0]/100 * (open_price - short_price_targets[0]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[0]  # remove the takeout from total remaining
                        if print_statements: printf("\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if log_statements: logger.send_message(f"\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if print_statements: printf("\t\tRemaining Short Amount: [{short_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["FirstShortTargetPrice"] = current_price
                        params["FirstShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[1] and not stp2:  # second target achieved
                        stp2 = True
                        short_realising = takeouts[1]/100 * (open_price - short_price_targets[1]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[1]  # remove the takeout from total remaining
                        if print_statements: printf(
                            "\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if log_statements: logger.send_message(f"\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if print_statements: printf("\t\tRemaining Short Amount: [{short_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["SecondShortTargetPrice"] = current_price
                        params["SecondShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[2] and not stp3:  # third target achieved
                        stp3 = True
                        short_realising = takeouts[2]/100 * (open_price - short_price_targets[2]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[2]  # remove the takeout from total remaining
                        if print_statements: printf("\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if log_statements: logger.send_message(f"\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if print_statements: printf("\t\tRemaining Short Amount: [{short_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["ThirdShortTargetPrice"] = current_price
                        params["ThirdShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[3] and not stp4:  # fourth target achieved
                        stp4 = True
                        short_realising = takeouts[3]/100 * (open_price - short_price_targets[3]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[3]  # remove the takeout from total remaining
                        if print_statements: printf(
                            "\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if log_statements: logger.send_message(f"\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if print_statements: printf("\t\tRemaining Short Amount: [{short_amount}]")
                        if log_statements: logger.send_message(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[4]:  # worst case, close all, end trade
                        if print_statements: printf("\tEXTREME CASE")
                        if log_statements: logger.send_message(f"\tEXTREME CASE")

                        short_realising = takeouts[4]/100 * (open_price - short_price_targets[4]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[4]  # remove the takeout from total remaining
                        if print_statements: printf("\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if log_statements: logger.send_message(f"\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        if print_statements: printf("\t\tRemaining Short Amount: [{short_amount}] (should be zero)")
                        if log_statements: logger.send_message(f"\t\tRemaining Short Amount: [{short_amount}] (should be zero)")

                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        long_realising = long_amount/100 * (current_price - open_price) / open_price * leverage * 100

                        if long_closed:
                            good_extreme_cases_counter += 1
                            if print_statements: printf("\t\tLong was already closed, good case (long realizing in logs below should be zero")
                            if log_statements: logger.send_message(f"\t\tLong was already closed, good case (long realizing in logs below should be zero")

                        else:
                            extreme_cases_counter += 1
                            if print_statements: printf("\t\tLong was not closed, extreme case [remained : {long_amount}]")
                            if log_statements: logger.send_message(f"\t\tLong was not closed, extreme case [remained : {long_amount}]")

                        if print_statements: printf("\t\tLong Realising: [{long_realising}]")
                        if log_statements: logger.send_message(f"\t\tLong Realising: [{long_realising}]")

                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                        if log_statements: logger.send_message(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        if print_statements: printf("CLOSING HEDGE")
                        if log_statements: logger.send_message("CLOSING HEDGE")
                        opened_hedge = False

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthShortTargetPrice"] = current_price
                        params["FifthShortTargetRealising"] = short_realising
                        params["ShortExtremedLongForceClosing"] = long_realising
                        if log_database : self.cache_enh_static_5(params, simex_id, unique_key, leverage, hedge_profit)

                        continue


        if log_statements: logger.send_message(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
        if print_statements: print(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
        gross = profits
        #double fees, because we count two positions
        fees = self.fees * 2 * 2 * cases_counter * leverage
        net = gross - fees
        statistics= {
            'returns to open after long': returns_to_open_from_long/cases_counter*100,
            'returns to open after short': returns_to_open_from_short/cases_counter*100,
            'good extreme': good_extreme_cases_counter/cases_counter*100,
            'extreme': extreme_cases_counter/cases_counter*100,
        }

        win_rate = (cases_counter - extreme_cases_counter)/ cases_counter * 100
        avg_profit_per_trade = net/cases_counter
        avg_trade_duration = total_trade_duration / cases_counter if cases_counter > 0 else 0

        if print_statements:
            print("\n\nRESULTS:")
            print(f"\tGross: {gross}")
            print(f"\tNet: {net}")
            print(f"\tTotal Fees : {fees}")
            print(f"\tTotal Trades: {cases_counter}")
            print(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
            print(f"\tWin Rate: {win_rate}")
            print(f"\tStatistics: {statistics}")
            print(f"\tAvg Trade Duration: {avg_trade_duration}")

        if log_statements:
            logger.send_message(f"\n\nRESULTS:")
            logger.send_message(f"\tGross: {gross}")
            logger.send_message(f"\tNet: {net}")
            logger.send_message(f"\tTotal Fees : {fees}")
            logger.send_message(f"\tTotal Trades: {cases_counter}")
            logger.send_message(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
            logger.send_message(f"\tWin Rate: {win_rate}")
            logger.send_message(f"\tStatistics: {statistics}")
            logger.send_message(f"\tAvg Trade Duration: {avg_trade_duration}")

        if print_statements:printf(f"Backtesting completed in {time.time() - start_time:.2f} seconds")
        if log_statements: logger.send_message(f"Backtesting completed in {time.time() - start_time:.2f} seconds")
        if log_statements: logger.send_message(f"Bye Bye Now <3")
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics



    """PRETTY SURE IT'S QUITE ALRIGHT"""
    def ENHEEA_static_5(self, df, targets, takeouts, leverage):
        if df is None: raise ValueError("can't back test on empty dataframe")
        start_time = time.time()
        print("began the backtesting")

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

        start_time = time.time()

        for i in range(len(df)):


            if i==len(df)-1:
                print("out of prices, last trade isn't getting counted...")
                break
            current_price = df['close'].iloc[i]

            if oh_opened_hedge == True:
                oh_counter = oh_counter + 1
                oh_amount = 100
                pnl = (current_price - open_price) / open_price * 100 * leverage
                first_Target_flag = False
                second_Target_flag = False
                if abs(pnl) > targets[3]:
                    pnl = (current_price - open_price) / open_price * 100 * leverage
                    if abs(pnl) >= targets[4] + 5 and first_Target_flag == False:
                        oh_amount = oh_amount / 2
                        oh_total_profit = oh_total_profit + (abs(pnl) - targets[4]) / 2 / 100
                        profits = profits + (abs(pnl) - targets[4]) * oh_amount / 2 / 100
                        first_Target_flag = True
                    if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
                        oh_total_profit = oh_total_profit + (abs(pnl) - targets[4]) * oh_amount / 100
                        profits = profits + (abs(pnl) - targets[4]) * oh_amount / 100
                        second_Target_flag = True
                        oh_opened_hedge = False
                if oh_opened_hedge:
                    if not first_Target_flag:
                        oh_opened_hedge = False

            if opened_hedge == False:

                #stats for db
                start_date = df.index[i]
                cases_counter += 1
                open_price = current_price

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

                pnl = (current_price - open_price) / open_price * 100 * leverage
                if pnl > 0:

                    if stp1 == True:  # if returning from an already winning short position, close
                        short_realizing = -pnl / 100 * short_amount  # realize immediate stoploss from whatever is left
                        long_realizing = (pnl / 100 * long_amount)  # we exit trade completly, so we realize everything
                        end_date = df.index[i]
                        profits = profits + short_realizing + long_realizing  # log them
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                        # TODO:log trade in db


                        returns_to_open_counter += 1
                        opened_hedge = False  # we are about to close this trade
                        continue

                    if pnl <= targets[0]:
                        if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]

                            # TODO:log trade in db
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            returns_to_1_counter += 1
                            opened_hedge = False  # set it to false, as we closed and it needs to open anew

                            continue

                    if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                        if ltp3 == True:  # and pnl<=7.5:  # eea close

                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            #TODO:log trade in db

                            returns_to_2_counter += 1

                            opened_hedge = False  # set it to false, as we closed and it needs to open anew

                            continue

                        if ltp1 == False:
                            ltp1 = True  # target hit
                            long_realizing = (pnl / 100) * takeouts[0]  # removing 30 from 100
                            long_amount -= takeouts[0]
                            profits = profits + long_realizing

                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if pnl > targets[1] and pnl < (targets[2] + targets[1]) / 2:

                        if ltp4 == True:  # and pnl<=7.5:  # eea close

                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            # TODO:log trade in db

                            returns_to_3_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            continue

                    if pnl > targets[1] and pnl < targets[2]:

                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                long_realizing = (pnl / 100) * (takeouts[1] + takeouts[0])
                                long_amount -= takeouts[1]
                                long_amount -= takeouts[0]

                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing
                                continue

                            else:
                                ltp2 = True  # target hit
                                long_realizing = (pnl / 100) * takeouts[1]
                                long_amount -= takeouts[1]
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
                                    long_amount -= takeouts[2]
                                    long_amount -= takeouts[1]
                                    long_amount -= takeouts[0]
                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing

                                    continue
                                else:
                                    ltp2 = True
                                    ltp3 = True
                                    long_realizing = (pnl / 100) * (takeouts[2] + takeouts[1])

                                    long_amount = long_amount - takeouts[2] - takeouts[1]
                                    profits = profits + long_realizing
                                    hedge_profit = hedge_profit + long_realizing

                                    continue

                            else:

                                ltp3 = True  # target hit
                                long_realizing = (pnl / 100) * takeouts[2]
                                long_amount -= takeouts[2]
                                profits = profits + long_realizing
                                hedge_profit = hedge_profit + long_realizing

                                continue

                    if pnl >= targets[3] and pnl <= targets[4]:
                        if ltp4 == False:
                            ltp4 = True  # target hit
                            long_realizing = (pnl / 100) * takeouts[3]  # removing 30 from 100
                            long_amount-= takeouts[3]
                            profits = profits + long_realizing
                            hedge_profit = hedge_profit + long_realizing

                            continue

                    if pnl >= targets[4]:  # worst case, f it we roll failled miserably



                        long_realizing = (pnl / 100) * long_amount
                        short_realizing = - (pnl / 100) * short_amount
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        profits = profits + long_realizing + short_realizing

                        extreme_cases_counter += 1
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue

                if pnl < 0:

                    if ltp1 == True:  # position has wins from long and eea closes us
                        short_realizing = -pnl / 100 * short_amount  # we exit trade completly, so we realize everything
                        long_realizing = (pnl / 100 * long_amount)  # realize immediate stoploss from whatever is left

                        end_date = df.index[i]
                        # TODO:log trade in db
                        profits = profits + short_realizing + long_realizing  # log them
                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                        returns_to_open_counter += 1

                        opened_hedge = False  # we are about to close this trade
                        continue

                    if pnl >= -targets[0]:
                        if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]
                            # TODO:log trade in db

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue

                    if pnl < -targets[0] and pnl > -targets[1]:

                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = -(pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]
                            # TODO:log trade in db

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them


                            returns_to_2_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue

                        if stp1 == False:
                            stp1 = True  # target hit
                            short_realizing = - (pnl / 100) * takeouts[0]
                            short_amount -= takeouts[0]
                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue

                    if pnl < -targets[1] and pnl > (-targets[2] - targets[1]) / 2:

                        if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (pnl / 100) * long_amount
                            short_realizing = - (pnl / 100) * short_amount
                            profits = profits + long_realizing + short_realizing

                            end_date = df.index[i]
                            # TODO:log trade in db

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            returns_to_3_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue
                    if pnl < -targets[1] and pnl > -targets[2]:

                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                short_realizing = -(pnl / 100) * (takeouts[1] + takeouts[0])
                                short_amount -= takeouts[0]
                                short_amount -= takeouts[1]

                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue

                            else:
                                stp2 = True
                                short_realizing = -(pnl / 100) * takeouts[1]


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
                                    short_amount -= takeouts[0]
                                    short_amount -= takeouts[1]
                                    short_amount -= takeouts[2]
                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue
                                else:
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = - (pnl / 100) * (
                                            takeouts[2] + takeouts[1])
                                    short_amount -= takeouts[1]
                                    short_amount -= takeouts[2]
                                    profits = profits + short_realizing
                                    hedge_profit = hedge_profit + short_realizing
                                    continue
                            else:

                                stp3 = True  # target hit

                                short_realizing = - (pnl / 100) * takeouts[2]
                                short_amount -= takeouts[2]
                                profits = profits + short_realizing
                                hedge_profit = hedge_profit + short_realizing
                                continue

                    if pnl <= - targets[3] and pnl >= -targets[4]:
                        if stp4 == False:
                            stp4 = True  # target hit
                            short_realizing = - (pnl / 100) * takeouts[3]
                            short_amount -= takeouts[3]
                            profits = profits + short_realizing
                            hedge_profit = hedge_profit + short_realizing
                            continue
                    if pnl <= -targets[4]:

                        short_realizing = -(pnl / 100) * short_amount
                        long_realizing = (pnl / 100) * long_amount
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        profits = profits + long_realizing + short_realizing
                        extreme_cases_counter += 1
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue


        # statistics
        extreme_cases_rate = extreme_cases_counter/cases_counter * 100
        win_rate = (cases_counter - extreme_cases_counter)/cases_counter * 100
        returns_to_open = (returns_to_open_counter)/cases_counter * 100
        returns_to_1 = returns_to_1_counter/cases_counter * 100
        returns_to_2 = returns_to_2_counter/cases_counter * 100
        returns_to_3 = returns_to_3_counter/cases_counter * 100

        total_fees = cases_counter * 2 * 2 * self.fees * leverage
        gross = profits
        net = gross - total_fees
        avg_pnl_per_trade = net/cases_counter
        statistics = {
            'returns to open' : returns_to_open,
            'returns to 1' : returns_to_1,
            'returns to 2' : returns_to_2,
            'returns to 3' : returns_to_3,
            'extreme': extreme_cases_rate
        }
        return gross, net, cases_counter, avg_pnl_per_trade, win_rate, statistics


    def ENH_dynamic5(self, df, targets, takeouts, leverage, volume_spike=None, volume_window=None, candles_required_volume=None):
        return NotImplemented

    def ENHEEA_dynamic5(self, df, targets, takeouts, leverage, volume_spike=None, volume_window=None, candles_required_volume=None):
        return NotImplemented



































# executable = ANH_liveSimualator(fees=0.01)
# bybit_api_nestor = bybit_Client_hosted.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
# mexc_api = MXC_Client.mexcClient(SECRETS["MEXC_HOSTED_API_KEY"],SECRETS["MEXC_HOSTED_SECRET_KEY"])
# # logger.send_message("hi all, don't respond to any message, please, this is a test for the configuration of the logges")
# executable.ENH_static_5(coin='AEVOUSDT',api=bybit_api_nestor,duration_in_hours=0.25, leverage=10, targets=[0.05,0.075, 0.1, 0.125, 0.15], takeouts=[30,30,20,10,10], print_statements=True, log_statements=True)
