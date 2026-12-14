from Futures_Statistics.secrets_config import SECRETS
import uuid
from datetime import datetime
import ccxt
import time

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from Futures_Statistics.Wrappers import printf
from Futures_Statistics.Clients import MXC_Client, bybit_Client_hosted, MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# from Futures_Statistics.Clients import Mexc_Selenium_Client
# MEXSEL = Mexc_Selenium_Client.MXC_SeleniumClient()
from Futures_Statistics.Services import MeiMeiLiveReport as meimei
logger_discord = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_1"])
error_logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_2"])
exchange = ccxt.mexc()

class ANH:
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

    def get_last_minute_close_price(self, symbol):
        # Fetch the last 1-minute candle
        ohlcv = exchange.fetch_ohlcv(symbol=symbol, timeframe='1m', limit=2)
        # Get the close price of the last candle
        close_price = ohlcv[-2][4]
        return float(close_price)
    def analyze_and_plot_pnl(self, calculated_profits, actual_profits):
        if len(calculated_profits) != len(actual_profits):
            print("No available profits for extra statistics")
            return
        if len(calculated_profits) == 0 or len(actual_profits) == 0:
            print("No available profits for extra statistics")
            return
        # Convert profits to numpy arrays for easier calculations
        calculated_profits = np.array(calculated_profits)
        actual_profits = np.array(actual_profits)

        # Calculate cumulative profits
        cumulative_calculated_profits = np.cumsum(calculated_profits)
        cumulative_actual_profits = np.cumsum(actual_profits)

        # Plot the cumulative profits
        plt.figure(figsize=(10, 6))
        plt.plot(cumulative_calculated_profits, label='Calculated Cumulative PnL')
        plt.plot(cumulative_actual_profits, label='Actual Cumulative PnL')
        plt.xlabel('Trade Number')
        plt.ylabel('Cumulative PnL')
        plt.title('Cumulative PnL per Trade')
        plt.legend()
        plt.show()

        # Plot the profit height at each trade
        plt.figure(figsize=(10, 6))
        plt.plot(calculated_profits, label='Calculated Profit Height')
        plt.plot(actual_profits, label='Actual Profit Height')
        plt.xlabel('Trade Number')
        plt.ylabel('Profit Height')
        plt.title('Profit Height per Trade')
        plt.legend()
        plt.show()

        # Function to calculate statistics
        def calculate_statistics(profits):
            cumulative_profits = np.cumsum(profits)
            rolling_max = np.maximum.accumulate(cumulative_profits)
            drawdowns = rolling_max - cumulative_profits
            max_drawdown = np.max(drawdowns)

            consecutive_losses = 0
            max_consecutive_losses = 0
            consecutive_wins = 0
            max_consecutive_wins = 0

            for profit in profits:
                if profit < 0:
                    consecutive_losses += 1
                    consecutive_wins = 0
                else:
                    consecutive_wins += 1
                    consecutive_losses = 0

                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
                max_consecutive_wins = max(max_consecutive_wins, consecutive_wins)

            total_trades = len(profits)
            total_profit = np.sum(profits)
            win_rate = np.sum(profits > 0) / total_trades * 100
            avg_profit_per_trade = np.mean(profits)
            avg_win = np.mean(profits[profits > 0]) if np.sum(profits > 0) > 0 else 0
            avg_loss = np.mean(profits[profits < 0]) if np.sum(profits < 0) > 0 else 0

            return {
                'total_trades': total_trades,
                'total_profit': total_profit,
                'win_rate': win_rate,
                'avg_profit_per_trade': avg_profit_per_trade,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'max_drawdown': max_drawdown,
                'max_consecutive_wins': max_consecutive_wins,
                'max_consecutive_losses': max_consecutive_losses
            }

        # Calculate statistics for both lists
        calculated_stats = calculate_statistics(calculated_profits)
        actual_stats = calculate_statistics(actual_profits)

        # Print the statistics
        def print_statistics(stats, label):
            print(f"=== {label} ===")
            print(f"Total Trades: {stats['total_trades']}")
            print(f"Total Profit: {stats['total_profit']:.2f}")
            print(f"Win Rate: {stats['win_rate']:.2f}%")
            print(f"Average Profit per Trade: {stats['avg_profit_per_trade']:.2f}")
            print(f"Average Win: {stats['avg_win']:.2f}")
            print(f"Average Loss: {stats['avg_loss']:.2f}")
            print(f"Max Drawdown: {stats['max_drawdown']:.2f}")
            print(f"Max Consecutive Wins: {stats['max_consecutive_wins']}")
            print(f"Max Consecutive Losses: {stats['max_consecutive_losses']}")
            print()

        print_statistics(calculated_stats, "Calculated Profits")
        print_statistics(actual_stats, "Actual Profits")

    def ENH_static_5_SPECIAL_MXC_SELENIUM_INTEGRATION_no_volume(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage=1, tvp=2, print_statements=False, log_statements=True,
                     log_database=True, simex_id=None, unique_key=None, description=None, request_time=1, log_actions=True, money_report_file_path='report.txt'):

        def cache_enh_static_5(self, params, simex_id, unique_key, leverage, hedge_profit):
            # -+-+-+-+-+-+-+-+-+-+-+-+LOGGING TO DB-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

            if simex_id and (unique_key is None):
                mode = 'try'
                trade_unique_key = f"{simex_id} {uuid.uuid4()}"
            elif unique_key and (simex_id is None):
                mode = 'full_cache'
                trade_unique_key = f"{unique_key} {uuid.uuid4()}"

            if simex_id:  # try insert trade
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
                                                                  parameters=params, simex_unique_key=simex_id,
                                                                  trade_unique_key=trade_id)  # trade id because trade log was scucessful
                else:
                    print("trade failed to log")
                    print("caching parameters")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5',
                                                insert_type='insert_simex_trade_parameters', data={
                            'parameters': params,
                            'simex_unique_key': simex_id,
                            'trade_unique_key': trade_unique_key
                        })
            else:  # shouldnt happen that often...but if it does, we cache the trade and the parameters (and whole simulation will be cached so lets avoid this okey?)
                if unique_key:  # always true
                    print("caching trade-simex cached")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5', insert_type='insert_simex_trade',
                                                data={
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
        def logger(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements: logger_discord.send_message(fstring)

        def trade_report(fstring):
            with open(money_report_file_path, 'a') as file:
                file.write(fstring)



        params = {
            "Coin": coin,  # static anyway
            "Targets": targets,  # static anyway
            "Takeouts": takeouts,  # static anyway
            "Leverage": leverage,  # static anyway
            "TerminationValueDividor": f"/{tvp}",  # static anyway
        }
        coin_for_MEXSEL = coin.replace("_", " ") + " Perpetual"
        print("Converting from ", coin, " to ", coin_for_MEXSEL)
        if simex_id and (unique_key is None):
            key_to_use = simex_id
        elif unique_key and (simex_id is None):
            key_to_use = unique_key

        #logging choice // ignore
        if log_statements and print_statements:
            printf(
                "Logging service is set ON for BOTH Discord and Console. Note that they show same statements. DO you really want to continue with both? [y/n]")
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

        # GENERAL INFORMATION
        price_request_counter = 0
        price_request_counter_for_logger = 0
        # if api is None: exit("API must be provided to review what happened")
        if takeouts is None or targets is None or duration_in_hours is None: exit(
            "takeouts and targets must be provided")


        logger(f"EXECUTION BEGIN:\n+-+-+-+\n")
        logger(f"Attributes:\n\t[COIN] {coin} \n\t[TARGETS] {targets} \n\t[TAKEOUTS] {takeouts} \n\t[LEVERAGE] {leverage} \n\t[PRINT STATEMENTS] {print_statements} \n\t[LOG STATEMENTS] {log_statements} \n\t[LOG TO DB STATEMENTS] {log_database} \n\t[LOG ACTIONS] {log_actions}")
        logger(f"\n+-+-+-+")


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
                logger(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break


            #get current price
            try:
                #time.sleep(request_time)
                #TODO: REVIEW
                current_price = float(MEXSEL.get_future_price())
            except Exception as e:
                print("Error while seeing price, retrying...")
                if price_request_counter_for_logger > 20:
                    logger_discord.send_message(f"PLEASE CHECK ENVIROMENT, PRICES MAY BE UNAVAILABLE AND CODE IS STUCK")
                    price_request_counter_for_logger = 0
                else:
                    price_request_counter_for_logger += 1
                continue



            if opened_hedge == False:

                open_price = current_price

                cases_counter += 1
                #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                response_of_MEXSEL = MEXSEL.open_hedge_position(quantity=amount_to_trade, coin=coin_for_MEXSEL, delay=0.7) #true or false
                if response_of_MEXSEL.success:
                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - NEW TRADE SECTION\n")
                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] ENH opens hedge position at {open_price}\n")
                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Hedge Opened Successfully, MEXSEL Response: {response_of_MEXSEL.message}\n")
                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long entered at: Short at: --NOT YER DEVELOPED-CHECK MANUALLY\n")
                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                else:
                    error_logger.send_message(f"Hedge Open Error: {response_of_MEXSEL.message}, Program Closes!!!")
                    exit(response_of_MEXSEL.message)
                #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                # extra check:
                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                time.sleep(1)
                response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                if response.success:
                    if response.extra[0] != 2:
                        error_logger.send_message(
                            f"Error while opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                        exit(
                            "Error while opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                open_time = time.time()
                open_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)
                logger(f"\tOPENED HEDGE")
                logger(f"\tTargets Configured with open price [{open_price}]")
                logger(f"\t[LONG] {long_price_targets}")
                logger(f"\t[SHORT] {short_price_targets}")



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
                logger(f"\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")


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
                if short_closed:  # short has closed, we are waiting for long to close
                    if current_price < termination_value_short:  # short starts gaining again..., we close positions

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_all_positions_completely(coin_for_MEXSEL)  # true or false
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [PYTHON LOGS] Short was already closed, Long hits TVP, Long closed\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [MEXSEL LOGS] Both Positions Closed Successfully, At: Long Reached Termination Point, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [API LOGS] Long closed at: Short at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(
                                f"At: Long Reached Termination Point : Error while closing both positions: {response_of_MEXSEL.message}, Program Closes!!!")
                            exit(response_of_MEXSEL.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        time.sleep(1)
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error while closing hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    f"Error while closing hedge, positions left are not , but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+


                        opened_hedge = False
                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")

                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100

                        #long_realizing/100 = x/amount_to_trade => x = long_realizing*amount_to_trade/100



                        # TODO REVIEWED TILL HERE


                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                        logger(f"\tShortTerminationPoint [{termination_value_short}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}]")
                        logger(f"\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")


                        hedge_profit += long_realising + short_realising
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_short += 1

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["LongClosesAtTVP"] = current_price
                        params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["LongClosesAtTVPRealising"] = long_realising
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter

                        # response = api.history_positions()
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)

                        continue

                if long_closed:  # long has closed, we are waiting for short to close
                    if current_price > termination_value_long:  # long starts gaining again..., we close positions

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_all_positions_completely(coin_for_MEXSEL)  # true or false
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long was already closed, Short hits TVP, Short closed\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Both Positions Closed Successfully, At: Short Reached Termination Point, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short Reached Termination Point : Error while closing both positions: {response_of_MEXSEL.message}, Program Closes!!!")
                            exit(response_of_MEXSEL.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        time.sleep(1)
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error while closing hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    f"Error while closing hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        opened_hedge = False
                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100



                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger(f"\tLongTerminationPoint [{termination_value_long}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        logger(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")

                        profits += hedge_profit
                        returns_to_open_from_long += 1

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        params["ShortClosesAtTVP"] = current_price
                        params["ShortClosesAtTVPRealising"] = short_realising
                        params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        continue

                if current_price > open_price:  # long is winning

                    if stp1 and not short_closed:  # we close short after having hit target

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_position_completely(coin_for_MEXSEL, 'Short')
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Short Position Closed Successfully, At: Short hits target 1, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short returns to Open, Error while closing short position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        time.sleep(1)
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"Error while closing short, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    "Error while opening hedge, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tPosition switched to LONG after successful SHORT. Closing SHORT...")

                        short_amount = 0

                        short_closed = True
                        params["ShortClosesPrice"] = current_price
                        params["ShortClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        continue

                    if current_price > long_price_targets[0] and not ltp1:  # first target achieved
                        ltp1 = True
                        long_realising = takeouts[0] / 100 * (
                                    long_price_targets[0] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[0]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Long', long_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits target 1\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Long Position Partially Closed Successfully, At:Long hits target 1, amount parsed to MESEL: {long_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            with open(money_report_file_path, 'a') as file:
                                file.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - Long position partially closed, At:Long hits target 1, amount_parsed_to_selenium:{long_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                        else:
                            error_logger.send_message(f" At:Long hits target 1, Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[0]  # remove the takeout from total remaining
                        logger(f"\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["FirstLongTargetPrice"] = current_price
                        params["FristLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstLongTargetRealising"] = long_realising
                        continue

                    if current_price > long_price_targets[1] and not ltp2:  # second target achieved
                        ltp2 = True
                        long_realising = takeouts[1] / 100 * (
                                    long_price_targets[1] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[1]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Long', long_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits Target 2\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Long Position Partially Closed Successfully, At:Long hits Target 2, amount_parsed_to_selenium:{long_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")

                        else:
                            error_logger.send_message(f"At:Long hits Target 2, Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[1]  # remove the takeout from total remaining
                        logger(f"\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["SecondLongTargetPrice"] = current_price
                        params["SecondLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[2] and not ltp3:  # third target achieved
                        ltp3 = True
                        long_realising = takeouts[2] / 100 * (
                                    long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade*takeouts[2] / 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Long', long_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 3\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Long Position Partially Closed Successfully, At: Long hits target 3, amount_parsed_to_selenium:{long_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger(f"\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["ThirdLongTargetPrice"] = current_price
                        params["ThirdLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[3] and not ltp4:  # fourth target achieved
                        ltp4 = True
                        long_realising = takeouts[3] / 100 * (
                                    long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Long', long_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 4\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Long Position Partially Closed Successfully, At: Long hits target 4, amount_parsed_to_selenium:{long_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 4, Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger(f"\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["FourthLongTargetPrice"] = current_price
                        params["FourthLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FourthLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[4]:  # worst case, close all, end trade
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_all_positions_completely(coin_for_MEXSEL)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At: Long hits target 5\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] All Positions Closed Successfully, At: Long hits target 5, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] All positions closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 5, Error while closing all positions: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        time.sleep(1)
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error while closing hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    f"Error while closing hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tEXTREME CASE")
                        long_realising = takeouts[4] / 100 * (
                                    long_price_targets[4] - open_price) / open_price * 100 * leverage
                        long_amount = long_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}] (should be zero)")


                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100

                        if short_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tShort was already closed, good case (short realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tShort was not closed, extreme case")


                        # print(f"Extra debug statements: short amount : {short_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")
                        opened_hedge = False

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthLongTargetPrice"] = current_price
                        params["FifthLongTargetRealising"] = long_realising
                        params["LongExtremedShortForceClosing"] = short_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)

                        continue

                # =======================================================================================================================#

                if current_price < open_price:  # short is winning

                    if ltp1 and not long_closed:  # we close long after having hit target
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_position_completely(coin_for_MEXSEL, 'Long')
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long hits target 1\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Long Position Closed Successfully, At: Long returns to open, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Long closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(
                                f"At: long returns to Open, Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"Error while closing long, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    "Error while closing long, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tPosition switched to SHORT after successful LONG. Closing LONG...")
                        long_closed = True
                        long_amount = 0

                        params["LongClosesPrice"] = current_price
                        params["LongClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        continue

                    if current_price < short_price_targets[0] and not stp1:  # first target achieved
                        stp1 = True
                        short_realising = takeouts[0] / 100 * (
                                    open_price - short_price_targets[0]) / open_price * 100 * leverage

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round( amount_to_trade *takeouts[0]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Short', short_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 1\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Short Position Partially Closed Successfully, At: Short hits target 1, amount_parsed_to_selenium:{short_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 1, Error while closing short position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount = short_amount - takeouts[0]  # remove the takeout from total remaining
                        logger(f"\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["FirstShortTargetPrice"] = current_price
                        params["FirstShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[1] and not stp2:  # second target achieved
                        stp2 = True
                        short_realising = takeouts[1] / 100 * (
                                    open_price - short_price_targets[1]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[1]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade *takeouts[1]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, '', short_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 2\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Short Position Partially Closed Successfully, At: Short hits target 2, amount_parsed_to_selenium:{short_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 2, Error while closing short position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["SecondShortTargetPrice"] = current_price
                        params["SecondShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[2] and not stp3:  # third target achieved
                        stp3 = True
                        short_realising = takeouts[2] / 100 * (
                                    open_price - short_price_targets[2]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[2]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[2]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Short', short_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 3\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Short Position Partially Closed Successfully, At: Short hits target 3, amount_parsed_to_selenium:{short_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")

                        else:
                            error_logger.send_message(f"At: Short hits target 3, Error while closing short position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")

                        hedge_profit += short_realising

                        params["ThirdShortTargetPrice"] = current_price
                        params["ThirdShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[3] and not stp4:  # fourth target achieved
                        stp4 = True
                        short_realising = takeouts[3] / 100 * (
                                    open_price - short_price_targets[3]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[3]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        response_of_MEXSEL = MEXSEL.partially_close_position(coin_for_MEXSEL, 'Short', short_amount_to_actually_realize)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 4\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] Short Position Partially Closed Successfully, At: Short hits target 4, amount_parsed_to_selenium:{short_amount_to_actually_realize}, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Short partially closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 4, Error while closing short position: {response_of_MEXSEL.message}, Programm Closes!!!")
                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")

                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[4]:  # worst case, close all, end trade

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        response_of_MEXSEL = MEXSEL.close_all_positions_completely(coin_for_MEXSEL)
                        if response_of_MEXSEL.success:
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Both positions completely closed, At: Short hits target 5\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [MEXSEL LOGS] All Positions Closed Successfully, At: Short hits target 5, MEXSEL Response: {response_of_MEXSEL.message}\n")
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] All positions closed at: --NOT YET DEVELOPED-CHECK MANUALLY\n")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(
                                f"At: Short hits target 5, Error while closing long position: {response_of_MEXSEL.message}, Programm Closes!!!")

                            exit(response_of_MEXSEL.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        time.sleep(1)
                        response = MEXSEL.get_open_positions_and_margins(coin_for_MEXSEL)
                        if response.success:
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error while opening hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                exit(
                                    "Error while opening hedge, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tEXTREME CASE")


                        short_realising = takeouts[4] / 100 * (
                                    open_price - short_price_targets[4]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}] (should be zero)")


                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100

                        if long_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tLong was already closed, good case (long realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tLong was not closed, extreme case [remained : {long_amount}]")


                        logger(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")

                        opened_hedge = False

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthShortTargetPrice"] = current_price
                        params["FifthShortTargetRealising"] = short_realising
                        params["ShortExtremedLongForceClosing"] = long_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)

                        continue

        logger(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")

        gross = profits
        # double fees, because we count two positions
        fees = self.fees * 2 * 2 * cases_counter * leverage
        net = gross - fees
        statistics = {
            'returns to open after long': returns_to_open_from_long / cases_counter * 100,
            'returns to open after short': returns_to_open_from_short / cases_counter * 100,
            'good extreme': good_extreme_cases_counter / cases_counter * 100,
            'extreme': extreme_cases_counter / cases_counter * 100,
        }

        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        avg_profit_per_trade = net / cases_counter
        avg_trade_duration = total_trade_duration / cases_counter if cases_counter > 0 else 0


        logger(f"\n\nRESULTS:")
        logger(f"\tGross: {gross}")
        logger(f"\tNet: {net}")
        logger(f"\tTotal Fees : {fees}")
        logger(f"\tTotal Trades: {cases_counter}")
        logger(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
        logger(f"\tWin Rate: {win_rate}")
        logger(f"\tStatistics: {statistics}")
        logger(f"\tAvg Trade Duration: {avg_trade_duration}")

        logger(f"Backtesting completed in {time.time() - start_time:.2f} seconds")
        logger(f"Bye Bye Now <3")
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics

    def ENH_static_5_REAL(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage=1, tvp=2, print_statements=False, log_statements=True,
                     log_database=True, simex_id=None, unique_key=None, description=None, request_time=1, log_actions=True, money_report_file_path='report.txt'):

        def cache_enh_static_5(self, params, simex_id, unique_key, leverage, hedge_profit):
            # -+-+-+-+-+-+-+-+-+-+-+-+LOGGING TO DB-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

            if simex_id and (unique_key is None):
                mode = 'try'
                trade_unique_key = f"{simex_id} {uuid.uuid4()}"
            elif unique_key and (simex_id is None):
                mode = 'full_cache'
                trade_unique_key = f"{unique_key} {uuid.uuid4()}"

            if simex_id:  # try insert trade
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
                                                                  parameters=params, simex_unique_key=simex_id,
                                                                  trade_unique_key=trade_id)  # trade id because trade log was scucessful
                else:
                    print("trade failed to log")
                    print("caching parameters")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5',
                                                insert_type='insert_simex_trade_parameters', data={
                            'parameters': params,
                            'simex_unique_key': simex_id,
                            'trade_unique_key': trade_unique_key
                        })
            else:  # shouldnt happen that often...but if it does, we cache the trade and the parameters (and whole simulation will be cached so lets avoid this okey?)
                if unique_key:  # always true
                    print("caching trade-simex cached")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5', insert_type='insert_simex_trade',
                                                data={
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
        def logger(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements: logger_discord.send_message(fstring)
        # api = MXC_Client.mexcClient()

        def extra_trades_logger():
            long_response = api.ANHUSE_last_orders(positionId=long_position_id, symbol=coin, orders_to_fetch_till_20=counter_long_commands)
            if long_response.success:
                logger(f"\n==================ORDERS_HISTORY_FOR_PREVIOUS_HEDGE_POSITION==================")
                logger(f"\tLong Position Orders:")
                for order in long_response.extra:
                    logger(f"\t\t{order}")
            else: logger(f"\tFailed to get orders for long position")
            short_response = api.ANHUSE_last_orders(positionId=short_position_id, symbol=coin,
                                                   orders_to_fetch_till_20=counter_short_commands)
            if short_response.success:
                logger(f"\tShort Position Orders:")
                for order in long_response.extra:
                    logger(f"\t\t{order}")
            else:
                logger(f"\tFailed to get orders for short position")
            logger(f"==========================================================\n")
        def trade_report(fstring):
            with open(money_report_file_path, 'a') as file:
                file.write(fstring)

        def check_and_log_last_order(where=None):
            response2 = api.last_order(symbol=coin)
            if response2.success:
                price_at_which_command_was_executed = response2.extra['price_executed']
                volume_used = response2.extra['vol_executed']
                side = response2.extra['side']
                executed_at = response2.extra['executed_at']
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] CAUSE: {where if where is not None else 'Not Registered'} | ACTION: {side} at price: {price_at_which_command_was_executed} using volume: {volume_used} (a {(volume_used - amount_to_trade) / amount_to_trade * 100}% difference), order executed at: {executed_at}\n")
            else:
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Failed to get response for order (At:Futures_Statistics/Algorithms/ANH/ENH_static_5_REAL/{where if where is not None else 'Not Registered'})\n")

        #TODO: CHECK VOLUME AVAILABILITY

        params = {
            "Coin": coin,  # static anyway
            "Targets": targets,  # static anyway
            "Takeouts": takeouts,  # static anyway
            "Leverage": leverage,  # static anyway
            "TerminationValueDividor": f"/{tvp}",  # static anyway
        }
        coin_for_MEXSEL = coin.replace("_", " ") + " Perpetual"
        print("Converting from ", coin, " to ", coin_for_MEXSEL)
        if simex_id and (unique_key is None):
            key_to_use = simex_id
        elif unique_key and (simex_id is None):
            key_to_use = unique_key

        #logging choice // ignore
        if log_statements and print_statements:
            printf(
                "Logging service is set ON for BOTH Discord and Console. Note that they show same statements. DO you really want to continue with both? [y/n]")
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

        # GENERAL INFORMATION
        price_request_counter = 0
        price_request_counter_for_logger = 0
        # if api is None: exit("API must be provided to review what happened")
        if takeouts is None or targets is None or duration_in_hours is None: raise ValueError(
            "takeouts and targets must be provided")


        logger(f"EXECUTION BEGIN:\n+-+-+-+\n")
        logger(f"Attributes:\n\t[COIN] {coin} \n\t[TARGETS] {targets} \n\t[TAKEOUTS] {takeouts} \n\t[LEVERAGE] {leverage} \n\t[PRINT STATEMENTS] {print_statements} \n\t[LOG STATEMENTS] {log_statements} \n\t[LOG TO DB STATEMENTS] {log_database} \n\t[LOG ACTIONS] {log_actions}")
        logger(f"\n+-+-+-+")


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
                logger(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break


            #get current price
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
                logger(f"Total profits till now: {profits}")
                counter_short_commands = 0
                counter_long_commands = 0
                open_price = current_price
                cases_counter += 1

                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - NEW TRADE SECTION\n")
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] ENH opens hedge position at {open_price}, trying to use volume {amount_to_trade}\n")
                response = api.open_market(coin=coin, vol=amount_to_trade, side='LONG', leverage=leverage)
                counter_long_commands +=1
                if response.success:
                    counter_long_commands+=1
                    check_and_log_last_order("Open Hedge, Open long")

                else:
                    error_logger.send_message(f"Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)

                response = api.open_market(coin=coin, vol=amount_to_trade, side='SHORT', leverage=leverage)
                if response.success:
                    counter_short_commands+=1
                    check_and_log_last_order("Open Hedge, Open short")
                else:
                    error_logger.send_message(f"Hedge Open Error::Short Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)
                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                #extra check:
                response = api.check_open_positions(coin=coin)
                if response.extra[0] != 2:
                    error_logger.send_message(f"Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                    raise ValueError("Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                else:
                    data = response.extra[1]
                    long_position_id = data[0]['positionId'] if data[0]['side'] == 'LONG' else data[1]['positionId']
                    short_position_id = data[1]['positionId'] if data[1]['side'] == 'SHORT' else data[0]['positionId']
                #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                logger(f"USING POSITION IDS: LONG: {long_position_id}, SHORT: {short_position_id}")

                # short_position_id=None
                # long_position_id=None

                open_time = time.time()
                open_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)
                logger(f"\tOPENED HEDGE")
                logger(f"\tTargets Configured with open price [{open_price}]")
                logger(f"\t[LONG] {long_price_targets}")
                logger(f"\t[SHORT] {short_price_targets}")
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
                logger(f"\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")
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
                if short_closed:  # short has closed, we are waiting for long to close
                    if current_price < termination_value_short:  # short starts gaining again..., we close positions

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                        if long_position_id:
                            response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)  # true or false
                        else:
                            response = api.close_whole_position_market(coin=coin, side='LONG')

                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [PYTHON LOGS] Short was already closed, Long hits TVP {termination_value_short}, Long closed\n")
                            #api.get_order_status(long_position_id)
                            check_and_log_last_order("Long hits TVP")
                            # Here the whole position is closed, it doesn't matter
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(
                                f"At: Long Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        #extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError("Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        opened_hedge = False

                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")

                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100

                        #long_realizing/100 = x/amount_to_trade => x = long_realizing*amount_to_trade/100

                        # TODO REVIEWED TILL HERE
                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                        logger(f"\tShortTerminationPoint [{termination_value_short}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}]")
                        logger(f"\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")


                        hedge_profit += long_realising + short_realising
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_short += 1

                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["LongClosesAtTVP"] = current_price
                        params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["LongClosesAtTVPRealising"] = long_realising
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter

                        # response = api.history_positions()
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()
                        continue

                if long_closed:  # long has closed, we are waiting for short to close
                    if current_price > termination_value_long:  # long starts gaining again..., we close positions

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        if short_position_id:
                            response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                        else:
                            response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long was already closed, Short hits TVP {termination_value_long}, Short closed\n")
                            #api.get_order_status(short_position_id)
                            check_and_log_last_order("Short hits TVP")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        #extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+


                        opened_hedge = False

                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger(f"\tLongTerminationPoint [{termination_value_long}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        logger(f"\t\tShort Realising: [{short_realising}]")
                        hedge_profit += long_realising + short_realising
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_long += 1
                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ShortClosesAtTVP"] = current_price
                        params["ShortClosesAtTVPRealising"] = short_realising
                        params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()
                        continue

                if current_price > open_price:  # long is winning

                    if stp1 and not short_closed:  # we close short after having hit target
                        if not long_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{0}\n")
                                check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition switched to LONG after successful SHORT. Closing SHORT...")

                            short_amount = 0

                            short_closed = True
                            params["ShortClosesPrice"] = current_price
                            params["ShortClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            continue
                        else:
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                           positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{short_realising}\n")
                                check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                trade_report(
                                    f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition [SHORT] returned to open after successful [LONG]. Closing [SHORT]...")

                            short_amount = 0
                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger(f"\t\tShort Realising: [{short_realising}]")
                            hedge_profit += short_realising
                            logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["ShortClosesAtTVP"] = current_price
                            params["ShortClosesAtTVPRealising"] = short_realising
                            params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            continue

                    if current_price > long_price_targets[0] and not ltp1:  # first target achieved
                        ltp1 = True
                        long_realising = takeouts[0] / 100 * (
                                    long_price_targets[0] - open_price) / open_price * 100 * leverage
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[0]/ 100)
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits target 1, (price:{current_price},amount_realized:{long_realising}\n")
                            check_and_log_last_order('Long hits ltp1')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f" At:Long hits target 1, Error while closing long position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[0]  # remove the takeout from total remaining
                        logger(f"\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["FirstLongTargetPrice"] = current_price
                        params["FristLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstLongTargetRealising"] = long_realising
                        continue

                    if current_price > long_price_targets[1] and not ltp2:  # second target achieved
                        ltp2 = True
                        long_realising = takeouts[1] / 100 * (
                                    long_price_targets[1] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[1]/ 100)
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)

                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits Target 2, (price:{current_price},amount_realized:{long_realising}\n")
                            check_and_log_last_order('Long hits ltp2')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At:Long hits Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[1]  # remove the takeout from total remaining
                        logger(f"\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising

                        params["SecondLongTargetPrice"] = current_price
                        params["SecondLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[2] and not ltp3:  # third target achieved
                        ltp3 = True
                        long_realising = takeouts[2] / 100 * (
                                    long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade*takeouts[2] / 100)
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 3, (price:{current_price}, amount_realized:{long_realising}\n")
                            check_and_log_last_order('Long hits ltp3')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"Error while closing long position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger(f"\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["ThirdLongTargetPrice"] = current_price
                        params["ThirdLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[3] and not ltp4:  # fourth target achieved
                        ltp4 = True
                        long_realising = takeouts[3] / 100 * (
                                    long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 4, (price:{current_price},amount_realizing:{long_realising}\n")
                            check_and_log_last_order('Long hits ltp4')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 4, Error while closing long position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)


                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger(f"\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["FourthLongTargetPrice"] = current_price
                        params["FourthLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FourthLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[4]:  # worst case, close all, end trade
                        long_realising = takeouts[4] / 100 * (
                                long_price_targets[4] - open_price) / open_price * 100 * leverage
                        short_realising = short_amount / 100 * (
                                open_price - current_price) / open_price * leverage * 100
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not short_closed:
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount)
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Long extremes')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Long hits target 5, Error while closing short position: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                            check_and_log_last_order('Long extremes')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 5, Error while closing long position: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tEXTREME CASE")

                        long_amount = long_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}] (should be zero)")




                        if short_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tShort was already closed, good case (short realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tShort was not closed, extreme case")


                        # print(f"Extra debug statements: short amount : {short_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")
                        opened_hedge = False


                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthLongTargetPrice"] = current_price
                        params["FifthLongTargetRealising"] = long_realising
                        params["LongExtremedShortForceClosing"] = short_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()

                        continue

                # =======================================================================================================================#

                if current_price < open_price:  # short is winning

                    if ltp1 and not long_closed:  # we close long after having hit target
                        if not short_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long hits target 1, (price:{current_price},amount_realizing:{0}\n")
                                check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"At: long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")

                            logger(f"\tPosition switched to SHORT after successful LONG. Closing LONG...")
                            long_closed = True
                            long_amount = 0

                            params["LongClosesPrice"] = current_price
                            params["LongClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                            continue
                        else:
                            long_realising = long_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                           positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long successfuly returns to open after short succesfully close (price:{current_price},amount_realized:{long_realising}\n")
                                check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                trade_report(
                                    f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"At: Long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition [LONG] returned to open after successful [SHORT]. Closing [LONG]...")

                            short_amount = 0
                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger(f"\t\tLong Realising: [{long_realising}]")
                            hedge_profit += long_realising
                            logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["LongClosesAtTVP"] = current_price
                            params["LongClosesAtTVPRealising"] = long_realising
                            params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            continue


                    if current_price < short_price_targets[0] and not stp1:  # first target achieved
                        stp1 = True
                        short_realising = takeouts[0] / 100 * (
                                    open_price - short_price_targets[0]) / open_price * 100 * leverage

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round( amount_to_trade *takeouts[0]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 1, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp1')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 1, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        short_amount = short_amount - takeouts[0]  # remove the takeout from total remaining
                        logger(f"\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["FirstShortTargetPrice"] = current_price
                        params["FirstShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FirstShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[1] and not stp2:  # second target achieved
                        stp2 = True
                        short_realising = takeouts[1] / 100 * (
                                    open_price - short_price_targets[1]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[1]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade *takeouts[1]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands+=1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 2, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp2')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising

                        params["SecondShortTargetPrice"] = current_price
                        params["SecondShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["SecondShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[2] and not stp3:  # third target achieved
                        stp3 = True
                        short_realising = takeouts[2] / 100 * (
                                    open_price - short_price_targets[2]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[2]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[2]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 3, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp3')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")

                        else:
                            error_logger.send_message(f"At: Short hits target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        # extra check:
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        # check margin left
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")

                        hedge_profit += short_realising

                        params["ThirdShortTargetPrice"] = current_price
                        params["ThirdShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ThirdShortTargetRealising"] = short_realising

                        continue

                    if current_price < short_price_targets[3] and not stp4:  # fourth target achieved
                        stp4 = True
                        short_realising = takeouts[3] / 100 * (
                                    open_price - short_price_targets[3]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[3]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 4, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp4')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 4, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")

                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[4]:  # worst case, close all, end trade

                        short_realising = takeouts[4] / 100 * (
                                open_price - short_price_targets[4]) / open_price * 100 * leverage
                        long_realising = long_amount / 100 * (
                                current_price - open_price) / open_price * leverage * 100

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not long_closed:
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount)
                            if response.success:
                                counter_long_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long closed at, At: Short hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                                check_and_log_last_order('Short extremes')
                                trade_report(
                                    f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"At: Short hits target 5, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(
                                f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short closed, At: Short hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short extremes')
                            trade_report(
                                f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(
                                f"At: Short hits target 5, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger(f"\tEXTREME CASE")



                        short_amount = short_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}] (should be zero)")


                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")


                        if long_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tLong was already closed, good case (long realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tLong was not closed, extreme case [remained : {long_amount}]")


                        logger(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")

                        opened_hedge = False


                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthShortTargetPrice"] = current_price
                        params["FifthShortTargetRealising"] = short_realising
                        params["ShortExtremedLongForceClosing"] = long_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()

                        continue

        logger(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")

        gross = profits
        # double fees, because we count two positions
        fees = self.fees * 2 * 2 * cases_counter * leverage
        net = gross - fees
        statistics = {
            'returns to open after long': returns_to_open_from_long / cases_counter * 100,
            'returns to open after short': returns_to_open_from_short / cases_counter * 100,
            'good extreme': good_extreme_cases_counter / cases_counter * 100,
            'extreme': extreme_cases_counter / cases_counter * 100,
        }

        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        avg_profit_per_trade = net / cases_counter
        avg_trade_duration = total_trade_duration / cases_counter if cases_counter > 0 else 0


        logger(f"\n\nRESULTS:")
        logger(f"\tGross: {gross}")
        logger(f"\tNet: {net}")
        logger(f"\tTotal Fees : {fees}")
        logger(f"\tTotal Trades: {cases_counter}")
        logger(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
        logger(f"\tWin Rate: {win_rate}")
        logger(f"\tStatistics: {statistics}")
        logger(f"\tAvg Trade Duration: {avg_trade_duration}")

        logger(f"Backtesting completed in {time.time() - start_time:.2f} seconds")
        logger(f"Bye Bye Now <3")
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics


    def ENH_static_5__after_3rd_target_EEA_is_enabled_REAL(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage=1, tvp=2, print_statements=False, log_statements=True,
                     log_database=True, simex_id=None, unique_key=None, description=None, request_time=1, log_actions=True, money_report_file_path='report.txt'):

        logger_discord1 = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_3"])

        def cache_enh_static_5(self, params, simex_id, unique_key, leverage, hedge_profit):
            # -+-+-+-+-+-+-+-+-+-+-+-+LOGGING TO DB-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-

            if simex_id and (unique_key is None):
                mode = 'try'
                trade_unique_key = f"{simex_id} {uuid.uuid4()}"
            elif unique_key and (simex_id is None):
                mode = 'full_cache'
                trade_unique_key = f"{unique_key} {uuid.uuid4()}"

            if simex_id:  # try insert trade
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
                                                                  parameters=params, simex_unique_key=simex_id,
                                                                  trade_unique_key=trade_id)  # trade id because trade log was scucessful
                else:
                    print("trade failed to log")
                    print("caching parameters")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5',
                                                insert_type='insert_simex_trade_parameters', data={
                            'parameters': params,
                            'simex_unique_key': simex_id,
                            'trade_unique_key': trade_unique_key
                        })
            else:  # shouldnt happen that often...but if it does, we cache the trade and the parameters (and whole simulation will be cached so lets avoid this okey?)
                if unique_key:  # always true
                    print("caching trade-simex cached")
                    mdfc.cache_failed_insertion(type_id='simex_caches/f_enh_static_5', insert_type='insert_simex_trade',
                                                data={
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
        def logger1(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements:
                logger_discord1.send_message(fstring)

        # api = MXC_Client.mexcClient()

        def report_last_hedge_position(python_profit = None):
            response = api.last_n_positions(symbol=coin, n=2)
            if response.success:
                with open('hedge_positions_report.txt', 'a') as file:
                    logger1("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    file.write("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    total_api_profit = 0
                    for position in response.extra:
                        total_api_profit += position['pnl']
                        logger1("------")
                        file.write("------")
                        logger1(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        file.write(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        logger1(f"Coin: {position['coin']}")
                        file.write(f"Coin: {position['coin']}")
                        logger1(f"PNL: {position['pnl']}")
                        file.write(f"PNL: {position['pnl']}")
                        logger1(f"Direction: {position['direction']}")
                        file.write(f"Direction: {position['direction']}")
                        logger1(f"Open_time: {position['opened_at']}")
                        file.write(f"Open_time: {position['opened_at']}")
                    logger1(f"Total API Profit: {total_api_profit}")
                    file.write(f"Total API Profit: {total_api_profit}")
                    if python_profit is not None:
                        logger1(f"Error in comparison to the Python Expected Profit: {(total_api_profit - python_profit)/python_profit*100 if python_profit !=0 else 0}%\n")
                        file.write(f"Error in comparison to the Python Expected Profit: {(total_api_profit - python_profit)/python_profit*100 if python_profit !=0 else 0}%\n")


        def extra_trades_logger():
            long_response = api.ANHUSE_last_orders(positionId=long_position_id, symbol=coin, orders_to_fetch_till_20=counter_long_commands)
            if long_response.success:
                logger1(f"\n==================ORDERS_HISTORY_FOR_PREVIOUS_HEDGE_POSITION==================")
                logger1(f"\tLong Position Orders:")
                for order in long_response.extra:
                    logger1(f"\t\t{order}")
            else: logger1(f"\tFailed to get orders for long position")
            short_response = api.ANHUSE_last_orders(positionId=short_position_id, symbol=coin,
                                                   orders_to_fetch_till_20=counter_short_commands)
            if short_response.success:
                logger1(f"\tShort Position Orders:")
                for order in long_response.extra:
                    logger1(f"\t\t{order}")
            else:
                logger1(f"\tFailed to get orders for short position")
            logger1(f"==========================================================\n")
        def trade_report(fstring):
            with open(money_report_file_path, 'a') as file:
                file.write(fstring)

        def check_and_log_last_order(where=None):
            response2 = api.last_order(symbol=coin)
            if response2.success:
                price_at_which_command_was_executed = response2.extra['price_executed']
                volume_used = response2.extra['vol_executed']
                side = response2.extra['side']
                executed_at = response2.extra['executed_at']
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] CAUSE: {where if where is not None else 'Not Registered'} | ACTION: {side} at price: {price_at_which_command_was_executed} using volume: {volume_used} (a {(volume_used - amount_to_trade) / amount_to_trade * 100}% difference), order executed at: {executed_at}\n")
            else:
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Failed to get response for order (At:Futures_Statistics/Algorithms/ANH/ENH_static_5_REAL/{where if where is not None else 'Not Registered'})\n")

        #TODO: CHECK VOLUME AVAILABILITY

        params = {
            "Coin": coin,  # static anyway
            "Targets": targets,  # static anyway
            "Takeouts": takeouts,  # static anyway
            "Leverage": leverage,  # static anyway
            "TerminationValueDividor": f"/{tvp}",  # static anyway
        }
        coin_for_MEXSEL = coin.replace("_", " ") + " Perpetual"
        print("Converting from ", coin, " to ", coin_for_MEXSEL)
        if simex_id and (unique_key is None):
            key_to_use = simex_id
        elif unique_key and (simex_id is None):
            key_to_use = unique_key

        #logging choice // ignore
        if log_statements and print_statements:
            printf(
                "Logging service is set ON for BOTH Discord and Console. Note that they show same statements. DO you really want to continue with both? [y/n]")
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

        # GENERAL INFORMATION
        price_request_counter = 0
        price_request_counter_for_logger = 0
        # if api is None: exit("API must be provided to review what happened")
        if takeouts is None or targets is None or duration_in_hours is None: raise ValueError(
            "takeouts and targets must be provided")


        logger1(f"EXECUTION BEGIN:\n+-+-+-+\n")
        logger1(f"Attributes:\n\t[COIN] {coin} \n\t[TARGETS] {targets} \n\t[TAKEOUTS] {takeouts} \n\t[LEVERAGE] {leverage} \n\t[PRINT STATEMENTS] {print_statements} \n\t[LOG STATEMENTS] {log_statements} \n\t[LOG TO DB STATEMENTS] {log_database} \n\t[LOG ACTIONS] {log_actions}")
        logger1(f"\n+-+-+-+")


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
        returns_to_previous_counter = 0

        cases_counter = 0
        total_trade_duration = 0

        profits = 0

        run = True
        while run:

            if not (time.time() - start_time < duration_seconds) and not opened_hedge:
                run = False
                logger1(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break


            #get current price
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
                logger1(f"Total profits till now: {profits}")
                counter_short_commands = 0
                counter_long_commands = 0
                open_price = current_price
                cases_counter += 1

                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - NEW TRADE SECTION\n")
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] ENH opens hedge position at {open_price}, trying to use volume {amount_to_trade}\n")
                response = api.open_market(coin=coin, vol=amount_to_trade, side='LONG', leverage=leverage)
                counter_long_commands +=1
                if response.success:
                    counter_long_commands+=1
                    check_and_log_last_order("Open Hedge, Open long")

                else:
                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)

                response = api.open_market(coin=coin, vol=amount_to_trade, side='SHORT', leverage=leverage)
                if response.success:
                    counter_short_commands+=1
                    check_and_log_last_order("Open Hedge, Open short")
                else:
                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Hedge Open Error::Short Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)
                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                #extra check:
                response = api.check_open_positions(coin=coin)
                if response.extra[0] != 2:
                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                    raise ValueError("Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                else:
                    data = response.extra[1]
                    long_position_id = data[0]['positionId'] if data[0]['side'] == 'LONG' else data[1]['positionId']
                    short_position_id = data[1]['positionId'] if data[1]['side'] == 'SHORT' else data[0]['positionId']
                #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                logger1(f"USING POSITION IDS: LONG: {long_position_id}, SHORT: {short_position_id}")

                # short_position_id=None
                # long_position_id=None

                open_time = time.time()
                open_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)
                logger1(f"\tOPENED HEDGE")
                logger1(f"\tTargets Configured with open price [{open_price}]")
                logger1(f"\t[LONG] {long_price_targets}")
                logger1(f"\t[SHORT] {short_price_targets}")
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
                logger1(f"\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")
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
                if short_closed:  # short has closed, we are waiting for long to close
                    if ltp1:
                        if current_price<=open_price:
                            if long_amount != 0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                               positionId=long_position_id)  # true or false
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [PYTHON LOGS] Short was already closed, Long returns to open after having hit target {open_price}, Long closed\n")
                                    # api.get_order_status(long_position_id)
                                    check_and_log_last_order("Long returns to open after short closed")
                                    # Here the whole position is closed, it doesn't matter
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long Returns to opena fter Short closed : Error while closing long position: {response.message}, Program Closes!!!")
                                    raise ValueError(response.message)

                                # extra check:
                                response = api.check_open_positions(coin=coin)
                                if response.extra[0] != 0:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                    raise ValueError(
                                        "Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")

                            long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100

                            # long_realizing/100 = x/amount_to_trade => x = long_realizing*amount_to_trade/100

                            # TODO REVIEWED TILL HERE

                            logger1(f"\tLong Retraced to open having hit target and short closed [{open_price}], long closed")
                            logger1(f"\t\tLong Realising: [{long_realising}]")

                            hedge_profit += long_realising
                            logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_long += 1

                            close_time = time.time()
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            total_trade_duration += (close_time - open_time)

                            params["LongClosesAtReturnsToOpenAfterClosedShort"] = current_price
                            params["LongClosesAtReturnsToOpenAfterClosedShortTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["LongClosesAtReturnsToOpenAfterClosedShortRealizing"] = long_realising
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter

                            # response = api.history_positions()
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue
                    else:
                        if current_price < termination_value_short:  # short starts gaining again..., we close positions

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                            if long_amount!=0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)  # true or false
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [PYTHON LOGS] Short was already closed, Long hits TVP {termination_value_short}, Long closed\n")
                                    #api.get_order_status(long_position_id)
                                    check_and_log_last_order("Long hits TVP")
                                    # Here the whole position is closed, it doesn't matter
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                                    raise ValueError(response.message)

                                #extra check:
                                response = api.check_open_positions(coin=coin)
                                if response.extra[0] != 0:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                    raise ValueError("Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")

                            long_realising = long_amount / 100 * (
                                        current_price - open_price) / open_price * leverage * 100

                            #long_realizing/100 = x/amount_to_trade => x = long_realizing*amount_to_trade/100

                            # TODO REVIEWED TILL HERE
                            short_realising = short_amount / 100 * (
                                        open_price - current_price) / open_price * leverage * 100
                            logger1(f"\tShortTerminationPoint [{termination_value_short}] reached, positions closed")
                            logger1(f"\t\tLong Realising: [{long_realising}]")
                            logger1(f"\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")


                            hedge_profit += long_realising + short_realising
                            logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1

                            close_time = time.time()
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            total_trade_duration += (close_time - open_time)

                            params["LongClosesAtTVP"] = current_price
                            params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["LongClosesAtTVPRealising"] = long_realising
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter

                            # response = api.history_positions()
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                     hedge_profit)
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue

                if long_closed:  # long has closed, we are waiting for short to close
                    if stp1:
                        if current_price>=open_price:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount > 0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long was already closed, Short returns to open {open_price}, Short closed\n")
                                    # api.get_order_status(short_position_id)
                                    check_and_log_last_order("Short returns to open after long closed")
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short Returned to Open after Long closed: Error while closing short position: {response.message}, Program Closes!!!")
                                    raise ValueError(response.message)

                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            opened_hedge = False


                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(f"\tShort returned to Open after long closed [{open_price}], positions closed")

                            logger1(f"\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_long += 1
                            close_time = time.time()
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            total_trade_duration += (close_time - open_time)
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["ShortReturnsToOpenAfterLongClosed"] = current_price
                            params["ShortReturnsToOpenAfterLongClosedRealising"] = short_realising
                            params["ShortReturnsToOpenAfterLongClosedTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue
                    if current_price > termination_value_long:  # long starts gaining again..., we close positions

                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if short_amount>0:
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long was already closed, Short hits TVP {termination_value_long}, Short closed\n")
                                #api.get_order_status(short_position_id)
                                check_and_log_last_order("Short hits TVP")
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)

                        #extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+


                        opened_hedge = False

                        long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                        short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger1(f"\tLongTerminationPoint [{termination_value_long}] reached, positions closed")
                        logger1(f"\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        logger1(f"\t\tShort Realising: [{short_realising}]")
                        hedge_profit += long_realising + short_realising
                        logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_long += 1
                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["ShortClosesAtTVP"] = current_price
                        params["ShortClosesAtTVPRealising"] = short_realising
                        params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()
                        report_last_hedge_position(hedge_profit, open_price)
                        continue

                if current_price > open_price:  # long is winning

                    if stp1 and not short_closed:  # we close short after having hit target
                        if not long_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount > 0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{0}\n")
                                    check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            logger1(f"\tPosition switched to LONG after successful SHORT. Closing SHORT...")

                            short_amount = 0

                            short_closed = True
                            params["ShortClosesPrice"] = current_price
                            params["ShortClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            continue
                        else:
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount > 0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger1(f"\tPosition [SHORT] returned to open after successful [LONG]. Closing [SHORT]...")

                            short_amount = 0
                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(f"\t\tShort Realising: [{short_realising}]")
                            hedge_profit += short_realising
                            logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["ShortClosesAtTVP"] = current_price
                            params["ShortClosesAtTVPRealising"] = short_realising
                            params["ShortClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)

                            continue

                    if current_price > long_price_targets[0] and current_price <= long_price_targets[1]:  # first target achieved
                        if not ltp1:
                            ltp1 = True
                            long_realising = takeouts[0] / 100 * (
                                        long_price_targets[0] - open_price) / open_price * 100 * leverage
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade * takeouts[0]/ 100)
                            if long_amount_to_actually_realize != 0:
                                if long_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits target 1, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long hits ltp1')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long hits target 1, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            long_amount = long_amount - takeouts[0]  # remove the takeout from total remaining
                            logger1(f"\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger1(f"\t\tRemaining Long Amount: [{long_amount}]")

                            hedge_profit += long_realising

                            params["FirstLongTargetPrice"] = current_price
                            params["FristLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["FirstLongTargetRealising"] = long_realising
                            continue
                        if ltp3:

                            opened_hedge = False
                            long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                            #+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount > 0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At:Long returns Target 2, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long returns to ltp2')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long returns to Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            else: logger1(f"\tSupportive logs, long amount is zero, not gonna call api, Long 3->2")
                            #+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount>0:
                                if not short_closed:
                                    if short_position_id:
                                        response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                    else:
                                        response = api.close_whole_position_market(coin=coin, side='SHORT')
                                    if response.success:
                                        counter_short_commands += 1
                                        trade_report(
                                            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At:Long returns Target 2, (price:{current_price},amount_realized:{short_realising}\n")
                                        check_and_log_last_order('Long returns to ltp2')
                                        trade_report(
                                            f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                    else:
                                        error_logger.send_message(
                                            f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long returns to Target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                                        raise ValueError(response.message)
                            else: logger1(
                                        f"\tSupportive logs, short amount is zero, not gonna call api, short 3->2")
                            #+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            #extra_check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after long returns to previous [2], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after long returns to previous [2], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(
                                "\tLONG Returns to 2nd [{current_price}], positions closed")
                            logger1("\t\tLong Realising: [{long_realising}]")
                            logger1(
                                "\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            logger1("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_previous_counter += 1

                            close_time = time.time()
                            # total_trade_duration += (close_time - open_time).total_seconds()
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue

                    if current_price > long_price_targets[1] and current_price <= long_price_targets[2]:  # second target achieved
                        if not ltp2:
                            if not ltp1:
                               ltp1 = True
                               ltp2 = True
                               long_realising = (takeouts[0]+takeouts[1]) / 100 * (
                                       long_price_targets[1] - open_price) / open_price * 100 * leverage
                               long_amount_to_actually_realize = round(amount_to_trade * (takeouts[1]+takeouts[0]) / 100)

                               if long_amount_to_actually_realize != 0:
                                   if long_position_id:
                                       response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                             vol=long_amount_to_actually_realize,
                                                                             positionId=long_position_id)
                                   else:
                                       response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                             vol=long_amount_to_actually_realize)

                                   if response.success:
                                       counter_long_commands += 1
                                       trade_report(
                                           f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits Target 2 [NOTE:LTP1 WASNT REALIZED, REALIZED NOW], (price:{current_price},amount_realized:{long_realising}\n")
                                       check_and_log_last_order('Long hits ltp2')
                                       trade_report(
                                           f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                   else:
                                       error_logger.send_message(
                                           f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long hits Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                                       raise ValueError(response.message)
                               # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                               long_amount = long_amount - takeouts[1] - takeouts[0] # remove the takeout from total remaining
                               logger1(f"\tSecond [2] LONG Target Achieved [NOTE: LTP1 WASNT REALIZED, REALIZED NOW], Realising Profit: [{long_realising}]")
                               logger1(f"\t\tRemaining Long Amount: [{long_amount}]")
                               hedge_profit += long_realising

                               params["SecondLongTargetPrice"] = current_price
                               params["SecondLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                               params["SecondLongTargetRealising"] = long_realising

                               continue

                            ltp2 = True
                            long_realising = takeouts[1] / 100 * (
                                        long_price_targets[1] - open_price) / open_price * 100 * leverage


                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade * takeouts[1]/ 100)
                            if long_amount_to_actually_realize !=0:
                                if long_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits Target 2, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long hits ltp2')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long hits Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            long_amount = long_amount - takeouts[1]  # remove the takeout from total remaining
                            logger1(f"\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger1(f"\t\tRemaining Long Amount: [{long_amount}]")
                            hedge_profit += long_realising

                            params["SecondLongTargetPrice"] = current_price
                            params["SecondLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["SecondLongTargetRealising"] = long_realising

                            continue

                        if ltp4:

                            opened_hedge = False
                            long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                               positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At:Long returns Target 3, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long returns to ltp3')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long returns to Target 3, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            else: logger1(f"\tSupportive logs, long amount is zero, not gonna call api, Long 4->3")
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if not short_closed and short_amount>0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At:Long returns Target 3, (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Long returns to ltp3')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Long returns to Target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra_check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after long returns to previous [3], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after long returns to previous [3], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(
                                "\tLONG Returns to 3rd [{current_price}], positions closed")
                            logger1("\t\tLong Realising: [{long_realising}]")
                            logger1(
                                "\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            logger1("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_previous_counter += 1

                            close_time = time.time()
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            # total_trade_duration += (close_time - open_time).total_seconds()

                            continue

                    if current_price > long_price_targets[2] and current_price <= long_price_targets[3]:  # third target achieved
                        if not ltp3:

                            if not ltp2:
                                ltp2 = True
                                ltp3 = True
                                long_realising = (takeouts[2] + takeouts[1]) / 100 * (
                                        long_price_targets[3] - open_price) / open_price * 100 * leverage

                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                                long_amount_to_actually_realize = round(amount_to_trade * (takeouts[1]+takeouts[2]) / 100)
                                if long_amount_to_actually_realize != 0:
                                    if long_position_id:
                                        response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                              vol=long_amount_to_actually_realize,
                                                                              positionId=long_position_id)
                                    else:
                                        response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                              vol=long_amount_to_actually_realize)
                                    if response.success:
                                        counter_long_commands += 1
                                        trade_report(
                                            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 3 [NOTE: LTP2 WASNT REALIZED, REALIZED NOW], (price:{current_price}, amount_realized:{long_realising}\n")
                                        check_and_log_last_order('Long hits ltp3')
                                        trade_report(
                                            f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                    else:
                                        error_logger.send_message(
                                            f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error while closing long position: {response.message}, Programm Closes!!!")
                                        raise ValueError(response.message)
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                                long_amount = long_amount - takeouts[2] - takeouts[1] # remove the takeout from total remaining
                                logger1(f"\tThird [3] LONG Target Achieved [NOTE: LTP2 WASNT REALIZED, REALIZED NOW], Realising Profit: [{long_realising}]")
                                logger1(f"\t\tRemaining Long Amount: [{long_amount}]")

                                hedge_profit += long_realising

                                params["ThirdLongTargetPrice"] = current_price
                                params["ThirdLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                params["ThirdLongTargetRealising"] = long_realising

                                continue

                            ltp3 = True
                            long_realising = takeouts[2] / 100 * (
                                        long_price_targets[2] - open_price) / open_price * 100 * leverage

                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade*takeouts[2] / 100)
                            if long_amount_to_actually_realize !=0:
                                if long_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 3, (price:{current_price}, amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long hits ltp3')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            long_amount = long_amount - takeouts[2]  # remove the takeout from total remaining
                            logger1(f"\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger1(f"\t\tRemaining Long Amount: [{long_amount}]")

                            hedge_profit += long_realising

                            params["ThirdLongTargetPrice"] = current_price
                            params["ThirdLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["ThirdLongTargetRealising"] = long_realising

                            continue



                    if current_price > long_price_targets[3] and current_price <= long_price_targets[4] and not ltp4:  # fourth target achieved
                        ltp4 = True
                        long_realising = takeouts[3] / 100 * (
                                    long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if long_amount_to_actually_realize !=0:
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 4, (price:{current_price},amount_realizing:{long_realising}\n")
                                check_and_log_last_order('Long hits ltp4')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long hits target 4, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger1(f"\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger1(f"\t\tRemaining Long Amount: [{long_amount}]")

                        hedge_profit += long_realising

                        params["FourthLongTargetPrice"] = current_price
                        params["FourthLongTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        params["FourthLongTargetRealising"] = long_realising

                        continue

                    if current_price > long_price_targets[4]:  # worst case, close all, end trade
                        long_realising = takeouts[4] / 100 * (
                                long_price_targets[4] - open_price) / open_price * 100 * leverage
                        short_realising = short_amount / 100 * (
                                open_price - current_price) / open_price * leverage * 100
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not short_closed and short_amount>0:
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Long extremes')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long hits target 5, Error while closing short position: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if long_amount>0:
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                                check_and_log_last_order('Long extremes')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long hits target 5, Error while closing long position: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger1(f"\tEXTREME CASE")

                        long_amount = long_amount - takeouts[4]  # remove the takeout from total remaining
                        logger1(f"\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger1(f"\t\tRemaining Long Amount: [{long_amount}] (should be zero)")




                        if short_closed:
                            good_extreme_cases_counter += 1
                            logger1(f"\t\tShort was already closed, good case (short realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger1(f"\t\tShort was not closed, extreme case")


                        # print(f"Extra debug statements: short amount : {short_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                        logger1(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger1(f"CLOSING HEDGE")
                        opened_hedge = False


                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthLongTargetPrice"] = current_price
                        params["FifthLongTargetRealising"] = long_realising
                        params["LongExtremedShortForceClosing"] = short_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()
                        report_last_hedge_position(hedge_profit, open_price)

                        continue

                # =======================================================================================================================#

                if current_price < open_price:  # short is winning

                    if ltp1 and not long_closed:  # we close long after having hit target
                        if not short_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long hits target 1, (price:{current_price},amount_realizing:{0}\n")
                                    check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")

                            logger1(f"\tPosition switched to SHORT after successful LONG. Closing LONG...")
                            long_closed = True
                            long_amount = 0

                            params["LongClosesPrice"] = current_price
                            params["LongClosesTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                            continue
                        else:
                            long_realising = long_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount>0:
                                    if long_position_id:
                                        response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                                   positionId=long_position_id)
                                    else:
                                        response = api.close_whole_position_market(coin=coin, side='LONG')  # true or false
                                    if response.success:
                                        counter_short_commands += 1
                                        trade_report(
                                            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long successfuly returns to open after short succesfully close (price:{current_price},amount_realized:{long_realising}\n")
                                        check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                        trade_report(
                                            f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                    else:
                                        error_logger.send_message(
                                            f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                        raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger1(f"\tPosition [LONG] returned to open after successful [SHORT]. Closing [LONG]...")

                            short_amount = 0
                            opened_hedge = False

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(f"\t\tLong Realising: [{long_realising}]")
                            hedge_profit += long_realising
                            logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["LongClosesAtTVP"] = current_price
                            params["LongClosesAtTVPRealising"] = long_realising
                            params["LongClosesAtTVPTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["End"] = close_time_parameter
                            params["Start"] = open_time_parameter
                            if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                hedge_profit)
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue

                    if current_price < short_price_targets[0] and current_price >= short_price_targets[1]:  # first target achieved
                        if not stp1:
                            stp1 = True
                            short_realising = takeouts[0] / 100 * (
                                        open_price - short_price_targets[0]) / open_price * 100 * leverage

                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            short_amount_to_actually_realize = round( amount_to_trade *takeouts[0]/ 100)
                            if short_amount_to_actually_realize != 0:
                                if short_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 1, (price:{current_price},amount_realizing:{short_realising}\n")
                                    check_and_log_last_order('Short hits stp1')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 1, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            short_amount = short_amount - takeouts[0]  # remove the takeout from total remaining
                            logger1(f"\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                            logger1(f"\t\tRemaining Short Amount: [{short_amount}]")
                            hedge_profit += short_realising

                            params["FirstShortTargetPrice"] = current_price
                            params["FirstShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["FirstShortTargetRealising"] = short_realising

                            continue

                        if stp3:

                            opened_hedge = False
                            long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount > 0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At:Short returns Target 2, (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Short returns to stp2')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Short returns to Target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            else:
                                logger1(f"\tSupportive logs, short amount is zero, not gonna call api, Long 3->2")
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if not long_closed and long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                               positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At:Short returns Target 2, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Short returns to stp2')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Short returns to Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra_check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after short returns to previous [2], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after short returns to previous [2], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(
                                "\tSHORT Returns to 2nd [{current_price}], positions closed")
                            logger1("\t\tLong Realising: [{long_realising}]")
                            logger1(
                                "\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            logger1("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_previous_counter += 1

                            close_time = time.time()
                            # total_trade_duration += (close_time - open_time).total_seconds()
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue

                    if current_price < short_price_targets[1] and current_price >= short_price_targets[2]:  # second target achieved
                        if not stp2:

                            if not stp1:
                                stp1=True
                                stp2 = True
                                short_realising = (takeouts[0]+takeouts[1]) / 100 * (
                                        open_price - short_price_targets[1]) / open_price * 100 * leverage
                                short_amount = short_amount - takeouts[1]-takeouts[0]  # remove the takeout from total remaining

                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                                short_amount_to_actually_realize = round(amount_to_trade * (takeouts[0]+takeouts[1]) / 100)
                                if short_amount_to_actually_realize != 0:
                                    if short_position_id:
                                        response = api.close_market_by_volume(coin=coin, side='SHORT',
                                                                              vol=short_amount_to_actually_realize,
                                                                              positionId=short_position_id)
                                    else:
                                        response = api.close_market_by_volume(coin=coin, side='SHORT',
                                                                              vol=short_amount_to_actually_realize)
                                    if response.success:
                                        counter_short_commands += 1
                                        trade_report(
                                            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 2 [NOTE: STP1 WASNT REALIZED, REALIZED NOW], (price:{current_price},amount_realizing:{short_realising}\n")
                                        check_and_log_last_order('Short hits stp2')
                                        trade_report(
                                            f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                    else:
                                        error_logger.send_message(
                                            f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                                        raise ValueError(response.message)
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                                logger1(f"\tSecond [2] SHORT Target Achieved [NOTE: STP1 WASNT REALIZED, REALIZED NOW], Realising Profit: [{short_realising}]")
                                logger1(f"\t\tRemaining Short Amount: [{short_amount}]")
                                hedge_profit += short_realising

                                params["SecondShortTargetPrice"] = current_price
                                params["SecondShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                params["SecondShortTargetRealising"] = short_realising

                                continue


                            stp2 = True
                            short_realising = takeouts[1] / 100 * (
                                        open_price - short_price_targets[1]) / open_price * 100 * leverage
                            short_amount = short_amount - takeouts[1]  # remove the takeout from total remaining

                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            short_amount_to_actually_realize = round(amount_to_trade *takeouts[1]/ 100)
                            if short_amount_to_actually_realize != 0:
                                if short_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                                if response.success:
                                    counter_short_commands+=1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 2, (price:{current_price},amount_realizing:{short_realising}\n")
                                    check_and_log_last_order('Short hits stp2')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            logger1(f"\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                            logger1(f"\t\tRemaining Short Amount: [{short_amount}]")
                            hedge_profit += short_realising

                            params["SecondShortTargetPrice"] = current_price
                            params["SecondShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["SecondShortTargetRealising"] = short_realising

                            continue

                        if stp4:

                            opened_hedge = False
                            long_realising = long_amount / 100 * (
                                    current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                    open_price - current_price) / open_price * leverage * 100
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount > 0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At:Short returns Target 3, (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Short returns to stp3')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Short returns to Target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if not long_closed and long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                               positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At:Short returns Target 3, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Short returns to stp3')
                                    trade_report(
                                        f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(
                                        f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At:Short returns to Target 3, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra_check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after short returns to previous [3], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both positions after short returns to previous [3], positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")
                            logger1(
                                "\tSHORT Returns to 3rd [{current_price}], positions closed")
                            logger1("\t\tLong Realising: [{long_realising}]")
                            logger1(
                                "\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            logger1("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_previous_counter += 1

                            close_time = time.time()
                            # total_trade_duration += (close_time - open_time).total_seconds()
                            extra_trades_logger()
                            report_last_hedge_position(hedge_profit, open_price)
                            continue

                    if current_price < short_price_targets[2] and current_price >= short_price_targets[3]:  # third target achieved
                        if not stp3:

                            if not stp2:
                                stp2 = True
                                stp3 = True
                                short_realising = (takeouts[1]+takeouts[2]) / 100 * (
                                        open_price - short_price_targets[2]) / open_price * 100 * leverage
                                short_amount = short_amount - takeouts[2] - takeouts[1]  # remove the takeout from total remaining

                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                                short_amount_to_actually_realize = round(amount_to_trade * (takeouts[1]+takeouts[2]) / 100)
                                if short_amount_to_actually_realize != 0:
                                    if short_position_id:
                                        response = api.close_market_by_volume(coin=coin, side='SHORT',
                                                                              vol=short_amount_to_actually_realize,
                                                                              positionId=short_position_id)
                                    else:
                                        response = api.close_market_by_volume(coin=coin, side='SHORT',
                                                                              vol=short_amount_to_actually_realize)
                                    if response.success:
                                        counter_short_commands += 1
                                        trade_report(
                                            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 3 [NOTE: STP2 WASNT REALIZED, REALIZED NOW], (price:{current_price},amount_realizing:{short_realising}\n")
                                        check_and_log_last_order('Short hits stp3')
                                        trade_report(
                                            f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")

                                    else:
                                        error_logger.send_message(
                                            f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                                        raise ValueError(response.message)
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                                # extra check:
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                                # check margin left
                                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                                logger1(f"\tThird [3] SHORT Target Achieved [NOTE: STP2 WASNT REALIZED, REALIZED NOW], Realising Profit: [{short_realising}]")
                                logger1(f"\t\tRemaining Short Amount: [{short_amount}]")

                                hedge_profit += short_realising

                                params["ThirdShortTargetPrice"] = current_price
                                params["ThirdShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                params["ThirdShortTargetRealising"] = short_realising

                                continue


                            stp3 = True
                            short_realising = takeouts[2] / 100 * (
                                        open_price - short_price_targets[2]) / open_price * 100 * leverage
                            short_amount = short_amount - takeouts[2]  # remove the takeout from total remaining

                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            short_amount_to_actually_realize = round(amount_to_trade * takeouts[2]/ 100)
                            if short_amount_to_actually_realize != 0:
                                if short_position_id:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                                else:
                                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                                if response.success:
                                    counter_short_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 3, (price:{current_price},amount_realizing:{short_realising}\n")
                                    check_and_log_last_order('Short hits stp3')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")

                                else:
                                    error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            # extra check:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # check margin left
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            logger1(f"\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                            logger1(f"\t\tRemaining Short Amount: [{short_amount}]")

                            hedge_profit += short_realising

                            params["ThirdShortTargetPrice"] = current_price
                            params["ThirdShortTargetTime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            params["ThirdShortTargetRealising"] = short_realising

                            continue



                    if current_price < short_price_targets[3] and current_price >= short_price_targets[4] and not stp4:  # fourth target achieved
                        stp4 = True
                        short_realising = takeouts[3] / 100 * (
                                    open_price - short_price_targets[3]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[3]  # remove the takeout from total remaining

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if short_amount_to_actually_realize != 0:
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 4, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Short hits stp4')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 4, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger1(f"\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger1(f"\t\tRemaining Short Amount: [{short_amount}]")

                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[4]:  # worst case, close all, end trade

                        short_realising = takeouts[4] / 100 * (
                                open_price - short_price_targets[4]) / open_price * 100 * leverage
                        long_realising = long_amount / 100 * (
                                current_price - open_price) / open_price * leverage * 100

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not long_closed and long_amount>0:
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if response.success:
                                counter_long_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long closed at, At: Short hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                                check_and_log_last_order('Short extremes')
                                trade_report(
                                    f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 5, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if short_amount > 0:

                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')
                            if response.success:
                                counter_short_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short closed, At: Short hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Short extremes')
                                trade_report(
                                    f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): At: Short hits target 5, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"ENH_static_5__after_3rd_target_EEA_is_enabled_REAL (ignore): Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                        logger1(f"\tEXTREME CASE")



                        short_amount = short_amount - takeouts[4]  # remove the takeout from total remaining
                        logger1(f"\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger1(f"\t\tRemaining Short Amount: [{short_amount}] (should be zero)")


                        # print(f"Extra debug statements: long amount : {long_amount}, current price : {current_price}, open price : {open_price}, leverage : {leverage}")


                        if long_closed:
                            good_extreme_cases_counter += 1
                            logger1(f"\t\tLong was already closed, good case (long realizing in logs below should be zero)")


                        else:
                            extreme_cases_counter += 1
                            logger1(f"\t\tLong was not closed, extreme case [remained : {long_amount}]")


                        logger1(f"\t\tShort Realising: [{short_realising}]")


                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger1(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger1(f"CLOSING HEDGE")

                        opened_hedge = False


                        close_time = time.time()
                        close_time_parameter = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        total_trade_duration += (close_time - open_time)

                        params["End"] = close_time_parameter
                        params["Start"] = open_time_parameter
                        params["FifthShortTargetPrice"] = current_price
                        params["FifthShortTargetRealising"] = short_realising
                        params["ShortExtremedLongForceClosing"] = long_realising
                        if log_database: cache_enh_static_5(params, simex_id, unique_key, leverage,
                                                                 hedge_profit)
                        extra_trades_logger()
                        report_last_hedge_position(hedge_profit, open_price)

                        continue

        logger1(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")

        gross = profits
        # double fees, because we count two positions
        fees = self.fees * 2 * 2 * cases_counter * leverage
        net = gross - fees
        statistics = {
            'returns to open after long': returns_to_open_from_long / cases_counter * 100,
            'returns to open after short': returns_to_open_from_short / cases_counter * 100,
            'good extreme': good_extreme_cases_counter / cases_counter * 100,
            'extreme': extreme_cases_counter / cases_counter * 100,
        }

        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        avg_profit_per_trade = net / cases_counter
        avg_trade_duration = total_trade_duration / cases_counter if cases_counter > 0 else 0


        logger1(f"\n\nRESULTS:")
        logger1(f"\tGross: {gross}")
        logger1(f"\tNet: {net}")
        logger1(f"\tTotal Fees : {fees}")
        logger1(f"\tTotal Trades: {cases_counter}")
        logger1(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
        logger1(f"\tWin Rate: {win_rate}")
        logger1(f"\tStatistics: {statistics}")
        logger1(f"\tAvg Trade Duration: {avg_trade_duration}")
        logger1(f"Backtesting completed in {time.time() - start_time:.2f} seconds")
        logger1(f"Bye Bye Now <3")
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics



    def EXPERIMENTAL_ELORA_GYRNA_PISW_I_ESTWW_TILEFONA(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage=1, tvp=2, print_statements=True, log_statements=False, use_ccxt_timecandles=False, request_time=1, log_actions=True, money_report_file_path='report.txt', supportive_api=None):

        def logger(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements: logger_discord.send_message(fstring)

        def trade_report(fstring):
            with open(money_report_file_path, 'a') as file:
                file.write(fstring)
        def check_and_log_last_order(where=None):
            response2 = api.last_order(symbol=coin)
            if response2.success:
                price_at_which_command_was_executed = response2.extra['price_executed']
                volume_used = response2.extra['vol_executed']
                side = response2.extra['side']
                executed_at = response2.extra['executed_at']
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] CAUSE: {where if where is not None else 'Not Registered'} | ACTION: {side} at price: {price_at_which_command_was_executed} using volume: {volume_used} (a {(volume_used - amount_to_trade) / amount_to_trade * 100}% difference), order executed at: {executed_at}\n")
            else:
                trade_report(
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [API LOGS] Failed to get response for order (At:Futures_Statistics/Algorithms/ANH/ENH_static_5_REAL/{where if where is not None else 'Not Registered'})\n")
        def report_last_hedge_position(python_profit=None, open_price=None):
            response = api.last_n_positions(symbol=coin, n=2)
            if response.success:
                with open('hedge_positions_report.txt', 'a') as file:
                    logger("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    file.write("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    total_api_profit = 0
                    for position in response.extra:
                        total_api_profit += position['pnl']
                        logger("------")
                        file.write("------")
                        logger(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        file.write(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        logger(f"Coin: {position['coin']}")
                        file.write(f"Coin: {position['coin']}")
                        logger(f"PNL: {position['pnl']}")
                        file.write(f"PNL: {position['pnl']}")
                        logger(f"Direction: {position['direction']}")
                        file.write(f"Direction: {position['direction']}")
                        logger(f"Open_time: {position['opened_at']}")
                        file.write(f"Open_time: {position['opened_at']}")
                    logger(f"Total API Profit: {total_api_profit}")
                    file.write(f"Total API Profit: {total_api_profit}")
                    if python_profit is not None:
                        if open_price is not None:
                            expected_profit = python_profit * open_price*amount_to_trade*leverage
                            logger(f"Expected Profit: {expected_profit}, API Profit: {total_api_profit}, Comparison: {(total_api_profit - expected_profit)/expected_profit*100 if expected_profit !=0 else 0}%")
                    return total_api_profit
            else:
                logger("Failed to get last hedge position")
                return 0

        if log_statements and print_statements:
            printf(
                "Logging service is set ON for BOTH Discord and Console. Note that they show same statements. DO you really want to continue with both? [y/n]")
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

        # GENERAL INFORMATION
        prices_logged = list()
        general_start_time = time.time()
        price_request_counter = 0
        price_request_counter_for_logger = 0
        # if api is None: exit("API must be provided to review what happened")
        if takeouts is None or targets is None or duration_in_hours is None: raise ValueError(
            "takeouts and targets must be provided")

        logger(f"EXECUTION BEGIN:\n+-+-+-+\n")
        logger(f"Attributes:\n\t[COIN] {coin} \n\t[TARGETS] {targets} \n\t[TAKEOUTS] {takeouts} \n\t[LEVERAGE] {leverage} \n\t[PRINT STATEMENTS] {print_statements} \n\t[LOG STATEMENTS] {log_statements}\n\t[LOG ACTIONS] {log_actions}")
        logger(f"\n+-+-+-+")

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
        EEA_3_2 = 0
        cases_counter = 0
        total_trade_duration = 0

        profits = 0
        api_profits = 0
        EXTRA_PROFITS_LIST = list()
        EXTRA_PROFITS_API_LIST = list()
        if supportive_api is not None:
            price_modulo = 1
            request_time=request_time/2

        run = True
        while run:

            if not (time.time() - start_time < duration_seconds) and not opened_hedge:
                run = False
                logger(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break


            #get current price

            try:
                if use_ccxt_timecandles == False:
                    if supportive_api is not None:
                        if price_modulo%2==0:
                            current_price = float(api.get_future_price(coin))
                            price_modulo+=1
                        else:
                            current_price = float(supportive_api.get_future_price(coin))
                    else:
                        current_price = float(api.get_future_price(coin))
                else:
                    time.sleep(5)
                    current_price = self.get_last_minute_close_price(coin)

                time.sleep(request_time)
            except Exception as e:
                print(f"Error while getting price: {e}")
                if price_request_counter>5:
                    time.sleep(30)
                    price_request_counter = 0
                else:
                    price_request_counter += 1
                    time.sleep(1)
                continue

            prices_logged.append([current_price, time.time()])


            if opened_hedge == False:
                logger(f"Total profits till now: {profits}")
                logger(f"Total profits from API till now: {api_profits}")
                counter_short_commands = 0
                counter_long_commands = 0
                open_price = current_price
                cases_counter += 1

                # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - NEW TRADE SECTION\n")
                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] ENH opens hedge position at {open_price}, trying to use volume {amount_to_trade}\n")
                response = api.open_market(coin=coin, vol=amount_to_trade, side='LONG', leverage=leverage)
                counter_long_commands +=1
                if response.success:
                    counter_long_commands+=1
                    check_and_log_last_order("Open Hedge, Open long")

                else:
                    error_logger.send_message(f"Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)

                response = api.open_market(coin=coin, vol=amount_to_trade, side='SHORT', leverage=leverage)
                if response.success:
                    counter_short_commands+=1
                    check_and_log_last_order("Open Hedge, Open short")
                else:
                    error_logger.send_message(f"Hedge Open Error::Short Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)
                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                #extra check:
                response = api.check_open_positions(coin=coin)
                if response.extra[0] != 2:
                    error_logger.send_message(f"Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                    raise ValueError("Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                else:
                    data = response.extra[1]
                    long_position_id = data[0]['positionId'] if data[0]['side'] == 'LONG' else data[1]['positionId']
                    short_position_id = data[1]['positionId'] if data[1]['side'] == 'SHORT' else data[0]['positionId']
                #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                logger(f"USING POSITION IDS: LONG: {long_position_id}, SHORT: {short_position_id}")

                open_time = time.time()
                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)
                logger(f"\tOPENED HEDGE")
                logger(f"\tTargets Configured with open price [{open_price}]")
                logger(f"\t[LONG] {long_price_targets}")
                logger(f"\t[SHORT] {short_price_targets}")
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
                logger(f"\tTermination Values: LONG : [{termination_value_long}] and SHORT : [{termination_value_short}]")
                """General form of parameters"""

            else:
                if short_closed:  # short has closed, we are waiting for long to close
                    if current_price < termination_value_short:  # short starts gaining again..., we close positions
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-
                        if long_position_id:
                            response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)  # true or false
                        else:
                            response = api.close_whole_position_market(coin=coin, side='LONG')

                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -  [PYTHON LOGS] Short was already closed, Long hits TVP {termination_value_short}, Long closed\n")
                            check_and_log_last_order("Long hits TVP")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        #extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError("Error in closing long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        opened_hedge = False
                        long_realising = long_amount / 100 * (current_price - open_price) / open_price * leverage * 100
                        short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                        logger(f"\tShortTerminationPoint [{termination_value_short}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}]")
                        logger(f"\t\tShort Realising: [{short_realising}] (should be zero, if not there is an error)")

                        hedge_profit += long_realising + short_realising
                        api_profit = report_last_hedge_position(hedge_profit, open_price)
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_short += 1
                        close_time = time.time()
                        total_trade_duration += close_time - open_time
                        continue

                if long_closed:  # long has closed, we are waiting for short to close
                    if current_price > termination_value_long:  # long starts gaining again..., we close positions
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if short_position_id:
                            response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                        else:
                            response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long was already closed, Short hits TVP {termination_value_long}, Short closed\n")
                            check_and_log_last_order("Short hits TVP")
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short Reached Termination Point : Error while closing both positions: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        #extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        opened_hedge = False
                        long_realising = long_amount / 100 * (current_price - open_price) / open_price * leverage * 100
                        short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                        logger(f"\tLongTerminationPoint [{termination_value_long}] reached, positions closed")
                        logger(f"\t\tLong Realising: [{long_realising}] (should be zero, if not there is an error)")
                        logger(f"\t\tShort Realising: [{short_realising}]")
                        hedge_profit += long_realising + short_realising
                        api_profit = report_last_hedge_position(hedge_profit, open_price)
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        profits += hedge_profit
                        returns_to_open_from_long += 1
                        close_time = time.time()
                        total_trade_duration += (close_time - open_time)
                        continue

                if current_price > open_price:  # long is winning

                    if stp1 and not short_closed:  # we close short after having hit target
                        if not long_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{0}\n")
                                check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(
                                    f"Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition switched to LONG after successful SHORT. Closing SHORT...")
                            short_amount = 0
                            short_closed = True
                            continue
                        else:
                            short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At: Short hits target 1 (price:{current_price},amount_realized:{short_realising}\n")
                                check_and_log_last_order('Closing Short after returning to open after having hit stp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(
                                    f"At: Short returns to Open, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in closing short after returning to open, after having successful long, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition [SHORT] returned to open after successful [LONG]. Closing [SHORT]...")
                            short_amount = 0
                            opened_hedge = False

                            logger(f"\t\tShort Realising: [{short_realising}]")
                            hedge_profit += short_realising
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue

                    if current_price > long_price_targets[0] and current_price <= long_price_targets[1]:  # first target achieved
                        if not ltp1:
                            ltp1 = True
                            long_realising = takeouts[0] / 100 * (long_price_targets[0] - open_price) / open_price * 100 * leverage
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade * takeouts[0]/ 100)
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits target 1, (price:{current_price},amount_realized:{long_realising}\n")
                                check_and_log_last_order('Long hits ltp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f" At:Long hits target 1, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount = long_amount - takeouts[0]  # remove the takeout from total remaining
                            logger(f"\tFirst [1] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                            hedge_profit += long_realising
                            continue

                    if current_price > long_price_targets[1] and current_price <= long_price_targets[2]:  # second target achieved
                        if not ltp2:
                            ltp2 = True
                            long_realising = takeouts[1] / 100 * (long_price_targets[1] - open_price) / open_price * 100 * leverage
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade * takeouts[1]/ 100)
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)

                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At:Long hits Target 2, (price:{current_price},amount_realized:{long_realising}\n")
                                check_and_log_last_order('Long hits ltp2')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At:Long hits Target 2, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount = long_amount - takeouts[1]  # remove the takeout from total remaining
                            logger(f"\tSecond [2] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                            hedge_profit += long_realising
                            continue
                        if ltp3:
                            long_realising = long_amount / 100 * (
                                        current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                        open_price - current_price) / open_price * leverage * 100
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount >0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At:Long retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Long retraces, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            if short_amount>0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At:Long retraces, (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Long retraces, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in long retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in long retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            opened_hedge = False

                            if print_statements: printf("\tReturns to 2nd [{current_price}], positions closed")
                            if print_statements: printf("\t\tLong Realising: [{long_realising}]")
                            if print_statements: printf("\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EEA_3_2 +=1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue

                    if current_price > long_price_targets[2] and current_price <= long_price_targets[3]:  # third target achieved
                        if not ltp3:
                            ltp3 = True
                            long_realising = takeouts[2] / 100 * (long_price_targets[2] - open_price) / open_price * 100 * leverage
                            long_amount = long_amount - takeouts[2]
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            long_amount_to_actually_realize = round(amount_to_trade*takeouts[2] / 100)
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 3, (price:{current_price}, amount_realized:{long_realising}\n")
                                check_and_log_last_order('Long hits ltp3')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            logger(f"\tThird [3] LONG Target Achieved, Realising Profit: [{long_realising}]")
                            logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                            hedge_profit += long_realising
                            continue
                        if ltp4:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At:Long retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Long retraces, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            if short_amount>0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At:Long retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Long retraces, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in long retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in long retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            opened_hedge = False
                            long_realising = long_amount / 100 * (current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                            if print_statements: printf("\tReturns to 3rd [{current_price}], positions closed")
                            if print_statements: printf("\t\tLong Realising: [{long_realising}]")
                            if print_statements: printf("\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EEA_3_2 += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue

                    if current_price > long_price_targets[3] and not ltp4:  # fourth target achieved
                        ltp4 = True
                        long_realising = takeouts[3] / 100 * (long_price_targets[3] - open_price) / open_price * 100 * leverage

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount_to_actually_realize)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position partially closed, At: Long hits target 4, (price:{current_price},amount_realizing:{long_realising}\n")
                            check_and_log_last_order('Long hits ltp4')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 4, Error while closing long position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)

                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        long_amount = long_amount - takeouts[3]  # remove the takeout from total remaining
                        logger(f"\tFourth [4] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}]")
                        hedge_profit += long_realising
                        continue

                    if current_price > long_price_targets[4]:  # worst case, close all, end trade
                        long_realising = takeouts[4] / 100 * (long_price_targets[4] - open_price) / open_price * 100 * leverage
                        short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not short_closed:
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount)
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Long extremes')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Long hits target 5, Error while closing short position: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if long_position_id:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount, positionId=long_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount)
                        if response.success:
                            counter_long_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position completely closed, At: Long hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                            check_and_log_last_order('Long extremes')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Long hits target 5, Error while closing long position: {response.message}, Program Closes!!!")
                            raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (LONG EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tEXTREME CASE")
                        long_amount = long_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] LONG Target Achieved, Realising Profit: [{long_realising}]")
                        logger(f"\t\tRemaining Long Amount: [{long_amount}] (should be zero)")
                        if short_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tShort was already closed, good case (short realizing in logs below should be zero)")
                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tShort was not closed, extreme case")

                        logger(f"\t\tShort Realising: [{short_realising}]")
                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")
                        opened_hedge = False
                        api_profit = report_last_hedge_position(hedge_profit, open_price)
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)


                        close_time = time.time()
                        total_trade_duration += (close_time - open_time)
                        continue

                # =======================================================================================================================#

                if current_price < open_price:  # short is winning

                    if ltp1 and not long_closed:  # we close long after having hit target
                        if not short_closed:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if response.success:
                                counter_long_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long hits target 1, (price:{current_price},amount_realizing:{0}\n")
                                check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                error_logger.send_message(f"Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in closing long after returning to open, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition switched to SHORT after successful LONG. Closing LONG...")
                            long_closed = True
                            long_amount = 0
                            continue
                        else:
                            long_realising = long_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG',positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')  # true or false
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At: Long successfuly returns to open after short succesfully close (price:{current_price},amount_realized:{long_realising}\n")
                                check_and_log_last_order('Closing Long after returning to open after having hit ltp1')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Long returns to Open, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in closing long after returning to open, after having successful short, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            logger(f"\tPosition [LONG] returned to open after successful [SHORT]. Closing [LONG]...")
                            short_amount = 0
                            opened_hedge = False
                            logger(f"\t\tLong Realising: [{long_realising}]")
                            hedge_profit += long_realising
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            returns_to_open_from_short += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue

                    if current_price < short_price_targets[0] and not stp1:  # first target achieved
                        stp1 = True
                        short_realising = takeouts[0] / 100 * (open_price - short_price_targets[0]) / open_price * 100 * leverage
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round( amount_to_trade *takeouts[0]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 1, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp1')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 1, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount = short_amount - takeouts[0]  # remove the takeout from total remaining
                        logger(f"\tFirst [1] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[1] and current_price >= short_price_targets[2]:  # second target achieved
                        if not stp2:
                            stp2 = True
                            short_realising = takeouts[1] / 100 * (open_price - short_price_targets[1]) / open_price * 100 * leverage
                            short_amount = short_amount - takeouts[1]  # remove the takeout from total remaining
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            short_amount_to_actually_realize = round(amount_to_trade *takeouts[1]/ 100)
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                            if response.success:
                                counter_short_commands+=1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 2, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Short hits stp2')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Short hits target 2, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            logger(f"\tSecond [2] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                            logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                            hedge_profit += short_realising
                            continue

                        if stp3:
                            long_realising = long_amount / 100 * (
                                        current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (
                                        open_price - current_price) / open_price * leverage * 100
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount>0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT',positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At:Short retraces, (price:{current_price},amount_realized:{short_realising}\n")
                                    check_and_log_last_order('Short retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Short retraces, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            if long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')

                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At:Short retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Short retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Short retraces, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in short retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in short retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            opened_hedge = False

                            if print_statements: printf("\tReturns to 2nd [{current_price}], positions closed")
                            if print_statements: printf("\t\tLong Realising: [{long_realising}]")
                            if print_statements: printf("\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EEA_3_2 += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue

                    if current_price < short_price_targets[2] and current_price >= short_price_targets[3]:  # third target achieved
                        if not stp3:
                            stp3 = True
                            short_realising = takeouts[2] / 100 * (open_price - short_price_targets[2]) / open_price * 100 * leverage
                            short_amount = short_amount - takeouts[2]  # remove the takeout from total remaining
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            short_amount_to_actually_realize = round(amount_to_trade * takeouts[2]/ 100)
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                            if response.success:
                                counter_short_commands += 1
                                trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 3, (price:{current_price},amount_realizing:{short_realising}\n")
                                check_and_log_last_order('Short hits stp3')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Short hits target 3, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            logger(f"\tThird [3] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                            logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                            hedge_profit += short_realising
                            continue

                        if stp4:
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            if short_amount>0:
                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position closed, At:Long retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Long retraces, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            if long_amount>0:
                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if response.success:
                                    counter_long_commands += 1
                                    trade_report(
                                        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long position closed, At:Long retraces, (price:{current_price},amount_realized:{long_realising}\n")
                                    check_and_log_last_order('Long retraces')
                                    trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                                else:
                                    error_logger.send_message(f"At:Short retraces, Error while closing long position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)

                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(f"Error in short retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(f"Error in short retraces, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                            opened_hedge = False
                            long_realising = long_amount / 100 * (current_price - open_price) / open_price * leverage * 100
                            short_realising = short_amount / 100 * (open_price - current_price) / open_price * leverage * 100
                            if print_statements: printf("\tReturns to 2nd [{current_price}], positions closed")
                            if print_statements: printf("\t\tLong Realising: [{long_realising}]")
                            if print_statements: printf("\t\tShort Realising: [{short_realising}]")
                            hedge_profit += long_realising + short_realising
                            if print_statements: printf("\tTotal Hedge Profit: [{hedge_profit}]")
                            profits += hedge_profit
                            api_profit = report_last_hedge_position(hedge_profit, open_price)
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EEA_3_2 += 1
                            close_time = time.time()
                            total_trade_duration += (close_time - open_time)
                            continue


                    if current_price < short_price_targets[3] and not stp4:  # fourth target achieved
                        stp4 = True
                        short_realising = takeouts[3] / 100 * (open_price - short_price_targets[3]) / open_price * 100 * leverage
                        short_amount = short_amount - takeouts[3]  # remove the takeout from total remaining
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-REAL MONEY PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        short_amount_to_actually_realize = round(amount_to_trade * takeouts[3]/ 100)
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short position partially closed, At: Short hits target 4, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short hits stp4')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 4, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tFourth [4] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}]")
                        hedge_profit += short_realising
                        continue

                    if current_price < short_price_targets[4]:  # worst case, close all, end trade

                        short_realising = takeouts[4] / 100 * (open_price - short_price_targets[4]) / open_price * 100 * leverage
                        long_realising = long_amount / 100 * (current_price - open_price) / open_price * leverage * 100
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if not long_closed:
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount, positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG', vol=long_amount)
                            if response.success:
                                counter_long_commands += 1
                                trade_report(
                                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Long closed at, At: Short hits target 5, (price:{current_price},amount_realizing:{long_realising}\n")
                                check_and_log_last_order('Short extremes')
                                trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                            else:
                                error_logger.send_message(f"At: Short hits target 5, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                        #-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        if short_position_id:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount, positionId=short_position_id)
                        else:
                            response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount)
                        if response.success:
                            counter_short_commands += 1
                            trade_report(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] - [PYTHON LOGS] Short closed, At: Short hits target 5, (price:{current_price},amount_realizing:{short_realising}\n")
                            check_and_log_last_order('Short extremes')
                            trade_report(f"+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+\n")
                        else:
                            error_logger.send_message(f"At: Short hits target 5, Error while closing short position: {response.message}, Programm Closes!!!")
                            raise ValueError(response.message)

                        # extra check:
                        response = api.check_open_positions(coin=coin)
                        if response.extra[0] != 0:
                            error_logger.send_message(f"Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                            raise ValueError(f"Error in closing both (SHORT EXTREME), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                        # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-MXC SELENIUM PART-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                        logger(f"\tEXTREME CASE")
                        short_amount = short_amount - takeouts[4]  # remove the takeout from total remaining
                        logger(f"\tFifth [5] SHORT Target Achieved, Realising Profit: [{short_realising}]")
                        logger(f"\t\tRemaining Short Amount: [{short_amount}] (should be zero)")

                        if long_closed:
                            good_extreme_cases_counter += 1
                            logger(f"\t\tLong was already closed, good case (long realizing in logs below should be zero)")
                        else:
                            extreme_cases_counter += 1
                            logger(f"\t\tLong was not closed, extreme case [remained : {long_amount}]")

                        logger(f"\t\tShort Realising: [{short_realising}]")
                        hedge_profit += long_realising + short_realising
                        profits += hedge_profit
                        logger(f"\tTotal Hedge Profit: [{hedge_profit}]")
                        logger(f"CLOSING HEDGE")
                        opened_hedge = False
                        api_profit = report_last_hedge_position(hedge_profit, open_price)
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        close_time = time.time()
                        total_trade_duration += (close_time - open_time)
                        continue


        general_end_time = time.time()
        logger(f"+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
        gross = profits
        # double fees, because we count two positions
        fees = self.fees * 2 * 2 * cases_counter * leverage
        net = gross - fees
        statistics = {
            'returns to open after long': returns_to_open_from_long / cases_counter * 100,
            'returns to open after short': returns_to_open_from_short / cases_counter * 100,
            'good extreme': good_extreme_cases_counter / cases_counter * 100,
            'extreme': extreme_cases_counter / cases_counter * 100,
            'EEA_3_2': EEA_3_2 / cases_counter * 100
        }

        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        avg_profit_per_trade = net / cases_counter
        avg_trade_duration = total_trade_duration / cases_counter if cases_counter > 0 else 0


        logger(f"\n\nRESULTS:")
        logger(f"\tGross: {gross}")
        logger(f"\tNet: {net}")
        logger(f"\tTotal Fees : {fees}")
        logger(f"\tTotal Trades: {cases_counter}")
        logger(f"\tAvg Profit Per Trade: {avg_profit_per_trade}")
        logger(f"\tWin Rate: {win_rate}")
        logger(f"\tStatistics: {statistics}")
        logger(f"\tAvg Trade Duration: {avg_trade_duration}")
        logger(f"\n\tActual API PROFIT : {api_profits}")

        if print_statements:
            printf(f"\n\nANALYTICAL STATISTICS:")
            print(EXTRA_PROFITS_LIST)
            print(EXTRA_PROFITS_API_LIST)
            self.analyze_and_plot_pnl(EXTRA_PROFITS_LIST, EXTRA_PROFITS_API_LIST)

        logger(f"Bye Bye Now <3")
        return prices_logged, general_start_time, general_end_time
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics


    def S_ELORIANNA_AUDI_S3_2009_BTW_REAL_NAME__ENHEEASTATIC5OHONLY_______IM_SO_F_COOKED_I_DONT___(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage, oh_level=[5, 10], oh_takeouts=[50, 50], tvp=4,print_statements=False, log_statements=False, supportive_api=None, request_time=1, use_ccxt_timecandles=False):

        def logger(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements: logger_discord.send_message(fstring)

        def report_last_hedge_position(python_profit=None, open_price=None):
            response = api.last_n_positions(symbol=coin, n=1)
            if response.success:
                with open('hedge_positions_report.txt', 'a') as file:
                    logger("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    file.write("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    total_api_profit = 0

                    try:
                        position = response.extra
                    except Exception as e:
                        position = response.extra[0]

                    total_api_profit += position['pnl']
                    logger("------")
                    file.write("------")
                    logger(f"LAST POSITION ACTUAL RESULTS:")
                    file.write(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                    logger(f"Coin: {position['coin']}")
                    file.write(f"Coin: {position['coin']}")
                    logger(f"PNL: {position['pnl']}")
                    file.write(f"PNL: {position['pnl']}")
                    logger(f"Direction: {position['direction']}")
                    file.write(f"Direction: {position['direction']}")
                    logger(f"Open_time: {position['opened_at']}")
                    file.write(f"Open_time: {position['opened_at']}")

                    logger(f"Total API Profit: {total_api_profit}")
                    file.write(f"Total API Profit: {total_api_profit}")
                    if python_profit is not None:
                        if open_price is not None:
                            expected_profit = python_profit * open_price*amount_to_trade*leverage
                            logger(f"Expected Profit: {expected_profit}, API Profit: {total_api_profit}, Comparison: {(total_api_profit - expected_profit)/expected_profit*100 if expected_profit !=0 else 0}%")
                    return total_api_profit
            else:
                logger("Failed to get last hedge position")
                return 0

        logger("begann")
        logger(
            f"Parameters Used: LEVERAGE={leverage}, OH_LEVEL={oh_level}, OH_TAKEOUTS={oh_takeouts}, TARGETS={targets}, TVP={tvp}, TAKEOUTS={takeouts}, PRINT_STATEMENTS={print_statements}")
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
        good_extreme_counter = 0

        cases_counter = 0

        profits = 0

        EXTRA_PROFITS_LIST = list()
        EXTRA_PROFITS_API_LIST = list()
        prices_logged = list()
        if supportive_api is not None:
            price_modulo = 1
            request_time = request_time / 2

        start_time = time.time()
        duration_seconds = duration_in_hours * 60 * 60
        run = True
        general_start_time = time.time()

        api_profits = 0
        while run:

            if not (time.time() - start_time < duration_seconds) and not opened_hedge:
                run = False
                logger(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break

            # get current price

            try:
                if use_ccxt_timecandles == False:
                    if supportive_api is not None:
                        if price_modulo % 2 == 0:
                            current_price = float(api.get_future_price(coin))
                            price_modulo += 1
                        else:
                            current_price = float(supportive_api.get_future_price(coin))
                    else:
                        current_price = float(api.get_future_price(coin))
                else:
                    time.sleep(5)
                    current_price = self.get_last_minute_close_price(coin)

                time.sleep(request_time)
            except Exception as e:
                print(f"Error while getting price: {e}")
                if price_request_counter > 5:
                    time.sleep(30)
                    price_request_counter = 0
                else:
                    price_request_counter += 1
                    time.sleep(1)
                continue

            prices_logged.append([current_price, time.time()])

            if opened_hedge == False and oh_opened_hedge == False:
                logger(f"\nTotal profits till now: {profits}")
                logger(f"Total profits from API till now: {api_profits}")
                logger(f"Opening new position, {cases_counter}st/nd/rd/th position")
                if cases_counter > 0:
                    logger("TOTAL TILL NOW: {}".format(profits))
                open_price = current_price


                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)
                long_tvp = long_price_targets[4] - tvp / 100 * long_price_targets[4]
                long_oh_levels = [long_price_targets[4] + oh_level[0] / 100 * long_price_targets[4],
                                  long_price_targets[4] + oh_level[1] / 100 * long_price_targets[4]]
                short_oh_levels = [short_price_targets[4] - oh_level[0] / 100 * short_price_targets[4],
                                   short_price_targets[4] - oh_level[1] / 100 * short_price_targets[4]]
                short_tvp = short_price_targets[4] + tvp / 100 * short_price_targets[4]

                logger("OPENED HEDGE, [TIME: {}]".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

                logger(f'\tTargets Configured with open price [{open_price}]'), print(
                    f'\t[LONG] {long_price_targets}'), print(f'\t[SHORT] {short_price_targets}')
                logger(f'\t[LONG] TVP: {long_tvp}'), print(f'\t[SHORT] TVP: {short_tvp}')
                logger(f'\t[LONG] OH LEVELS: {long_oh_levels}'), print(
                    f'\t[SHORT] OH LEVELS: {short_oh_levels}')

                cases_counter += 1
                ltp1 = False
                ltp2 = False
                ltp3 = False
                ltp4 = False
                stp1 = False
                stp2 = False
                stp3 = False
                stp4 = False
                second_Target_flag = False
                first_Target_flag = False

                opened_hedge = True
                oh_opened_hedge = False
                oh_profit = 0

            else:

                if oh_opened_hedge == True:
                    if opened_hedge:raise ValueError("oh_opened_hedge reached with inner still open")
                    if current_price < open_price:  # short extreme

                        if current_price > short_tvp:  # closing due to retrace
                            oh_opened_hedge = False
                            if not (first_Target_flag or second_Target_flag):
                                outer_hedge_loss = (short_price_targets[4] - current_price) / short_price_targets[4] * 100
                                logger(f"[SHORT] hits stop-loss at price: {current_price}")
                                logger(f"[SHORT] Outer Position lost [laut Python]: {outer_hedge_loss}")

                                if short_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                                if not response.success:
                                    logger(
                                        f"At: Short hits tvp, Error while closing short position: {response.message}, Programm Closes!!!")
                                    error_logger.send_message(
                                        f"At: Short hits tvp, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                                # extra check:
                                response = api.check_open_positions(coin=coin)
                                if response.extra[0] != 0:
                                    error_logger.send_message(
                                        f"Error in closing short (SHORT TVP), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                    raise ValueError(
                                        f"Error in closing short (SHORT TVP), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                                api_profit = report_last_hedge_position()
                                api_profits = api_profits + api_profit


                                extreme_cases_counter+=1
                                oh_profit = outer_hedge_loss
                                profits += oh_profit

                                EXTRA_PROFITS_LIST.append(oh_profit)
                                EXTRA_PROFITS_API_LIST.append(api_profit)

                                continue
                            else:
                                raise ValueError("Error in Short hitting tvp, shouldn't hit TVP after having hit at least one Target")

                        if current_price >= short_price_targets[4] and first_Target_flag:
                            logger(f"[SHORT] Oh closes after returning to open having secured one target, profit: {oh_profit}")

                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                           positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')
                            if not response.success:
                                logger(
                                    f"At: Short returns to open after having hit target, Error while closing short position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Short returns to open after having hit target, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing short (SHORT RETURNS TO OPEN), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short (SHORT RETURNS TO OPEN), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit



                            EXTRA_PROFITS_LIST.append(oh_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            oh_opened_hedge = False
                            good_extreme_counter+=1
                            profits += oh_profit
                            continue

                        if current_price <= short_oh_levels[0] and first_Target_flag == False:
                            oh_profit += (short_price_targets[4] - current_price) / short_price_targets[
                                4] * 100 * oh_takeouts[0] / 100
                            logger(f"OH target 1 acquired, profit [laut python]: {(short_price_targets[4] - current_price) / short_price_targets[
                                4] * 100 * oh_takeouts[0] / 100}")
                            first_Target_flag = True
                            short_amount_to_actually_realize = round(amount_to_trade * oh_takeouts[0] / 100)
                            if short_position_id:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize, positionId=short_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                            if not response.success:
                                logger(
                                    f"At: Short hits tp1, Error while closing short position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Short hits tp1, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)

                            continue

                        if current_price <= short_oh_levels[1] and second_Target_flag == False:
                            oh_profit += (short_price_targets[4] - current_price) / short_price_targets[
                                4] * 100 * oh_takeouts[1] / 100
                            logger(f"OH target 2 acquired, profit: {(short_price_targets[4] - current_price) / short_price_targets[
                                4] * 100 * oh_takeouts[1] / 100}")
                            second_Target_flag = True


                            logger(
                                f"OH closes after acquiring both targets, profit: {oh_profit}")

                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='SHORT',
                                                                           positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='SHORT')
                            if not response.success:
                                logger(
                                    f"At: Short aces OH, Error while closing short position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Short aces OH, Error while closing short position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing short (short aces OH), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing short (short aces OH), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit



                            EXTRA_PROFITS_LIST.append(oh_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            oh_opened_hedge = False
                            good_extreme_counter+=1
                            profits += oh_profit
                            continue


                    if current_price > open_price:  # short extreme

                        if current_price < long_tvp:  # closing due to retrace
                            oh_opened_hedge = False
                            if not (first_Target_flag or second_Target_flag):
                                outer_hedge_loss = (current_price - long_price_targets[4]) / long_price_targets[4] * 100
                                logger(f"[LONG] hits stop-loss at price: {current_price}")
                                logger(f"[LONG] Outer Position lost [laut Python]: {outer_hedge_loss}")

                                if long_position_id:
                                    response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                               positionId=short_position_id)
                                else:
                                    response = api.close_whole_position_market(coin=coin, side='LONG')
                                if not response.success:
                                    logger(
                                        f"At: Long hits tvp, Error while closing short position: {response.message}, Programm Closes!!!")
                                    error_logger.send_message(
                                        f"At: Long hits tvp, Error while closing short position: {response.message}, Programm Closes!!!")
                                    raise ValueError(response.message)
                                # extra check:
                                response = api.check_open_positions(coin=coin)
                                if response.extra[0] != 0:
                                    error_logger.send_message(
                                        f"Error in closing long (LONG TVP), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                    raise ValueError(
                                        f"Error in closing long (LONG TVP), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                                api_profit = report_last_hedge_position()
                                api_profits = api_profits + api_profit

                                extreme_cases_counter += 1
                                oh_profit = outer_hedge_loss
                                profits += oh_profit

                                EXTRA_PROFITS_LIST.append(oh_profit)
                                EXTRA_PROFITS_API_LIST.append(api_profit)

                                continue

                        if current_price <= long_price_targets[4] and first_Target_flag:
                            logger(
                                f"[LONG] Oh closes after returning to open having secured one target, profit: {oh_profit}")

                            if short_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                           positionId=short_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if not response.success:
                                logger(
                                    f"At: Long returns to open after having hit target, Error while closing long position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Long returns to open after having hit target, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing long (SHORT RETURNS TO LONG), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long (SHORT RETURNS TO LONG), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit

                            EXTRA_PROFITS_LIST.append(oh_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            oh_opened_hedge = False
                            good_extreme_counter += 1
                            profits += oh_profit
                            continue

                        if current_price >= long_oh_levels[0] and first_Target_flag == False:
                            oh_profit += (current_price - long_price_targets[4]) / long_price_targets[4] * 100 * oh_takeouts[0] / 100
                            logger(
                                f"OH target 1 acquired, profit [laut python]: {(current_price - long_price_targets[4]) / long_price_targets[4] * 100 * oh_takeouts[0] / 100}")
                            first_Target_flag = True
                            long_amount_to_actually_realize = round(amount_to_trade * oh_takeouts[0] / 100)
                            if long_position_id:
                                response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                      vol=long_amount_to_actually_realize,
                                                                      positionId=long_position_id)
                            else:
                                response = api.close_market_by_volume(coin=coin, side='LONG',
                                                                      vol=long_amount_to_actually_realize)
                            if not response.success:
                                logger(
                                    f"At: Long hits tp1, Error while closing long position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Long hits tp1, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)

                            continue

                        if current_price >= long_oh_levels[1] and second_Target_flag == False:
                            oh_profit += (current_price - long_price_targets[4]) / long_price_targets[4] * 100 * oh_takeouts[1] / 100
                            logger(
                                f"OH target 2 acquired, profit: {(current_price - long_price_targets[4]) / long_price_targets[4] * 100 * oh_takeouts[1] / 100}")
                            second_Target_flag = True

                            logger(
                                f"OH closes after acquiring both targets, profit: {oh_profit}")

                            if long_position_id:
                                response = api.close_whole_position_market(coin=coin, side='LONG',
                                                                           positionId=long_position_id)
                            else:
                                response = api.close_whole_position_market(coin=coin, side='LONG')
                            if not response.success:
                                logger(
                                    f"At: Long aces OH, Error while closing long position: {response.message}, Programm Closes!!!")
                                error_logger.send_message(
                                    f"At: Long aces OH, Error while closing long position: {response.message}, Programm Closes!!!")
                                raise ValueError(response.message)
                            # extra check:
                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 0:
                                error_logger.send_message(
                                    f"Error in closing long (long aces OH), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    f"Error in closing long (long aces OH), positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit

                            EXTRA_PROFITS_LIST.append(oh_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            oh_opened_hedge = False
                            good_extreme_counter += 1
                            profits += oh_profit
                            continue


                    continue


                if opened_hedge:

                    if current_price > open_price:

                        if stp1 == True:  # if returning from aan already winning short position, close
                            returns_to_open_counter += 1
                            opened_hedge = False  # we are about to close this trade
                            continue

                        if current_price <= long_price_targets[0]:
                            if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                                returns_to_1_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                        if current_price > long_price_targets[0] and current_price < long_price_targets[1]:  # register first target and check if second was achieved (eea close)
                            if ltp3 == True:  # and pnl<=7.5:  # eea close
                                returns_to_2_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                            if ltp1 == False:
                                ltp1 = True  # target hit
                                continue

                        if current_price > long_price_targets[1] and current_price < (long_price_targets[2] + long_price_targets[1]) / 2:

                            if ltp4 == True:  # and pnl<=7.5:  # eea close
                                returns_to_3_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                        if current_price > long_price_targets[1] and current_price < long_price_targets[2]:
                            if ltp2 == False:  # we hit second long tp
                                if ltp1 == False:
                                    ltp1 = True
                                    ltp2 = True
                                    continue
                                else:
                                    ltp2 = True  # target hit
                                    continue

                        if current_price > long_price_targets[2] and current_price < long_price_targets[3]:
                            if ltp3 == False:  # we hit third long tp
                                if ltp2 == False:
                                    if ltp1 == False:
                                        ltp3 = True  # target hit
                                        ltp2 = True
                                        ltp1 = True
                                        continue
                                    else:
                                        ltp2 = True
                                        ltp3 = True
                                        continue

                                else:
                                    ltp3 = True  # target hit
                                    continue

                        if current_price >= long_price_targets[3] and current_price <= long_price_targets[4]:
                            if ltp4 == False:
                                ltp4 = True  # target hit
                                continue

                        if current_price >= long_price_targets[4]:  # worst case, f it we roll failled miserably
                            logger("Calling OH from Long")

                            response = api.open_market(coin=coin, vol=amount_to_trade, side='LONG', leverage=leverage)
                            if response.success:
                                logger(f"Successfully opened Long Position, LONG_TARGETS:[{long_oh_levels}], LONG_TAKEOUTS:[{oh_takeouts}], LONG_STOPLOSS:[{long_tvp}], with OPEN_PRICE:[{open_price}]")
                            else:
                                logger(
                                    f"Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                                error_logger.send_message(
                                    f"Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)

                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                logger(
                                    f"Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")

                                error_logger.send_message(
                                    f"Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    "Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            else:
                                data = response.extra[1]
                                long_position_id = data[0]['positionId'] if data[0]['side'] == 'LONG' else data[1][
                                    'positionId']
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            logger(f"USING LONG POSITION ID: LONG: {long_position_id}")

                            oh_open_price = current_price

                            opened_hedge = False
                            oh_opened_hedge = True
                            continue

                    if current_price < open_price:
                        if ltp1 == True:  # position has wins from long and eea closes us
                            returns_to_open_counter += 1
                            opened_hedge = False  # we are about to close this trade
                            continue

                        if current_price <= short_price_targets[0]:
                            if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                                returns_to_1_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                        if current_price < short_price_targets[0] and current_price > short_price_targets[1]:
                            if stp3 == True:  # and pnl>=-7.5:  # eea close
                                # we exit
                                returns_to_2_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                            if stp1 == False:
                                stp1 = True  # target hit
                                continue

                        if current_price < short_price_targets[1] and current_price > (short_price_targets[2] + short_price_targets[1]) / 2:

                            if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                                # we exit
                                returns_to_3_counter += 1
                                opened_hedge = False  # set itto false, as we closed and it needs to open anew
                                continue

                        if current_price < short_price_targets[1] and current_price > short_price_targets[2]:
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    continue

                                else:
                                    stp2 = True
                                    continue

                        if current_price < short_price_targets[2] and current_price > short_price_targets[3]:
                            if stp3 == False:  # we hit third long tp
                                if stp2 == False:
                                    if stp1 == False:
                                        stp1 = True
                                        stp2 = True
                                        stp3 = True  # target hit
                                        continue

                                    else:
                                        stp2 = True
                                        stp3 = True  # target hit
                                        continue
                                else:
                                    stp3 = True  # target hit
                                    continue

                        if current_price <= short_price_targets[3] and current_price >= short_price_targets[4]:
                            if stp4 == False:
                                stp4 = True  # target hit
                                continue

                        if current_price <= short_price_targets[4]:
                            logger("Calling OH from Short")

                            response = api.open_market(coin=coin, vol=amount_to_trade, side='SHORT', leverage=leverage)
                            if response.success:
                                logger(
                                    f"Successfully opened Short Position, SHORT_TARGETS:[{short_oh_levels}], SHORT_TAKEOUTS:[{oh_takeouts}], SHORT_STOPLOSS:[{short_tvp}], with OPEN_PRICE:[{current_price}]")
                            else:
                                logger(
                                    f"OH Open Error::Short Part: {response.message}, Program Closes!!!")
                                error_logger.send_message(
                                    f"OH Open Error::Short Part: {response.message}, Program Closes!!!")
                                raise ValueError(response.message)

                            response = api.check_open_positions(coin=coin)
                            if response.extra[0] != 1:
                                logger(
                                    f"Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")

                                error_logger.send_message(
                                    f"Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                                raise ValueError(
                                    "Error in opening OH, positions left are not 1, but {response.extra[0]} --ACTION REQUIRED")
                            else:
                                data = response.extra[1]
                                short_position_id = data[0]['positionId'] if data[0]['side'] == 'SHORT' else data[1][
                                    'positionId']
                            # -+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
                            logger(f"USING SHORT POSITION ID: LONG: {short_position_id}")

                            oh_open_price = current_price

                            opened_hedge = False
                            oh_opened_hedge = True
                            continue


        general_end_time = time.time()

        logger("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter,
                                                                                     cases_counter, (
                                                                                             cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                     extreme_cases_counter / cases_counter * 100))

        logger(
            f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, returns to 3rd tp {returns_to_3_counter}, extreme case: {extreme_cases_counter}, good extreme cases: {good_extreme_counter}")
        logger(
            f"general cases %:\n returns to open: {returns_to_open_counter / cases_counter * 100}, return to first tp: {returns_to_1_counter / cases_counter * 100}, returns to second tp{returns_to_2_counter / cases_counter * 100}, returns to 3rd tp {returns_to_3_counter / cases_counter * 100},  extreme case: {extreme_cases_counter / cases_counter * 100}, good extreme cases: {good_extreme_counter / cases_counter * 100}")

        logger("after all: we got total profit of {}".format(profits))

        logger("calculating total fees:\n")
        fee = self.fees * cases_counter * leverage
        logger("total fees are: {}".format(fee))
        logger("final profit = {}".format(profits - fee))

        logger("\n OH TOTAL PROFIT = {}".format(oh_total_profit))
        logger("OH TOTAL FEES ARE: {}".format(oh_counter * self.fees))
        logger("OH REAL TOTAL is {}".format(oh_total_profit - oh_counter * self.fees))

        gross = profits * leverage
        net = profits - self.fees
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
            "good_extreme": good_extreme_counter,
        }

        if print_statements:
            printf(f"\n\nANALYTICAL STATISTICS:")
            print(EXTRA_PROFITS_LIST)
            print(EXTRA_PROFITS_API_LIST)
            self.analyze_and_plot_pnl(EXTRA_PROFITS_LIST, EXTRA_PROFITS_API_LIST)

        logger(f"Bye Bye Now <3")
        return prices_logged, general_start_time, general_end_time
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics


    def A_DYO_KAI_MPLE_AMA_DOULEPSEI_AYTO_TRYPISTE_MOU_TI_MYTI_MISW_TI_zWH_MOU_ENH_EEA_static_5_NOOH(self, coin, amount_to_trade, api, duration_in_hours, targets, takeouts, leverage, print_statements=False, log_statements=False, supportive_api=None, request_time=1, use_ccxt_timecandles=False):

        def logger(fstring):
            if print_statements:
                try:
                    print(fstring)
                except Exception as e:
                    printf(fstring)
            if log_statements: logger_discord.send_message(fstring)

        def INNER_CLOSE_SHORT(at_message):
            if short_amount>0:
                if short_position_id:
                    response = api.close_whole_position_market(coin=coin, side='SHORT', positionId=short_position_id)
                else:
                    response = api.close_whole_position_market(coin=coin, side='SHORT')
                if not response.success:
                    logger(
                        f"At: {at_message}, Error while closing short position: {response.message}, Programm Closes!!!")
                    error_logger.send_message(
                        f"At: {at_message}, Error while closing short position: {response.message}, Programm Closes!!!")
                    raise ValueError(response.message)

        def INNER_CLOSE_LONG(at_message):
            if long_amount>0:
                if long_position_id:
                    response = api.close_whole_position_market(coin=coin, side='LONG', positionId=long_position_id)
                else:
                    response = api.close_whole_position_market(coin=coin, side='LONG')
                if not response.success:
                    logger(
                        f"At: {at_message}, Error while closing long: {response.message}, Programm Closes!!!")
                    error_logger.send_message(
                        f"At: {at_message}, Error while closing long position: {response.message}, Programm Closes!!!")
                    raise ValueError(response.message)

        def INNER_EXTRA_CHECK(at_message):
            # extra check:
            response = api.check_open_positions(coin=coin)
            if response.extra[0] != 0:
                error_logger.send_message(
                    f"Error in {at_message}, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
                raise ValueError(
                    f"Error in {at_message}, positions left are not 0, but {response.extra[0]} --ACTION REQUIRED")
        def INNER_PARTIALLY_CLOSE_LONG(long_amount_to_actually_realize, at_message):
            if long_amount_to_actually_realize>0:
                if long_position_id:
                    response = api.close_market_by_volume(coin=coin, side='LONG',
                                                          vol=long_amount_to_actually_realize,
                                                          positionId=long_position_id)
                else:
                    response = api.close_market_by_volume(coin=coin, side='LONG',
                                                          vol=long_amount_to_actually_realize)
                if not response.success:
                    logger(
                        f"At: {at_message}, Error while closing long position: {response.message}, Programm Closes!!!")
                    error_logger.send_message(
                        f"At: {at_message}, Error while closing long position: {response.message}, Programm Closes!!!")
                    raise ValueError(response.message)
        def INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_actually_realize, at_message):
            if short_amount_to_actually_realize>0:
                if short_position_id:
                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize,
                                                          positionId=short_position_id)
                else:
                    response = api.close_market_by_volume(coin=coin, side='SHORT', vol=short_amount_to_actually_realize)
                if not response.success:
                    logger(
                        f"At: {at_message}, Error while closing short position: {response.message}, Programm Closes!!!")
                    error_logger.send_message(
                        f"At: {at_message}, Error while closing short position: {response.message}, Programm Closes!!!")
                    raise ValueError(response.message)

        def report_last_hedge_position(python_profit=None, open_price=None):
            response = api.last_n_positions(symbol=coin, n=2)
            if response.success:
                with open('hedge_positions_report.txt', 'a') as file:
                    logger("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    file.write("LAST HEDGE POSITION, WHAT REALLY HAPPENED")
                    total_api_profit = 0
                    for position in response.extra:
                        total_api_profit += position['pnl']
                        logger("------")
                        file.write("------")
                        logger(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        file.write(f"LAST HEDGE POSITION ACTUAL RESULTS:")
                        logger(f"Coin: {position['coin']}")
                        file.write(f"Coin: {position['coin']}")
                        logger(f"PNL: {position['pnl']}")
                        file.write(f"PNL: {position['pnl']}")
                        logger(f"Direction: {position['direction']}")
                        file.write(f"Direction: {position['direction']}")
                        logger(f"Open_time: {position['opened_at']}")
                        file.write(f"Open_time: {position['opened_at']}")
                    logger(f"Total API Profit: {total_api_profit}")
                    file.write(f"Total API Profit: {total_api_profit}")
                    if python_profit is not None:
                        if open_price is not None:
                            expected_profit = python_profit * open_price*amount_to_trade*leverage
                            logger(f"Expected Profit: {expected_profit}, API Profit: {total_api_profit}, Comparison: {(total_api_profit - expected_profit)/expected_profit*100 if expected_profit !=0 else 0}%")
                    return total_api_profit
            else:
                logger("Failed to get last hedge position")
                return 0

        logger("begann")
        logger(
            f"Parameters Used: LEVERAGE={leverage}, TARGETS={targets}, TAKEOUTS={takeouts}, PRINT_STATEMENTS={print_statements}")
        opened_hedge = False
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

        EXTRA_PROFITS_LIST = list()
        EXTRA_PROFITS_API_LIST = list()
        prices_logged = list()
        if supportive_api is not None:
            price_modulo = 1
            request_time = request_time / 2

        start_time = time.time()
        duration_seconds = duration_in_hours * 60 * 60
        run = True
        general_start_time = time.time()

        api_profits = 0
        while run:

            if not (time.time() - start_time < duration_seconds) and not opened_hedge:
                run = False
                logger(f"\n+-+-+-+\nLast Position Closed, Simulation Completed...\nBelow follow the results\n+-+-+-+")
                break

            # get current price

            try:
                if use_ccxt_timecandles == False:
                    if supportive_api is not None:
                        if price_modulo % 2 == 0:
                            current_price = float(api.get_future_price(coin))
                            price_modulo += 1
                        else:
                            current_price = float(supportive_api.get_future_price(coin))
                    else:
                        current_price = float(api.get_future_price(coin))
                else:
                    time.sleep(5)
                    current_price = self.get_last_minute_close_price(coin)

                time.sleep(request_time)
            except Exception as e:
                print(f"Error while getting price: {e}")
                if price_request_counter > 5:
                    time.sleep(30)
                    price_request_counter = 0
                else:
                    price_request_counter += 1
                    time.sleep(1)
                continue

            prices_logged.append([current_price, time.time()])

            if opened_hedge == False:

                logger(f"Opening new position, {cases_counter}st/nd/rd/th position")
                if cases_counter > 0:
                    logger("TOTAL TILL NOW: {}".format(profits))
                open_price = current_price

                response = api.open_market(coin=coin, vol=amount_to_trade, side='LONG', leverage=leverage)
                if not response.success:
                    error_logger.send_message(f"Hedge Open Error::Long Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)

                response = api.open_market(coin=coin, vol=amount_to_trade, side='SHORT', leverage=leverage)
                if not response.success:
                    error_logger.send_message(f"Hedge Open Error::Short Part: {response.message}, Program Closes!!!")
                    raise ValueError(response.message)

                response = api.check_open_positions(coin=coin)
                if response.extra[0] != 2:
                    error_logger.send_message(
                        f"Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                    raise ValueError(
                        "Error in opening hedge, positions left are not 2, but {response.extra[0]} --ACTION REQUIRED")
                else:
                    data = response.extra[1]
                    long_position_id = data[0]['positionId'] if data[0]['side'] == 'LONG' else data[1]['positionId']
                    short_position_id = data[1]['positionId'] if data[1]['side'] == 'SHORT' else data[0]['positionId']

                open_time = time.time()

                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)


                logger("\nOPENED HEDGE")

                logger(f'\tTargets Configured with open price [{open_price}]')
                logger(f'\t[LONG] {long_price_targets}')
                logger(f'\t[SHORT] {short_price_targets}')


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

                if current_price > open_price:

                    if stp1 == True:  # if returning from aan already winning short position, close
                        INNER_CLOSE_SHORT("Short returns to open after having hit target")
                        INNER_CLOSE_LONG("Short returns to open after having hit target")
                        INNER_EXTRA_CHECK("Short returns to open after having hit target")

                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        logger("Returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(short_realizing, long_realizing))

                        hedge_profit += short_realizing + long_realizing  # log them
                        logger("Inner Hedge ended! total: {}".format(hedge_profit))
                        logger("total: {}".format(hedge_profit))
                        logger("==============\n")

                        returns_to_open_counter += 1



                        opened_hedge = False  # we are about to close this trade
                        profits += hedge_profit

                        api_profit = report_last_hedge_position()
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)

                        continue

                    if current_price <= long_price_targets[0]:
                        if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit

                            INNER_CLOSE_SHORT("Long retraced to previous target (2->1), EEA closes the hedge.")
                            INNER_CLOSE_LONG("Long retraced to previous target (2->1), EEA closes the hedge.")
                            INNER_EXTRA_CHECK("Long retraced to previous target (2->1), EEA closes the hedge.")

                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100

                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            logger(
                                "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            logger("Inner Hedge ended! stats:\n")
                            logger("total: {}".format(hedge_profit))

                            logger("==============\n")



                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            continue

                    if current_price > long_price_targets[0] and current_price < long_price_targets[1]:  # register first target and check if second was achieved (eea close)
                        if ltp3 == True:  # and pnl<=7.5:  # eea close

                            INNER_CLOSE_SHORT("Long retraced to previous target (3->2), EEA closes the hedge.")
                            INNER_CLOSE_LONG("Long retraced to previous target (3->2), EEA closes the hedge.")
                            INNER_EXTRA_CHECK("Long retraced to previous target (3->2), EEA closes the hedge.")
                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            logger(
                                "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))

                            logger: print("Inner Hedge ended! stats:\n")
                            logger("total: {}".format(hedge_profit))

                            logger("==============\n")

                            returns_to_2_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            continue

                        if ltp1 == False:
                            ltp1 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * takeouts[0] / 100
                            long_amount = long_amount - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            long_amount_to_realize=round(amount_to_trade * takeouts[0] / 100)
                            INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 1 hit")
                            logger(
                                "Long target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100, long_realizing, long_amount))
                            hedge_profit = hedge_profit + long_realizing

                            continue

                    if current_price > long_price_targets[1] and current_price < (long_price_targets[2] + long_price_targets[1]) / 2:

                        if ltp4 == True:  # and pnl<=7.5:  # eea close

                            INNER_CLOSE_SHORT("Long retraced to previous target (4->3), EEA closes the hedge.")
                            INNER_CLOSE_LONG("Long retraced to previous target (4->3), EEA closes the hedge.")
                            INNER_EXTRA_CHECK("Long retraced to previous target (4->3), EEA closes the hedge.")

                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100

                            logger(
                                "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            logger("Inner Hedge ended! stats:\n")
                            logger("total: {}".format(hedge_profit))
                            logger("==============\n")

                            returns_to_3_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            continue

                    if current_price > long_price_targets[1] and current_price < long_price_targets[2]:
                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                long_amount = long_amount - takeouts[1] - takeouts[0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                long_amount_to_realize=round(amount_to_trade * (takeouts[0] + takeouts[1]) / 100)
                                INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 2 hit")
                                logger(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))

                                hedge_profit = hedge_profit + long_realizing
                                continue

                            else:
                                ltp2 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[1]) / 100

                                long_amount = long_amount - takeouts[1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                long_amount_to_realize=round(amount_to_trade * takeouts[1] / 100)
                                INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 2 hit")
                                logger(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,

                                        long_amount))

                                hedge_profit = hedge_profit + long_realizing
                                continue

                    if current_price > long_price_targets[2] and current_price < long_price_targets[3]:
                        if ltp3 == False:  # we hit third long tp
                            if ltp2 == False:
                                if ltp1 == False:
                                    ltp3 = True  # target hit
                                    ltp2 = True
                                    ltp1 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[0]
                                    long_amount_to_realize=round(amount_to_trade * (takeouts[0] + takeouts[1] + takeouts[2]) / 100)
                                    INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 3 hit")
                                    logger(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))

                                    hedge_profit = hedge_profit + long_realizing

                                    continue
                                else:
                                    ltp2 = True
                                    ltp3 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1]
                                    long_amount_to_realize=round(amount_to_trade * (takeouts[1] + takeouts[2]) / 100)
                                    INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 3 hit")
                                    logger(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))
                                    hedge_profit = hedge_profit + long_realizing

                                    continue

                            else:

                                ltp3 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                takeouts[2]) / 100
                                long_amount = long_amount - takeouts[2]
                                long_amount_to_realize=round(amount_to_trade * takeouts[2] / 100)
                                INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 3 hit")
                                logger(
                                    "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing
                                continue

                    if current_price >= long_price_targets[3] and current_price <= long_price_targets[4]:
                        if ltp4 == False:
                            ltp4 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[3]) / 100
                            long_amount = long_amount - takeouts[3]
                            long_amount_to_realize=round(amount_to_trade * takeouts[3] / 100)
                            INNER_PARTIALLY_CLOSE_LONG(long_amount_to_realize, "Long target 4 hit")
                            logger(
                                "Long target 4 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100, long_realizing, long_amount))
                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if current_price >= long_price_targets[4]:  # worst case, f it we roll failled miserably

                        INNER_CLOSE_SHORT("Worst case scenario!--LONG")
                        INNER_CLOSE_LONG("Worst case scenario!--LONG")
                        INNER_EXTRA_CHECK("Worst case scenario!--LONG")
                        logger("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        logger(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing

                        logger("Inner Hedge ended! total: {}".format(hedge_profit))
                        logger("total: {}".format(hedge_profit))
                        logger("==============\n")
                        extreme_cases_counter+=1
                        opened_hedge = False
                        profits = profits + hedge_profit

                        api_profit = report_last_hedge_position()
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        continue

                if current_price < open_price:

                    if ltp1 == True:  # position has wins from long and eea closes us
                        INNER_CLOSE_LONG("Long returns to open after having hit target")
                        INNER_CLOSE_SHORT("Long returns to open after having hit target")
                        INNER_EXTRA_CHECK("Long returns to open after having hit target")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        logger(
                            "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                short_realizing,
                                long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        logger("Inner Hedge ended! total: {}".format(hedge_profit))

                        logger("==============\n")

                        returns_to_open_counter += 1
                        profits += hedge_profit
                        opened_hedge = False  # we are about to close this trade
                        api_profit = report_last_hedge_position()
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        continue

                    if current_price <= short_price_targets[0]:
                        if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            INNER_CLOSE_LONG("Short retraced to previous target (2->1), EEA closes the hedge.")
                            INNER_CLOSE_SHORT("Short retraced to previous target (2->1), EEA closes the hedge.")
                            INNER_EXTRA_CHECK("Short retraced to previous target (2->1), EEA closes the hedge.")
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            logger(
                                "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            logger("Inner Hedge ended! total: {}".format(hedge_profit))

                            logger("==============\n")

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            
                            continue

                    if current_price < short_price_targets[0] and current_price > short_price_targets[1]:
                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            # we exit
                            INNER_CLOSE_LONG("Long returns to open after having hit target")
                            INNER_CLOSE_SHORT("Long returns to open after having hit target")
                            INNER_EXTRA_CHECK("Long returns to open after having hit target")
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            logger(
                                "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            logger("Inner Hedge ended! total: {}".format(hedge_profit))
                            logger("==============\n")
                            returns_to_2_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)

                            continue

                        if stp1 == False:
                            stp1 = True  # target hit
                            short_realizing = (open_price - current_price) / open_price * 100 * takeouts[0] / 100

                            short_amount = short_amount - takeouts[0]
                            short_amount_to_realize=round(amount_to_trade * takeouts[0] / 100)
                            INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 1 hit")
                            if print_statements: print(
                                "Short target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (open_price - current_price) / open_price * 100, short_realizing, short_amount))
                            hedge_profit = hedge_profit + short_realizing
                            continue

                    if current_price < short_price_targets[1] and current_price > (short_price_targets[2] + short_price_targets[1]) / 2:

                        if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            INNER_CLOSE_LONG("Short retraced to previous target (4->3)")
                            INNER_CLOSE_SHORT("Short retraced to previous target (4->3)")
                            INNER_EXTRA_CHECK("Short retraced to previous target (4->3)")
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            logger(
                                "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            logger("Inner Hedge ended! total: {}".format(hedge_profit))
                            logger("==============\n")

                            returns_to_3_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            api_profit = report_last_hedge_position()
                            api_profits = api_profits + api_profit
                            EXTRA_PROFITS_LIST.append(hedge_profit)
                            EXTRA_PROFITS_API_LIST.append(api_profit)
                            continue

                    if current_price < short_price_targets[1] and current_price > short_price_targets[2]:

                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                short_amount = short_amount - takeouts[1] - takeouts[0]
                                short_amount_to_realize=round(amount_to_trade * (takeouts[0] + takeouts[1]) / 100)
                                INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 2 hit")
                                logger(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue

                            else:
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100

                                short_amount = short_amount - takeouts[1]
                                short_amount_to_realize=round(amount_to_trade * takeouts[1] / 100)
                                INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 2 hit")
                                logger(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))

                                hedge_profit = hedge_profit + short_realizing
                                continue

                    if current_price < short_price_targets[2] and current_price > short_price_targets[3]:
                        if stp3 == False:  # we hit third long tp
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = (open_price - current_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                    short_amount_to_realize=round(amount_to_trade * (takeouts[0] + takeouts[1] + takeouts[2]) / 100)
                                    INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 3 hit")

                                    logger(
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
                                    short_amount_to_realize=round(amount_to_trade * (takeouts[1] + takeouts[2]) / 100)
                                    INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 3 hit")
                                    logger(
                                        "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (open_price - current_price) / open_price * 100,
                                            short_realizing,
                                            short_amount))
                                    hedge_profit = hedge_profit + short_realizing
                                    continue
                            else:

                                stp3 = True  # target hit

                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                takeouts[2]) / 100
                                short_amount = short_amount - takeouts[2]
                                short_amount_to_realize=round(amount_to_trade * takeouts[2] / 100)
                                INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 3 hit")
                                logger(
                                    "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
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
                            short_amount_to_realize=round(amount_to_trade * takeouts[3] / 100)
                            INNER_PARTIALLY_CLOSE_SHORT(short_amount_to_realize, "Short target 4 hit")
                            logger(
                                "Short target 4 hit with pnl {}, realized {}  and continued with {}".format(
                                    (open_price - current_price) / open_price * 100, short_realizing, short_amount))
                          # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            hedge_profit = hedge_profit + short_realizing
                            continue
                    if current_price <= short_price_targets[4]:
                        INNER_CLOSE_SHORT("Worst case scenario!--SHORT")
                        INNER_CLOSE_LONG("Worst case scenario!--SHORT")
                        INNER_EXTRA_CHECK("Worst case scenario!--SHORT")
                        logger("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        logger(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing

                        logger("Inner Hedge ended! total: {}".format(hedge_profit))
                        logger("total: {}".format(hedge_profit))
                        logger("==============\n")
                        extreme_cases_counter+=1
                        opened_hedge = False
                        profits = profits + hedge_profit
                        api_profit = report_last_hedge_position()
                        api_profits = api_profits + api_profit
                        EXTRA_PROFITS_LIST.append(hedge_profit)
                        EXTRA_PROFITS_API_LIST.append(api_profit)
                        continue

        general_end_time = time.time()

        if print_statements:
            print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter,
                                                                                         cases_counter, (
                                                                                                 cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                         extreme_cases_counter / cases_counter * 100))

            print(
                f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, returns to 3rd tp {returns_to_3_counter}, extreme case: {extreme_cases_counter}")
            print(
                f"general cases %:\n returns to open: {returns_to_open_counter / cases_counter * 100}, return to first tp: {returns_to_1_counter / cases_counter * 100}, returns to second tp{returns_to_2_counter / cases_counter * 100}, returns to 3rd tp {returns_to_3_counter / cases_counter * 100},  extreme case: {extreme_cases_counter / cases_counter * 100}")

            print("after all: we got total profit of {}".format(profits))

            print("calculating total fees:\n")
            fee = self.fees * cases_counter * leverage
            print("total fees are: {}".format(fee))
            print("final profit = {}".format(profits - fee))


            print("OH TOTAL FEES ARE: {}".format(oh_counter * self.fees))


        gross = profits * leverage
        net = profits - self.fees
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
        }
        return prices_logged, general_start_time, general_end_time
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics



# ANH=  ANH(fees=0)
# while True:
#     print(ANH.get_last_minute_close_price('APT_USDT'))
#     time.sleep(10)

