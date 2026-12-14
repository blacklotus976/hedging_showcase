from Futures_Statistics.secrets_config import SECRETS
import numpy as np
import time
from datetime import datetime, timedelta
import warnings
import talib
from scipy.signal import argrelextrema
from Futures_Statistics.Clients import MXC_Client as service
api_key_spyros = SECRETS["MEXC_TECHNO_API_KEY"]
secret_key_spyros = SECRETS["MEXC_TECHNO_SECRET_KEY"]
WEB_TOKEN = SECRETS["MEXC_WEB_TOKEN_7"]
client = service.mexcClient(api_key=api_key_spyros, secret_key=secret_key_spyros, webToken=WEB_TOKEN)

from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Services import MeiMeiLiveReport as meimei

logger_discord = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_6"])
error_logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_2"])
"""PARAMETERS"""
MEXC_SYMBOL = 'ADA_USDT'
SYMBOL = 'ADA/USDT'
if MEXC_SYMBOL.split('_')[0] != SYMBOL.split('/')[0]:
    raise ValueError("Immediate Termination: Symbol mismatch between MXC and Binance")
timeframe = '1m'
n=10 #-- how many 5-hour intervals to run
duration_seconds = n*60*60
general_starter_time = time.time()
LEVERAGE = 10 #-- leverage to use
VOLUME_TO_TRADE = 10 #-- volume to trade
MODE='strict' #-- strict or normal
strict_threshold = 2 #-- threshold for strict mode
console_logs = True # Enable console logs
discord_logs = True # Enable discord logs
share_insights = True # Enable insights sharing
time_debug_logs = True


def client_caller(func_call):
    try:
        return func_call
    except Exception as e:
        printc(f"Error in function call:\n{e}", color='red')
        printc("Reinitializing client and retrying...", color='red')
        global client
        client = service.mexcClient(api_key=api_key_spyros, secret_key=secret_key_spyros, webToken=WEB_TOKEN)
        return func_call

def calculate_indicators(this_df, fastk_period=14, slowk_period=3, slowd_period=3, zz_deviation=12):
    """
    Enriches df with Stochastic Oscillator and ZigZag indicators.
    """
    this_df['%K'], this_df['%D'] = talib.STOCH(this_df['high'], this_df['low'], this_df['close'],
                                     fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)

    def zigzag(highs, lows, deviation):
        # Find local peaks and troughs based on the deviation parameter
        peaks = argrelextrema(highs.values, np.greater, order=deviation)[0]
        troughs = argrelextrema(lows.values, np.less, order=deviation)[0]
        return peaks, troughs
    peaks, troughs = zigzag(this_df['high'], this_df['low'], zz_deviation)
    # Create new columns to store ZigZag highs and lows
    this_df['ZigZag_High'] = np.nan
    this_df['ZigZag_Low'] = np.nan
    # Ensure proper indexing by using .iloc for alignment
    this_df.iloc[peaks, this_df.columns.get_loc('ZigZag_High')] = this_df.iloc[peaks]['high']
    this_df.iloc[troughs, this_df.columns.get_loc('ZigZag_Low')] = this_df.iloc[troughs]['low']
    # Forward fill ZigZag values to get a continuous trend line
    this_df['ZigZag_High'] = this_df['ZigZag_High'].fillna(method='ffill')
    this_df['ZigZag_Low'] = this_df['ZigZag_Low'].fillna(method='ffill')
    return this_df


def wait_until_next_minute():
    now = datetime.now()
    next_minute = (now + timedelta(minutes=1)).replace(second=0, microsecond=10)
    wait_time = (next_minute - now).total_seconds()
    if time_debug_logs: printc(f"TimeDebugLogs: Waiting for {wait_time} seconds until the next minute.", color='yellow')
    time.sleep(wait_time)
def logger(mssg, color='green'):
    mssg = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Log for COIN:[{MEXC_SYMBOL}]:\n{mssg}'
    if console_logs:
        printc('\n'+mssg, color=color)
    if discord_logs:
        if color == 'red':
            error_logger.send_message(f'FROM TECHNO_NESTO on coin:{MEXC_SYMBOL}:\n```{mssg}```')
            logger_discord.send_message(f'```{mssg}```')
        else:
            logger_discord.send_message(mssg)


def OPEN(side, extra_info)->bool:
    response = client_caller(
        client.open_market(coin=MEXC_SYMBOL, leverage=LEVERAGE, side=side, vol=VOLUME_TO_TRADE,
                           position_mode='OneWay'))
    if response.success:
        orderId = response.extra['orderId']
        mssg = f'Position Opened!\n\tDirection : {side}\n\tOpen Price : {extra_info['entry_price']}\n\tOrder ID : {orderId}\n\tNote: Open Prices may differ slightly, use order id to look it up...\n\tNote: in future versions, the open price will be compared here as well (actual vs python\'s expected)\n\tTo be fair, TN thinks it opens trade with price : {extra_info['entry_price']}, python thinks she opens trade with price : {extra_info['entry_price']}, while actual open price may differ'
        logger(mssg, color='blue')
        return True
    else:
        mssg = f'ACHTUNG: Position not opened!\n\tReason : {response.message}'
        logger(mssg, color='red')
        warnings.warn(f"Position not opened!\n\tReason : {response.message}")
        return False

def CLOSE(side, extra_info)->bool:
    response = client_caller(
        client.close_whole_position_market(coin=MEXC_SYMBOL, side=side.upper(), volume=VOLUME_TO_TRADE,
                                           position_mode='OneWay'))
    if not response.success:
        mssg = f'ACHTUNG: Position not closed!\n\tReason : {response.message}\n\tSOMEONE CHECK ON THIS IMMEDIATELY!!!'
        logger(mssg, color='red')
        warnings.warn(f"Position not closed!\n\tReason : {response.message}")
        return False

    last_position_response = client_caller(client.last_position(symbol=MEXC_SYMBOL))
    if not last_position_response.success:
        mssg = f'ACHTUNG: Error in retrieving last position info!\n\tReason : {last_position_response.message}\n\tProgram will not be terminated!\n\tA dev is kindly requested to take a look at this!'
        logger(mssg, color='red')
        warnings.warn(f"Error in retrieving last position info!\n\tReason : {last_position_response.message}")
        return True
    else:
        close_price = last_position_response.extra['close']
        open_price = last_position_response.extra['open']
        total_actual_pnl = (close_price - open_price) / open_price * 100 if side == 'LONG' else (open_price - close_price) / open_price * 100
        mssg = f'Position Closed!\n\tReason: TN decided to do so!\n\tTotal RoI : {total_actual_pnl}% --vs Python\'s Expected RoI : {extra_info['pnl']}\n\tClosed at : {close_price} --vs Python\'s Expected Close Price : {extra_info['exit_price']}\n\tOpened at : {open_price} --vs Python\'s Expected Open Price : {extra_info['entry_price']}'
        logger(mssg, 'blue')
        return True

run = True
trades = []
trade_open = False
trade_open_time = None
last_timestamp = None
# Main loop
while run:
    wait_until_next_minute()
    df_with_last_prices = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=500))
    new_last_timestamp = df_with_last_prices['timestamp'].iloc[-1]
    if last_timestamp == new_last_timestamp:
        #reask for new data
        printc(f"Data not updated, reasking for new data...", color='yellow')
        continue
    else:
        last_timestamp = new_last_timestamp
    df = calculate_indicators(df_with_last_prices)

    if not (time.time() - general_starter_time < duration_seconds) and not trade_open:
        run = False
        mssg = f'Program Terminated\n\t{n} hours passed and last trade closed\n\tGoing to sleep, hope your trades were successful!<3'
        logger(mssg, color='green')
        mssg=f'Bevor ich es vergesse:\nRough Estimation:\n\tTotal Trades : {len(trades)}\n\tTotal RoI : {sum([trade["pnl"] for trade in trades])}%\n\tAverage RoI : {sum([trade["pnl"] for trade in trades])/len(trades)}%\n\tTotal Duration : {sum([trade["total_duration"] for trade in trades])} minutes\n\tAverage Duration : {sum([trade["total_duration"] for trade in trades])/len(trades)} minutes\nBye Now<3!'
        logger(mssg, color='green')
        break


    # Fetch the last 48 hourly candles
    # Check if we have a trade open
    if not trade_open:
        if len(df) > 2:
            current_index = len(df)-1 #df.index[-1]
            # print(current_index)
            # print(df.tail())
        else:
            warnings.warn("Not enough data to calculate indicators!")
            print(df)
            continue
        #ENTRY CONDITIONS
        if df['%K'].iloc[current_index-1] > df['%D'].iloc[current_index-1] and df['%K'].iloc[current_index] < df['%D'].iloc[current_index]:  # Downtrend signal
            if MODE == 'strict' and df['%K'].iloc[current_index-1] - df['%K'].iloc[current_index] < strict_threshold:
                continue  # Skip weak signals
            open_trade = {
                'entry_price': df['close'].iloc[current_index],
                'entry_time': df['timestamp'].iloc[current_index],
                'direction': 'SHORT'
            }
            response = OPEN('SHORT', open_trade)
            if response:
                trade_open = True
                continue
            else:
                printc(f'Error in opening trade! Will retry in the next iteration...', color='red')
                continue


        elif df['%K'].iloc[current_index-1] < df['%D'].iloc[current_index-1] and df['%K'].iloc[current_index] > df['%D'].iloc[current_index]:  # Uptrend signal
            if MODE == 'strict' and df['%K'].iloc[current_index] - df['%K'].iloc[current_index - 1] < strict_threshold:
                continue  # Skip weak signals
            open_trade = {
                'entry_price': df['close'].iloc[current_index],
                'entry_time': df['timestamp'].iloc[current_index],
                'direction': 'LONG'
            }
            response = OPEN('LONG', open_trade)
            if response:
                trade_open = True
                continue
            else:
                printc(f'Error in opening trade! Will retry in the next iteration...', color='red')
                continue

        continue

    else:
        if ((open_trade['direction'] == 'LONG' and df['ZigZag_High'].iloc[current_index] < df['ZigZag_High'].iloc[current_index-1]) or
        (open_trade['direction'] == 'SHORT' and df['ZigZag_Low'].iloc[current_index] > df['ZigZag_Low'].iloc[current_index-1])):

            #CLIENT CLOSE

            close_price = df.iloc[current_index]['close']
            expected_pnl = (close_price - open_trade['entry_price']) / open_trade['entry_price'] * 100 if open_trade['direction'] == 'long' else (open_trade['entry_price'] - close_price) / open_trade['entry_price'] * 100
            open_trade['exit_price'] = close_price
            open_trade['exit_time'] = df.iloc[current_index]['timestamp']
            open_trade['total_duration'] = (datetime.strptime(open_trade['exit_time'], '%Y-%m-%d %H:%M:%S') - datetime.strptime(open_trade['entry_time'], '%Y-%m-%d %H:%M:%S')).total_seconds()/60
            open_trade['pnl'] = expected_pnl
            response = CLOSE(open_trade['direction'], open_trade)
            if response:
                trade_open = False
                trades.append(open_trade)
            else:
                printc(f'Error in closing trade! Will retry in the next iteration...', color='red')

            continue

        continue

printc(f'Successfully exited the loop!', color='green')