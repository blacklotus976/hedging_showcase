from Futures_Statistics.extras.extraDB import databaseBearbeiten as db

db.upload_prices_live(10,'AEVO_USDT')

# start_time = time.time()
# duration_hours = 10
# duration_seconds = 10*60*60
# coin_list = ['AEVO_USDT', 'MYRO_USDT']
# while time.time()-duration_seconds < start_time:
#     for coin in coin_list:
#         db.upload_price(coin, datetime.now().strftime("%H:%M:%S"))