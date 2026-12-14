import numpy as np
from tqdm import tqdm
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
import itertools
import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
def process_combination(coin_data_df, takeout, look_back, i , central_area):
    profits, cases_counter, statistics = ANH.NOOH_auto_adjsuted_SUS_CENTRIC(df=coin_data_df.copy(), how_many_targets=i, takeouts=takeout,
                                                                    leverage=1, print_statements=False,
                                                                    look_back=look_back, central_area=central_area)

    return {

        'takeouts': takeout,
        'look_back': look_back,
        'central area': central_area,
        'net': profits,
        'cases_counter': cases_counter,
        'avg_profit_per_trade': profits/cases_counter if cases_counter !=0 else 0,
        'statistics': statistics,
        'using target': i,
    }
util = utilities(ccxt.mexc())
# PANDAS CONFIGURATION FOR SHOWING DATA
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)
ANH = ANH_backTest(fees=0)
# GENERAL DECLARATIONS
COIN = 'ADA/USDT'
start_date = '2024-01-01 00:00:00'
start_date_ccxt = '2025-01-31T04:00:00Z'
end_date = '2025-01-01 00:00:00'
end_date_ccxt = '2024-12-31T16:00:00Z'
timeframe = '1m'
cdata = {}



# exit()
TEST_TOTAL_TARGET_LENS = 4
already_simualated_coins = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'ADA/USDT', 'XRP/USDT', 'XLM/USDT', 'DOGE/USDT', 'SHIB/USDT', 'LTC/USDT', 'BCH/USDT', 'UNI/USDT', 'AAVE/USDT', 'SAND/USDT', 'MANA/USDT', 'DOT/USDT', 'ATOM/USDT']
# all_coins = [
#     "PENGU/USDT",
#     "ZIL/USDT",
#     "IO/USDT",
#     "EIGEN/USDT",
#     "POL/USDT",
#     "SOL/USDT",
#     "MEME/USDT",
#     "SUI/USDT",
#     "TRUMP/USDT",
#     "TAO/USDT",
#     "ADA/USDT",
#     "POPCAT/USDT",
#     "LINK/USDT",
#     "PEPE/USDT",
#     "AVAX/USDT",
#     "SHIB/USDT",
#     "ENA/USDT",
#     "CHILLGUY/USDT",
#     "WIF/USDT",
#     "JASMY/USDT",
#     "NEAR/USDT",
#     "FET/USDT",
#     "LTC/USDT",
#     "ONDO/USDT",
#     "CRV/USDT",
#     "INJ/USDT",
#     "TIA/USDT",
#     "VINE/USDT",
#     "AAVE/USDT",
#     "DOT/USDT",
#     "OP/USDT",
#     "WLD/USDT",
#     "ARB/USDT",
#     "HBAR/USDT",
#     "ATOM/USDT",
#     "TON/USDT",
#     "SEI/USDT",
#     "VIRTUAL/USDT",
#     "RENDER/USDT",
#     "GALA/USDT",
#     "AR/USDT",
#     "TURBO/USDT",
#     "USUAL/USDT",
#     "BOME/USDT",
#     "FIL/USDT",
#     "DOGS/USDT",
#     "XLM/USDT",
#     "MUBARAK/USDT",
#     "RAY/USDT",
#     "NOT/USDT",
#     "ORDI/USDT",
#     "ALGO/USDT",
#     "LDO/USDT",
#     "PNUT/USDT",
#     "CAKE/USDT",
#     "SU/USDT",
#     "MELANIA/USDT",
#     "ICP/USDT",
#     "KAS/USDT",
#     "BRETT/USDT",
#     "MANA/USDT",
#     "AI16Z/USDT",
#     "FLOKI/USDT",
#     "1000BONK/USDT",
#     "MNT/USDT",
#     "UNI/USDT",
#     "APE/USDT",
#     "MOODENG/USDT",
#     "ROSE/USDT",
#     "PYTH/USDT",
#     "AIXBT/USDT",
#     "ETC/USDT",
#     "AUCTION/USDT",
#     "NEIROCTO/USDT",
#     "GRT/USDT",
#     "VET/USDT",
#     "GOAT/USDT",
#     "RUNE/USDT",
#     "LUNC/USDT",
#     "STRK/USDT",
#     "HOLD/USDT",
#     "SONIC/USDT",
#     "XAI/USDT",
#     "VRA/USDT",
#     "ZK/USDT",
#     "1INCH/USDT",
#     "STX/USDT",
#     "MANTA/USDT",
#     "PONKE/USDT",
#     "DOG/USDT",
#     "BEAMX/USDT",
#     "SOL/USDC",
#     "TRU/USDT",
#     "TST/USDT",
#     "TOKEN/USDT",
#     "VELO/USDT",
#     "CKB/USDT",
#     "KAIA/USDT",
#     "TRUMP/USDC",
#     "SUI/USDC",
#     "PEPE/USDC",
#     "ADA/USDC",
#     "LINK/USDC",
#     "AVAX/USDC",
#     "HBAR/USDC",
#     "LTC/USDC",
#     "CRV/USDC",
#     "1000BONK/USDC",
#     "ENA/USDC",
#     "BOME/USDC",
#     "ARB/USDC",
#     "WLD/USDC",
#     "TIA/USDC",
#     "SHIB/USDC",
#     "ORDI/USDC",
#     "PNUT/USDC",
#     "ETHFI/USDC",
#     "DOGE/USDT",
#     "APT/USDT",
#     "USDC/USDT",
#     "BTC/USDT",
# ]
all_coins = [
    "XRP/USDT",
    "SOL/USDT",
    "DOGE/USDT",
    "ADA/USDT",
    "TRX/USDT",
    "SUI/USDT",
    "LINK/USDT",
    "AVAX/USDT",
    "XLM/USDT",
    "TON/USDT",
    "HBAR/USDT",
    "SHIB/USDT",
    "BCH/USDT",
    "DOT/USDT",
    "LTC/USDT",

    # "XMR/USDT",
    "ALGO/USDT",  # Algorand
    "CHZ/USDT",  # Chiliz
    "SAND/USDT",  # The Sandbox
    "AXS/USDT",  # Axie Infinity
    "ICP/USDT",  # Internet Computer
    "NEAR/USDT",  # Near Protocol
    "ZIL/USDT",  # Zilliqa
    "KSM/USDT",  # Kusama
    "FLOKI/USDT",  # Floki Inu
    "PUMP/USDT",  # Pump Coin
]
results_df = pd.DataFrame()
is_first = True

# target_adj_f = [0.5, 1,1.5,2,2.5,3,4]

# look_backs = [30,45,60,90,120,180,240,300, 360,420,480,540,600]
look_backs = [60*5,60*6,60*7,60*8,60*9,60*10, 60*11, 60*12, 72*12, 120*12, 240*12, 300*12, 360*12, 420*12, 480*12, 540*12, 600*12, 720*12]
# entropied = [2,3,4,5,6,7,8,9,10,12,15,20,25,30,35,40,45]
central_Areas = [40,30,20,10,5]
best_net = 0
best_row = []
results = []
#PARAMETERS SECTION
takeouts = [[45, 45, 10], [35, 35, 30], [25, 35, 40],
            [20, 30, 50], [10, 45, 45]] if TEST_TOTAL_TARGET_LENS == 3 else [[25,25,25,25], [30,30,30,10], [20,30,25,25], [20,20,30,30], [15,25,25,35], [10,30,30,30], [10,20,30,40]]
pbar = tqdm(total=len(takeouts) * len(look_backs) * len(central_Areas)*(len(all_coins)-len(already_simualated_coins))/2 *2, desc="Processing combinations")
for n, coin in enumerate(all_coins):
    if coin in already_simualated_coins:
        continue
    df = mdfc.get_ohlcv_data(coin, start_date, end_date)
    for targets_len in [4,3]:
        for takeout in takeouts:
            for look_back in look_backs:
                for central_area in central_Areas:
                    response = process_combination(df, takeout, look_back, targets_len, central_area)
                    response['coin'] = coin
                    pbar.update(1)
                    if is_first:
                        results_df = pd.DataFrame([response])
                        is_first = False
                    else:
                        results_df = uiui.append(results_df, response)

                    if len(results_df) > 25:
                        results_df.to_csv('NOOH_STATIC_FINAL_MIDCOINS.csv', mode='a', header=is_first, index=False)
                        results_df = pd.DataFrame()
                        is_first = True

                    if response['net'] > best_net:
                        best_net = response['net']
                        best_row = response
                        print(f'Best Net: {best_net} with takeouts: {takeout} and look_back: {look_back} and central area: {central_area}: {response}')

