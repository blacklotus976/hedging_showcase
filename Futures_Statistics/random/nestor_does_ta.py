from Futures_Statistics.secrets_config import SECRETS
import ccxt
import pandas as pd
from Futures_Statistics.extras.PatternPy.tradingpatterns import tradingpatterns as trd
import time
from datetime import timedelta
import warnings
from datetime import datetime
from Futures_Statistics.Clients import bybit_Client_hosted
# Configure your exchange and symbol
exchange_id = 'binance'
symbol = 'AEVO/USDT'
timeframes = ['30m', '1h', '4h', '1d']  # Timeframes to check
risk_reward_ratio = 2.0  # Example: Risk-Reward Ratio for TP and SL

#bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_SPY_API_KEY"], api_secret=SECRETS["BYBIT_SPY_API_SECRET"]) spymel
bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])

# Ignore FutureWarning
warnings.simplefilter(action='ignore', category=FutureWarning)

# Initialize CCXT exchange
exchange_class = getattr(ccxt, exchange_id)
exchange = exchange_class({
    'enableRateLimit': True,  # required by the Manual
})


def fetch_ohlcv_backTest(symbol, interval, start_time):
    exchange = ccxt.binance()  # Replace with your exchange if different
    ohlcv_data = []

    # Convert start_time to datetime if it's not already
    if isinstance(start_time, float):
        start_time = datetime.fromtimestamp(start_time)

    # Convert start_time to milliseconds
    since = int(start_time.timestamp() * 1000)

    while True:
        # Fetch OHLCV data
        data = exchange.fetch_ohlcv(symbol, interval, since=since, limit=1000)
        if not data:
            break

        ohlcv_data.extend(data)
        since = data[-1][0] + (1 * 60 * 1000)  # Move to the next timestamp after the last fetched

        # Break if we've caught up to the current time
        if data[-1][0] >= exchange.parse8601(exchange.iso8601(exchange.milliseconds() - (1 * 60 * 1000))):
            break

    return ohlcv_data
# Function to fetch OHLCV data
def fetch_ohlcv(symbol, timeframe, hours=1, limit=1000):

    since = datetime.now() - timedelta(hours)
    since_timestamp = int(since.timestamp() * 1000)
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return df

# Function to check for trading signals
def check_trading_signals(df, timeframe):
    signals = []

    # Detect patterns
    df = trd.detect_head_shoulder(df.copy())
    df = trd.detect_multiple_tops_bottoms(df.copy())
    df = trd.calculate_support_resistance(df.copy())
    df = trd.detect_triangle_pattern(df.copy())
    df = trd.detect_wedge(df.copy())
    df = trd.detect_channel(df.copy())
    df = trd.detect_double_top_bottom(df.copy())
    df = trd.detect_trendline(df.copy())

    # Define pattern priorities
    pattern_priority = [
        ('head_shoulder_pattern', 'Head and Shoulder', 'Inverse Head and Shoulder'),
        ('double_pattern', 'Double Top', 'Double Bottom'),
        ('multiple_top_bottom_pattern', 'Multiple Top', 'Multiple Bottom'),
        ('triangle_pattern', 'Ascending Triangle', 'Descending Triangle'),
        ('wedge_pattern', 'Wedge Up', 'Wedge Down'),
        ('channel_pattern', 'Channel Up', 'Channel Down'),
        ('support', 'Support', 'Support'),  # Support doesn't have a direction but included for completeness
        ('resistance', 'Resistance', 'Resistance')  # Resistance doesn't have a direction but included for completeness
    ]

    for pattern_name, sell_pattern, buy_pattern in pattern_priority:
        if pattern_name in df.columns:
            pattern_result = df[df[pattern_name].notna()]
            if not pattern_result.empty:
                pattern = pattern_result.iloc[-1]
                if pattern[pattern_name] == sell_pattern:
                    direction = 'SELL'
                    sl_price = pattern['high_roll_max']
                    tp_price = pattern['Close'] - (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                elif pattern[pattern_name] == buy_pattern:
                    direction = 'BUY'
                    sl_price = pattern['low_roll_min']
                    tp_price = pattern['Close'] + (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                else:
                    continue  # Skip patterns that do not match sell or buy patterns

                signal = {
                    'timeframe': timeframe,
                    'pattern': pattern_name,
                    'direction': direction,
                    'entry_price': pattern['Close'],
                    'tp_price': tp_price,
                    'sl_price': sl_price,
                    'time' : time.time(),
                }

                # Check for existing signal with lower priority and replace if necessary
                existing_signal = None
                for s in signals:
                    if s['timeframe'] == timeframe:
                        existing_signal = s
                        break

                if existing_signal:
                    existing_priority_index = next((i for i, p in enumerate(pattern_priority) if p[0] == existing_signal['pattern']), float('inf'))
                    current_priority_index = next((i for i, p in enumerate(pattern_priority) if p[0] == pattern_name), float('inf'))
                    if current_priority_index < existing_priority_index:
                        signals.remove(existing_signal)
                        signals.append(signal)
                else:
                    signals.append(signal)

    return signals

def check_trading_signals_logs(df, timeframe):
    signals = []
    countB = 0
    countS = 0
    Bavg_entry = 0
    Bavg_target = 0
    Bavg_stop = 0

    Savg_entry = 0
    Savg_target = 0
    Savg_stop = 0
    # Detect patterns
    df = trd.detect_head_shoulder(df.copy())
    df = trd.detect_multiple_tops_bottoms(df.copy())
    df = trd.calculate_support_resistance(df.copy())
    df = trd.detect_triangle_pattern(df.copy())
    df = trd.detect_wedge(df.copy())
    df = trd.detect_channel(df.copy())
    df = trd.detect_double_top_bottom(df.copy())
    df = trd.detect_trendline(df.copy())

    # Define pattern priorities
    pattern_priority = [
        ('head_shoulder_pattern', 'Head and Shoulder', 'Inverse Head and Shoulder'),
        ('double_pattern', 'Double Top', 'Double Bottom'),
        ('multiple_top_bottom_pattern', 'Multiple Top', 'Multiple Bottom'),
        ('triangle_pattern', 'Ascending Triangle', 'Descending Triangle'),
        ('wedge_pattern', 'Wedge Up', 'Wedge Down'),
        ('channel_pattern', 'Channel Up', 'Channel Down'),
        ('support', 'Support', 'Support'),  # Support doesn't have a direction but included for completeness
        ('resistance', 'Resistance', 'Resistance')  # Resistance doesn't have a direction but included for completeness
    ]

    for pattern_name, sell_pattern, buy_pattern in pattern_priority:
        if pattern_name in df.columns:
            pattern_result = df[df[pattern_name].notna()]
            if not pattern_result.empty:
                pattern = pattern_result.iloc[-1]
                if pattern[pattern_name] == sell_pattern:
                    direction = 'SELL'
                    sl_price = pattern['high_roll_max']
                    tp_price = pattern['Close'] - (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                elif pattern[pattern_name] == buy_pattern:
                    direction = 'BUY'
                    sl_price = pattern['low_roll_min']
                    tp_price = pattern['Close'] + (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                else:
                    continue  # Skip patterns that do not match sell or buy patterns

                signal = {
                    'timeframe': timeframe,
                    'pattern': pattern_name,
                    'direction': direction,
                    'entry_price': pattern['Close'],
                    'tp_price': tp_price,
                    'sl_price': sl_price,
                    'time': time.time()
                }

                # print("====================================================")
                # print(f"Signal Detected on {symbol} at {timeframe}:")
                # print("----------------------------------------------------")
                # print(f"Pattern: {pattern_name}")
                # print(f"Direction: {direction}")
                # print(f"Entry Price: {pattern['Close']}")
                # print(f"Take Profit Price: {tp_price}")
                # print(f"Stop Loss Price: {sl_price}")
                # print("====================================================")

                # Check for existing signal with lower priority and replace if necessary
                existing_signal = None
                for s in signals:
                    if s['timeframe'] == timeframe:
                        existing_signal = s
                        break

                if existing_signal:
                    existing_priority_index = next((i for i, p in enumerate(pattern_priority) if p[0] == existing_signal['pattern']), float('inf'))
                    current_priority_index = next((i for i, p in enumerate(pattern_priority) if p[0] == pattern_name), float('inf'))
                    if current_priority_index < existing_priority_index:
                        signals.remove(existing_signal)
                        signals.append(signal)
                else:
                    signals.append(signal)

    for signal in signals:
        if signal['direction'] == 'BUY':
            countB+=1
            Bavg_entry = Bavg_entry + signal['entry_price']
            Bavg_target = Bavg_target + signal['tp_price']
            Bavg_stop = Bavg_stop + signal['sl_price']

        if signal['direction'] == 'SELL':
            countS+=1
            Savg_entry = Savg_entry + signal['entry_price']
            Savg_target = Savg_target + signal['tp_price']
            Savg_stop = Savg_stop + signal['sl_price']

    if countB > countS:
        return ['BUY', Bavg_entry/countB, Bavg_target/countB, Bavg_stop/countB]
    elif countB == countS:
        return ['HOLD',0,0,0]
    else:
        return ['SHORT', Savg_entry / countS, Savg_target / countS, Savg_stop / countS]

def dummy_loggs(mod, symbo, entry, target, stoploss, roi_targets, takeouts):
    print("========================================================")
    print("NEW POSITION")
    print("========================================================")
    print(f"Opening a {mod} on Coin {symbo} using entry {entry}, target {target} and stoploss {stoploss}")


    print("ROI TARGETS ARE: {}".format(roi_targets))
    print("using takeouts: {}".format(takeouts))

def handle_signal(symbol, entry, sl, tp, mod, roi_targets, takeouts,leverage):
    tp1= False
    tp2= False
    tp3= False
    tp4= False
    profit = None
    case = None
    position_opened = False
    trading_amount = 100
    run = True
    print("started handling")
    #TODO: add profit to return and finalize function
    while run:
            #timeframe control USE TIMEFRAME IF MINUTES, WHEN HOURS *60
            #time.sleep(5)
            time.sleep(0.5)
            try:
                current_price = float(bybit_api.get_future_price(symbol))
            except Exception as e:
                print(e)
                print("waiting for 20sec and retrying")
                time.sleep(20)
            if not position_opened:
                if mod == 'SELL':
                    if current_price >= sl:
                        #print("signal getting skipped, price already greater than stoploss")
                        run = False
                    if current_price >= entry and current_price <= entry + abs(entry - sl)*(0.5):
                        dummy_loggs(mod,symbol, entry, tp, sl, roi_targets, takeouts )
                        print("position opened at price {}".format(current_price))

                        open_price = current_price
                        sl = sl = open_price - entry +sl
                        print("force adjusted sl price to {}".format(sl))
                        position_opened = True
                        profit = 0
                        continue
                    elif current_price < entry:
                        if current_price >= entry - abs(entry - tp)/4/5:
                            dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                            print("delayed position opened")
                            print("opened at price {}".format(current_price))
                            open_price = current_price
                            position_opened = True
                            profit = 0
                            continue
                        else:
                            # print("signal aborted")
                            # print("because price went too much down")
                            run = False
                            continue
                if mod == 'BUY':
                    if current_price <= sl:
                        #print("signal getting skipped, price already smaller than stoploss")
                        run = False
                        continue
                    if current_price <= entry and current_price>= entry - abs(entry-sl)*(0.5)  :
                        dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                        print("position opened at price {}".format(current_price))

                        open_price = current_price
                        sl = open_price - entry +sl
                        print("force adjusted sl price to {}".format(sl))
                        position_opened = True
                        profit = 0
                        continue
                    elif current_price > entry:
                        if current_price <= entry + abs(entry - tp)/4/5:
                            dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                            print("delayed position opened")
                            print("opened at price {}".format(current_price))
                            open_price = current_price
                            profit = 0
                            position_opened = True
                            continue
                        else:
                            # print("signal aborted")
                            # print("because price went too much up")
                            run = False



            if position_opened:
                #current_price = float(bybit_api.get_future_price(symbol))
                if mod == 'SELL':
                    pnl = -(current_price - open_price)/open_price*100*leverage
                    if current_price > sl:
                        if tp1:
                            print("returns to open after successful target 1 (1->0)")
                            case = 0
                            print("realized : {}".format(pnl * trading_amount / 100))
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue
                        print("we got f... price is {}".format(current_price))
                        case = -1
                        print("stoploss hit, realized : {}".format(pnl*trading_amount/100))
                        profit = profit + pnl*trading_amount/100

                        run = False
                        continue

                    if pnl >= roi_targets[0] and pnl <= roi_targets[1]:
                        if tp2 == True:
                            print("returned to previous target, (2->1), closing and realizing all left: {}".format(pnl * trading_amount / 100))
                            case = 1
                            profit - profit +  pnl * trading_amount / 100
                            run = False
                            continue

                        if tp1 == False:
                            print("hit 1st target, claimed {}".format(pnl*takeouts[0] / 100))
                            profit = profit + pnl*takeouts[0]/100
                            trading_amount = trading_amount - takeouts[0]
                            print("continued with {}".format(trading_amount))
                            tp1 = True
                            sl = open_price +abs(open_price - tp)/4/5
                            continue

                    if pnl >= roi_targets[1] and pnl <= roi_targets[2]:
                        if tp3 == True:
                            print("returned to previous target, (3->2), closing and realizing all left: {}".format(
                                pnl * trading_amount / 100))
                            case = 1
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue

                        if tp2 == False:
                            print("hit 2ndt target, claimed {}".format(pnl * takeouts[1] / 100))
                            profit = profit + pnl * takeouts[1] /100
                            # TODO: add skip target control
                            trading_amount = trading_amount - takeouts[1]
                            print("continued with {}".format(trading_amount))
                            tp2 = True
                            continue

                    if pnl >= roi_targets[2] and pnl <= roi_targets[3]:
                        if tp3 == False:
                            print("hit 3rd target, claimed {}".format(pnl * takeouts[2]/ 100))
                            profit = profit + pnl * takeouts[2]/ 100
                            trading_amount = trading_amount - takeouts[2]
                            print("continued with {}".format(trading_amount))
                            tp3 = True
                            continue

                    if pnl >= roi_targets[3]:
                        if tp4 == False:
                            print("hit 4th target, NAILED IT, claimed (realized all left) {}".format(pnl * takeouts[3] / 100))
                            case = 2
                            profit = profit + pnl * takeouts[3] / 100

                            tp4 = True
                            run = False
                            continue

                if mod == 'BUY':
                        pnl = (current_price - open_price) / open_price * 100 * leverage
                        if current_price < sl:
                            if tp1 == True:
                                print("returns to open after successful target 1 (1->0)")
                                case = 0
                                print("realized : {}".format(pnl * trading_amount / 100))
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            print("we got f...")
                            case = -1
                            print("stoploss hit, realized : {}".format(pnl * trading_amount / 100 ))
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue


                        if pnl >= roi_targets[0] and pnl <= roi_targets[1]:
                            if tp2 == True:
                                print("returned to previous target, (2->1), closing and realizing all left: {}".format(
                                    pnl * trading_amount / 100))
                                case = 1
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            if tp1 == False:
                                print("hit 1st target, claimed {}".format(pnl * takeouts[0]/ 100))

                                profit = profit + pnl * takeouts[0]/ 100
                                trading_amount = trading_amount - takeouts[0]
                                print("continued with {}".format(trading_amount))
                                tp1 = True
                                sl = open_price + abs(open_price - tp) / 4 / 5
                                continue

                        if pnl >= roi_targets[1] and pnl <= roi_targets[2]:
                            if tp3 == True:
                                print("returned to previous target, (3->2), closing and realizing all left: {}".format(
                                    pnl * trading_amount / 100))
                                case = 2
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            if tp2 == False:
                                print("hit 2ndt target, claimed {}".format(pnl * takeouts[1] / 100))

                                #TODO: add skip target control
                                profit = profit +pnl * takeouts[1] / 100
                                trading_amount = trading_amount - takeouts[1]
                                print("continued with {}".format(trading_amount))
                                tp2 = True
                                continue

                        if pnl >= roi_targets[2] and pnl <= roi_targets[3]:
                            if tp3 == False:
                                print("hit 3rd target, claimed {}".format(pnl * takeouts[2] / 100))
                                profit = profit + pnl * takeouts[2] / 100
                                trading_amount = trading_amount - takeouts[2]
                                print("continued with {}".format(trading_amount))
                                tp3 = True
                                continue

                        if pnl >= roi_targets[3]:
                            if tp4 == False:
                                print("hit 4th target, NAILED IT, claimed {}".format(pnl * takeouts[3] / 100))
                                profit = profit + pnl * takeouts[3] / 100

                                tp4 = True
                                run = False
                                continue

    return profit, case


def handle_signal_simple(symbol, entry, sl, tp, mod, leverage):
    start = time.time()
    profit = None
    position_opened = False
    trading_amount = 100
    run = True
    print("Started handling")
    display_await = False

    while run:
        if time.time() - start > 5*60 and not position_opened:
            print("Waited 5 minutes, cancelling order")
            return None
        time.sleep(1)  # Adjust time interval as needed
        try:
            current_price = float(bybit_api.get_future_price(symbol))
        except Exception as e:
            print(e)
            print("Waiting for 20 sec and retrying")
            time.sleep(20)
            continue

        if not position_opened:
            if mod == 'SELL' and entry - abs(entry - sl) * 0.5 <= current_price <= entry:
                print("Position opened at price", current_price)
                open_price = current_price
                position_opened = True
            elif mod == 'BUY' and entry <= current_price <= entry + abs(entry - sl) * 0.5:
                print("Position opened at price", current_price)
                open_price = current_price
                position_opened = True
            else:
                if not display_await:
                    display_await = True
                    print("Waiting to open")

        if position_opened:
            time.sleep(10)  # Wait for some time to let the price change significantly
            try:
                current_price = float(bybit_api.get_future_price(symbol))
            except Exception as e:
                print(e)
                print("Waiting for 20 sec and retrying")
                time.sleep(20)
                continue

            if mod == 'SELL':
                pnl = -(current_price - open_price) / open_price * 100 * leverage
                if current_price >= sl:
                    print("Stop loss hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                elif current_price <= tp:
                    print("Take profit hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                else: continue
            elif mod == 'BUY':
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if current_price <= sl:
                    print("Stop loss hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                elif current_price >= tp:
                    print("Take profit hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                else: continue

    return profit


def check_trading_signals_backTest(df, timeframe):
    signals = []

    # Detect patterns
    df = trd.detect_head_shoulder(df.copy())
    df = trd.detect_multiple_tops_bottoms(df.copy())
    df = trd.calculate_support_resistance(df.copy())
    df = trd.detect_triangle_pattern(df.copy())
    df = trd.detect_wedge(df.copy())
    df = trd.detect_channel(df.copy())
    df = trd.detect_double_top_bottom(df.copy())
    df = trd.detect_trendline(df.copy())

    # Define pattern types
    pattern_types = [
        ('head_shoulder_pattern', 'Head and Shoulder', 'Inverse Head and Shoulder'),
        ('double_pattern', 'Double Top', 'Double Bottom'),
        ('multiple_top_bottom_pattern', 'Multiple Top', 'Multiple Bottom'),
        ('triangle_pattern', 'Ascending Triangle', 'Descending Triangle'),
        ('wedge_pattern', 'Wedge Up', 'Wedge Down'),
        ('channel_pattern', 'Channel Up', 'Channel Down'),
        ('support', 'Support', 'Support'),  # Support doesn't have a direction but included for completeness
        ('resistance', 'Resistance', 'Resistance')  # Resistance doesn't have a direction but included for completeness
    ]

    risk_reward_ratio = 1.5  # Adjust as necessary

    for pattern_name, sell_pattern, buy_pattern in pattern_types:
        if pattern_name in df.columns:
            pattern_result = df[df[pattern_name].notna()]
            if not pattern_result.empty:
                pattern = pattern_result.iloc[-1]
                if pattern[pattern_name] == sell_pattern:
                    direction = 'SELL'
                    sl_price = pattern['high_roll_max']
                    tp_price = pattern['Close'] - (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                elif pattern[pattern_name] == buy_pattern:
                    direction = 'BUY'
                    sl_price = pattern['low_roll_min']
                    tp_price = pattern['Close'] + (pattern['high_roll_max'] - pattern['low_roll_min']) * risk_reward_ratio
                else:
                    continue  # Skip patterns that do not match sell or buy patterns

                signal = {
                    'timeframe': timeframe,
                    'pattern': pattern_name,
                    'direction': direction,
                    'entry_price': pattern['Close'],
                    'tp_price': tp_price,
                    'sl_price': sl_price,
                    'time': time.time(),
                }

                signals.append(signal)

    return signals
def handle_signal_simple_backTest(entry, sl, tp, mod, leverage, data):
    start = time.time()
    profit = None
    position_opened = False
    trading_amount = 100
    run = True
    print("Started handling")
    display_await = False

    for price in data:
        if time.time() - start > 5*60 and not position_opened:
            print("Waited 5 minutes, cancelling order")
            return None
        time.sleep(1)  # Adjust time interval as needed
        current_price = float(price)

        if not position_opened:
            if mod == 'SELL' and entry - abs(entry - sl) * 0.5 <= current_price <= entry:
                print("Position opened at price", current_price)
                open_price = current_price
                position_opened = True
            elif mod == 'BUY' and entry <= current_price <= entry + abs(entry - sl) * 0.5:
                print("Position opened at price", current_price)
                open_price = current_price
                position_opened = True
            else:
                if not display_await:
                    display_await = True
                    print("Waiting to open")

        if position_opened:
            time.sleep(10)  # Wait for some time to let the price change significantly
            current_price = float(price)

            if mod == 'SELL':
                pnl = -(current_price - open_price) / open_price * 100 * leverage
                if current_price >= sl:
                    print("Stop loss hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                elif current_price <= tp:
                    print("Take profit hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                else: continue
            elif mod == 'BUY':
                pnl = (current_price - open_price) / open_price * 100 * leverage
                if current_price <= sl:
                    print("Stop loss hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                elif current_price >= tp:
                    print("Take profit hit. Closing position at price", current_price)
                    profit = pnl * trading_amount / 100
                    run = False
                else: continue

    return profit
def handle_signal(symbol, entry, sl, tp, mod, roi_targets, takeouts,leverage):
    tp1= False
    tp2= False
    tp3= False
    tp4= False
    profit = None
    case = None
    position_opened = False
    trading_amount = 100
    run = True
    print("started handling")
    #TODO: add profit to return and finalize function
    while run:
            #timeframe control USE TIMEFRAME IF MINUTES, WHEN HOURS *60
            time.sleep(5)
            time.sleep(0.5)
            try:
                current_price = float(bybit_api.get_future_price(symbol))
            except Exception as e:
                print(e)
                print("waiting for 20sec and retrying")
                time.sleep(20)
            if not position_opened:
                if mod == 'SELL':
                    if current_price >= sl:
                        #print("signal getting skipped, price already greater than stoploss")
                        run = False
                    if current_price >= entry and current_price <= entry + abs(entry - sl)*(0.5):
                        dummy_loggs(mod,symbol, entry, tp, sl, roi_targets, takeouts )
                        print("position opened at price {}".format(current_price))

                        open_price = current_price
                        sl = sl = open_price - entry +sl
                        print("force adjusted sl price to {}".format(sl))
                        position_opened = True
                        profit = 0
                        continue
                    elif current_price < entry:
                        if current_price >= entry - abs(entry - tp)/4/5:
                            dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                            print("delayed position opened")
                            print("opened at price {}".format(current_price))
                            open_price = current_price
                            position_opened = True
                            profit = 0
                            continue
                        else:
                            # print("signal aborted")
                            # print("because price went too much down")
                            run = False
                            continue
                if mod == 'BUY':
                    if current_price <= sl:
                        #print("signal getting skipped, price already smaller than stoploss")
                        run = False
                        continue
                    if current_price <= entry and current_price>= entry - abs(entry-sl)*(0.5)  :
                        dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                        print("position opened at price {}".format(current_price))

                        open_price = current_price
                        sl = open_price - entry +sl
                        print("force adjusted sl price to {}".format(sl))
                        position_opened = True
                        profit = 0
                        continue
                    elif current_price > entry:
                        if current_price <= entry + abs(entry - tp)/4/5:
                            dummy_loggs(mod, symbol, entry, tp, sl, roi_targets, takeouts)
                            print("delayed position opened")
                            print("opened at price {}".format(current_price))
                            open_price = current_price
                            profit = 0
                            position_opened = True
                            continue
                        else:
                            # print("signal aborted")
                            # print("because price went too much up")
                            run = False



            if position_opened:
                #current_price = float(bybit_api.get_future_price(symbol))
                if mod == 'SELL':
                    pnl = -(current_price - open_price)/open_price*100*leverage
                    if current_price > sl:
                        if tp1:
                            print("returns to open after successful target 1 (1->0)")
                            case = 0
                            print("realized : {}".format(pnl * trading_amount / 100))
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue
                        print("we got f... price is {}".format(current_price))
                        case = -1
                        print("stoploss hit, realized : {}".format(pnl*trading_amount/100))
                        profit = profit + pnl*trading_amount/100

                        run = False
                        continue

                    if pnl >= roi_targets[0] and pnl <= roi_targets[1]:
                        if tp2 == True:
                            print("returned to previous target, (2->1), closing and realizing all left: {}".format(pnl * trading_amount / 100))
                            case = 1
                            profit - profit +  pnl * trading_amount / 100
                            run = False
                            continue

                        if tp1 == False:
                            print("hit 1st target, claimed {}".format(pnl*takeouts[0] / 100))
                            profit = profit + pnl*takeouts[0]/100
                            trading_amount = trading_amount - takeouts[0]
                            print("continued with {}".format(trading_amount))
                            tp1 = True
                            sl = open_price +abs(open_price - tp)/4/5
                            continue

                    if pnl >= roi_targets[1] and pnl <= roi_targets[2]:
                        if tp3 == True:
                            print("returned to previous target, (3->2), closing and realizing all left: {}".format(
                                pnl * trading_amount / 100))
                            case = 1
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue

                        if tp2 == False:
                            print("hit 2ndt target, claimed {}".format(pnl * takeouts[1] / 100))
                            profit = profit + pnl * takeouts[1] /100
                            # TODO: add skip target control
                            trading_amount = trading_amount - takeouts[1]
                            print("continued with {}".format(trading_amount))
                            tp2 = True
                            continue

                    if pnl >= roi_targets[2] and pnl <= roi_targets[3]:
                        if tp3 == False:
                            print("hit 3rd target, claimed {}".format(pnl * takeouts[2]/ 100))
                            profit = profit + pnl * takeouts[2]/ 100
                            trading_amount = trading_amount - takeouts[2]
                            print("continued with {}".format(trading_amount))
                            tp3 = True
                            continue

                    if pnl >= roi_targets[3]:
                        if tp4 == False:
                            print("hit 4th target, NAILED IT, claimed (realized all left) {}".format(pnl * takeouts[3] / 100))
                            case = 2
                            profit = profit + pnl * takeouts[3] / 100

                            tp4 = True
                            run = False
                            continue

                if mod == 'BUY':
                        pnl = (current_price - open_price) / open_price * 100 * leverage
                        if current_price < sl:
                            if tp1 == True:
                                print("returns to open after successful target 1 (1->0)")
                                case = 0
                                print("realized : {}".format(pnl * trading_amount / 100))
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            print("we got f...")
                            case = -1
                            print("stoploss hit, realized : {}".format(pnl * trading_amount / 100 ))
                            profit = profit + pnl * trading_amount / 100
                            run = False
                            continue


                        if pnl >= roi_targets[0] and pnl <= roi_targets[1]:
                            if tp2 == True:
                                print("returned to previous target, (2->1), closing and realizing all left: {}".format(
                                    pnl * trading_amount / 100))
                                case = 1
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            if tp1 == False:
                                print("hit 1st target, claimed {}".format(pnl * takeouts[0]/ 100))

                                profit = profit + pnl * takeouts[0]/ 100
                                trading_amount = trading_amount - takeouts[0]
                                print("continued with {}".format(trading_amount))
                                tp1 = True
                                sl = open_price + abs(open_price - tp) / 4 / 5
                                continue

                        if pnl >= roi_targets[1] and pnl <= roi_targets[2]:
                            if tp3 == True:
                                print("returned to previous target, (3->2), closing and realizing all left: {}".format(
                                    pnl * trading_amount / 100))
                                case = 2
                                profit = profit + pnl * trading_amount / 100
                                run = False
                                continue

                            if tp2 == False:
                                print("hit 2ndt target, claimed {}".format(pnl * takeouts[1] / 100))

                                #TODO: add skip target control
                                profit = profit +pnl * takeouts[1] / 100
                                trading_amount = trading_amount - takeouts[1]
                                print("continued with {}".format(trading_amount))
                                tp2 = True
                                continue

                        if pnl >= roi_targets[2] and pnl <= roi_targets[3]:
                            if tp3 == False:
                                print("hit 3rd target, claimed {}".format(pnl * takeouts[2] / 100))
                                profit = profit + pnl * takeouts[2] / 100
                                trading_amount = trading_amount - takeouts[2]
                                print("continued with {}".format(trading_amount))
                                tp3 = True
                                continue

                        if pnl >= roi_targets[3]:
                            if tp4 == False:
                                print("hit 4th target, NAILED IT, claimed {}".format(pnl * takeouts[3] / 100))
                                profit = profit + pnl * takeouts[3] / 100

                                tp4 = True
                                run = False
                                continue

    return profit, case

def main(hours):
    start_time = time.time()
    coins_data = ['AEVO/USDT', 'BTC/USDT', 'BOME/USDT', 'XRP/USDT', 'WLD/USDT']
    coins = ['AEVOUSDT', 'BTCUSDT', 'BOMEUSDT', 'XRPUSDT', 'WLDUSDT']
    returns_to_open = 0
    returns_to_1 = 0
    returns_to_2 = 0
    extreme = 0
    duration_seconds = hours * 60 * 60
    trade_counter = 0
    i=0

    total_profit = 0
    timeframes = ['3m']
        # Run the loop
    while time.time() - start_time < duration_seconds:
        if i%4 == 0:
            symbol = 'XRPUSDT'
            sybol_for_data = 'XRP/USDT'
        elif i%5==0:
            symbol = 'WLDUSDT'
            sybol_for_data = 'WLD/USDT'
        elif i%3==0:
            symbol = 'BOMEUSDT'
            sybol_for_data = 'BOME/USDT'
        elif i%2==0:
            symbol = 'BTCUSDT'
            sybol_for_data = 'BTC/USDT'
        else:
            symbol = 'AEVOUSDT'
            sybol_for_data = 'AEVO/USDT'
        i=i+1
        try:
            # print("=============================================")
            # print("SEARCHING PHASE -- IGNORE")
            # print("getting past data")
            ohlcv = fetch_ohlcv(sybol_for_data, timeframes[0])
            result = check_trading_signals_logs(ohlcv, timeframes[0])
            #if signals:
                # print(f"Signals for {symbol} at {timeframes[0]}:")
                # for signal in signals:
                #     print(signal)
                # print("\n")
        except Exception as e:
            print(f"Error fetching data for {timeframes[0]}: {str(e)}")
            continue

        #print("==========================================")
        mod = result[0]
        if mod =='HOLD':
            print("continuing to next, mod was HOLD")
            continue
        entry = result[1]
        sl = result[3]
        tp = result[2]
        leverage = 20
        print(f"{mod}  at coin {symbol}, entry {entry}, target {tp}, sl {sl}")
        temp = abs(entry - tp)/entry*100*leverage #total roi at best case
        roi_targets = [temp/4, temp/2, 3*temp/4, temp]
        #print("ROI TARGETS ARE: {}".format(roi_targets))
        response, case = handle_signal(symbol, entry, sl, tp, mod, roi_targets, [40,20,20,20],leverage)
        if response is not None:
            trade_counter +=1
            print("we got total profit of {}".format(response))
            total_profit = total_profit + response
            print(f"TOTAL GROSS TILL NOW: {total_profit}")
            print(f"TOTAL NET TILL NOW: {total_profit - trade_counter*0.2}")
            if case ==0:
                returns_to_open +=1
            elif case ==1:
                returns_to_1 +=1
            elif case == 2:
                returns_to_2 +=1
            elif case == -1:
                extreme +=1
        else:
            print("----------------------------------------------------")
            print("a suggested signal was deemed not worthy. entry too far from current price")
            print("----------------------------------------------------")







    print("FINAL LOGS:")
    print("DONE {} TRADES -> FEES {}".format(trade_counter, trade_counter*leverage*0.01))
    print("TOTAL NET PROFIT {}".format(total_profit - trade_counter*0.2))
    print("STATISTICS:")
    print("RETURNS TO OPEN: {} OR {}".format(returns_to_open, returns_to_open/trade_counter *100))
    print("RETURNS TO 1ST: {} OR {}".format(returns_to_1, returns_to_1/trade_counter *100))
    print("RETURNS TO 2ND: {} OR {}".format(returns_to_2, returns_to_2/trade_counter *100))
    print("EXTREME CASE: {} OR {}".format(extreme, extreme/trade_counter *100))









    print("mixed total profit was : {}".format(total_profit))
    print("clean total profit after fees is : {}".format(total_profit - trade_counter*0.01*leverage))

def main1():
    ohlcv = fetch_ohlcv('AEVO/USDT', '3m', hours=3)
    result = check_trading_signals_logs(ohlcv, '1m')
    print("\n\n")
    print(result)

def main_simple(hours):
    start_time = time.time()
    coins_data = ['AEVO/USDT', 'BTC/USDT', 'BOME/USDT', 'XRP/USDT', 'WLD/USDT']
    coins = ['AEVOUSDT', 'BTCUSDT', 'BOMEUSDT', 'XRPUSDT', 'WLDUSDT']
    returns_to_open = 0
    returns_to_1 = 0
    returns_to_2 = 0
    extreme = 0
    duration_seconds = hours * 60 * 60
    trade_counter = 0
    i=0

    total_profit = 0
    timeframes = ['3m']
        # Run the loop
    while time.time() - start_time < duration_seconds:
        if i%4 == 0:
            symbol = 'XRPUSDT'
            sybol_for_data = 'XRP/USDT'
        elif i%5==0:
            symbol = 'WLDUSDT'
            sybol_for_data = 'WLD/USDT'
        elif i%3==0:
            symbol = 'BOMEUSDT'
            sybol_for_data = 'BOME/USDT'
        elif i%2==0:
            symbol = 'BTCUSDT'
            sybol_for_data = 'BTC/USDT'
        else:
            symbol = 'AEVOUSDT'
            sybol_for_data = 'AEVO/USDT'
        i=i+1
        try:
            # print("=============================================")
            # print("SEARCHING PHASE -- IGNORE")
            # print("getting past data")
            ohlcv = fetch_ohlcv(sybol_for_data, timeframes[0])
            result = check_trading_signals_logs(ohlcv, timeframes[0])
            print(result)
            #if signals:
                # print(f"Signals for {symbol} at {timeframes[0]}:")
                # for signal in signals:
                #     print(signal)
                # print("\n")
        except Exception as e:
            print(f"Error fetching data for {timeframes[0]}: {str(e)}")
            continue

        #print("==========================================")
        mod = result[0]
        if mod =='HOLD':
            print("continuing to next, mod was HOLD")
            continue
        entry = result[1]
        sl = result[3]
        tp = result[2]
        leverage = 20
        if mod == 'BUY':
            mod = 'SELL'
            #print("cahnged to SELL")
        elif mod == 'SHORT':
            mod = 'BUY'
            #print("changed to buy")
        elif mod == "HOLD":
            continue
        else:
            exit("couldn't change")
        print(f"{mod}  at coin {symbol}, entry {entry}, target {sl}, sl {tp}")
        profit = handle_signal_simple(symbol=symbol, entry=entry, sl=tp, tp=sl, mod=mod, leverage=leverage)
        if profit is not None:
            trade_counter +=1
            print("we got total profit of {}\n\n".format(profit))
            total_profit = total_profit + profit
        else:
            print(f"signal got skipped, continuing...\n\n")

    print("after all we got {} as total and {} as fees --> {}".format(total_profit, trade_counter*0.01*20*4, total_profit - trade_counter*0.01*20*4))

def main_backtesting(hours):
    coin_list = ['TRX/USDT', 'XTZ/USDT', 'RLC/USDT', 'JST/USDT', 'RUNE/USDT', 'AUDIO/USDT', 'IDEX/USDT', 'PERP/USDT', '1INCH/USDT',
     'LINA/USDT', 'GTC/USDT', 'KLAY/USDT']

    start_time = time.time()
    duration_seconds = hours*60*60
    total_profit = 0
    head_and_Shoulder_signals = list()
    double_pattern = list()
    multiple_pattern = list()
    triangle_pattern = list()
    wedge_pattern = list()
    channel_pattern = list()
    support_pattern = list()
    resistance_pattern = list()
    timeframes = '3m'
    counter = 0
    # Run the loop
    while time.time() - start_time < duration_seconds:
        coin = coin_list[counter % len(coin_list)]
        #time.sleep((3*60))
        #print("on coin:{}".format(coin))
        try:
            ohlcv = fetch_ohlcv(coin, timeframes)
            result = check_trading_signals_backTest(ohlcv, timeframes)
        except Exception as e:
            print(f"Error fetching data for {timeframes[0]}: {str(e)}")
            continue

        #print(result)

        for signal in result:
            if signal['pattern'] in ('head_shoulder_pattern', 'Head and Shoulder', 'Inverse Head and Shoulder'):
                head_and_Shoulder_signals.append(signal)
            elif signal['pattern'] in ('double_pattern', 'Double Top', 'Double Bottom'):
                double_pattern.append(signal)
            elif signal['pattern'] in ('multiple_top_bottom_pattern', 'Multiple Top', 'Multiple Bottom'):
                multiple_pattern.append(signal)
            elif signal['pattern'] in ('triangle_pattern', 'Ascending Triangle', 'Descending Triangle'):
                triangle_pattern.append(signal)
            elif signal['pattern'] in  ('wedge_pattern', 'Wedge Up', 'Wedge Down'):
                wedge_pattern.append(signal)
            elif signal['pattern'] in  ('support', 'Support', 'Support'):
                support_pattern.append((signal))
            elif signal['pattern'] in ('resistance', 'Resistance', 'Resistance'):
                support_pattern.append(signal)

        counter += 1

    time.sleep(30*60)


    profit = 0
    for signal in head_and_Shoulder_signals:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod =='SHORT':mod= 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVOUSDT','1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o)+float(c))/2))

        trade_result = handle_signal_simple_backTest(float(signal['entry_price']), float(signal['sl_price']), float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit +=trade_result

    print("head and shoulders pattern give :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in double_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("double pattern gives :".format(profit))

    profit = 0
    for signal in multiple_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("multy pattern gives :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in triangle_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("triangle pattern gives :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in wedge_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("wedge pattern gives :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in channel_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', start_time)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("channel pattern gives :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in support_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVO_USDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("support pattern gives :".format(profit))

    print("\n\n\n")

    profit = 0
    for signal in resistance_pattern:
        hour = signal['time']
        start_time = datetime.fromtimestamp(hour)
        mod = signal['direction']
        if mod == 'SHORT': mod = 'SELL'
        if mod == 'LONG': mod = 'BUY'
        data_to_check = fetch_ohlcv_backTest('AEVOUSDT', '1m', hour)
        data_list = list()

        for ohlcv in data_to_check:
            timestamp, o, h, l, c, v = ohlcv
            data_list.append(abs((float(o) + float(c)) / 2))

        trade_result = handle_signal_simple_backTest(float(signal['entry']), float(signal['sl_price']),
                                                     float(signal['tp_price']), mod, leverage=20, data=data_list)
        if trade_result: profit += trade_result

    print("resistance pattern gives :".format(profit))







#main_simple(2)
print("started")
main_backtesting(0.5)