import concurrent.futures
import time
import ccxt
from itertools import product
from Futures_Statistics.Tests.BackTesting import BackTestingService as backTestingService

# Configuration
start = '2024-07-17T00:00:00Z'
end = '2024-07-24T00:00:00Z'

start = '2024-07-15T01:00:00Z'
end = '2024-07-21T10:30:00Z'
timeframe = '1m'
exchange_name = 'binance'
coin_list = ['BTC/USDT']
lev_list = [10, 20, 30]

minD_list = [3, 5, 7]

minP_list = [3, 5, 7]

FEES = 0.01
nesto_file = "../nesto.txt"

def create_trade_log_file(filename, comment):
    with open(filename, 'w') as file:
        file.write("Comment: " + comment + '\n\n\n')
        file.write("coin | leverage | minP | minD | Gross | Net | fees \n")
        file.write("----------------------------------------------------------------------------------------\n")

def nesto_logs_massive_backTests(filename, coin, gross, net, fees, leverage, minD, minP):
    with open(filename, 'a') as file:
        file.write(f"COIN:{coin}: Results: --lev:{leverage}--minp:{minP}--minD:{minD}--->Gross:{gross}--Net:{net}--fees:{fees}\n")

def backtest(coin, lev, minD, minP, panda_data, data, exchange, fees, filename):
    print(f"began checking {coin} with {lev}x lev, minD {minD} and minP {minP} over {len(data)} candles")
    service = SIBA.SIBA_backTest(coin, lev, 'SIBEN_main', exchange=exchange, minProfit=minP, minDistance=minD,
                                 priceConfig='op_middle', fees=fees * lev * 2)
    gross, net, fees, trades = service.runTest_SIBEN(data, [100, 0, 0, 0])
    print(f"Simulation Results -> GROSS:{gross}, NET:{net}, total TRADES:{trades}, total FEES:{fees}")
    nesto_logs_massive_backTests(filename, coin, gross, net, fees, lev, minD, minP)

def process_combinations(combinations, panda_data, data, exchange, fees, filename):
    with concurrent.futures.ProcessPoolExecutor() as pool:
        futures = [pool.submit(backtest, coin, lev, minD, minP, panda_data, data, exchange, fees, filename)
                   for coin, lev, minD, minP in combinations]
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"Generated an exception: {e}")

def main():
    print("creating log file...")
    create_trade_log_file(nesto_file, "analysis on multiple configurations combinations")

    for coin in coin_list:
        print(f"Started {coin}")
        start_timer = time.time()
        exchange_class = getattr(ccxt, exchange_name)
        exchange = exchange_class({'enableRateLimit': True})
        data_service = backTestingService.utilities(exchange=exchange)
        panda_data, data = data_service.fetch_ohlcv(symbol=coin, timeframe=timeframe, start_date=start, end_date=end, limit=100)

        combinations = list(product([coin], lev_list, minD_list, minP_list))

        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(process_combinations, combinations, panda_data, data, exchange, FEES, nesto_file)
            try:
                future.result()
            except Exception as e:
                print(f"Generated an exception: {e}")

        print(f"Backtesting for {coin} completed in {time.time() - start_timer:.2f} seconds.")

if __name__ == '__main__':
    main()
