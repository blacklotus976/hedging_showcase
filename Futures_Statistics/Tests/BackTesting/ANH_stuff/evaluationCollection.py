from joblib import Parallel, delayed
import concurrent.futures
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
from Futures_Statistics.Services import itachiTheCombsCalculator as itachi
import ccxt
import time
from datetime import datetime, timedelta
import joblib
class targetEvaluationlgorithmsCollection:
    #TODO: handle maxLoss
    """GENERAL CALL METHOD FOR ALL THE DIFFERENT LOGICS"""
    def __init__(self, exchange, symbol, leverage, priceConfig):
        self.exchange =  exchange
        if type(exchange) == type(str):
            exchange_class = getattr(ccxt, self.exchange)
            self.exchange = exchange_class({
                'enableRateLimit': True,  # required by the Manual
            })
        try:
            self.symbol = symbol.replace('_','/')
        except:
            self.symbol = symbol
        self.leverage = leverage
        self.priceConfig = priceConfig



    def find_targets(self, logic, minDistance, minProfit, time_now,  hours_to_check=1):
        start_time_temp = time.time()
        service = utilities(exchange=self.exchange)
        targets_list = itachi.generate_combinations_withDistance(minDistance, minProfit, minProfit)
        #print(f"got targets after {time.time() - start_time_temp} seconds, targets {len(targets_list)}")
        best_targets = None
        best_score = -float('inf')
        total_trades = None
        #print(f"Converting timestamp {time_now} to datetime.")

        if self.priceConfig == 'manual':
            end_date_dt = datetime.utcfromtimestamp(time_now)  # Convert milliseconds to seconds
            end_date = end_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            start_date_dt = end_date_dt - timedelta(hours=hours_to_check)
            start_date = start_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            end_date = end_date[:-3] + '00Z'
            start_date = start_date[:-3] + '00Z'
        else:
            # end_date = datetime.utcfromtimestamp(time_now)
            # start_date = datetime.utcfromtimestamp(time_now)
            time_now_seconds = time_now / 1000  # Convert milliseconds to seconds
            end_date_dt = datetime.utcfromtimestamp(time_now_seconds)
            end_date = end_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            start_date_dt = end_date_dt - timedelta(hours=hours_to_check)
            start_date = start_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')

        #print(f"Converting timestamp {time_now} to datetime.")

        time.sleep(1)
        # print(f"Fetching OHLCV data from {start_date} to {end_date}.")

        #print(f"Fetching OHLCV data from {start_date} to {end_date}.")
        panda_data, data = service.fetch_ohlcv(self.symbol, '1m', start_date, end_date)
        if len(data) == 0: print("error returned 0 candles")
        #print(panda_data)

        #print(f" collected {len(data)} candles. check if that coresponsd to the {hours_to_check} requested in timeframe 1m")





        start_time_temp = time.time()
        for targets in targets_list:
            if logic == 'evaluate_SIBA':
                score, trades = self.evaluate_SIBA(targets, data, self.leverage)
            elif logic == 'evaluate_ENH_PPAttribute':
                score, trades = self.evaluate_ENH_PPAttribute(targets, data, self.leverage)
            elif logic == 'SIBEN_retrace_pp':
                score, trades = self.SIBEN_retrace_pp(targets, data, self.leverage, '1m')
            elif logic == 'SIBEN_main':
                score, trades = self.SIBEN_main(targets, data, self.leverage)
            else: exit("bad request:  error in logic selection for targets")
            if score > best_score:
                best_score = score
                best_targets = targets
                total_trades = trades

        #print(f"evaluated all targets  after {time.time() - start_time_temp} seconds")
        if total_trades == 0:
            #print("recalcing")
            time.sleep(1)
            return self.find_targets(logic,minDistance,minProfit,time_now,hours_to_check+1)


        return best_targets

    def find_targets_parallel(self, logic, minDistance, minProfit, time_now,  hours_to_check=1):
        start_time_temp = time.time()
        service = utilities(exchange=self.exchange)
        targets_list = itachi.generate_combinations_withDistance(minDistance, minProfit, minProfit)
        #print(f"got targets after {time.time() - start_time_temp} seconds, targets {len(targets_list)}")
        best_targets = None
        best_score = -float('inf')
        total_trades = None
        #print(f"Converting timestamp {time_now} to datetime.")

        #print(f"Converting timestamp {time_now} to datetime.")
        end_date_dt = datetime.utcfromtimestamp(time_now)  # Convert milliseconds to seconds
        end_date = end_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        start_date_dt = end_date_dt - timedelta(hours=hours_to_check)
        start_date = start_date_dt.strftime('%Y-%m-%dT%H:%M:%SZ')

        #print(f"Fetching OHLCV data from {start_date} to {end_date}.")
        time.sleep(1)
        try:
            panda_data, data = service.fetch_ohlcv(self.symbol, '1m', start_date, end_date)
        except:
            time.sleep(60)
            panda_data, data = service.fetch_ohlcv(self.symbol, '1m', start_date, end_date)

        #print(f" collected {len(data)} candles. check if that coresponsd to the {hours_to_check} requested in timeframe 1m")
        # print("calculating targets")

        def submit_tasks(executor, func, targets_list, data, leverage):
            futures = [
                executor.submit(func, target, data, leverage)
                for target in targets_list
            ]
            return [future.result() for future in concurrent.futures.as_completed(futures)]

        if logic == 'evaluate_SIBA':
            with concurrent.futures.ThreadPoolExecutor() as executor:
                results = submit_tasks(executor, self.evaluate_SIBA, targets_list, data, self.leverage)

            if max(results) == 0:
                # print("recalcing")
                time.sleep(5)
                return self.find_targets(logic, minDistance, minProfit, time_now, hours_to_check + 1)
            else:
                max_index = results.index(max(results))
                #print("found targets")
                return targets_list[max_index]

        elif logic == 'evaluate_ENH_PPAttribute':
            with concurrent.futures.ThreadPoolExecutor() as executor:
                results = submit_tasks(executor, self.evaluate_ENH_PPAttribute, targets_list, data, self.leverage)

            if max(results) == 0:
                # print("recalcing")
                time.sleep(5)
                return self.find_targets(logic, minDistance, minProfit, time_now, hours_to_check + 1)
            else:
                max_index = results.index(max(results))
                #print("found targets")
                return targets_list[max_index]

        elif logic == 'SIBEN_main':
            with concurrent.futures.ThreadPoolExecutor() as executor:
                results = submit_tasks(executor, self.SIBEN_main, targets_list, data, self.leverage)

            if max(results) == 0:
                # print("recalcing")
                time.sleep(5)
                return self.find_targets(logic, minDistance, minProfit, time_now, hours_to_check + 1)
            else:
                max_index = results.index(max(results))
                # print("found targets")
                return targets_list[max_index]


        else:
            exit("bad request: error in logic selection for targets")


    """latest ENH target evaluation strategy, retraces to pre-previous """
    def evaluate_ENH_PPAttribute(self, targets, historical_data, leverage):
        trades = 0
        left_over = False
        re_open = 0
        re_1 = 0
        re_2 = 0
        re_3 = 0
        extr = 0
        candles_counter = len(historical_data)
        total_score = 0
        empty_candles = 0
        real_targets = list()
        contra_real_targets = list()

        for i, candle in enumerate(historical_data):
            timestamp, o, h, l, c, v = candle
            if left_over == False:
                open_price = (o + c) / 2
                trades = trades + 1
            else:
                empty_candles += 1

            highest_target_hit = -10

            # TODO: new take cases with both long and sort!!!!
            for j in range(len(targets) - 1, -1, -1):
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                real_targets.append(target_price)
                contra_real_targets.append(contra_target_price)
            for j in range(len(targets) - 1, -1, -1):
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                if h >= target_price or l <= contra_target_price:
                    highest_target_hit = j
                    if h >= target_price: pos = 'long'
                    if l <= contra_target_price: pos = 'short'
                    break
            if highest_target_hit == -10:
                left_over = True
                continue

            left_over = False
            if highest_target_hit == 4:  # Extreme case: 5th target is hit
                total_score += 20
                extr += 1
                continue
            elif (highest_target_hit == 3) and (
                    (c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
                total_score += 15
                re_3 += 1
                continue

            elif highest_target_hit == 2 and (
                    (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 10
                re_2 += 1
                continue

            elif highest_target_hit == 1 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score += 5
                re_1 += 1
                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score -=20
                re_open += 1
                continue

            else:
                left_over = True
                continue

        frequency = [re_open, re_1, re_2, re_3, extr]
        if candles_counter == 0:
            return 0, 0
        if total_score == 0 or trades - 1 == 0:
            return 0, 0
        return total_score,  trades - 1


    """latest SIBA evaluation logic, scores based on avoiding stop-loss and highest target hit """
    def evaluate_SIBA(self, targets, historical_data, leverage):
        trades = 0
        left_over = False
        re_open = 0
        re_1 = 0
        re_2 = 0
        re_3 = 0
        extr = 0
        candles_counter = len(historical_data)
        total_score = 0
        empty_candles = 0
        real_targets = list()
        contra_real_targets = list()

        for i, candle in enumerate(historical_data):
            timestamp, o, h, l, c, v = candle


            if left_over == False:
                open_price = (o + c) / 2

                trades = trades + 1

            else:
                empty_candles += 1

            highest_target_hit = -10
            # TODO: new take cases with both long and sort!!!!
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                real_targets.append(target_price)
                contra_real_targets.append(contra_target_price)
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                if h >= target_price or l <= contra_target_price:
                    highest_target_hit = j
                    if h >= target_price: pos = 'long'
                    if l <= contra_target_price: pos = 'short'
                    break  # Once a target is hit, no need to check further targets

            if highest_target_hit == -10:
                left_over = True
                continue

            left_over = False
            if highest_target_hit == 4:  # Extreme case: 5th target is hit
                total_score += 20

                extr += 1

                continue
            elif (highest_target_hit == 3):
                total_score += 15
                re_3 += 1

                continue

            elif highest_target_hit == 2 :
                total_score += 10
                re_2 += 1

                continue

            elif highest_target_hit == 1:
                total_score += 5

                re_1 += 1

                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score -=20

                re_open += 1
                continue

            else:
                left_over = True

                continue


        frequency = [re_open, re_1, re_2, re_3, extr]

        if candles_counter == 0:
            print("Zero candles error")

            return 0, 0

        if total_score == 0 or trades - 1 == 0:
            return 0, 0

        # ACTUNG: /100 depemnds on how we score!!!!!!!
        return total_score, trades - 1

    """SIBEN NORMAL"""
    def SIBEN_main(self, targets, historical_data, leverage):
        k = 0
        trades = 0
        left_over = False
        total_return = 0
        re_open = 0
        re_1 = 0
        re_2 = 0
        re_3 = 0
        extr = 0
        candles_counter = len(historical_data)
        total_score = 0
        empty_candles = 0
        real_targets = list()
        contra_real_targets = list()

        for i, candle in enumerate(historical_data):
            k = k + 1

            timestamp, o, h, l, c, v = candle
            if left_over == False:

                open_price = (o + c) / 2

                trades = trades + 1

            else:
                empty_candles += 1

            highest_target_hit = -10  # Track the highest target hit in this candle

            # TODO: new take cases with both long and sort!!!!
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                # print(f"roi->target : {targets[j]} -> {target_price}")
                # print(f"{targets[j]} converted to price -> {target_price}")
                real_targets.append(target_price)
                contra_real_targets.append(contra_target_price)
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                # print(f"roi->target : {targets[j]} -> {target_price}")
                # print(f"{targets[j]} converted to price -> {target_price}")
                if h >= target_price or l <= contra_target_price:
                    highest_target_hit = j
                    if h >= target_price: pos = 'long'
                    if l <= contra_target_price: pos = 'short'

                    break  # Once a target is hit, no need to check further targets

            if highest_target_hit == -10:
                left_over = True
                # print("skipped")
                continue

            left_over = False

            if highest_target_hit == 4:
                total_score += 20

                extr += 1

                continue
            elif (highest_target_hit == 3) and (
                    (c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 9

                re_3 += 1
                continue

            elif highest_target_hit == 2 and (
                    (c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 7

                re_2 += 1

                continue

            elif highest_target_hit == 1 and (
                    (c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 5

                re_1 += 1

                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score -= 20

                re_open += 1

                continue

            else:
                left_over = True

                continue

        frequency = [re_open, re_1, re_2, re_3, extr]
        # print(f"checked {k} candles")
        if candles_counter == 0:
            print("Zero candles error")

            return 0, 0

        if total_score == 0 or trades - 1 == 0:
            return 0, 0

        # ACTUNG: /100 depemnds on how we score!!!!!!!
        return total_score, trades - 1


    """SIBEN RETURNS TO PRE-PREVIOUS"""
    def SIBEN_retrace_pp(self, targets, historical_data, leverage, timeframe):
        # print("in here")
        k = 0
        # print("\nnew targets check {}\n".format(targets))
        trades = 0
        left_over = False
        total_return = 0
        re_open = 0
        re_1 = 0
        re_2 = 0
        re_3 = 0
        extr = 0
        candles_counter = len(historical_data)
        total_score = 0
        empty_candles = 0
        real_targets = list()
        contra_real_targets = list()
        #print(historical_data)
        for  candle in historical_data:
            k = k + 1
            # print("checking candle {}".format(k))
            timestamp, o, h, l, c, v = candle  # Considering only the first 5 elements of the candle data
            # print(f"\nleft over flag = {left_over}")

            if left_over == False:
                # print("new open price")
                # print("opened new price")
                open_price = (o + c) / 2  # Assume we open hedge position at the middle of the candle
                # print(f"open {o} high {h} close {c} low {l}")
                # print(f"current hedge open price = {open_price}")
                trades = trades + 1
                # print("trades till now {}".format(trades))
            else:
                empty_candles += 1

            highest_target_hit = -10  # Track the highest target hit in this candle

            # TODO: new take cases with both long and sort!!!!
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                # print(f"roi->target : {targets[j]} -> {target_price}")
                # print(f"{targets[j]} converted to price -> {target_price}")
                real_targets.append(target_price)
                contra_real_targets.append(contra_target_price)
            for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
                target_price = (targets[j] / 100 / leverage) * open_price + open_price
                contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
                # print(f"roi->target : {targets[j]} -> {target_price}")
                # print(f"{targets[j]} converted to price -> {target_price}")
                if h >= target_price or l <= contra_target_price:
                    highest_target_hit = j
                    if h >= target_price: pos = 'long'
                    if l <= contra_target_price: pos = 'short'
                    # print(f"hit {j} target")
                    # print("breaking of target finder -- -- --- ")
                    break  # Once a target is hit, no need to check further targets

            if highest_target_hit == -10:
                # No target hit, keep the same open price for the next candle
                left_over = True
                # print("skipped")
                continue

            left_over = False
            # Evaluate the retracement to previous targets
            if highest_target_hit == 4:  # Extreme case: 5th target is hit
                total_score += 20
                # total_score -= targets[4]  # Subtract points for extreme case
                extr += 1
                # print(f"extreme counter {extr}")
                # print("retraced--boom")
                # print(left_over)
                continue
            elif (highest_target_hit == 3) and (
                    (c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
                total_score += 15
                # total_score +=targets[3] - targets[2] # Score for retracing to the 3rd TP
                # total_score += 40*targets[3] + 20*targets[2] + 20*targets[1]  +20*targets[0]- 100*targets[2]  # Score for retracing to the 3rd TP
                re_3 += 1

                # print((f"returns to 3rd till now {re_3}"))
                # print("retraced")
                # print(left_over)
                continue

            elif highest_target_hit == 2 and (
                    (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 10
                # total_score += targets[2] - targets[1]  # Score for retracing to the 2nd TP
                # total_score += 60*targets[2] + 20* targets[1] + 20*targets[0] - 100*targets[1]  # Score for retracing to the 2nd TP
                re_2 += 1

                # print((f"returns to 2nd till now {re_2}"))
                # print("retraced")
                # print(left_over)
                continue

            elif highest_target_hit == 1 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score += 5
                # total_score += targets[1] - targets[0]  # Score for retracing to the 1st TP
                # total_score += 80*targets[1] + 20*targets[0] - 100*targets[0]  # Score for retracing to the 1st TP
                re_1 += 1
                # print((f"returns to 1st till now {re_1}"))
                # print("retraced")
                # print(left_over)
                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score -= 20
                # total_score += 100* targets[0]  # Score for retracing to the open price
                re_open += 1
                # print((f"returns to open till now {re_open}"))
                # print("retraced")
                # print(left_over)
                continue

            else:
                left_over = True
                # print("hit but skipped")
                continue
                # print("target maybe hit, but not retraced in this close")
                # print("lea    ving left_over")

        frequency = [re_open, re_1, re_2, re_3, extr]
        # print(f"checked {k} candles")
        if candles_counter == 0:
            print("Zero candles error")

            return 0, 0

        # if trades != sum(frequency):
        #     # print("Error, total trades do not match sum of frequencies, correcting total trades")
        #     trades = sum(frequency)

        # print(f"Targets {targets} scored {total_score} with return {total_return}-- used {candles_counter} candles out of {len(historical_data)} - with average trade duration {len(historical_data) / candles_counter} candles -- backtested {len(historical_data)} candles of timeframe {timeframe}")
        # print(f"Frequency appeared is {frequency}")

        if total_score == 0 or trades - 1 == 0:
            return 0, 0
        # ACTUNG: /100 depemnds on how we score!!!!!!!
        return total_score,trades - 1

