import time

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting import BackTestingService

"""process to score a roi Target"""
def process(target, leverage, format, data):
    """The doubling here happens because we need targets that can go straight up to 2nd target to get profit, first indicates open"""
    target = 2*target
    trades = 0
    new_open_price = True
    long_score = 0
    longClarity = True
    shortClarity = True
    short_score = 0
    pos = 'not'

    for i, candle in enumerate(data):
        timestamp, o, h, l, c, v = candle

        if new_open_price == True:
            new_open_price = False
            open_price = (o + c) / 2  # Assume we open the hedge position at the middle of the candle
            long_target_price = uiui.decomposeTarget(open_price, leverage, target, format, side='LONG')
            short_target_price = uiui.decomposeTarget(open_price, leverage, target, format, side='SHORT')
            trades += 1
            continue

        else:

            """FINDING SOME TARGETS HIT"""
            if h > long_target_price or l < short_target_price:
                if h > long_target_price: pos = 'long'
                if l < short_target_price: pos = 'short'

                """check clarity"""
                if  pos == 'long':
                    for j in range(i):
                        if data[j][3] < short_target_price: #if l of j-th candle < short_target
                            #print("target not clear")
                            longClarity = False
                elif  pos == 'short':
                    for j in range(i):
                        if data[j][2] > long_target_price: #if h of j-th candle < short_target
                            #print("target not clear")
                            shortClarity = False

            """checking if targets are acceptable and scoring them"""
            if pos == 'long' and longClarity:
                long_score = long_score + 10*i
                new_open_price = True #target secured check if we have more hits in that candles

            elif pos == 'short' and shortClarity:
                short_score = short_score + 10 * i
                new_open_price = True  # target secured check if we have more hits in that candles


    return long_score, short_score



"""general function to find the best minD"""
def calculateMinDistance(symbol, leverage, format, timeframe='1m', hours_to_check=1):
    #Get the wanted Data
    candles_data = uiui.fetch_ohlcv(symbol, timeframe, hours_to_check)
    #print("candles used : {}".format(len(candles_data)))
    bestLongMinDistance = None
    bestLongMinDistanceScore = 0
    bestShortMinDistance = None
    bestShortMinDistanceScore = 0
    for counter in range(1,25):
        roi = counter + 1
        long_score, short_score = process(roi, leverage, format, candles_data)
        #print(f"ROI target {roi}% scored long: {long_score} and short: {short_score}")

        if long_score is not None:
            if long_score > bestLongMinDistanceScore:
                bestLongMinDistance = roi
                bestLongMinDistanceScore = long_score
        if short_score is not None:
            if short_score > bestShortMinDistanceScore:
                bestShortMinDistance = roi
                bestShortMinDistanceScore = short_score

    if bestLongMinDistance is None and bestShortMinDistance is None:
        print("recalcing minDistance...")
        return calculateMinDistance(symbol, leverage, format, timeframe='1m', hours_to_check=hours_to_check+1)
    elif bestLongMinDistance is None and bestShortMinDistance is not None:
        print("long minDistance is None gonna use shorts'...")
        print(f"minD is {bestShortMinDistance}")
        return bestShortMinDistance, bestShortMinDistance
    elif bestShortMinDistance is None and bestLongMinDistance is not None:
        print("short minDistance is None gonna use longs'...")
        print(f"minD is {bestLongMinDistance}")
        return bestLongMinDistance, bestLongMinDistance
    else:
        print(f"Best minimum distance found for long: {bestLongMinDistance}% with score : {bestLongMinDistanceScore} and for short: {bestShortMinDistance}% with score {bestShortMinDistanceScore} --all that using leverage: {leverage}")
        return bestLongMinDistance, bestShortMinDistance


# start = time.time()
# leverage_list = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50]
# for leverage in leverage_list:
#     longD, shortD = calculateMinDistance('AEVO/USDT', leverage, 3, '1m', hours_to_check=2)
# print(f"Task executed in {time.time() - start} seconds")





