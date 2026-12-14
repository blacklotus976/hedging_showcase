from Futures_Statistics.secrets_config import SECRETS
import ccxt
import numpy as np
import pandas as pd
import time
from datetime import datetime, timedelta
import pickle
import talib

from Futures_Statistics.Clients import MXC_Client as service
api_key_spyros = SECRETS["MEXC_SPYROPS_API_KEY"]
secret_key_spyros = SECRETS["MEXC_SPYROPS_SECRET_KEY"]
WEB_TOKEN = SECRETS["MEXC_WEB_TOKEN_6"]
client = service.mexcClient(api_key=api_key_spyros, secret_key=secret_key_spyros, webToken=WEB_TOKEN)
from tensorflow.keras.models import load_model
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Services import MeiMeiLiveReport as meimei
logger_discord = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_1"])
error_logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_2"])
# Load the LSTM model
model_window_size_12 = load_model('now_model_12.keras')
# Load the scaler
with open('scaler12.pkl', 'rb') as f:
    scaler12 = pickle.load(f)

# Load the LSTM model
model_window_size_18 = load_model('now_model_18.keras')
# Load the scaler
with open('scaler18.pkl', 'rb') as f:
    scaler18 = pickle.load(f)

# Load the LSTM model
model_window_size_24 = load_model('now_model_24.keras')
# Load the scaler
with open('scaler24.pkl', 'rb') as f:
    scaler24 = pickle.load(f)

# Load the LSTM model
model_window_size_36 = load_model('now_model_36.keras')
# Load the scaler
with open('scaler36.pkl', 'rb') as f:
    scaler36 = pickle.load(f)


# Load the LSTM model
model_window_size_47 = load_model('now_model_48.keras')
# Load the scaler
with open('scaler48.pkl', 'rb') as f:
    scaler48 = pickle.load(f)


"""PARAMETERS"""
MEXC_SYMBOL = 'ADA_USDT'
SYMBOL = 'ADA/USDT'
if MEXC_SYMBOL.split('_')[0] != SYMBOL.split('/')[0]:
    raise ValueError("Immediate Termination: Symbol mismatch between MXC and Binance")
timeframe = '1h'
n=10 #-- how many 5-hour intervals to run
duration_seconds = n*5*60*60
general_starter_time = time.time()
LEVERAGE = 10 #-- leverage to use
VOLUME_TO_TRADE = 10 #-- volume to trade
stop_loss = -2  # Stop loss in percentage -- default configured for long
target_profit = None  # Target profit in percentage -- default configured for long
console_logs = True # Enable console logs
discord_logs = False # Enable discord logs
share_insights = True # Enable insights sharing
time_debug_logs = True
depth_to_use=4
count_threshold=3

def client_caller(func_call):
    try:
        return func_call
    except Exception as e:
        printc(f"Error in function call:\n{e}", color='red')
        printc("Reinitializing client and retrying...", color='red')
        global client
        client = service.mexcClient(api_key=api_key_spyros, secret_key=secret_key_spyros, webToken=WEB_TOKEN)
        return func_call

# Usage example
result = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=100))

def calculate_pct_change_and_anomalies(df):
    """
    Calculates percentage changes for different time horizons and detects anomaly thresholds.

    :param df: DataFrame containing 'close' prices.
    :return: Dictionary with pct_change columns added and anomaly thresholds printed.
    """
    horizons = [12, 18, 24, 36, 48]
    anomaly_thresholds = {}

    for h in horizons:
        df[f'pct_change_{h}'] = (df['close'].shift(-h) - df['close']) / df['close'] * 100

        # Exclude NaN values from tail shift
        pct_changes = df[f'pct_change_{h}'].dropna()

        # Determine anomaly thresholds (exclude top & bottom 10%)
        lower_threshold, upper_threshold = np.percentile(pct_changes, [7.5, 92.5])
        anomaly_thresholds[h] = (lower_threshold, upper_threshold)

        # print(f"For horizon {h} hours, normal pct_change range: {lower_threshold:.2f}% to {upper_threshold:.2f}%")
        #drop new column
        df.drop(columns=[f'pct_change_{h}'], inplace=True)

    return anomaly_thresholds

#TODO:
# 1. THINK ABOUT THAT WAITING YOU FOR TIME TO PASS
def wait_until_next_hour():
    now = datetime.now()
    next_hour = (now + timedelta(hours=1)).replace(minute=0, second=2, microsecond=0)
    wait_time = (next_hour - now).total_seconds()
    logger(f"Waiting for {wait_time/60} minutes until the next hour.")
    time.sleep(wait_time)
def logger(mssg, color='green'):
    mssg = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Log:\n{mssg}'
    if console_logs:
        printc('\n'+mssg, color=color)
    if discord_logs:
        if color == 'red':
            error_logger.send_message(mssg)
        else:
            logger_discord.send_message(mssg)

features_to_use = ['macd_hist', 'stoch_k', 'bol_b_percent', 'atr', 'vwap', 'adx', 'mfi']
def add_features(df, colums=features_to_use):
    """
    Adds selected features to the DataFrame.
    """
    macd, macd_signal, macd_hist = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    if 'macd' in features_to_use: df['macd'] = macd
    if 'macd_signal' in features_to_use: df['macd_signal'] = macd_signal
    if 'macd_hist' in features_to_use: df['macd_hist'] = macd_hist
    stoch_k, stock_d = talib.STOCH(df["high"], df["low"], df["close"])
    if 'stoch_k' in features_to_use: df['stoch_k'] = stoch_k
    if 'stoch_d' in features_to_use: df['stoch_d'] = stock_d
    bol_up, bol_mid, bol_low = talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2)
    if 'bol_upper' in features_to_use: df['bol_upper'] = bol_up
    if 'bol_middle' in features_to_use: df['bol_middle'] = bol_mid
    if 'bol_lower' in features_to_use: df['bol_lower'] = bol_low
    if 'bol_b_percent' in features_to_use: df['bol_b_percent'] = (df['close'] - bol_low) / (bol_up - bol_low)
    # Bollinger Band Width (Width = Upper Band - Lower Band)
    if 'bol_width' in features_to_use: df['bol_width'] = bol_up - bol_low
    if 'cmf' in features_to_use: df['cmf'] = talib.ADOSC(df["high"], df["low"], df["close"], df["volume"], fastperiod=3, slowperiod=10).iloc[-1]
    if 'obv' in features_to_use: df['obv'] = talib.OBV(df['close'], df['volume'])
    if 'rsi' in features_to_use: df['rsi'] = talib.RSI(df['close'], timeperiod=14)
    if 'atr' in features_to_use: df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    if 'vwap' in features_to_use: df['vwap'] = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
    if 'adx' in features_to_use: df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
    if 'mfi' in features_to_use: df['mfi'] = talib.MFI(df['high'], df['low'], df['close'], df['volume'], timeperiod=14)
    return df

def predict(df, model, scaler, window_size, debug_statements=False):

    # Drop unnecessary columns
    df = df.drop(columns=['coin', 'open', 'high', 'low', 'close', 'volume', 'timestamp'], errors='ignore')

    # Check if the first pct_change value is 0
    # if df['pct_change'].iloc[0] == 0:
    #     raise ValueError("Mismatch in pct_change values. The first pct_change value is 0.")

    # Drop the pct_change column for features
    # print('for predict we use fuel : \n{}'.format(df))
    # print(f'incoming df:\n{df}')
    features = df.values
    if len(features) < window_size:
        raise ValueError(
            f"Not enough data to create a window of size {window_size}. Available data size: {len(features)}")

    # Ensure the input data has the correct shape
    input_data = features[-window_size:].reshape((1, window_size, features.shape[1]))

    # Scale the input data
    input_data_shape = input_data.shape
    input_data = input_data.reshape(-1, input_data_shape[2])
    input_data = scaler.transform(input_data)
    input_data = input_data.reshape(input_data_shape)

    if debug_statements:
        print(f'Using input: {input_data}')

    # Predict the next value
    prediction = model.predict(input_data, verbose=0).flatten()

    if debug_statements:
        print(f'Predicted (scaled): {prediction}')
    return prediction


# Function to check trade conditions and open a trade
def check_and_open_trade(fuel_df):
    # Add features to the DataFrame
    fuel_df = add_features(fuel_df)
    calculate_pct_change_and_anomalies(fuel_df)


    #MODEL PREDICTION PART
    window_sizes = [12, 18, 24, 36, 48]
    prediction_horizons = [1, 2, 3, 4, 5]
    # Use the last 48 rows for prediction

    open_price = fuel_df['close'].iloc[-1]
    predictions_free = []
    predicted_pnls_free = []
    for window_size in window_sizes:
        df_for_predict = fuel_df.iloc[-window_size - 1:]
        if window_size == 12:
            current_model=model_window_size_12
            current_scaler=scaler12
        elif window_size == 18:
            current_model=model_window_size_18
            current_scaler=scaler18
        elif window_size == 24:
            current_model=model_window_size_24
            current_scaler=scaler24
        elif window_size == 36:
            current_model=model_window_size_36
            current_scaler=scaler36
        elif window_size == 48:
            current_model=model_window_size_47
            current_scaler=scaler48
        else:
            raise ValueError("Window size not found")
        first_price = df_for_predict['close'].iloc[0]
        df_for_predict['pct_change'] = (df_for_predict['close'] - first_price) / first_price * 100
        df_for_predict = df_for_predict.drop(df_for_predict.index[0])  # Drop the first row

        # Predict
        # print(df_for_predict)
        prediction_free = predict(df_for_predict, current_model, current_scaler, window_size, debug_statements=False)
        predicted_price_free = first_price * (1 + prediction_free / 100)
        predicted_pnl_free = (predicted_price_free - open_price) / open_price * 100
        predicted_pnls_free.append(predicted_pnl_free)

    #TODO: ADD GEORGIOS THRESHOLDS (LEFT OUT BECAUSE WE TRY WITH NONE)
    # avg_prediction = sum(predicted_pnls_free[:depth_to_use]) / depth_to_use
    # direction = "LONG" if avg_prediction > 0 else "SHORT"
    def majority_check(numbers):
        positive_count = sum(1 for num in numbers if num > 0)
        negative_count = sum(1 for num in numbers if num < 0)
        if positive_count >= count_threshold:
            return True, "LONG"
        elif negative_count >=count_threshold:
            return True, "SHORT"
        else:
            return False, "none"

    count_condition, direction = majority_check(predicted_pnls_free)
    return True, direction, predicted_pnls_free


run = True
trade_open = False
trade_open_time = None
# Main loop
#fix while to exit after n*6 hours, if trade_open is False
while run:

    if not (time.time() - general_starter_time < duration_seconds) and not trade_open:
        run = False
        mssg = f'Program Terminated\n\t{n} set of 5-hours interval passed and last trade closed\n\tGoing to sleep, hope your trades were successful!<3'
        logger(mssg, color='green')
        break


    # Fetch the last 48 hourly candles
    # Check if we have a trade open
    if not trade_open:
        df_with_last_prices = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=100))
        #TIME CONTROL: RECHECK PLEASE
        last_timestamp = df_with_last_prices['timestamp'].iloc[-1]
        last_timestamps_hour = last_timestamp.split(' ')[1].split(':')[0]
        current_hour = datetime.now().hour
        if time_debug_logs: print(f"Last timestamp from fetched data: {last_timestamp}")
        # Check the time difference
        # if not(int(last_timestamps_hour) == current_hour - 2):
        #     mssg = f'ACHTUNG: Time difference between last timestamp and current hour is not 2 hours!\n\tLast Timestamp : {last_timestamp}\n\tCurrent Hour : {current_hour}\n\tWaiting for 1 hour to fetch data again...'
        #     logger(mssg, color='red')
        #     wait_until_next_hour()
        #     continue
        # else:
        mssg = f'Last timestamp and current hour difference is 2 hours, proceeding with the trade... (greeces timezone vs wherever the hell mexcs server is)'
        if time_debug_logs: print(mssg)

        now = datetime.now()
        last_time = datetime.strptime(last_timestamp, '%Y-%m-%d %H:%M:%S')
        time_difference = (now - last_time).total_seconds() / 3600  # Convert to hours

        # Allow a buffer of 5 minutes (2 hours and 5 minutes)
        buffer_hours = 2 + 15 / 60

        if time_difference > buffer_hours:
            print(f"Time difference is more than {buffer_hours} hours: {time_difference} hours. Waiting.")
            wait_until_next_hour()
            df_with_last_prices = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=100))
        else:
            # Check if the price change is within ±0.25% of the last hourly close
            current_price = client_caller(client.get_future_price(MEXC_SYMBOL) ) # Replace with actual function to get the current price
            last_hourly_close = df_with_last_prices['close'].iloc[-1]
            price_change = (current_price - last_hourly_close) / last_hourly_close * 100

            if abs(price_change) <= 0.25:
                if time_debug_logs:print(f"Proceeding with trade. Current price change: {price_change:.2f}%")
            else:
                if time_debug_logs:print(f"Price change is more than ±0.25%: {price_change:.2f}%. Waiting until the next hour.")
                wait_until_next_hour()
                df_with_last_prices = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=100))
                time.sleep(2)
                continue





        # wait_until_next_hour()
        # df_with_last_prices = client_caller(client.get_last_prices(symbol=MEXC_SYMBOL, timeframe=timeframe, how_many=100)
        # print(df_with_last_prices)
        trade_open, direction, predictions = check_and_open_trade(df_with_last_prices)
        #clearing pnls list
        all_pnls = list()
        if trade_open:
            trade_open_time = time.time()
            open_price = client_caller(client.get_future_price(MEXC_SYMBOL)) #get now price
            if direction == 'LONG':
                # open trade with client
                response = client_caller(client.open_market(coin=MEXC_SYMBOL, leverage=LEVERAGE, side='LONG', vol=VOLUME_TO_TRADE, position_mode='OneWay'))
                if response.success:
                    orderId = response.extra['orderId']
                    mssg = f'Position Opened!\n\tDirection : {direction}\n\tOpen Price : {open_price}\n\tOrder ID : {orderId}\n\tNote: Open Prices may differ slightly, use order id to look it up...\n\tNote: in future versions, the open price will be compared here as well (actual vs python\'s expected)\n\tTo be fair, LSTM thinks it opens trade with price : {df_with_last_prices["close"].iloc[-1]}, python thinks she opens trade with price : {open_price}, while actual open price may differ'
                    logger(mssg, color='blue')
                    trade_open = True
                    continue
                else:
                    mssg = f'ACHTUNG: Position not opened!\n\tReason : {response.message}'
                    logger(mssg, color='red')
                    trade_open = False
                    raise ValueError(f"Position not opened!\n\tReason : {response.message}")
            elif direction == 'SHORT':
                # open trade with client
                response = client_caller(client.open_market(coin=MEXC_SYMBOL, leverage=LEVERAGE, side='SHORT', vol=VOLUME_TO_TRADE,
                                              position_mode='OneWay'))
                if response.success:
                    orderId = response.extra['orderId']
                    mssg = f'Position Opened!\n\tDirection : {direction}\n\tOpen Price : {open_price}\n\tOrder ID : {orderId}\n\tNote: Open Prices may differ slightly, use order id to look it up...\n\tNote: in future versions, the open price will be compared here as well (actual vs python\'s expected)'
                    logger(mssg, color='blue')
                    trade_open = True
                    continue
                else:
                    mssg = f'ACHTUNG: Position not opened!\n\tReason : {response.message}'
                    logger(mssg, color='red')
                    trade_open = False
                    raise ValueError(f"Position not opened!\n\tReason : {response.message}")

            else:
                mssg = f'ACHTUNG: Invalid direction: {direction}'
                logger(mssg, color='red')
                raise ValueError(f"Invalid direction: {direction}")

        else:
            mssg = (f'New position not configured:\n\tDirection : {direction}\n\tCause : Strategy Parameters / Conditions not met\nRetrying in an hour... don\'t bother me till then!')
            logger(mssg, color='blue')
            #sleep for 1 hour
            time.sleep(60*60)
        continue

    else:
        # Monitor the trade
        while trade_open:
            #client get current price
            current_price = client_caller(client.get_future_price(MEXC_SYMBOL))
            # Calculate current PnL
            current_pnl = (current_price - open_price) / open_price * 100 if direction == 'LONG' else (
                    open_price - current_price) / open_price * 100
            all_pnls.append(current_pnl)
            elapsed_time = time.time() - trade_open_time


            #TODO: THE CODE BELOW REPEATS IT SELF THRICE, MAKE IT A FUNCTION OR UNDER A SINGLE CONDITION WITH ORs. The difference is the mssg
            if elapsed_time >= 5*60*60:
                #client force close
                response = client_caller(client.close_whole_position_market(coin=MEXC_SYMBOL, side=direction.upper(), volume=VOLUME_TO_TRADE, position_mode='OneWay'))
                if not response.success:
                    mssg = f'ACHTUNG: Position not closed!\n\tReason : {response.message}\n\tSOMEONE CHECK ON THIS IMMEDIATELY!!!'
                    logger(mssg, color='red')
                    raise ValueError(f"Position not closed!\n\tReason : {response.message}")
                last_position_response = client_caller(client.last_position(symbol=MEXC_SYMBOL))
                if not last_position_response.success:
                    mssg = f'ACHTUNG: Error in retrieving last position info!\n\tReason : {last_position_response.message}\n\tProgram will not be terminated!\n\tA dev is kindly requested to take a look at this!'
                    logger(mssg, color='red')
                else:
                    close_price = last_position_response.extra['close']
                    open_price = last_position_response.extra['open']
                    total_actual_pnl = (close_price - open_price) / open_price * 100 if direction == 'LONG' else (open_price - close_price) / open_price * 100
                    mssg = f'Position Closed!\n\tReason: Time Limit Reached\n\tTotal RoI : {total_actual_pnl}% --vs Python\'s Expected RoI : {current_pnl if direction=='LONG' else -current_pnl}\n\tClosed at : {close_price} --vs Python\'s Expected Close Price : {current_price}\n\tOpened at : {open_price} --vs Python\'s Expected Open Price : {open_price}'
                    logger(mssg, 'blue')
                    if share_insights:
                        mssg = f'Insights during Trade Duration:\n\tAverage RoI : {sum(all_pnls)/len(all_pnls)}% --vs LSTM\'s : {sum(predictions)/len(predictions)}\n\tMax RoI : {max(all_pnls)}% --vs LSTM\'s : {max(predictions)}\n\tMin RoI : {min(all_pnls)}% --vs LSTM\'s : {min(predictions)}'
                        logger(mssg, 'blue')

                trade_open = False
                break

            # Check stop loss
            if stop_loss is not None and ((direction=="LONG" and current_pnl <= stop_loss) or (direction=="SHORT" and current_pnl >= stop_loss)):
                response = client_caller(client.close_whole_position_market(coin=MEXC_SYMBOL, side=direction.upper(), volume=VOLUME_TO_TRADE,
                                                              position_mode='OneWay'))
                if not response.success:
                    mssg = f'ACHTUNG: Position not closed!\n\tReason : {response.message}\n\tSOMEONE CHECK ON THIS IMMEDIATELY!!!'
                    logger(mssg, color='red')
                    raise ValueError(f"Position not closed!\n\tReason : {response.message}")
                last_position_response = client_caller(client.last_position(symbol=MEXC_SYMBOL))
                if not last_position_response.success:
                    mssg = f'ACHTUNG: Error in retrieving last position info!\n\tReason : {last_position_response.message}\n\tProgram will not be terminated!\n\tA dev is kindly requested to take a look at this!'
                    logger(mssg, color='red')
                else:
                    close_price = last_position_response.extra['close']
                    open_price = last_position_response.extra['open']
                    total_actual_pnl = (close_price - open_price) / open_price * 100 if direction == 'LONG' else (
                                                                                                                             open_price - close_price) / open_price * 100
                    mssg = f'Position Closed!\n\tReason: Stop-Loss Triggered\n\tTotal RoI : {total_actual_pnl}% --vs Python\'s Expected RoI : {-abs(current_pnl)}\n\tClosed at : {close_price} --vs Python\'s Expected Close Price : {current_price}\n\tOpened at : {open_price} --vs Python\'s Expected Open Price : {open_price}'
                    logger(mssg, 'blue')
                    if share_insights:
                        mssg = f'Insights during Trade Duration:\n\tAverage RoI : {sum(all_pnls) / len(all_pnls)}% --vs LSTM\'s : {sum(predictions) / len(predictions)}\n\tMax RoI : {max(all_pnls)}% --vs LSTM\'s : {max(predictions)}\n\tMin RoI : {min(all_pnls)}% --vs LSTM\'s : {min(predictions)}'
                        logger(mssg, 'blue')

                trade_open = False
                break

            # Check target profit
            if target_profit is not None and ((direction=="LONG" and current_pnl >= target_profit) or (direction=="SHORT" and current_pnl <= target_profit)):
                response = client_caller(client.close_whole_position_market(coin=MEXC_SYMBOL, side=direction.upper(), volume=VOLUME_TO_TRADE,
                                                              position_mode='OneWay'))
                if not response.success:
                    mssg = f'ACHTUNG: Position not closed!\n\tReason : {response.message}\n\tSOMEONE CHECK ON THIS IMMEDIATELY!!!'
                    logger(mssg, color='red')
                    raise ValueError(f"Position not closed!\n\tReason : {response.message}")
                last_position_response = client_caller(client.last_position(symbol=MEXC_SYMBOL))
                if not last_position_response.success:
                    mssg = f'ACHTUNG: Error in retrieving last position info!\n\tReason : {last_position_response.message}\n\tProgram will not be terminated!\n\tA dev is kindly requested to take a look at this!'
                    logger(mssg, color='red')
                else:
                    close_price = last_position_response.extra['close']
                    open_price = last_position_response.extra['open']
                    total_actual_pnl = (close_price - open_price) / open_price * 100 if direction == 'LONG' else (
                                                                                                                             open_price - close_price) / open_price * 100
                    mssg = f'Position Closed!\n\tReason: Target Profit Reached\n\tTotal RoI : {total_actual_pnl}% --vs Python\'s Expected RoI : {abs(current_pnl)}\n\tClosed at : {close_price} --vs Python\'s Expected Close Price : {current_price}\n\tOpened at : {open_price} --vs Python\'s Expected Open Price : {open_price}'
                    logger(mssg, 'blue')
                    if share_insights:
                        mssg = f'Insights during Trade Duration:\n\tAverage RoI : {sum(all_pnls) / len(all_pnls)}% --vs LSTM\'s : {sum(predictions) / len(predictions)}\n\tMax RoI : {max(all_pnls)}% --vs LSTM\'s : {max(predictions)}\n\tMin RoI : {min(all_pnls)}% --vs LSTM\'s : {min(predictions)}'
                        logger(mssg, 'blue')

                trade_open = False
                break


            # Wait for 1 minute before checking again
            time.sleep(60)
            continue