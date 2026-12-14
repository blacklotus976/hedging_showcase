import ccxt
import time
import pandas as pd
from datetime import datetime
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.extras.extraDB import databaseBearbeiten as db
from Futures_Statistics.Tests.BackTesting.ANH_stuff import evaluationCollection as eval
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from functools import wraps
def memoize(func):
    cache = {}
    @wraps(func)
    def wrapper(*args, **kwards):
        key = str(args) + str(kwards)

        if key not in cache:
            cache[key] = func(*args, **kwards)

        return cache[key]
    return wrapper


"""TEXT LOGS CONFIGURATIONS"""
log_file = "../results.txt"
signal_log_file = "../signals.txt"
nesto_file = "../nesto.txt"
def create_trade_log_file(filename, comment):
    # Create or overwrite the log file with the header
    with open(filename, 'w') as file:
        file.write("Comment: "+comment+'\n\n\n')
        file.write("tradeId | open_price | time_open | time_close | targets | highest_target_hit | takeouts | final profit -- no fees\n")
        file.write("----------------------------------------------------------------------------------------\n")
def add_SIBEN_rade_log_entry(filename, trade_id, open_price, time_open, time_close, targets, highest_target_hit, takeouts, final_profit):
    with open(filename, 'a') as file:
        file.write(f"{trade_id:<8} | {open_price:<5} | {time_open:<9} | {time_close:<10} | {targets} | {highest_target_hit} | {takeouts} | {final_profit}%\n")

def add_trade_log_entry(filename, tradeId, open_price, time_open, time_close, targets, highest_target_hit, takeouts, final_profit):
    # Append a new entry to the log file
    with open(filename, 'a') as file:
        file.write(f"{tradeId:<8} | {open_price:<5} | {time_open:<9} | {time_close:<10} | {targets} | {highest_target_hit} | {takeouts} | {final_profit}%\n")


def nesto_logs_massive_backTests(filename, coin, gross, net, fees, leverage, minD, minP):

    # Append a new entry to the log file
    with open(filename, 'a') as file:
        file.write(f"COIN:{coin}: Results: --lev:{leverage}--minp:{minP}--minD:{minD}--->Gross:{gross}--Net:{net}--fees:{fees}\n")

def create_signal_log_file(filename):
    with open(filename, 'w') as file:
        file.write("signalId | open_price | stop_loss | targets | takeouts | time_open\n")
        file.write("----------------------------------------------------------------------------------------\n")

def add_signal_log_entry(filename, signal, signalId, takeouts):
    # Append a new entry to the log file
    with open(filename, 'a') as file:
        file.write(f"{signalId} | {signal['entry']} | {signal['stoploss']} | {signal['targets']} | {takeouts} | {signal['time_open']} \n")









'''price configuration -> open, close, middle ((high + low)/2), op_middle ((open+close)/2), random (unsupported yet)'''
price_config = 'op_middle'

'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)  # Show all rows
pd.set_option('display.max_columns', None)  # Show all columns
pd.set_option('display.width', None)  # Ensure that each row will be displayed fully
pd.set_option('display.colheader_justify', 'left')  # Left-align column headers
pd.set_option('display.precision', 7)  # Set precision for floating-point numbers

'''global static variables -- change manually per run or call from other file the exportable function with other parameters'''
'''SET COIN TO CHECK'''
COIN = 'BTC/USDT'
'''SET THE WANTED LEVERAGE'''
LEVERAGE = 10
'''TIME_INTERVAL TO CHECK'''
START_DATE = '2024-07-15'
END_DATE = '2024-07-21'
'''EXCHANGE TO OPERATE ON'''
EXCHANGE = 'bybit'
'''SET FEE ACCORDING TO DESIRED EXCHANGE'''
FEES = (0.01) * LEVERAGE * 2
'''SET MAX PROFIT DESIRED'''
MIN_PROFIT = 3
'''TIME ACCURACY WANTED : TIMEFRAME'''
TIMEFRAME = '1m'


'''EXCHANGE DECLARATION'''
exchange_class = getattr(ccxt, EXCHANGE )
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})

#TODO: complete run, add quick_run (no prints), add print_all_signals_found-- in lkogs add retracement index
class SIBA_backTest:
    def __init__(self, symbol, leverage, logic_to_use, exchange, minProfit, minDistance, priceConfig, fees):
        self.evaluation_strategy = logic_to_use
        self.logic = logic_to_use
        self.priceConfig = priceConfig
        self.symbol = symbol
        self.leverage = leverage
        self.fees =fees
        self.minProfit = minProfit
        self.minDistance = minDistance
        self.exchange = exchange
        if type(exchange) == type(str):
            exchange_class = getattr(ccxt, self.exchange)
            self.exchange = exchange_class({
                'enableRateLimit': True,  # required by the Manual
            })
        self.evalService = eval.targetEvaluationlgorithmsCollection(self.exchange, self.symbol, self.leverage, self.priceConfig)

    @memoize
    def run_bakcTest(self, candles):

        # Create the trade log file (run this only once to create the file)

        start_timer = time.time()
        print("begann backTesting, please be patient")
        print("the Back test will happen over {} prices".format(len(candles)))
        takeouts = [100,0,0,0]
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
        opened_hedge = False
        counter = 0
        long = False
        short = False
        for candle in candles:

            if candle == candles[len(candles)-1]:
                print("out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break
            if self.priceConfig != 'manual':

                timestamp, o, h, l, c, v = candle

                '''price configuration -> open, close, middle, op_middle , random (unsupported yet)'''
                if self.priceConfig == 'op_middle':
                    price = (o + c) / 2
                elif self.priceConfig == 'open':
                    price = o
                elif self.priceConfig == 'close':
                    price = c
                elif self.priceConfig == 'middle':
                    price = (h + l) / 2
                elif self.priceConfig == 'adapt':
                    if long:
                        price = h
                        continue
                    if short:
                        price = l
                        continue
                    if not opened_hedge:
                        price = (h + l) / 2
                else:
                    exit("Bad Request, unsupported price configuration")
            else:
                price, timestamp = candle


            if opened_hedge == False:
                print(f"checking trade no.:{counter+1}")
                entry_timestamp = timestamp
                #print("searching targets")
                time_temp_start = time.time()
                targets = self.evalService.find_targets_parallel(logic=self.logic,minDistance=self.minDistance,minProfit= self.minProfit,time_now=timestamp/1000)
                #print(f"targets found: {targets} after {time.time() - time_temp_start} seconds")

                open_price = float(price)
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
                result = [0, 0, 0, 0, 0]
                continue

            else:

                current_price = float(price)
                pnl = (current_price - open_price) / open_price * 100 * self.leverage

                if pnl > targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'LONG')
                    signal = {'entry':current_price, 'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]], 'stoploss':open_price}
                    print(f"signal found : {signal}")



                    entry_price = current_price
                    sl_price = open_price
                    long = True
                    opened = True
                    continue
                if pnl < -targets[0] and not opened:

                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'SHORT')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price}
                    print(f"signal found : {signal}")

                    #log signalllfsfjpsoefjposejfopsjef

                    entry_price = current_price
                    sl_price = open_price
                    short = True
                    opened = True
                    continue

                if opened:
                    if long:

                        if current_price < sl_price:

                            if sl_price >= entry_price:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0]= 1

                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0] = 1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            add_trade_log_entry(log_file, counter, open_price,
                                                datetime.utcfromtimestamp(entry_timestamp/1000).strftime('%Y-%m-%d %H:%M:%S'),
                                                datetime.utcfromtimestamp(timestamp/1000).strftime('%Y-%m-%d %H:%M:%S'), targets,
                                                result, takeouts, profit)

                            opened = False
                            long = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl >= targets[1] and pnl < targets[2]:
                            if not ltp1:
                                #print("target 1 hit")
                                ltp1 = True
                                realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                result[1] = 1
                                continue

                        if pnl >= targets[2] and pnl < targets[3]:
                            if not ltp2:
                                #print("target 2 hit")
                                ltp2 = True
                                if not ltp1:
                                    ltp1 = True
                                    result[1] = 1
                                    result[2] = 1
                                    realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (
                                                pnl - targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue

                                result[2] = 1
                                realizing = takeouts[1] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl >= targets[3] and pnl < targets[4]:
                            if not ltp3:
                                #print("target 3 hit")
                                ltp3 = True
                                result[3] = 1
                                realizing = takeouts[2] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing
                                sl_price = prices_targets[2]
                                continue

                        if pnl >= targets[4]:
                            if not ltp4:
                                #print("target 4 hit")
                                ltp4 = True
                                result[4] = 1
                                realizing = takeouts[3] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                long = False
                                opened_hedge = False

                                add_trade_log_entry(log_file, counter, open_price,
                                                    datetime.utcfromtimestamp(entry_timestamp/1000).strftime(
                                                        '%Y-%m-%d %H:%M:%S'),
                                                    datetime.utcfromtimestamp(timestamp/1000).strftime('%Y-%m-%d %H:%M:%S'),
                                                    targets,
                                                    result, takeouts, profit)

                                continue

                    if short:

                        if current_price > sl_price:

                            if sl_price <= entry_price:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0] = 1
                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0]=1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            add_trade_log_entry(log_file, counter, open_price,
                                                datetime.utcfromtimestamp(entry_timestamp/1000).strftime(
                                                    '%Y-%m-%d %H:%M:%S'),
                                                datetime.utcfromtimestamp(timestamp/1000).strftime('%Y-%m-%d %H:%M:%S'),
                                                targets,
                                                result, takeouts, profit)

                            opened = False
                            short = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl <= -targets[1] and pnl > -targets[2]:
                            if not stp1:
                                #print("target 1 hit")
                                stp1 = True
                                result[1] = 1
                                realizing = - takeouts[0] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                continue

                        if pnl <= -targets[2] and pnl > -targets[3]:
                            if not stp2:
                                #print("target 2 hit")
                                stp2 = True
                                if not stp1:
                                    result[1] =1
                                    result[2] = 1
                                    stp1 = True
                                    realizing = (-takeouts[1] - takeouts[2]) / 100 * trading_amount * (
                                                pnl + targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue
                                stp2 = True
                                result[2] = 1
                                realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl <= -targets[3] and pnl < -targets[4]:
                            if not stp3:
                                #print("target 3 hit")
                                stp3 = True
                                result[3] = 1
                                realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing

                                sl_price = prices_targets[2]
                                continue

                        if pnl <= -targets[4]:
                            if not stp4:
                                #print("target 4 hit")
                                stp4 = True
                                result[4] = 1
                                realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                short = False

                                add_trade_log_entry(log_file, counter, open_price,
                                                    datetime.utcfromtimestamp(entry_timestamp / 1000).strftime(
                                                        '%Y-%m-%d %H:%M:%S'),
                                                    datetime.utcfromtimestamp(timestamp / 1000).strftime(
                                                        '%Y-%m-%d %H:%M:%S'),
                                                    targets,
                                                    result, takeouts, profit)

                                opened_hedge = False
                                continue


        net = total_profit - counter* self.fees
        duration = time.time() - start_timer
        print(f"BackTest is now completed. TET (total elapsed time) -> {duration}. Proceeding to show results, don't forget to text your .txt file")
        return net, total_profit, counter* self.fees, counter

    @memoize
    def run_bakcTest_nologs(self, candles):

        # Create the trade log file (run this only once to create the file)

        start_timer = time.time()
        # print("begann backTesting, please be patient")
        # print("the Back test will happen over {} prices".format(len(candles)))
        takeouts = [100, 0, 0, 0]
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
        opened_hedge = False
        counter = 0
        long = False
        short = False
        for candle in candles:

            if candle == candles[len(candles) - 1]:
                print(
                    "out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break
            if self.priceConfig != 'manual':

                timestamp, o, h, l, c, v = candle

                '''price configuration -> open, close, middle, op_middle , random (unsupported yet)'''
                if self.priceConfig == 'op_middle':
                    price = (o + c) / 2
                elif self.priceConfig == 'open':
                    price = o
                elif self.priceConfig == 'close':
                    price = c
                elif self.priceConfig == 'middle':
                    price = (h + l) / 2
                elif self.priceConfig == 'adapt':
                    if long:
                        price = h
                        continue
                    if short:
                        price = l
                        continue
                    if not opened_hedge:
                        price = (h + l) / 2
                else:
                    exit("Bad Request, unsupported price configuration")
            else:
                price, timestamp = candle

            if opened_hedge == False:
                # print(f"checking trade no.:{counter + 1}")
                entry_timestamp = timestamp
                # print("searching targets")
                time_temp_start = time.time()
                targets = self.evalService.find_targets_parallel(logic=self.logic, minDistance=self.minDistance, minProfit=self.minProfit, time_now=timestamp / 1000)
                # print(f"targets found: {targets} after {time.time() - time_temp_start} seconds")

                open_price = float(price)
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
                result = [0, 0, 0, 0, 0]
                continue

            else:

                current_price = float(price)
                pnl = (current_price - open_price) / open_price * 100 * self.leverage

                if pnl > targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'LONG')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price}
                    #print(f"signal found : {signal}")

                    entry_price = current_price
                    sl_price = open_price
                    long = True
                    opened = True
                    continue
                if pnl < -targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'SHORT')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price}
                    #print(f"signal found : {signal}")

                    # log signalllfsfjpsoefjposejfopsjef

                    entry_price = current_price
                    sl_price = open_price
                    short = True
                    opened = True
                    continue

                if opened:
                    if long:

                        if current_price < sl_price:

                            if sl_price >= entry_price:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0] = 1

                                success += 1
                                # print("good sl hit")
                            else:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0] = 1
                                fail += 1
                                # print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            # add_trade_log_entry(log_file, counter, open_price,
                            #                     datetime.utcfromtimestamp(entry_timestamp / 1000).strftime(
                            #                         '%Y-%m-%d %H:%M:%S'),
                            #                     datetime.utcfromtimestamp(timestamp / 1000).strftime(
                            #                         '%Y-%m-%d %H:%M:%S'), targets,
                            #                     result, takeouts, profit)

                            opened = False
                            long = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl >= targets[1] and pnl < targets[2]:
                            if not ltp1:
                                # print("target 1 hit")
                                ltp1 = True
                                realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                result[1] = 1
                                continue

                        if pnl >= targets[2] and pnl < targets[3]:
                            if not ltp2:
                                # print("target 2 hit")
                                ltp2 = True
                                if not ltp1:
                                    ltp1 = True
                                    result[1] = 1
                                    result[2] = 1
                                    realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (
                                            pnl - targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue

                                result[2] = 1
                                realizing = takeouts[1] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl >= targets[3] and pnl < targets[4]:
                            if not ltp3:
                                # print("target 3 hit")
                                ltp3 = True
                                result[3] = 1
                                realizing = takeouts[2] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing
                                sl_price = prices_targets[2]
                                continue

                        if pnl >= targets[4]:
                            if not ltp4:
                                # print("target 4 hit")
                                ltp4 = True
                                result[4] = 1
                                realizing = takeouts[3] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                long = False
                                opened_hedge = False

                                # add_trade_log_entry(log_file, counter, open_price,
                                #                     datetime.utcfromtimestamp(entry_timestamp / 1000).strftime(
                                #                         '%Y-%m-%d %H:%M:%S'),
                                #                     datetime.utcfromtimestamp(timestamp / 1000).strftime(
                                #                         '%Y-%m-%d %H:%M:%S'),
                                #                     targets,
                                #                     result, takeouts, profit)

                                continue

                    if short:

                        if current_price > sl_price:

                            if sl_price <= entry_price:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0] = 1
                                success += 1
                                # print("good sl hit")
                            else:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0] = 1
                                fail += 1
                                # print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            # add_trade_log_entry(log_file, counter, open_price,
                            #                     datetime.utcfromtimestamp(entry_timestamp / 1000).strftime(
                            #                         '%Y-%m-%d %H:%M:%S'),
                            #                     datetime.utcfromtimestamp(timestamp / 1000).strftime(
                            #                         '%Y-%m-%d %H:%M:%S'),
                            #                     targets,
                            #                     result, takeouts, profit)

                            opened = False
                            short = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl <= -targets[1] and pnl > -targets[2]:
                            if not stp1:
                                # print("target 1 hit")
                                stp1 = True
                                result[1] = 1
                                realizing = - takeouts[0] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                continue

                        if pnl <= -targets[2] and pnl > -targets[3]:
                            if not stp2:
                                # print("target 2 hit")
                                stp2 = True
                                if not stp1:
                                    result[1] = 1
                                    result[2] = 1
                                    stp1 = True
                                    realizing = (-takeouts[1] - takeouts[2]) / 100 * trading_amount * (
                                            pnl + targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue
                                stp2 = True
                                result[2] = 1
                                realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl <= -targets[3] and pnl < -targets[4]:
                            if not stp3:
                                # print("target 3 hit")
                                stp3 = True
                                result[3] = 1
                                realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing

                                sl_price = prices_targets[2]
                                continue

                        if pnl <= -targets[4]:
                            if not stp4:
                                # print("target 4 hit")
                                stp4 = True
                                result[4] = 1
                                realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                short = False

                                # add_trade_log_entry(log_file, counter, open_price,
                                #                     datetime.utcfromtimestamp(entry_timestamp / 1000).strftime(
                                #                         '%Y-%m-%d %H:%M:%S'),
                                #                     datetime.utcfromtimestamp(timestamp / 1000).strftime(
                                #                         '%Y-%m-%d %H:%M:%S'),
                                #                     targets,
                                #                     result, takeouts, profit)

                                opened_hedge = False
                                continue

        net = total_profit - counter * self.fees
        duration = time.time() - start_timer
        # print(
        #     f"BackTest is now completed. TET (total elapsed time) -> {duration}. Proceeding to show results, don't forget to text your .txt file")
        nesto_logs_massive_backTests(nesto_file,  self.symbol, total_profit, net, counter*self.fees, self.leverage, self.minDistance, self.minProfit)
        return net, total_profit, counter * self.fees, counter

    @memoize
    def run_bakcTest_strictlyPrices(self, pricesCollection):

        # Create the trade log file (run this only once to create the file)

        start_timer = time.time()
        print("begann backTesting, please be patient")
        print("the Back test will happen over {} prices".format(len(pricesCollection)))
        takeouts = [75,25,0,0]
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
        opened_hedge = False
        counter = 0
        long = False
        short = False
        for price_and_time in pricesCollection:

            if price_and_time == pricesCollection[len(pricesCollection)-1]:
                print("out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break

            price, timestamp = price_and_time
            price = float(price)

            if opened_hedge == False:
                print(f"checking trade no.:{counter+1}")
                entry_timestamp = timestamp
                #print("searching targets")
                time_temp_start = time.time()
                time_now = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')

                # Convert datetime object to Unix timestamp
                timestamp_unix = int(time.mktime(time_now.timetuple()))
                targets = self.evalService.find_targets(logic=self.logic,minDistance=self.minDistance,minProfit= self.minProfit,time_now=timestamp_unix)
                #print(f"targets found: {targets} after {time.time() - time_temp_start} seconds")

                open_price = float(price)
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
                result = [0, 0, 0, 0, 0]
                continue

            else:

                current_price = float(price)
                pnl = (current_price - open_price) / open_price * 100 * self.leverage

                if pnl > targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'LONG')
                    signal = {'entry':current_price, 'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]], 'stoploss':open_price}
                    print(f"signal found : {signal}")



                    entry_price = current_price
                    sl_price = open_price
                    long = True
                    opened = True
                    continue
                if pnl < -targets[0] and not opened:

                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'SHORT')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price}
                    print(f"signal found : {signal}")

                    #log signalllfsfjpsoefjposejfopsjef

                    entry_price = current_price
                    sl_price = open_price
                    short = True
                    opened = True
                    continue

                if opened:
                    if long:

                        if current_price < sl_price:

                            if sl_price >= entry_price:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0]= 1

                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0] = 1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            add_trade_log_entry(log_file, counter, open_price,
                                                entry_timestamp,
                                                timestamp,
                                                targets,
                                                result, takeouts, profit)

                            opened = False
                            long = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl >= targets[1] and pnl < targets[2]:
                            if not ltp1:
                                #print("target 1 hit")
                                ltp1 = True
                                realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                result[1] = 1
                                continue

                        if pnl >= targets[2] and pnl < targets[3]:
                            if not ltp2:
                                #print("target 2 hit")
                                ltp2 = True
                                if not ltp1:
                                    ltp1 = True
                                    result[1] = 1
                                    result[2] = 1
                                    realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (
                                                pnl - targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue

                                result[2] = 1
                                realizing = takeouts[1] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl >= targets[3] and pnl < targets[4]:
                            if not ltp3:
                                #print("target 3 hit")
                                ltp3 = True
                                result[3] = 1
                                realizing = takeouts[2] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing
                                sl_price = prices_targets[2]
                                continue

                        if pnl >= targets[4]:
                            if not ltp4:
                                #print("target 4 hit")
                                ltp4 = True
                                result[4] = 1
                                realizing = takeouts[3] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                long = False
                                opened_hedge = False

                                add_trade_log_entry(log_file, counter, open_price,
                                                    entry_timestamp,
                                                    timestamp,
                                                    targets,
                                                    result, takeouts, profit)

                                continue

                    if short:

                        if current_price > sl_price:

                            if sl_price <= entry_price:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0] = 1
                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0]=1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            add_trade_log_entry(log_file, counter, open_price,
                                                entry_timestamp,
                                                timestamp,
                                                targets,
                                                result, takeouts, profit)

                            opened = False
                            short = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl <= -targets[1] and pnl > -targets[2]:
                            if not stp1:
                                #print("target 1 hit")
                                stp1 = True
                                result[1] = 1
                                realizing = - takeouts[0] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                continue

                        if pnl <= -targets[2] and pnl > -targets[3]:
                            if not stp2:
                                #print("target 2 hit")
                                stp2 = True
                                if not stp1:
                                    result[1] =1
                                    result[2] = 1
                                    stp1 = True
                                    realizing = (-takeouts[1] - takeouts[2]) / 100 * trading_amount * (
                                                pnl + targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue
                                stp2 = True
                                result[2] = 1
                                realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl <= -targets[3] and pnl < -targets[4]:
                            if not stp3:
                                #print("target 3 hit")
                                stp3 = True
                                result[3] = 1
                                realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing

                                sl_price = prices_targets[2]
                                continue

                        if pnl <= -targets[4]:
                            if not stp4:
                                #print("target 4 hit")
                                stp4 = True
                                result[4] = 1
                                realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                short = False

                                add_trade_log_entry(log_file, counter, open_price,
                                                    entry_timestamp,
                                                    timestamp,
                                                    targets,
                                                    result, takeouts, profit)

                                opened_hedge = False
                                continue


        net = total_profit - counter* self.fees
        duration = time.time() - start_timer
        print(f"BackTest is now completed. TET (total elapsed time) -> {duration}. Proceeding to show results, don't forget to text your .txt file")
        return net, total_profit, counter* self.fees, counter

    @memoize
    def run_bakcTest_strictlyPrices_nologs(self, pricesCollection):

        # Create the trade log file (run this only once to create the file)

        start_timer = time.time()
        print("begann backTesting, please be patient")
        print("the Back test will happen over {} prices".format(len(pricesCollection)))
        takeouts = [75,25,0,0]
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
        opened_hedge = False
        counter = 0
        long = False
        short = False
        for price_and_time in pricesCollection:

            if price_and_time == pricesCollection[len(pricesCollection)-1]:
                print("out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break

            price, timestamp = price_and_time
            price = float(price)

            if opened_hedge == False:
                print(f"checking trade no.:{counter+1}")
                entry_timestamp = timestamp
                #print("searching targets")
                time_temp_start = time.time()
                time_now = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')

                # Convert datetime object to Unix timestamp
                timestamp_unix = int(time.mktime(time_now.timetuple()))
                targets = self.evalService.find_targets(logic=self.logic,minDistance=self.minDistance,minProfit= self.minProfit,time_now=timestamp_unix)
                #print(f"targets found: {targets} after {time.time() - time_temp_start} seconds")

                open_price = float(price)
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
                result = [0, 0, 0, 0, 0]
                continue

            else:

                current_price = float(price)
                pnl = (current_price - open_price) / open_price * 100 * self.leverage

                if pnl > targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'LONG')
                    signal = {'entry':current_price, 'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]], 'stoploss':open_price}
                    print(f"signal found : {signal}")



                    entry_price = current_price
                    sl_price = open_price
                    long = True
                    opened = True
                    continue
                if pnl < -targets[0] and not opened:

                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'SHORT')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price}
                    print(f"signal found : {signal}")

                    #log signalllfsfjpsoefjposejfopsjef

                    entry_price = current_price
                    sl_price = open_price
                    short = True
                    opened = True
                    continue

                if opened:
                    if long:

                        if current_price < sl_price:

                            if sl_price >= entry_price:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0]= 1

                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = trading_amount * (pnl - targets[0]) / 100
                                result[0] = 1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            # add_trade_log_entry(log_file, counter, open_price,
                            #                     entry_timestamp,
                            #                     timestamp,
                            #                     targets,
                            #                     result, takeouts, profit)

                            opened = False
                            long = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl >= targets[1] and pnl < targets[2]:
                            if not ltp1:
                                #print("target 1 hit")
                                ltp1 = True
                                realizing = takeouts[0] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                result[1] = 1
                                continue

                        if pnl >= targets[2] and pnl < targets[3]:
                            if not ltp2:
                                #print("target 2 hit")
                                ltp2 = True
                                if not ltp1:
                                    ltp1 = True
                                    result[1] = 1
                                    result[2] = 1
                                    realizing = (takeouts[1] + takeouts[2]) / 100 * trading_amount * (
                                                pnl - targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue

                                result[2] = 1
                                realizing = takeouts[1] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl >= targets[3] and pnl < targets[4]:
                            if not ltp3:
                                #print("target 3 hit")
                                ltp3 = True
                                result[3] = 1
                                realizing = takeouts[2] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing
                                sl_price = prices_targets[2]
                                continue

                        if pnl >= targets[4]:
                            if not ltp4:
                                #print("target 4 hit")
                                ltp4 = True
                                result[4] = 1
                                realizing = takeouts[3] / 100 * trading_amount * (pnl - targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                long = False
                                opened_hedge = False

                                # add_trade_log_entry(log_file, counter, open_price,
                                #                     entry_timestamp,
                                #                     timestamp,
                                #                     targets,
                                #                     result, takeouts, profit)

                                continue

                    if short:

                        if current_price > sl_price:

                            if sl_price <= entry_price:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0] = 1
                                success += 1
                                #print("good sl hit")
                            else:
                                realizing = - trading_amount * (pnl + targets[0]) / 100
                                result[0]=1
                                fail += 1
                                #print("sl hit")

                            profit = profit + realizing
                            total_profit = total_profit + profit

                            # add_trade_log_entry(log_file, counter, open_price,
                            #                     entry_timestamp,
                            #                     timestamp,
                            #                     targets,
                            #                     result, takeouts, profit)

                            opened = False
                            short = False
                            opened_hedge = False

                            continue

                        # check targets
                        if pnl <= -targets[1] and pnl > -targets[2]:
                            if not stp1:
                                #print("target 1 hit")
                                stp1 = True
                                result[1] = 1
                                realizing = - takeouts[0] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[0]
                                profit = profit + realizing
                                sl_price = entry_price
                                continue

                        if pnl <= -targets[2] and pnl > -targets[3]:
                            if not stp2:
                                #print("target 2 hit")
                                stp2 = True
                                if not stp1:
                                    result[1] =1
                                    result[2] = 1
                                    stp1 = True
                                    realizing = (-takeouts[1] - takeouts[2]) / 100 * trading_amount * (
                                                pnl + targets[0]) / 100
                                    trading_amount = trading_amount - takeouts[1] - takeouts[2]
                                    profit = profit + realizing
                                    sl_price = prices_targets[1]
                                    continue
                                stp2 = True
                                result[2] = 1
                                realizing = -takeouts[1] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[1]
                                profit = profit + realizing
                                sl_price = prices_targets[1]
                                continue

                        if pnl <= -targets[3] and pnl < -targets[4]:
                            if not stp3:
                                #print("target 3 hit")
                                stp3 = True
                                result[3] = 1
                                realizing = -takeouts[2] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[2]
                                profit = profit + realizing

                                sl_price = prices_targets[2]
                                continue

                        if pnl <= -targets[4]:
                            if not stp4:
                                #print("target 4 hit")
                                stp4 = True
                                result[4] = 1
                                realizing = -takeouts[3] / 100 * trading_amount * (pnl + targets[0]) / 100
                                trading_amount = trading_amount - takeouts[3]
                                profit = profit + realizing
                                total_profit = total_profit + profit
                                opened = False
                                short = False

                                # add_trade_log_entry(log_file, counter, open_price,
                                #                     entry_timestamp,
                                #                     timestamp,
                                #                     targets,
                                #                     result, takeouts, profit)

                                opened_hedge = False
                                continue


        net = total_profit - counter* self.fees
        duration = time.time() - start_timer
        print(f"BackTest is now completed. TET (total elapsed time) -> {duration}. Proceeding to show results, don't forget to text your .txt file")
        return net, total_profit, counter* self.fees, counter

    @memoize
    def runTest_SIBEN(self, pricesCollection, takeouts):
        print("begann")

        # GENERAL INITIALIZATIONS
        siba_counter = 0
        siba = False  # -> use to set it opened
        siba_dir = "not opened yet"  # / "LONG" / "SHORT"
        siba1 = False  # ->target1 --used for distinction
        siba2 = False  # ->target2 --used for distinction
        siba3 = False  # ->target3 --used for distinction
        siba4 = False  # ->target4 --used for distinction
        siba_entry = None  # -> keeps entry pnl
        siba_open_time = None
        siba_close_time = None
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


        for i, price_candle in enumerate(pricesCollection):
            #print(f"checking price/candle no: {i}")
            if price_candle == pricesCollection[len(pricesCollection) - 1]:
                print(
                    "out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break

            if self.priceConfig != 'manual':
                """here price acts like a candle"""
                timestamp, o, h, l, c, v = price_candle

                '''price configuration -> open, close, middle, op_middle , random (unsupported yet)'''
                if self.priceConfig == 'op_middle':
                    price = (o + c) / 2
                elif self.priceConfig == 'open':
                    price = o
                elif self.priceConfig == 'close':
                    price = c
                elif self.priceConfig == 'middle':
                    price = (h + l) / 2
                elif self.priceConfig == 'adapt':
                    if siba_dir == 'LONG':
                        price = h
                        continue
                    if siba_dir == 'SHORT':
                        price = l
                        continue
                    if not opened_hedge:
                        price = (h + l) / 2
                else:
                    exit("Bad Request, unsupported price configuration")
            else:
                price, timestamp = price_candle
            # if oh_opened_hedge == True:
            #     print("in oh")
            #
            #     oh_counter = oh_counter + 1
            #     current_price = float(price)
            #     oh_amount = 100
            #     pnl = (current_price - open_price) / open_price * 100 * self.leverage
            #     first_Target_flag = False
            #     second_Target_flag = False
            #     while abs(pnl) > targets[3]:
            #         current_price = float(price)
            #         pnl = (current_price - open_price) / open_price * 100 * self.leverage
            #         if abs(pnl) >= targets[4] + 5 and first_Target_flag == False:
            #             first_Target_flag = True
            #         if abs(pnl) >= targets[4] + 10 and second_Target_flag == False:
            #             second_Target_flag = True
            #             break
            #     if oh_opened_hedge:
            #         if not first_Target_flag:
            #             # print("THIS OH WON NOTHING")
            #             oh_opened_hedge = False
            #         oh_opened_hedge = False

            if opened_hedge == False:

                if self.priceConfig == 'manual':
                    time_now = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                    time_now = int(time.mktime(time_now.timetuple()))
                else:
                    time_now = timestamp
                    #print("calculaating targets")
                targets = self.evalService.find_targets(logic=self.logic, minDistance=self.minDistance, minProfit=self.minProfit, time_now=time_now)
                siba_targets = [targets[1]-targets[0], targets[2]-targets[0], targets[3]-targets[0], targets[4]-targets[0]]
                #print(f"checking counter no: {cases_counter} with targets {targets}")
                siba_dir = "not opened yet"
                siba_trading_amount_left = 100
                siba = False

                siba1 = False
                siba2 = False
                siba3 = False
                siba4 = False
                siba_entry = None
                siba_sl = None
                siba_open_time = None
                siba_close_time = None
                result = [0, 0, 0, 0, 0]
                siba_profit = 0
                siba_takeouts = takeouts
                siba_takeouts_amount = 100

                now = datetime.now()
                current_time = now.strftime("%H:%M:%S")
                #print(current_time)
                cases_counter += 1
                open_price = float(price)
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

                current_price = float(price)

                pnl = (current_price - open_price) / open_price * 100 * self.leverage

                if pnl > 0:

                    """Closing SHORT SIBA --stop-loss"""
                    if siba and siba_dir == 'SHORT':
                        siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts_amount / 100
                        total_siba = total_siba + siba_profit
                        siba = False
                        result[0]=1
                        if self.priceConfig == 'manual':
                            siba_close_time = timestamp
                        else:
                            siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                        add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time, siba_targets, result, siba_takeouts, siba_profit)


                    if stp1 == True:
                        returns_to_open_counter += 1
                        opened_hedge = False  # we are about to close this trade
                        continue

                    if stp2 == True:
                        returns_to_open_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew
                        continue

                    if pnl < targets[0]:
                        """ CLOSING SIBA AFTER HITTING FIRST TARGET --retraces to open """
                        if siba and siba_dir == 'LONG' and siba1:
                            siba = False
                            result[0] = 1
                            siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                            total_siba = total_siba + siba_profit
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)

                        """CASE WHERE WE FORCE STOP IF ABOVE STATEMENT FAILED """
                        if ltp3 == True:
                            if siba:

                                siba = False
                                if pnl > 0:
                                    force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                else:
                                    force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100

                                total_siba = total_siba + force_realizing
                                returns_to_1_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            continue

                    if pnl > targets[0] and pnl < targets[1]:  # register first target and check if second was achieved (eea close)
                        """CLOSING SIBA AFTER HITTING SECOND` TARGET --retraces to first """
                        if siba and siba_dir == 'LONG' and siba2:
                            siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                            siba = False
                            result[0] = 1
                            total_siba = total_siba + siba_profit
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)

                        """OPENING SIBA WITH LONG DIRECTION """
                        if siba == False and siba_dir == "not opened yet":
                            # initialize and print signal -> logging purposes
                            siba_dir = 'LONG'
                            siba = True
                            if self.priceConfig == 'manual' :siba_open_time = timestamp
                            else: siba_open_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            siba_counter+=1
                            siba_sl = 0
                            siba_entry = current_price

                        """EEA CLOSES ENH, FORCE CLOSING SIBA IF STILL OPEN"""
                        if ltp4 == True:  # and pnl<=7.5:  # eea close
                            if siba:
                                siba = False
                                if pnl > 0:
                                    force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                else:
                                    force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100
                                siba_profit = siba_profit + force_realizing
                                total_siba = total_siba + force_realizing
                                returns_to_2_counter += 1
                                if self.priceConfig == 'manual':
                                    siba_close_time = timestamp
                                else:
                                    siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime(
                                        '%Y-%m-%d %H:%M:%S')
                                add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                    siba_targets, result, siba_takeouts, siba_profit)

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            continue

                        if ltp1 == False:
                            ltp1 = True  # target hit
                            continue

                    if pnl > targets[1] and pnl < targets[2]:
                        """SIBA CLOSES AFTER RETURNING TO SECOND AFTER HITTING THIRD TARGET"""
                        if siba and siba_dir == 'LONG' and siba3:
                            siba_profit = siba_profit + siba_trading_amount_left * (pnl - targets[0]) / 100
                            siba = False
                            result[0] = 1
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)

                            total_siba = total_siba + siba_profit

                        """SIBA HITS TARGET"""
                        if siba and siba1 == False and siba_dir == 'LONG':
                            siba1 = True
                            siba_sl = targets[0]
                            siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[0] / 100
                            result[1] = 1
                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]

                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                continue

                            else:
                                ltp2 = True  # target hit
                                continue

                    if pnl > targets[2] and pnl < targets[3]:
                        """HITTING SIBA SECOND TARGET"""
                        if siba and siba2 == False and siba_dir == 'LONG':
                            siba2 = True
                            siba_sl = targets[1]
                            siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[1] / 100
                            result[2] = 1
                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]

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

                    if pnl >= targets[3] and pnl <= targets[4]:
                        """HITTING THIRD SIBA TARGET"""
                        if siba and siba3 == False and siba_dir == 'LONG':
                            siba3 = True
                            siba_sl = targets[3]
                            siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[2] / 100
                            result[3] = 1
                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]

                        if ltp4 == False:
                            ltp4 = True  # target hit
                            continue

                    """SIBA ACING EVERYTHING"""
                    if pnl >= targets[4]:  # worst case, f it we roll failled miserably
                        if siba4 == False and siba_dir == 'LONG':
                            siba4 = True
                            siba_sl = targets[4]
                            siba_profit = siba_profit + (pnl - targets[0]) * siba_takeouts[3] / 100
                            result[4] = 1
                            siba = False
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time=datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)

                            total_siba = total_siba + siba_profit

                        extreme_cases_counter += 1
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue

                if pnl < 0:
                    """SIBA LONG STOP-LOSS"""
                    if siba and siba_dir == 'LONG':
                        siba_profit = siba_profit + (pnl - targets[0]) * siba_trading_amount_left / 100
                        total_siba = total_siba + siba_profit
                        siba = False
                        result[0]=0
                        if self.priceConfig == 'manual':
                            siba_close_time = timestamp
                        else:
                            siba_close_time=datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                        add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time, siba_targets, result, siba_takeouts, siba_profit)


                    """SIBA SHORT RETRACING TO OPEN"""
                    if pnl > -targets[0]:
                        if siba and siba_dir == 'SHORT' and siba1:
                            siba = False
                            total_siba = total_siba + siba_profit
                            result[0] = 1
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time=datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)


                    if ltp1 == True:  # position has wins from long and eea closes us
                        returns_to_open_counter += 1
                        opened_hedge = False  # we are about to close this trade
                        continue

                    if ltp2 == True:

                        returns_to_open_counter += 1
                        opened_hedge = False  # set itto false, as we closed and it needs to open anew

                        continue

                    """OPENING SIBA SHORT"""
                    if pnl < -targets[0] and pnl > -targets[1]:
                        if siba == False and siba_dir == "not opened yet":
                            siba_dir = 'SHORT'
                            siba_sl = 0
                            siba = True
                            siba_counter +=1
                            siba_entry = current_price
                            if self.priceConfig == 'manual' :siba_open_time = timestamp
                            else: siba_open_time=datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            siba_entry = current_price

                        """SIBA RETURNS TO FIRST TARGET --SHORT"""
                        if siba and siba_dir == 'SHORT' and siba2:
                            siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                            siba = False
                            result[0]=1
                            if self.priceConfig == 'manual':
                                siba_close_time = timestamp
                            else:
                                siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S')
                            add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                siba_targets, result, siba_takeouts, siba_profit)

                            total_siba = total_siba + siba_profit

                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            if siba:
                                siba = False
                                if pnl > 0:
                                    force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                else:
                                    force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100

                                total_siba = total_siba + force_realizing
                                siba_profit = siba_profit +force_realizing
                                result[0] = 1
                                if self.priceConfig == 'manual':
                                    siba_close_time = timestamp
                                else:
                                    siba_close_time = datetime.utcfromtimestamp(timestamp / 1000).strftime(
                                        '%Y-%m-%d %H:%M:%S')
                                add_trade_log_entry(log_file, siba_counter, siba_entry, siba_open_time, siba_close_time,
                                                    siba_targets, result, siba_takeouts, siba_profit)

                            returns_to_1_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue

                    if pnl < -targets[1] and pnl > -targets[2]:

                        """SIBA SHORT HITTING FIRST TARGET"""
                        if siba and siba1 == False and siba_dir == 'SHORT':
                            siba1 = True
                            siba_sl = -targets[0]
                            siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[0] / 100

                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[0]
                            result[1] = 1

                        """SIBA RETRACING FROM THIRD TARGET TO SECOND"""
                        if siba and siba_dir == 'SHORT' and siba3:
                            siba_profit = siba_profit + siba_trading_amount_left * -(pnl + targets[0]) / 100
                            siba = False
                            total_siba = total_siba + siba_profit

                        if stp4 == True:
                            if siba:
                                siba = False
                                if pnl > 0:
                                    force_realizing = siba_trading_amount_left * (pnl - targets[0]) / 100
                                else:
                                    force_realizing = -siba_trading_amount_left * (pnl + targets[0]) / 100

                                total_siba = total_siba + force_realizing

                            returns_to_2_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew

                            continue

                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                continue

                            else:
                                stp2 = True
                                continue

                    if pnl < -targets[2] and pnl > -targets[3]:
                        """SIBA HITS SECOND TARGET --SHORT"""
                        if siba and siba2 == False and siba_dir == 'SHORT':
                            siba2 = True
                            siba_sl = -targets[1]
                            siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[1] / 100
                            result[2] = 1
                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[1]

                        if stp3 == False:  # we hit third long tp
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    stp3 = True
                                    continue

                                else:
                                    stp2 = True
                                    stp3 = True
                                    short_amount = short_amount - takeouts[2] - takeouts[
                                        1]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                                    continue

                            else:

                                stp3 = True
                                continue

                    if pnl <= - targets[3] and pnl >= -targets[4]:
                        """SIBA HITTING THIRD TARGET"""
                        if siba and siba3 == False and siba_dir == 'SHORT':
                            siba3 = True
                            siba_sl = -targets[2]
                            siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[2] / 100
                            result[3] = 1
                            siba_trading_amount_left = siba_trading_amount_left - siba_takeouts[2]

                        if stp4 == False:
                            stp4 = True
                            continue

                    if pnl <= -targets[4]:
                        """SIBA ACES --SHORT"""
                        if siba and siba4 == False and siba_dir == 'SHORT':
                            siba4 = True
                            siba_sl = -targets[3]
                            siba_profit = siba_profit - (pnl + targets[0]) * siba_takeouts[3] / 100
                            result[4] = 1
                            siba = False
                            total_siba = total_siba + siba_profit

                        extreme_cases_counter += 1
                        opened_hedge = False
                        oh_opened_hedge = True
                        continue

        gross = total_siba
        net = total_siba - siba_counter * self.fees
        fees = siba_counter * self.fees
        trades = siba_counter
        return gross, net, fees, trades

    @memoize
    def wallet_diff(self, candles):
        return NotImplemented

    @memoize
    def get_AllPossibleSignals(self, candles):
        create_signal_log_file(signal_log_file)
        start_timer = time.time()
        print("begann backTesting, please be patient")
        takeouts = [25, 25, 25, 25]
        # TODO : signal trading based on ENH INDEX! -- pnl corresponds? (signal pnl), - for shorts

        opened_hedge = False
        counter = 0
        for candle in candles:

            if candle == candles[len(candles) - 1]:
                print(
                    "out of prices! Violently force stopping the backTest. Assume current realized is the pnl of the position --since this is no hedge to require opposite handles")
                break

            timestamp, o, h, l, c, v = candle
            '''price configuration -> open, close, middle, op_middle , random (unsupported yet)'''
            if self.priceConfig == 'op_middle':
                price = (o + c) / 2
            elif self.priceConfig == 'open':
                price = o
            elif self.priceConfig == 'close':
                price = c
            elif self.priceConfig == 'middle':
                price = (h + l) / 2
            else:
                exit("Bad Request, unsupported price configuration")

            if opened_hedge == False:
                entry_timestamp = timestamp
                targets = self.evalService.find_targets(self.logic, self.minDistance, self.maxProfit,
                                                        time_now=timestamp / 1000)

                open_price = float(price)
                trading_amount = 100


                opened = False
                opened_hedge = True
                counter += 1

                long = False
                short = False
                continue

            else:

                current_price = float(price)
                pnl = (current_price - open_price) / open_price * 100 * self.leverage
                if pnl > targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'LONG')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price,
                              'time_open':  datetime.utcfromtimestamp(timestamp/1000).strftime('%Y-%m-%dT%H:%M:%SZ')}
                    add_signal_log_entry(signal_log_file, signal, counter, takeouts)
                    opened_hedge = False
                    continue

                if pnl < -targets[0] and not opened:
                    prices_targets = uiui.decomposeTargets(open_price, self.leverage, targets, 'SHORT')
                    signal = {'entry': current_price,
                              'targets': [prices_targets[1], prices_targets[2], prices_targets[3], prices_targets[4]],
                              'stoploss': open_price,
                              'time_open': datetime.utcfromtimestamp(timestamp / 1000).strftime('%Y-%m-%dT%H:%M:%SZ')}
                    add_signal_log_entry(signal_log_file, signal, counter, takeouts)
                    opened_hedge = False
                    continue


        duration = time.time() - start_timer
        print(
            f"BackTest is now completed. TET (total elapsed time) -> {duration}. Proceeding to show results, don't forget to text your .txt file")
        return None

def main(coin=COIN, leverage=LEVERAGE, start=START_DATE, end=END_DATE, exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME, minProfit=MIN_PROFIT, minDistance = 2):

    create_trade_log_file(log_file, f"backTest of accuracy (timeframe) -> {timeframe}, from {start} till {end} on coin -> {coin} using lev -> {leverage} and in {exchange} with minProfit -> {minProfit}")
    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)
    print(
        "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
    start_timer = time.time()
    start = f"{start}T00:00:00Z"
    start = '2024-06-23T00:00:00Z'
    end = f"{end}T00:00:00Z"
    end = '2024-06-25T00:00:00Z'
    panda_data, data = service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end)
    print(f"Collected {len(data)} candles, check if that corresponds to the requested time difference from {start} to {end} expressed in timeframe of {timeframe}")
    print(f"Task ended after {time.time()-start_timer} seconds")
    sibaSimulationClient = SIBA_backTest(coin,leverage,'evaluate_ENH_PPAttribute', exchange, minProfit, minDistance=minDistance, priceConfig='op_middle', fees=fees)
    net, gross, fees, trades = sibaSimulationClient.run_bakcTest(data)
    print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")

def main2(coin=COIN, leverage=LEVERAGE, start=START_DATE, end=END_DATE, exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME, minProfit=MIN_PROFIT):

    create_trade_log_file(log_file)
    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)
    print(
        "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
    start_timer = time.time()

    panda_data, data = service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end, limit=100)
    print(f"Collected {len(data)} candles, check if that corresponds to the requested time difference from {start} to {end} expressed in timeframe of {timeframe}")
    print(f"Task ended after {time.time()-start_timer} seconds")
    sibaSimulationClient = SIBA_backTest(coin,leverage,'evaluate_ENH_PPAttribute', exchange, minProfit=minProfit, minDistance=2, priceConfig='op_middle', fees=fees)
    sibaSimulationClient.get_AllPossibleSignals(data)

#todo: ADD check for timeintervals in database data collection
def main_procesCollection(coin='AEVO_USDT', leverage=LEVERAGE, exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME, minProfit=MIN_PROFIT, minDistance = 2):

    create_trade_log_file(log_file, f"backTest of accuracy (timeframe) -> {timeframe},  using lev -> {leverage} and in {exchange} with minProfit -> {minProfit}")
    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)
    print(
        "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
    start_timer = time.time()
    # data = db.get_prices_and_time_by_coin(coin, top = 244000  )
    data = db.get_prices_and_time_by_coin_no_top(coin)

    print(f"Collected {len(data)} candles")
    print(f"Task ended after {time.time()-start_timer} seconds")
    sibaSimulationClient = SIBA_backTest(coin,leverage,'evaluate_ENH_PPAttribute', exchange, minProfit, minDistance=1.5, priceConfig='op_middle', fees=fees)
    net, gross, fees, trades = sibaSimulationClient.run_bakcTest_strictlyPrices(data)
    print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")


def main_procesCollection_nologs(coin='AEVO_USDT', exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME):


    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)
    print(
        "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
    start_timer = time.time()
    # data = db.get_prices_and_time_by_coin(coin, top = 244000  )
    data = db.get_prices_and_time_by_coin_no_top(coin)

    print(f"Collected {len(data)} candles")
    print(f"Task ended after {time.time()-start_timer} seconds")
    for leverage in range(5,75,5):
        for minD in range(2,20):
            for minP in range(5,25):
                sibaSimulationClient = SIBA_backTest(coin,leverage,'evaluate_ENH_PPAttribute', exchange, minP, minDistance=minD,  priceConfig='op_middle', fees=fees)
                net, gross, fees, trades = sibaSimulationClient.run_bakcTest_strictlyPrices_nologs(data)
                print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")
                nesto_logs_massive_backTests(nesto_file,gross,net,fees,leverage,minD, minP)


def main_procesCollection_nologs_candles(coin='AEVO_USDT', exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME):

    start = '2024-06-17T00:00:00Z'
    end = '2024-06-18T00:00:00Z'
    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)
    print(
        "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
    start_timer = time.time()
    # data = db.get_prices_and_time_by_coin(coin, top = 244000  )
    panda_data, data = service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end, limit=100)
    print(
        f"Collected {len(data)} candles, check if that corresponds to the requested time difference from {start} to {end} expressed in timeframe of {timeframe}")
    print(f"Task ended after {time.time() - start_timer} seconds")


    print(f"Collected {len(data)} candles")
    print(f"Task ended after {time.time()-start_timer} seconds")
    for leverage in range(5,75,5):
        for minD in range(2,20):
            for minP in range(5,25):
                sibaSimulationClient = SIBA_backTest(coin,leverage,'evaluate_ENH_PPAttribute', exchange, minP, minDistance=minD,  priceConfig='op_middle', fees=fees)
                net, gross, fees, trades = sibaSimulationClient.run_bakcTest_nologs(data)
                print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")
                nesto_logs_massive_backTests(nesto_file,coin, gross,net,fees,leverage,minD, minP)


def main_SIBEN(coin=COIN, leverage=LEVERAGE, start=START_DATE, end=END_DATE, exchange=EXCHANGE, fees=FEES, timeframe=TIMEFRAME, minProfit=MIN_PROFIT, minDistance = 2):

    create_trade_log_file(log_file, f"backTest of accuracy (timeframe) -> {timeframe}, from {start} till {end} on coin -> {coin} using lev -> {leverage} and in {exchange} with minProfit -> {minProfit}")
    exchange_class = getattr(ccxt, exchange)
    exchange = exchange_class({
        'enableRateLimit': True,  # required by the Manual
    })
    service = utilities(exchange)

    start_timer = time.time()
    start = f"{start}T00:00:00Z"
    start = '2024-06-01T00:00:00Z'
    end = f"{end}T00:00:00Z"
    end = '2024-08-25T00:00:00Z'
    print(
        f"fetching data task, don't worry for program being stuck while this is displayed! It may take some time though... from {start} till {end}")
    panda_data, data = service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end)
    #data = db.get_prices_and_time_by_coin_no_top(coin,'dont use','dont use')
    print(f"Collected {len(data)} candles, check if that corresponds to the requested time difference from {start} to {end} expressed in timeframe of {timeframe}")
    print(f"Task ended after {time.time()-start_timer} seconds")
    sibaSimulationClient = SIBA_backTest(coin,leverage,'SIBEN_retrace_pp', exchange, minProfit, minDistance=minDistance, priceConfig='op_middle', fees=fees)

    gross, net, fees, trades = sibaSimulationClient.runTest_SIBEN(data, [100, 0, 0, 0])

    print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")

def runMe():
    x = compile("main_SIBEN(coin='MYRO/USDT', leverage=20, fees=20*0.01*2, timeframe='5m', minProfit=5, minDistance=3)", 'runMe', 'exec')
    exec(x)

runMe()

