import itertools

import numpy as np
import pandas as pd

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from joblib import Parallel, delayed
import itertools
import time

"""END OF OLD STUFF, MOVING FORWARD WITH LATEST"""
def evaluate_strategy_signalIndex0_anh(targets, historical_data, leverage, timeframe):
        k = 0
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
            k = k + 1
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
            if highest_target_hit == 4:
                total_score += 20
                extr += 1
                continue
            elif (highest_target_hit == 3) and (
                    (c < open_price * targets[2] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[2] / 100 / leverage + open_price and pos == 'short')):
                total_score += 15
                re_3 += 1
                continue

            elif highest_target_hit == 2 and (
                    (c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
                total_score += 10
                re_2 += 1
                continue

            elif highest_target_hit == 1 and (
                    (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                    c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
                total_score += 5
                re_1 += 1
                continue

            elif highest_target_hit == 0 and (
                    (pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
                total_score -= 10
                re_open += 1
                continue

            else:
                left_over = True

                continue


        frequency = [re_open, re_1, re_2, re_3, extr]

        if candles_counter == 0:
            print("Zero candles error")

            return 0, 0, 0, 0, 0



        if total_score == 0 or trades - 1 == 0:
            return 0, 0, 0, 0, 0

        # ACTUNG: /100 depemnds on how we score!!!!!!!
        return total_score, len(historical_data) / (
                    trades - 1), frequency, trades - 1, empty_candles

def evaluate_strategy_signalIndex0(targets, historical_data, leverage, timeframe):

    k=0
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
        k=k+1

        timestamp, o, h, l, c, v = candle
        if left_over == False:

                open_price = (o + c) / 2

                trades = trades +1

        else:
            empty_candles+=1

        highest_target_hit = -10  # Track the highest target hit in this candle

        #TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'

                break  # Once a target is hit, no need to check further targets


        if highest_target_hit == -10:

            left_over = True
            #print("skipped")
            continue

        left_over = False

        if highest_target_hit == 4 :
            total_score +=20

            extr += 1

            continue
        elif (highest_target_hit == 3 ) and ((c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long')  or (c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score += 9

            re_3 += 1
            continue

        elif highest_target_hit == 2 and ((c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long')  or (c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score +=7

            re_2 += 1

            continue

        elif highest_target_hit == 1  and ((c > open_price * targets[0] / 100 / leverage + open_price and pos == 'long')  or (c < open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score+=5

            re_1 += 1

            continue

        elif highest_target_hit == 0 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
                total_score -=20

                re_open += 1

                continue

        else:
            left_over = True

            continue




    frequency = [re_open, re_1, re_2, re_3, extr]
    #print(f"checked {k} candles")
    if candles_counter == 0:
        print("Zero candles error")


        return 0, 0, 0,0,0



    if total_score == 0 or trades-1 ==0:
        return 0,0,0,0,0

    #ACTUNG: /100 depemnds on how we score!!!!!!!
    return total_score, len(historical_data) / (trades-1), frequency, trades-1, empty_candles


""" EVALUATION STRATEGY FOR NEWEST SERVICE -- USES CANDLE DATA -> LESS ACCURATE BUT MORE DATA AND FASTER """
def evaluate_strategy(targets, historical_data, leverage, timeframe):

    k=0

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
        k=k+1
        #print("checking candle {}".format(k))
        timestamp, o, h, l, c, v = candle  # Considering only the first 5 elements of the candle data
        #print(f"\nleft over flag = {left_over}")

        if left_over == False:
                #print("new open price")
                #print("opened new price")
                open_price = (o + c) / 2  # Assume we open hedge position at the middle of the candle
                # print(f"open {o} high {h} close {c} low {l}")
                # print(f"current hedge open price = {open_price}")
                trades = trades +1
                #print("trades till now {}".format(trades))
        else:
            empty_candles+=1

        highest_target_hit = -10  # Track the highest target hit in this candle

        #TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'
                #print(f"hit {j} target")
                #print("breaking of target finder -- -- --- ")
                break  # Once a target is hit, no need to check further targets


        if highest_target_hit == -10:
            # No target hit, keep the same open price for the next candle
            left_over = True
            #print("skipped")
            continue

        left_over = False
        # Evaluate the retracement to previous targets
        if highest_target_hit == 4:  # Extreme case: 5th target is hit
            total_score -=20
            #total_score -= targets[4]  # Subtract points for extreme case
            extr += 1
            #print(f"extreme counter {extr}")
            # print("retraced--boom")
            # print(left_over)
            continue
        elif (highest_target_hit == 3 ) and ((c < open_price * targets[2] / 100 / leverage + open_price and pos == 'long')  or (c > open_price * -targets[2] / 100 / leverage + open_price and pos == 'short')):
            total_score += 3
            #total_score +=targets[3] - targets[2] # Score for retracing to the 3rd TP
            #total_score += 40*targets[3] + 20*targets[2] + 20*targets[1]  +20*targets[0]- 100*targets[2]  # Score for retracing to the 3rd TP
            re_3 += 1

            #print((f"returns to 3rd till now {re_3}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 2 and ((c < open_price * targets[1] / 100 / leverage + open_price and pos =='long') or ( c > open_price * -targets[1] / 100 / leverage + open_price and pos== 'short')):
            total_score +=5
            #total_score += targets[2] - targets[1]  # Score for retracing to the 2nd TP
            #total_score += 60*targets[2] + 20* targets[1] + 20*targets[0] - 100*targets[1]  # Score for retracing to the 2nd TP
            re_2 += 1

            #print((f"returns to 2nd till now {re_2}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 1 and ( (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long' ) or (c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score+=7
            #total_score += targets[1] - targets[0]  # Score for retracing to the 1st TP
            #total_score += 80*targets[1] + 20*targets[0] - 100*targets[0]  # Score for retracing to the 1st TP
            re_1 += 1
            #print((f"returns to 1st till now {re_1}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 0 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
                total_score +=9
                #total_score += 100* targets[0]  # Score for retracing to the open price
                re_open += 1
                #print((f"returns to open till now {re_open}"))
                # print("retraced")
                # print(left_over)
                continue

        else:
            left_over = True
            #print("hit but skipped")
            continue
            # print("target maybe hit, but not retraced in this close")
            # print("lea    ving left_over")



    frequency = [re_open, re_1, re_2, re_3, extr]
    #print(f"checked {k} candles")
    if candles_counter == 0:
        print("Zero candles error")


        return 0, 0, 0,0,0,0,0

    # if trades != sum(frequency):
    #     # print("Error, total trades do not match sum of frequencies, correcting total trades")
    #     trades = sum(frequency)

    # print(f"Targets {targets} scored {total_score} with return {total_return}-- used {candles_counter} candles out of {len(historical_data)} - with average trade duration {len(historical_data) / candles_counter} candles -- backtested {len(historical_data)} candles of timeframe {timeframe}")
    # print(f"Frequency appeared is {frequency}")

    if total_score == 0 or trades-1 ==0:
        return 0,0,0,0,0,0,0

    #ACTUNG: /100 depemnds on how we score!!!!!!!
    return total_score, len(historical_data) / (trades-1), frequency, trades-1, empty_candles, real_targets, contra_real_targets

def evaluate_strategy2(targets, historical_data, leverage, timeframe):

    k=0
    #print("\nnew targets check {}\n".format(targets))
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
        k=k+1
        #print("checking candle {}".format(k))
        timestamp, o, h, l, c, v = candle  # Considering only the first 5 elements of the candle data
        #print(f"\nleft over flag = {left_over}")

        if left_over == False:
                #print("new open price")
                #print("opened new price")
                open_price = (o + c) / 2  # Assume we open hedge position at the middle of the candle
                # print(f"open {o} high {h} close {c} low {l}")
                # print(f"current hedge open price = {open_price}")
                trades = trades +1
                #print("trades till now {}".format(trades))
        else:
            empty_candles+=1

        highest_target_hit = -10  # Track the highest target hit in this candle

        #TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'
                #print(f"hit {j} target")
                #print("breaking of target finder -- -- --- ")
                break  # Once a target is hit, no need to check further targets


        if highest_target_hit == -10:
            # No target hit, keep the same open price for the next candle
            left_over = True
            #print("skipped")
            continue

        left_over = False
        # Evaluate the retracement to previous targets
        if highest_target_hit == 4:  # Extreme case: 5th target is hit
            total_score -=20
            #total_score -= targets[4]  # Subtract points for extreme case
            extr += 1
            #print(f"extreme counter {extr}")
            # print("retraced--boom")
            # print(left_over)
            continue
        elif (highest_target_hit == 3 ) and ((c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long')  or (c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
            total_score += 3
            #total_score +=targets[3] - targets[2] # Score for retracing to the 3rd TP
            #total_score += 40*targets[3] + 20*targets[2] + 20*targets[1]  +20*targets[0]- 100*targets[2]  # Score for retracing to the 3rd TP
            re_3 += 1

            #print((f"returns to 3rd till now {re_3}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 2 and ((c < open_price * targets[0] / 100 / leverage + open_price and pos =='long') or ( c > open_price * -targets[0] / 100 / leverage + open_price and pos== 'short')):
            total_score +=5
            #total_score += targets[2] - targets[1]  # Score for retracing to the 2nd TP
            #total_score += 60*targets[2] + 20* targets[1] + 20*targets[0] - 100*targets[1]  # Score for retracing to the 2nd TP
            re_2 += 1

            #print((f"returns to 2nd till now {re_2}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 1 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
            total_score+=7
            #total_score += targets[1] - targets[0]  # Score for retracing to the 1st TP
            #total_score += 80*targets[1] + 20*targets[0] - 100*targets[0]  # Score for retracing to the 1st TP
            re_1 += 1
            #print((f"returns to 1st till now {re_1}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 0 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
                total_score +=9
                #total_score += 100* targets[0]  # Score for retracing to the open price
                re_open += 1
                #print((f"returns to open till now {re_open}"))
                # print("retraced")
                # print(left_over)
                continue

        else:
            left_over = True
            #print("hit but skipped")
            continue
            # print("target maybe hit, but not retraced in this close")
            # print("lea    ving left_over")



    frequency = [re_open, re_1, re_2, re_3, extr]
    #print(f"checked {k} candles")
    if candles_counter == 0:
        print("Zero candles error")


        return 0, 0, 0,0,0,0,0

    # if trades != sum(frequency):
    #     # print("Error, total trades do not match sum of frequencies, correcting total trades")
    #     trades = sum(frequency)

    # print(f"Targets {targets} scored {total_score} with return {total_return}-- used {candles_counter} candles out of {len(historical_data)} - with average trade duration {len(historical_data) / candles_counter} candles -- backtested {len(historical_data)} candles of timeframe {timeframe}")
    # print(f"Frequency appeared is {frequency}")

    if total_score == 0 or trades-1 ==0:
        return 0,0,0,0,0,0,0

    #ACTUNG: /100 depemnds on how we score!!!!!!!
    return total_score, len(historical_data) / (trades-1), frequency, trades-1, empty_candles, real_targets, contra_real_targets






def evaluate_strategy2_index(targets, historical_data, leverage, timeframe):
    # print("in here")
    k=0
    #print("\nnew targets check {}\n".format(targets))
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
        k=k+1
        #print("checking candle {}".format(k))
        timestamp, o, h, l, c, v = candle  # Considering only the first 5 elements of the candle data
        #print(f"\nleft over flag = {left_over}")

        if left_over == False:
                #print("new open price")
                #print("opened new price")
                open_price = (o + c) / 2  # Assume we open hedge position at the middle of the candle
                # print(f"open {o} high {h} close {c} low {l}")
                # print(f"current hedge open price = {open_price}")
                trades = trades +1
                #print("trades till now {}".format(trades))
        else:
            empty_candles+=1

        highest_target_hit = -10  # Track the highest target hit in this candle

        #TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            #print(f"roi->target : {targets[j]} -> {target_price}")
            # print(f"{targets[j]} converted to price -> {target_price}")
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'
                #print(f"hit {j} target")
                #print("breaking of target finder -- -- --- ")
                break  # Once a target is hit, no need to check further targets


        if highest_target_hit == -10:
            # No target hit, keep the same open price for the next candle
            left_over = True
            #print("skipped")
            continue

        left_over = False
        # Evaluate the retracement to previous targets
        if highest_target_hit == 4:  # Extreme case: 5th target is hit
            total_score +=20
            #total_score -= targets[4]  # Subtract points for extreme case
            extr += 1
            #print(f"extreme counter {extr}")
            # print("retraced--boom")
            # print(left_over)
            continue
        elif (highest_target_hit == 3 ) and ((c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long')  or (c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
            total_score += 15
            #total_score +=targets[3] - targets[2] # Score for retracing to the 3rd TP
            #total_score += 40*targets[3] + 20*targets[2] + 20*targets[1]  +20*targets[0]- 100*targets[2]  # Score for retracing to the 3rd TP
            re_3 += 1

            #print((f"returns to 3rd till now {re_3}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 2 and ((c < open_price * targets[0] / 100 / leverage + open_price and pos =='long') or ( c > open_price * -targets[0] / 100 / leverage + open_price and pos== 'short')):
            total_score +=10
            #total_score += targets[2] - targets[1]  # Score for retracing to the 2nd TP
            #total_score += 60*targets[2] + 20* targets[1] + 20*targets[0] - 100*targets[1]  # Score for retracing to the 2nd TP
            re_2 += 1

            #print((f"returns to 2nd till now {re_2}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 1 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
            total_score+=5
            #total_score += targets[1] - targets[0]  # Score for retracing to the 1st TP
            #total_score += 80*targets[1] + 20*targets[0] - 100*targets[0]  # Score for retracing to the 1st TP
            re_1 += 1
            #print((f"returns to 1st till now {re_1}"))
            # print("retraced")
            # print(left_over)
            continue

        elif highest_target_hit == 0 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
                total_score -=20
                #total_score += 100* targets[0]  # Score for retracing to the open price
                re_open += 1
                #print((f"returns to open till now {re_open}"))
                # print("retraced")
                # print(left_over)
                continue

        else:
            left_over = True
            #print("hit but skipped")
            continue
            # print("target maybe hit, but not retraced in this close")
            # print("lea    ving left_over")



    frequency = [re_open, re_1, re_2, re_3, extr]
    #print(f"checked {k} candles")
    if candles_counter == 0:
        print("Zero candles error")


        return 0, 0, 0,0,0,0,0

    # if trades != sum(frequency):
    #     # print("Error, total trades do not match sum of frequencies, correcting total trades")
    #     trades = sum(frequency)

    # print(f"Targets {targets} scored {total_score} with return {total_return}-- used {candles_counter} candles out of {len(historical_data)} - with average trade duration {len(historical_data) / candles_counter} candles -- backtested {len(historical_data)} candles of timeframe {timeframe}")
    # print(f"Frequency appeared is {frequency}")

    if total_score == 0 or trades-1 ==0:
        return 0,0,0,0,0,0,0

    #ACTUNG: /100 depemnds on how we score!!!!!!!
    return total_score, len(historical_data) / (trades-1), frequency, trades-1, empty_candles, real_targets, contra_real_targets


def evaluate_strategy_signalIndex(targets, historical_data, leverage, timeframe):
    trades = 0
    left_over = False
    stop_loss = 0
    first_target = 0
    second_target = 0
    third_target = 0
    fourth_target = 0
    candles_counter = len(historical_data)
    total_score = 0
    empty_candles = 0
    real_targets = []
    contra_real_targets = []

    for i, candle in enumerate(historical_data):
        timestamp, o, h, l, c, v = candle

        if not left_over:
            #print("in here")
            open_price = (o + c) / 2  # Assume we open the hedge position at the middle of the candle
            trades += 1

        highest_target_hit = -1
        pos = None

        for j in range(len(targets) - 1, -1, -1):
            target_price = (targets[j] / 100 / leverage) * open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)

            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                pos = 'long' if h >= target_price else 'short'
                break  # Exit the loop once the highest target is hit

        if highest_target_hit == -1:
            left_over = True
            empty_candles += 1
            continue

        left_over = False

        if highest_target_hit == 0 and ((c > open_price and pos == 'short') or (c < open_price and pos == 'long')):
            total_score -= 30
            stop_loss += 1
            continue

        if highest_target_hit == 4:
            total_score += 20
            fourth_target += 1
            continue

        if highest_target_hit == 3:
            total_score += 15
            third_target += 1
            continue

        if highest_target_hit == 2:
            total_score += 10
            second_target += 1
            continue

        if highest_target_hit == 1:
            total_score += 5
            first_target += 1
            continue

    frequency = [stop_loss, first_target, second_target, third_target, fourth_target]

    if candles_counter == 0:
        print("error in candles")
        return 0, 0, 0, 0, 0

    if trades != sum(frequency):
        trades = sum(frequency)

    if trades == 0:
        trades += 1

    if total_score == 0 or trades - 1 == 0:
        return 0, 0, 0, 0, 0

    # Emphasize bigger targets
    # avg_distance = ((targets[4] - targets[3]) + (targets[3] - targets[2]) + (targets[2] - targets[1])) / 3
    # total_score = total_score * avg_distance

    return total_score, len(historical_data) / (trades - 1), frequency, trades - 1, empty_candles

def evaluate_strategy_signalIndex3(targets, historical_data, leverage, timeframe):
    k=0
    trades = 0
    left_over = False
    sl = 0
    tp1 = 0
    tp2 = 0
    tp3 = 0
    tp4 = 0
    candles_counter = len(historical_data)
    total_score = 0
    empty_candles = 0
    real_targets = list()
    contra_real_targets = list()

    for i, candle in enumerate(historical_data):
        k=k+1
        timestamp, o, h, l, c, v = candle


        if left_over == False:
                open_price = (o + c) / 2
                trades = trades +1
        else:
            empty_candles+=1

        highest_target_hit = -10

        #TODO: new take cases with both long and sort!!!!
        for j in range(len(targets) - 1, -1, -1):
            target_price = (targets[j] / 100 / leverage)*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):
            target_price = (targets[j] / 100 / leverage )*open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage )*open_price + open_price
            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                if h >= target_price: pos = 'long'
                if l <= contra_target_price: pos = 'short'
                break


        if highest_target_hit == -10:
            left_over = True
            continue

        left_over = False
        if highest_target_hit == 4:
            total_score +=10
            tp4 += 1
            continue

        elif (highest_target_hit == 3 ) and ((c < open_price * targets[2] / 100 / leverage + open_price and pos == 'long')  or (c > open_price * -targets[2] / 100 / leverage + open_price and pos == 'short')):
            total_score += 7
            tp3 += 1
            continue

        elif highest_target_hit == 2 and ((c < open_price * targets[1] / 100 / leverage + open_price and pos =='long') or ( c > open_price * -targets[1] / 100 / leverage + open_price and pos== 'short')):
            total_score +=5
            tp2 += 1
            continue

        elif highest_target_hit == 1 and ( (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long' ) or (c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score+=3
            tp1 += 1
            continue

        elif highest_target_hit == 0 and ((pos =='long' and c < open_price) or (pos =='short' and  c > open_price)):
                total_score -=20
                sl += 1
                continue

        else:
            left_over = True
            continue




    frequency = [sl, tp1, tp2, tp3, tp3 ]
    if candles_counter == 0:
        print("Zero candles error")
        return 0, 0, 0,0,0


    if total_score == 0 or trades-1 ==0:
        return 0,0,0,0,0

    return total_score, len(historical_data) / (trades-1), frequency, trades-1, empty_candles

def evaluate_strategy_signalIndex1(targets, historical_data, leverage, timeframe):
    trades = 0
    left_over = False
    total_return = 0
    stop_loss = 0
    first_target = 0
    second_target = 0
    third_target = 0
    fourth_target = 0
    candles_counter = len(historical_data)
    total_score = 0
    empty_candles = 0
    real_targets = []
    contra_real_targets = []

    for i, candle in enumerate(historical_data):
        timestamp, o, h, l, c, v = candle

        if not left_over:
            open_price = (o + c) / 2  # Assume we open the hedge position at the middle of the candle
            trades += 1

        highest_target_hit = -1
        pos = None

        for j in range(len(targets) - 1, -1, -1):
            target_price = (targets[j] / 100 / leverage) * open_price + open_price
            contra_target_price = (-targets[j] / 100 / leverage) * open_price + open_price
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)

            if h >= target_price or l <= contra_target_price:
                highest_target_hit = j
                pos = 'long' if h >= target_price else 'short'
                break

        if highest_target_hit == -1:
            left_over = True
            empty_candles += 1
            continue

        left_over = False

        if highest_target_hit == 4:
            total_score += 20
            fourth_target += 1
            continue
        elif highest_target_hit == 3 and (
                (c < open_price * targets[2] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[2] / 100 / leverage + open_price and pos == 'short')):
            total_score += 15
            third_target += 1
            continue
        elif highest_target_hit == 2 and (
                (c < open_price * targets[1] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[1] / 100 / leverage + open_price and pos == 'short')):
            total_score += 10
            second_target += 1
            continue
        elif highest_target_hit == 1 and (
                (c < open_price * targets[0] / 100 / leverage + open_price and pos == 'long') or (
                c > open_price * -targets[0] / 100 / leverage + open_price and pos == 'short')):
            total_score += 5
            first_target += 1
            continue
        elif highest_target_hit == 0 and ((pos == 'long' and c < open_price) or (pos == 'short' and c > open_price)):
            total_score -= 10
            stop_loss += 1
            continue

        # If none of the above conditions are met, the signal has not retraced in this close
        left_over = True

    frequency = [stop_loss, first_target, second_target, third_target, fourth_target]

    if candles_counter == 0:
        return 0, 0, 0, 0, 0

    if trades != sum(frequency):
        trades = sum(frequency)

    if total_score == 0 or trades - 1 == 0:
        return 0, 0, 0, 0, 0

    # Emphasize bigger targets
    # avg_distance = ((targets[4] - targets[3]) + (targets[3] - targets[2]) + (targets[2] - targets[1])) / 3
    # total_score = total_score * avg_distance

    return total_score, len(historical_data) / (
                trades - 1), frequency, trades - 1, empty_candles

"""FINDS ALL POSSIBLE COMBINATIONS OF TAKEOUTS TO USE AFTER THE TARGETS -- NOTE: CURRENTLY AS TKEOUTS WE USE THE FREQUENCY OF TARGETS IN PERCENTAGE FORM!!! SPYMEL WANTED TO ADD LOGIC HERE"""
def generate_takeouts(weights, target):
    best_takeout = None
    takes = list()
    best_score = -1000000000
    for takeout_combo in itertools.combinations(range(1, 101), 5):  # takeouts
        if sum(takeout_combo) != 100:  # Check if the sum of takeouts is 100
            continue
        if takeout_combo[0] * takeout_combo[1] * takeout_combo[2] * takeout_combo[3] * takeout_combo[4] == 0:
            #  and (
            #             takeout_combo[0] >= 10 and takeout_combo[1] >= 10 and takeout_combo[2] >= 10 and
            #             takeout_combo[
            #                 3] >= 10)):
                continue
        takes.append(takeout_combo)
        actual_money = [target[0] * takeout_combo[0],
                        target[0] * takeout_combo[0] + target[1] * takeout_combo[1] + target[0]*(100 - takeout_combo[0]- takeout_combo[1]) - 100* target[0],
                        target[0] * takeout_combo[0] + target[1] * takeout_combo[1] + target[2] * takeout_combo[2] +target[1]*(100 - takeout_combo[0] -takeout_combo[1] - takeout_combo[2]) -100*target[1],
                        target[0] * takeout_combo[0] + target[1] * takeout_combo[1] + target[2] * takeout_combo[2] + target[3] * takeout_combo[3]  +target[2]*(100 - takeout_combo[0]-takeout_combo[1]-takeout_combo[2]) - 100*target[2],
                        target[0] * takeout_combo[0] + target[1] * takeout_combo[1] + target[2] * takeout_combo[2] + target[3] * takeout_combo[3] + target[4] * takeout_combo[4] - 100 * target[4]

                        ]
        profit = list()
        profit.clear()
        w= list()
        w.clear()
        if(len(actual_money)) != len(weights):
            print("error, werights, targers diff len")
            exit()
        else:
            for i in range(len(weights)):
                profit.append(actual_money[i]/100)#- 20*0.1*2 #todo
                w.append(actual_money[i] / 100 * weights[i])  # - 20*0.1*2 #todo
        temp_score = sum(w1 for w1 in w)
        # with open('spyros_logs_takeouts.txt', 'a') as file:
        #     # Save the original stdout
        #     original_stdout = sys.stdout
        #     sys.stdout = file
        #     print(
        #         f"targets {target}, takeouts {takeout_combo}, target weights {weights}, actual money = f(targets, takeouts) -> {actual_money}), score -> {temp_score}, analytical profit per target {actual_money[0] / 100 * weights[0]}, {actual_money[1] / 100 * weights[1]}, {actual_money[2] / 100 * weights[2]}, {actual_money[3] / 100 * weights[3]}, {actual_money[4] * weights[4] / 100}")

        # print(f"targets {target} and takeouts {takeout_combo} with weights {weights} (and actual money = f(targets, takeouts) -> {actual_money}) give score -> {temp_score} or {actual_money[0]/100*weights[0]}, {actual_money[1]/100*weights[1]}, {actual_money[2]/100*weights[2]}, {actual_money[3]/100*weights[3]}, {actual_money[4]*weights[4]/100}")

        if temp_score >best_score:
            best_takeout = takeout_combo
            best_score = temp_score
            best_profit = profit
        # with open('spyros_logs_takeouts.txt', 'a') as file:
        #     # Save the original stdout
        #     original_stdout = sys.stdout
        #     sys.stdout = file
        #     print(f"takeouts list lenght was {len(takes)}")
    return best_takeout, best_profit

"""BRINGS ALL POSSIBLE __ROI__ TARGETS TO CHECK AND FIND THE BEST"""
def generate_combinations():
    # Define the range of possible numbers (greater than 2.5 and less than 50)
    numbers = [i for i in range(5, 50)]  # start from 3 since we need integers greater than 2.5

    valid_combinations = []

    # Generate all combinations of 5 numbers from the list
    for combo in itertools.combinations(numbers, 5):
        # Check if the combination is in ascending order with the required distance
        if (all(combo[i] < combo[i + 1] and combo[i + 1] - combo[i] >= 1 for i in range(4))) :#and combo[4] - combo[3] >= 7.5:
            valid_combinations.append(combo)

    return valid_combinations

def generate_combinations_withDistance(minDistance, minProfit, maxLoss):
    # Define the range of possible numbers (greater than 2.5 and less than 50)
    numbers = [i for i in range(1, 50)]  # start from 3 since we need integers greater than 2.5

    valid_combinations = []

    # Generate all combinations of 5 numbers from the list
    for combo in itertools.combinations(numbers, 5):
        # Check if the combination is in ascending order with the required distance
        if ( (combo[4] - combo[3] >= minDistance) and (combo[3] - combo[2] >= minDistance) and (combo[2] - combo[1] >= minDistance)): # and combo[0]>=minDistance:???# and (combo[0]<=maxLoss) ):
            if combo[1] - combo[0] >= minProfit:
                valid_combinations.append(combo)

    return valid_combinations

def EVALUATE_TRADITIONAL(targets, prices, takeouts=None):
    left_over = False
    total_return = 0
    re_open = 0
    re_1 = 0
    re_2 = 0
    re_3 = 0
    extr = 0

    total_score = 0
    empty_candles = 0
    real_targets = list()
    contra_real_targets = list()

    for i in range(len(prices)):
        cur = prices[i]

        if left_over == False:
            open_price = cur
        else:
            empty_candles += 1

        highest_target_hit = -10  # Track the highest target hit in this candle

        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100) * open_price + open_price
            contra_target_price = (-targets[j] / 100) * open_price + open_price
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100) * open_price + open_price
            contra_target_price = (-targets[j] / 100) * open_price + open_price
            if cur >= target_price or cur <= contra_target_price:
                highest_target_hit = j
                if cur >= target_price: pos = 'long'
                if cur <= contra_target_price: pos = 'short'
                break  # Once a target is hit, no need to check further targets

        if highest_target_hit == -10:
            left_over = True
            continue

        left_over = False
        if highest_target_hit == 4:  # Extreme case: 5th target is hit

            if takeouts is None: total_score -= 20  # Subtract points for extreme case
            else: total_score -= 20*takeouts[4]/100
            extr += 1
            continue
        elif (highest_target_hit == 3) and (
                (cur < open_price * targets[2] / 100  + open_price and pos == 'long') or (
                cur > open_price * -targets[2] / 100  + open_price and pos == 'short')):

            if takeouts is None:total_score += 3  # Score for retracing to the 3rd TP
            else: total_score += 3*takeouts[3]/100
            re_3 += 1

            continue

        elif highest_target_hit == 2 and (
                (cur < open_price * targets[1] / 100 + open_price and pos == 'long') or (
                cur > open_price * -targets[1] / 100 + open_price and pos == 'short')):

            if takeouts is None:total_score += 5  # Score for retracing to the 2nd TP
            else: total_score += 5*takeouts[2]/100
            re_2 += 1

            continue

        elif highest_target_hit == 1 and (
                (cur < open_price * targets[0] / 100 + open_price and pos == 'long') or (
                cur > open_price * -targets[0] / 100 + open_price and pos == 'short')):

            if takeouts is None:total_score += 7
            else: total_score += 7*takeouts[1]/100
            re_1 += 1
            continue

        elif highest_target_hit == 0 and (
                (pos == 'long' and cur < open_price) or (pos == 'short' and cur > open_price)):

            if takeouts is None:total_score += 9
            else: total_score += 9*takeouts[0]/100
            re_open += 1
            continue

        else:
            left_over = True
            continue

    total_cases = re_open + re_1 + re_2 + re_3 + extr
    frequency = [re_open/total_cases*100 if total_cases!=0 else 0, re_1/total_cases*100 if total_cases!=0 else 0, re_2/total_cases*100 if total_cases!=0 else 0, re_3/total_cases*100 if total_cases!=0 else 0, extr/total_cases*100 if total_cases!=0 else 0]
    # print(f"checked {k} candles")


    return total_score, frequency

def EVALUATE_TRADITIONAL_REVERSED(targets, prices, takeouts=None):
    left_over = False
    total_return = 0
    re_open = 0
    re_1 = 0
    re_2 = 0
    re_3 = 0
    extr = 0

    total_score = 0
    empty_candles = 0
    real_targets = list()
    contra_real_targets = list()

    for i in range(len(prices)):
        cur = prices[i]

        if left_over == False:
            open_price = cur
        else:
            empty_candles += 1

        highest_target_hit = -10  # Track the highest target hit in this candle

        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100) * open_price + open_price
            contra_target_price = (-targets[j] / 100) * open_price + open_price
            real_targets.append(target_price)
            contra_real_targets.append(contra_target_price)
        for j in range(len(targets) - 1, -1, -1):  # Start checking from the highest target
            target_price = (targets[j] / 100) * open_price + open_price
            contra_target_price = (-targets[j] / 100) * open_price + open_price
            if cur >= target_price or cur <= contra_target_price:
                highest_target_hit = j
                if cur >= target_price: pos = 'long'
                if cur <= contra_target_price: pos = 'short'
                break  # Once a target is hit, no need to check further targets

        if highest_target_hit == -10:
            left_over = True
            continue

        left_over = False
        if highest_target_hit == 4:  # Extreme case: 5th target is hit

            if takeouts is None: total_score += 20  # Subtract points for extreme case
            else: total_score += 20*takeouts[3]/100
            extr += 1
            continue
        elif (highest_target_hit == 3) and (
                (cur < open_price * targets[2] / 100  + open_price and pos == 'long') or (
                cur > open_price * -targets[2] / 100  + open_price and pos == 'short')):

            if takeouts is None:total_score += 10  # Score for retracing to the 3rd TP
            else: total_score += 10*takeouts[3]/100
            re_3 += 1

            continue

        elif highest_target_hit == 2 and (
                (cur < open_price * targets[1] / 100 + open_price and pos == 'long') or (
                cur > open_price * -targets[1] / 100 + open_price and pos == 'short')):

            if takeouts is None:total_score += 5  # Score for retracing to the 2nd TP
            else: total_score += 5*takeouts[2]/100
            re_2 += 1

            continue

        elif highest_target_hit == 1 and (
                (cur < open_price * targets[0] / 100 + open_price and pos == 'long') or (
                cur > open_price * -targets[0] / 100 + open_price and pos == 'short')):

            if takeouts is None:total_score += 3
            else: total_score += 3*takeouts[1]/100
            re_1 += 1
            continue

        elif highest_target_hit == 0 and (
                (pos == 'long' and cur < open_price) or (pos == 'short' and cur > open_price)):

            if takeouts is None:total_score -= 9
            else: total_score -= 9
            re_open += 1
            continue

        else:
            left_over = True
            continue

    total_cases = re_open + re_1 + re_2 + re_3 + extr
    frequency = [re_open/total_cases*100 if total_cases!=0 else 0, re_1/total_cases*100 if total_cases!=0 else 0, re_2/total_cases*100 if total_cases!=0 else 0, re_3/total_cases*100 if total_cases!=0 else 0, extr/total_cases*100 if total_cases!=0 else 0]
    # print(f"checked {k} candles")


    return total_score, frequency



def ENH_EEA_DYN5_CALCUALTE_TARGETS_TRADITIONAL(prices, use_frequency_as_takeouts=True):
    profits = np.arange(0.5, 5.5, 0.5)

    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=5):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    takeouts = combinations
    targets_list = uiui.generate_combinations(profits, 0.24)

    best_targets = None
    best_score = -float('inf')
    if use_frequency_as_takeouts:
        for targets in targets_list:
                score, freq = EVALUATE_TRADITIONAL(targets, prices)
                if score > best_score:
                    best_score = score
                    best_freq = freq
                    best_targets = targets
        return best_targets, best_freq
    else:
        best_takeout=None
        for targets in targets_list:
            for takeout in takeouts:
                score , freq= EVALUATE_TRADITIONAL(targets, prices, takeout)
                if score > best_score:
                    best_score = score
                    best_targets = targets
                    best_takeout = takeout
        return best_targets, best_takeout

def ENH_EEA_DYN5_CALCUALTE_TARGETS_TRADITIONAL_REVERSED(prices, use_frequency_as_takeouts=True):
    profits = np.arange(0.5, 5.5, 0.5)

    combinations = []
    for combo in itertools.product([1, 2, 3, 4, 5, 0], repeat=4):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    takeouts = combinations
    targets_list = uiui.generate_combinations(profits, 0.24)

    best_targets = None
    best_score = -float('inf')
    if use_frequency_as_takeouts:
        for targets in targets_list:
                score, freq = EVALUATE_TRADITIONAL_REVERSED(targets, prices)
                if score > best_score:
                    best_score = score
                    best_freq = freq
                    best_targets = targets
        return best_targets, best_freq
    else:
        best_takeout=None
        for targets in targets_list:
            for takeout in takeouts:
                score , freq= EVALUATE_TRADITIONAL_REVERSED(targets, prices, takeout)
                if score > best_score:
                    best_score = score
                    best_targets = targets
                    best_takeout = takeout
        return best_targets, best_takeout

"""CALCULATES THE BEST TARGETS -- AND SUGGESTED TAKEOUTS THOUGH THEY ARE NOT USED CURRENTLY"""
def calc5_retrace(symbol, timeframe, leverage, hours_to_check):
    start = time.time()

    # Fetch historical candle data
    candles_data = UiUiTheAnalyser.fetch_ohlcv(symbol, timeframe, hours_to_check)
    print("using {} candles, check if that coresponds to requested {}".format(len(candles_data), f"{hours_to_check} hours expressed in timeframe: {timeframe}"))
    n = len(candles_data)

    for i in range(n):
        candle = candles_data[i]
        #print(candle)
        timestamp, o, h, l, c, v = candle

    # Define ranges for targets and takeouts
    targets_list = [
        [2.5, 5, 7.5, 10, 20],
        [2.5, 5, 7.5, 10, 30],
        [2.5, 5, 7.5, 10, 40],
        [2.5, 5, 7.5, 10, 50],
        [5, 10, 15, 20, 25],
        [5, 10, 15, 20, 30],
        [5, 10, 15, 20, 35],
        [5, 10, 15, 20, 40],
        [5, 10, 15, 20, 45],
        [5, 10, 15, 20, 50],
        [5, 7.5, 15, 20, 30],
        [5, 7.5, 15, 20, 40],
        [5, 7.5, 15, 20, 50],
        [2.5, 5, 7.5, 10, 20],
        [2.5, 5, 7.5, 10, 25],
        [2.5, 7.5, 12.5, 17.5, 25],
        [2.5, 7.5, 12.5, 17.5, 30],
        [2.5, 7.5, 12.5, 17.5, 40]
    ]
    targets_list = generate_combinations()
    #targets_list = [
        # [2.5, 5, 7.5, 10, 20],
        # [2.5, 5, 7.5, 10, 30]]
    best_targets = None
    best_score = -float('inf')
    best_Avg = None
    best_freq = None
    best_empty = None
    best_prices = None
    best_contra_prices = None
    #total_trades = None

    for targets in targets_list:
            score, avg, freq, total_cases, empty, prices, contra_prices  = evaluate_strategy(targets, candles_data, leverage, timeframe)
            #score, avg, freq, total_cases, empty = evaluate_strategy1(targets, candles_data, leverage, timeframe)
            #print(f" targets {targets}, score {score}, trades {total_cases}")
            if score > best_score:
                best_score = score
                best_Avg = avg
                best_freq = freq
                best_targets = targets
                total_trades = total_cases
                best_empty = empty
                best_prices = prices
                best_contra_prices = contra_prices
    #print(best_targets)
    #evaluate_strategy_logging(best_targets, candles_data, leverage,timeframe)


    print("simulated {} total trades".format(total_trades))
    print("skipped empty  {} candles".format(best_empty))


    percentages_freq = list()
    if total_trades ==0:
        print("recalcing...\n")
        return calc5_retrace(symbol, timeframe, leverage, hours_to_check+1)
        #percentages_freq=[30,20,20,20,10]
    else:
        if sum(best_freq) != total_trades:
            print("error, total_Trades != sum of freqeuncies, gonna use second as total trades")
            for befre in best_freq:
                percentages_freq.append(befre / sum(x for x in best_freq) * 100)
        else:
            for befre in best_freq:
                percentages_freq.append(befre/total_trades*100)

    print("Best Targets:", best_targets)
    #print(f"those targets correspond to {best_prices} for long and {best_contra_prices} for short")
    print("with Score index :", best_score)
    print("Avg {} candles for a trade of timeframe {}".format(best_Avg, timeframe))
    print("With frequency:  {} or {} in percentage".format(best_freq, percentages_freq))
    duration = time.time() - start
    print("total duration : {} seconds ".format(duration))
    #best_takeouts, corr_profit = generate_takeouts(best_freq, best_targets)
    print(f"percentage takeouts are {percentages_freq} based on targets' frequency")
    #print("suggested takeouts are {} based on weights frequency of targets {} and give profit profit per target -> {} )".format(best_takeouts, best_freq, corr_profit))
    print("btw, im Begriif zum Retracement Index:")

    # string_modified_coin = symbol.strip('USDT')
    # string_modified_coin = string_modified_coin + '/' + 'USDT'
    UiUiTheAnalyser.retracement_index_new(symbol)
    #print("though currently the frequency of targets will be used")
    #TODO: check this out
    #return best_targets, best_freq, percentages_freq
    #return best_targets, generate_takeouts(best_freq,best_targets)
    return best_targets, percentages_freq, percentages_freq #to retrun in third postion actual best takeouts

def calc5_retrace2(symbol, timeframe, leverage, hours_to_check):
    start = time.time()

    # Fetch historical candle data
    candles_data = UiUiTheAnalyser.fetch_ohlcv(symbol, timeframe, hours_to_check)
    print("using {} candles, check if that coresponds to requested {}".format(len(candles_data), f"{hours_to_check} hours expressed in timeframe: {timeframe}"))
    n = len(candles_data)

    for i in range(n):
        candle = candles_data[i]
        #print(candle)
        timestamp, o, h, l, c, v = candle

    # Define ranges for targets and takeouts
    targets_list = [
        [2.5, 5, 7.5, 10, 20],
        [2.5, 5, 7.5, 10, 30],
        [2.5, 5, 7.5, 10, 40],
        [2.5, 5, 7.5, 10, 50],
        [5, 10, 15, 20, 25],
        [5, 10, 15, 20, 30],
        [5, 10, 15, 20, 35],
        [5, 10, 15, 20, 40],
        [5, 10, 15, 20, 45],
        [5, 10, 15, 20, 50],
        [5, 7.5, 15, 20, 30],
        [5, 7.5, 15, 20, 40],
        [5, 7.5, 15, 20, 50],
        [2.5, 5, 7.5, 10, 20],
        [2.5, 5, 7.5, 10, 25],
        [2.5, 7.5, 12.5, 17.5, 25],
        [2.5, 7.5, 12.5, 17.5, 30],
        [2.5, 7.5, 12.5, 17.5, 40]
    ]
    targets_list = generate_combinations()
    #targets_list = [
        # [2.5, 5, 7.5, 10, 20],
        # [2.5, 5, 7.5, 10, 30]]
    best_targets = None
    best_score = -float('inf')
    best_Avg = None
    best_freq = None
    best_empty = None
    best_prices = None
    best_contra_prices = None
    #total_trades = None

    for targets in targets_list:
            score, avg, freq, total_cases, empty, prices, contra_prices  = evaluate_strategy2(targets, candles_data, leverage, timeframe)
            #score, avg, freq, total_cases, empty = evaluate_strategy1(targets, candles_data, leverage, timeframe)
            #print(f" targets {targets}, score {score}, trades {total_cases}")
            if score > best_score:
                best_score = score
                best_Avg = avg
                best_freq = freq
                best_targets = targets
                total_trades = total_cases
                best_empty = empty
                best_prices = prices
                best_contra_prices = contra_prices
    #print(best_targets)
    #evaluate_strategy_logging(best_targets, candles_data, leverage,timeframe)


    print("simulated {} total trades".format(total_trades))
    print("skipped empty  {} candles".format(best_empty))


    percentages_freq = list()
    if total_trades ==0:
        print("recalcing...\n")
        return calc5_retrace(symbol, timeframe, leverage, hours_to_check+1)
        #percentages_freq=[30,20,20,20,10]
    else:
        if sum(best_freq) != total_trades:
            print("error, total_Trades != sum of freqeuncies, gonna use second as total trades")
            for befre in best_freq:
                percentages_freq.append(befre / sum(x for x in best_freq) * 100)
        else:
            for befre in best_freq:
                percentages_freq.append(befre/total_trades*100)

    print("Best Targets:", best_targets)
    #print(f"those targets correspond to {best_prices} for long and {best_contra_prices} for short")
    print("with Score index :", best_score)
    print("Avg {} candles for a trade of timeframe {}".format(best_Avg, timeframe))
    print("With frequency:  {} or {} in percentage".format(best_freq, percentages_freq))
    duration = time.time() - start
    print("total duration : {} seconds ".format(duration))
    #best_takeouts, corr_profit = generate_takeouts(best_freq, best_targets)
    print(f"percentage takeouts are {percentages_freq} based on targets' frequency")
    #print("suggested takeouts are {} based on weights frequency of targets {} and give profit profit per target -> {} )".format(best_takeouts, best_freq, corr_profit))
    print("btw, im Begriif zum Retracement Index:")

    # string_modified_coin = symbol.strip('USDT')
    # string_modified_coin = string_modified_coin + '/' + 'USDT'
    UiUiTheAnalyser.retracement_index_new(symbol)
    #print("though currently the frequency of targets will be used")
    #TODO: check this out
    #return best_targets, best_freq, percentages_freq
    #return best_targets, generate_takeouts(best_freq,best_targets)
    return best_targets, percentages_freq, percentages_freq #to retrun in third postion actual best takeouts

def calc5_retrace2_minD_minP(symbol, timeframe, leverage, minD, minP, hours_to_check):
    start = time.time()

    # Fetch historical candle data
    candles_data = UiUiTheAnalyser.fetch_ohlcv(symbol, timeframe, hours_to_check)
    #print("using {} candles, check if that coresponds to requested {}".format(len(candles_data), f"{hours_to_check} hours expressed in timeframe: {timeframe}"))
    n = len(candles_data)

    for i in range(n):
        candle = candles_data[i]

    targets_list = generate_combinations_withDistance(minDistance=minD, minProfit=minP, maxLoss=minP)
    #targets_list = [
        # [2.5, 5, 7.5, 10, 20],
        # [2.5, 5, 7.5, 10, 30]]
    best_targets = None
    best_score = -float('inf')
    best_Avg = None
    best_freq = None
    best_empty = None
    best_prices = None
    best_contra_prices = None
    #total_trades = None

    for targets in targets_list:
            score, avg, freq, total_cases, empty, prices, contra_prices  = evaluate_strategy2_index(targets, candles_data, leverage, timeframe)
            #score, avg, freq, total_cases, empty = evaluate_strategy1(targets, candles_data, leverage, timeframe)
            #print(f" targets {targets}, score {score}, trades {total_cases}")
            if score > best_score:
                best_score = score
                best_Avg = avg
                best_freq = freq
                best_targets = targets
                total_trades = total_cases
                best_empty = empty
                best_prices = prices
                best_contra_prices = contra_prices
    #print(best_targets)
    #evaluate_strategy_logging(best_targets, candles_data, leverage,timeframe)


    # print("simulated {} total trades".format(total_trades))
    # print("skipped empty  {} candles".format(best_empty))


    percentages_freq = list()
    if total_trades ==0:
        print("recalcing...\n")
        return calc5_retrace2_minD_minP(symbol, timeframe, leverage, minD, minP, hours_to_check+1)
        #percentages_freq=[30,20,20,20,10]
    else:
        if sum(best_freq) != total_trades:
            #print("error, total_Trades != sum of freqeuncies, gonna use second as total trades")
            for befre in best_freq:
                percentages_freq.append(befre / sum(x for x in best_freq) * 100)
        else:
            for befre in best_freq:
                percentages_freq.append(befre/total_trades*100)

    print("Best Targets:", best_targets)
    #print(f"those targets correspond to {best_prices} for long and {best_contra_prices} for short")
    print("with Score index :", best_score)
    #print("Avg {} candles for a trade of timeframe {}".format(best_Avg, timeframe))
    #print("With frequency:  {} or {} in percentage".format(best_freq, percentages_freq))
    duration = time.time() - start
    #print("total duration : {} seconds ".format(duration))
    #best_takeouts, corr_profit = generate_takeouts(best_freq, best_targets)
    #print(f"percentage takeouts are {percentages_freq} based on targets' frequency")
    #print("suggested takeouts are {} based on weights frequency of targets {} and give profit profit per target -> {} )".format(best_takeouts, best_freq, corr_profit))
    # print("btw, im Begriif zum Retracement Index:")
    #
    # # string_modified_coin = symbol.strip('USDT')
    # # string_modified_coin = string_modified_coin + '/' + 'USDT'
    # UiUiTheAnalyser.retracement_index_new(symbol)
    #print("though currently the frequency of targets will be used")
    #TODO: check this out
    #return best_targets, best_freq, percentages_freq
    #return best_targets, generate_takeouts(best_freq,best_targets)
    return best_targets, percentages_freq, percentages_freq #to retrun in third postion actual best takeouts

def calc5_retrace_signalIndex(symbol, timeframe, leverage, minDistance, minProfit, maxLoss, hours_to_check):
    start = time.time()

    # Fetch historical candle data
    candles_data = UiUiTheAnalyser.fetch_ohlcv(symbol, timeframe, hours_to_check)


    targets_list = generate_combinations_withDistance(minDistance, minProfit, maxLoss)
    print(len(targets_list))

    best_targets = None
    best_score = -float('inf')

    best_freq = None

    total_trades = None
    start_time = time.time()
    for targets in targets_list:

            score, avg, freq, total_cases, empty = evaluate_strategy_signalIndex0(targets, candles_data, leverage, timeframe)
            if score > best_score:
                best_score = score
                best_Avg = avg
                best_freq = freq
                best_targets = targets
                total_trades = total_cases
                best_empty = empty
    print(f"calculated in {time.time() - start_time} seconds")
    if total_trades == 0:
        print("recalcing...\n")
        return calc5_retrace_signalIndex(symbol, timeframe, leverage, minDistance, minProfit, maxLoss, hours_to_check)

    print(f"Best Targets: {best_targets} with Score index : {best_score} and frequency over past {hours_to_check} -> {best_freq} (sl, tp1,  tp2, tp3, tp4)")
    duration = time.time() - start
    print("total duration : {} seconds ".format(duration))
    return best_targets

# from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
# ANH = ANH_backTest(fees=0)
def calculate_targets_entropy(df, current_i, do_parallel=False, how_many_targets=4, net_weight=0.7, avg_pnl_weight=0.3):
    target_adj_f = [0.5, 1, 1.5, 2, 2.5, 3, 4]
    look_backs = [30, 45, 60, 90, 120, 180, 240, 300, 360, 420, 480, 540, 600]
    entropied = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 35, 40, 45]

    if current_i < 600:
        return None, None, None, "it needs feed data up to 5 hours before to start working"

    test_df = []

    def process_combination(look_back, target_adj, ent):
        statistics, cases = ANH.NOOH_MINI_ENTROPY(df=df.copy(), how_many_targets=how_many_targets, look_back=look_back,
                                              num_bins=ent, target_adjustment_factor=target_adj)
        return {'look_back': look_back, 'target_adj': target_adj, 'ent': ent, 'statistics': statistics, 'cases': cases}

    if do_parallel:
        results = Parallel(n_jobs=4)(
            delayed(process_combination)(look_back, target_adj, ent) for look_back in look_backs for target_adj in
            target_adj_f for ent in entropied)
        test_df = pd.DataFrame(results)
    else:
        for look_back in look_backs:
            for target_adj in target_adj_f:
                for ent in entropied:
                    result = process_combination(look_back, target_adj, ent)
                    test_df.append(result)
        test_df = pd.DataFrame(test_df)

    # Calculate score
    def calculate_score(row):
        statistics = row['statistics']
        score = 0
        # More returns to open (first element) is better
        score += statistics[0] * 10
        # Fewer returns to extreme (last element) is better
        score -= statistics[-1] * 10
        # Intermediate cases are scored by their distance from the first and last element
        for i in range(1, len(statistics) - 1):
            distance_from_open = i
            distance_from_extreme = len(statistics) - 1 - i
            score += statistics[i] * (distance_from_extreme - distance_from_open)
        return score

    test_df['score'] = test_df.apply(calculate_score, axis=1)
    optimal_row = test_df.loc[test_df['score'].idxmax()]
    return optimal_row['look_back'], optimal_row['target_adj'], optimal_row['ent']
