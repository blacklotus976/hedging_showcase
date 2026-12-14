from Futures_Statistics.secrets_config import SECRETS
import sqlite3
import time
from datetime import datetime
from Futures_Statistics.Clients import bybit_Client_hosted, mexC_Client_old

client =  bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])

#client =  bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])
client = mexC_Client_old.MexCCLIENT_HOSTED(api_key = SECRETS["MEXC_HOSTED_API_KEY"], api_secret = SECRETS["MEXC_HOSTED_SECRET_KEY"])

db_name = 'fill path'
conn = sqlite3.connect(db_name)
cursor = conn.cursor()

def upload_price(coin, price, timestamp=None):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    if timestamp is None:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    else:
        timestamp = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')

    cursor.execute('''
    INSERT INTO prices (price, coin, timestamp) 
    VALUES (?, ?, ?)
    ''', (price, coin, timestamp))

    # Commit the transaction and close the connection
    conn.commit()

def upload_prices_live(hours, coins):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    seconds = hours*60*60
    start_time = time.time()
    while time.time() - start_time < seconds:

        for coin in coins:
            price = client.get_future_price(coin)
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')


            cursor.execute('''
            INSERT INTO backtestingPrices (coin, price, datetime) 
            VALUES (?, ?, ?)
            ''', (coin, price, timestamp))

            conn.commit()
            print(f"added {price} for {coin} at {timestamp}")

def get_prices_by_coin(coin, top=None):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    if top is None:
        cursor.execute('''
                SELECT price 
                FROM backtestingPrices 
                WHERE coin = ? 
                ORDER BY datetime
                ''', (coin,))


    else:
        cursor.execute('''
        SELECT price 
        FROM backtestingPrices 
        WHERE coin = ? 
        ORDER BY datetime
        LIMIT ?
        ''', (coin, top,))


    rows = cursor.fetchall()
    return rows

def get_prices_and_time_by_coin(coin, top):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    if top is None:
        cursor.execute('''
               SELECT price, datetime
               FROM backtestingPrices 
               WHERE coin = ? 
               ORDER BY datetime
               ''', (coin,))
    else:
        cursor.execute('''
        SELECT price, datetime
        FROM backtestingPrices
        WHERE coin = ? 
        ORDER BY datetime
        LIMIT ?
        ''', (coin, top,))

    rows = cursor.fetchall()
    return rows



def get_prices_and_time_by_coin_no_top(coin, start = None, end = None):

    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    if start=='dont use' and end=='dont use':
        cursor.execute('''
            SELECT price, datetime
            FROM backtestingPrices
            WHERE coin = ? 
            ORDER BY datetime;

            ''', (coin,))
    elif not start or not end:
        cursor.execute('''
            SELECT price, datetime
            FROM backtestingPrices
            WHERE coin = ? 
            and datetime > '2024-06-13' and datetime < '2024-06-17' ORDER BY datetime;
       
            ''', (coin, ))
    else:
        cursor.execute('''
                SELECT price, datetime
                FROM backtestingPrices
                WHERE coin = ? 
                and datetime >  and datetime < ? ORDER BY datetime;

                ''', (coin,start, end,))

    rows = cursor.fetchall()
    return rows



# you never are forced to give top parameter, ignore it if you will. ignoring it will return all data
'''Example usage to upload/collect prices'''
coins = ['AEVO_USDT', 'BTC_USDT', 'BOME_USDT', 'MYRO_USDT'] # add any as long as it is supported in mexc
# upload_prices_live(1, coins)

# '''Example usage to download prices'''
# prices_data= get_prices_by_coin('BTCUSDT',5) # top 5 returns five first (use n instead of 5)
# print(prices_data)
#
# '''Example usage to download prices alongside timestamp'''
# prices_data= get_prices_and_time_by_coin('BTCUSDT',5) # top 5 returns five first (use n instead of 5)
# print(prices_data)



