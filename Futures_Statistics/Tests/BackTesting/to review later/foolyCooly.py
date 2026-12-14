from Futures_Statistics.Tests.BackTesting import BackTestingService as backTestingService
import time
import ccxt

def create_trade_log_file(filename, comment):
    # Create or overwrite the log file with the header
    with open(filename, 'w') as file:
        file.write("Comment: "+comment+'\n\n\n')
        file.write("coin | leverage | minP | minD | Gross | Net | fees \n")
        file.write("----------------------------------------------------------------------------------------\n")

def nesto_logs_massive_backTests(filename, coin, gross, net, fees, leverage, minD, minP):
    # Append a new entry to the log file
    with open(filename, 'a') as file:
        file.write(f"COIN:{coin}: Results: --lev:{leverage}--minP:{minP}--minD:{minD}--->Gross:{gross}--Net:{net}--fees:{fees}\n")


"""CONFIGURE SETTINGS"""
start = '2024-07-17T00:00:00Z'
end = '2024-07-24T00:00:00Z'
timeframe = '1m'
exchange = 'binance'
coin_list = ['BTC/USDT']#'AEVO/USDT', 'MYRO/USDT',
lev_list = [10,20,30]
minD_list = [2,3,5]
minP_list = [3,5,7]
FEES = 0.01 #bybit...
nesto_file = "../nesto.txt"

create_trade_log_file(nesto_file, "analysis on multiple configurations combinations")

def giant_TEST():
    for coin in coin_list:
        # print(f"ON COIN = {coin}")
        # print(
        #     "fetching data task, don't worry for program being stuck while this is displayed! It may take some time though...")
        start_timer = time.time()
        exchange_class = getattr(ccxt, exchange)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })
        data_service = backTestingService.utilities(exchange=exchange)
        # data = db.get_prices_and_time_by_coin(coin, top = 244000  )
        panda_data, data = data_service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end, limit=100)
        # print(
        #     f"Collected {len(data)} candles, check if that corresponds to the requested time difference from {start} to {end} expressed in timeframe of {timeframe}")
        # print(f"Task ended after {time.time() - start_timer} seconds")


        for lev in lev_list:
            for minD in minD_list:
                for minP in minP_list:
                    service = SIBA.SIBA_backTest(coin, lev, 'SIBEN_main', exchange=exchange, minProfit=minP, minDistance=minD, priceConfig='op_middle', fees=FEES * lev * 2)
                    gross, net, fees, trades = service.runTest_SIBEN(data, [100, 0, 0, 0])
                    print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")
                    nesto_logs_massive_backTests(nesto_file, coin, gross, net, fees, lev, minD, minP)


dates = [['2024-07-15T00:00:00Z', '2024-07-16T00:00:00Z'], ['2024-07-16T00:00:00Z', '2024-07-17T00:00:00Z'], ['2024-07-17T00:00:00Z', '2024-07-18T00:00:00Z'], ['2024-07-18T00:00:00Z', '2024-07-19T00:00:00Z'], ['2024-07-19T00:00:00Z', '2024-07-20T00:00:00Z'], ['2024-07-20T00:00:00Z', '2024-07-21T00:00:00Z']]
def simple_TEST(leverage, minD, minP, coin, dates):
    for date in dates:
        start, end = date
        print(f"analysis for {start} till {end}")
        data_service = backTestingService.utilities(exchange=exchange)
        # data = db.get_prices_and_time_by_coin(coin, top = 244000  )
        panda_data, data = data_service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end,
                                                    limit=100)
        service = SIBA.SIBA_backTest(coin, leverage, 'SIBEN_main', exchange=exchange, minProfit=minP, minDistance=minD,
                                     priceConfig='op_middle', fees=FEES * leverage * 2)
        gross, net, fees, trades = service.runTest_SIBEN(data, [100, 0, 0, 0])
        print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}, for {start} till {end}")
        nesto_logs_massive_backTests(nesto_file, coin, gross, net, fees, leverage, minD, minP)

giant_TEST()
