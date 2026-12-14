import pandas as pd
import numpy as np
import tqdm
import talib
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc

pd.set_option('display.max_rows', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)


def add_burst_indicators(df):
    df['ATR'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    df['ATR_SMA'] = talib.SMA(df['ATR'], timeperiod=14)
    df['ATR_Burst'] = df['ATR'] > 2 * df['ATR_SMA']

    df['RSI'] = talib.RSI(df['close'], timeperiod=14)
    df['RSI_Burst'] = (df['RSI'] > 80) | (df['RSI'] < 20)

    macd, macdsignal, macdhist = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    df['MACD_Hist'] = macdhist
    df['MACD_Burst'] = abs(df['MACD_Hist']) > df['MACD_Hist'].rolling(14).mean()

    df['ROC'] = talib.ROC(df['close'], timeperiod=10)
    df['ROC_Burst'] = abs(df['ROC']) > df['ROC'].rolling(10).mean()

    df['BBW'] = (talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2)[0] -
                 talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2)[2])
    df['BBW_Burst'] = df['BBW'] > df['BBW'].rolling(20).mean()

    # Combine all bursts into one signal
    df['Burst_Signal'] = df[['ATR_Burst', 'RSI_Burst', 'MACD_Burst', 'ROC_Burst', 'BBW_Burst']].sum(axis=1) >= 5

    return df
def backtest_hedging_strategy(df, sl=-1, tp=5):
    results = []
    trade_open=False
    pbar = tqdm.tqdm(total=len(df), desc='iterating prices')
    for i in range(len(df)):
        pbar.update(1)
        current_price = df.iloc[i]['close']
        if not trade_open:
            if df.iloc[i]['Burst_Signal']:
                open_price = current_price
                long_stop_loss = open_price * (1 + sl/100)
                long_take_profit = open_price * (1 + tp/100)
                short_stop_loss = open_price * (1 - sl/100)
                short_take_profit = open_price * (1 - tp/100)
                trade_open = True
                short_closed = False
                long_closed = False
            else: continue
        else:
            if (long_closed) and (short_closed):
                trade_open = False
                long_pnl = (long_close_price - open_price)/open_price*100
                short_pnl = (open_price - short_close_price)/open_price*100
                results.append({'long_pnl': long_pnl, 'short_pnl': short_pnl, 'total_pnl': long_pnl+short_pnl})
                continue
            if not long_closed:
                if current_price>=long_take_profit or current_price<=long_stop_loss:
                    long_closed = True
                    long_close_price = current_price
                    continue
            if not short_closed:
                if current_price<=short_take_profit or current_price>=short_stop_loss:
                    short_closed = True
                    short_close_price = current_price
                    continue
    pbar.close()
    return pd.DataFrame(results)


def poor_nesto_hedge_one_session(df, start_index, sl=-1, tp=5):
    results = []
    trade_open=False
    for i in range(start_index,len(df)):
        current_price = df.iloc[i]['close']
        if not trade_open:
            open_price = current_price
            long_stop_loss = open_price * (1 + sl/100)
            long_take_profit = open_price * (1 + tp/100)
            short_stop_loss = open_price * (1 - sl/100)
            short_take_profit = open_price * (1 - tp/100)
            trade_open = True
            short_closed = False
            long_closed = False
        else:
            if (long_closed) and (short_closed):
                trade_open = False
                long_pnl = (long_close_price - open_price)/open_price*100
                short_pnl = (open_price - short_close_price)/open_price*100
                return {'long_pnl': long_pnl, 'short_pnl': short_pnl, 'total_pnl': long_pnl+short_pnl, 'end_index': i}
                break
            if not long_closed:
                if current_price>=long_take_profit or current_price<=long_stop_loss:
                    long_closed = True
                    long_close_price = current_price
                    continue
            if not short_closed:
                if current_price<=short_take_profit or current_price>=short_stop_loss:
                    short_closed = True
                    short_close_price = current_price
                    continue

    return 0,0,0,len(df)


# Example usage:
# df = mdfc.get_ohlcv_data('ADA/USDT', '2024-01-01 00:00:00', '2025-01-01 00:00:00')
# df = add_burst_indicators(df)
#
# test_results = backtest_hedging_strategy(df)
# print(test_results)
# print(f'Total net = {test_results["total_pnl"].sum()}')
# print(f'Win rate = {len(test_results[test_results["total_pnl"]>0])/len(test_results)*100}%')
# print(f'Average win = {test_results[test_results["total_pnl"]>0]["total_pnl"].mean()}%')
# print(f'Total cases = {len(test_results)}')
#

