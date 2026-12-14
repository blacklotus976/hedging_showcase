from Futures_Statistics.secrets_config import SECRETS
import time
from Futures_Statistics.Services import EFindsEntryPrices as eloras
from Futures_Statistics.Clients import Mexc_Selenium_Client as handler, MXC_Client as client
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
api_key =  SECRETS["MEXC_SIBEN_API_KEY"]  #'<MEXC_OLD_API_KEY> '
secret_key = SECRETS["MEXC_SIBEN_SECRET_KEY"] #SECRETS["MEXC_OLD_SECRET_KEY"]
mexcOficialAPI = client.mexcClient(api_key, secret_key)

"""
NOTES:
    0)GUIDELINES ON HOW TO INITIALIZE CHROME ARE FOUND IN THE SELENIUM CLIENT PAGE
    1)ON CHROME PAGE NAVIGATE TO THE ACCORDING SYMBOL TRADING PAGE -- login with my credentials : <YOUR MEXC EMAIL>, <YOUR MEXC PASSWORD>
    2)NEEDS TO END IN "USDT"     
"""

symbol='AEVO_USDT'
adjusted_symbol='AEVO/USDT'
LEVERAGE = mexcOficialAPI.get_leverage(symbol)
QUANTITY = 1*LEVERAGE + 1
print(f"LEVERAGE retrieved for symbol {symbol}, lev = {LEVERAGE}x")
price = handler.get_future_price()
format = len(str(price)) - 2
print(f"format is {format} based on price {price}")




def TEST(open_percentage, target_percentage, format):
    print("Test started")
    reference_price = float(handler.get_future_price())
    long_open = uiui.decomposeTarget(reference_price, LEVERAGE, open_percentage, format, 'LONG')
    short_open = uiui.decomposeTarget(reference_price, LEVERAGE, open_percentage, format, 'SHORT')
    long_open_theoretical = long_open
    short_open_theoretical = short_open
    best_price, total_volume, safety_advice = eloras.find_best_price(adjusted_symbol, long_open, QUANTITY, 'buy')
    if 'suggested' in safety_advice:
        print(f"price altered")
        long_open=best_price

    best_price, total_volume, safety_advice = eloras.find_best_price(adjusted_symbol, short_open, QUANTITY, 'sell')
    if 'suggested' in safety_advice:
        print(f"price altered")
        short_open = best_price


    long_target = uiui.decomposeTarget(reference_price, LEVERAGE, target_percentage, format, 'LONG')
    short_target = uiui.decomposeTarget(reference_price, LEVERAGE, target_percentage, format, 'SHORT')

    print(f"TEST INFO. REFERENCE = {reference_price}, LONG ENTRY = {long_open_theoretical}->{long_open}, and long target is {long_target}, SHORT ENTRY = {short_open_theoretical}->{short_open}, and short target is {short_target}")
    print(f"we shall open either LONG at {long_open} or SHORT at {short_open}")
    print(f"long target is {long_target} and short target is {short_target}")
    handler.set_quantity(QUANTITY)

    position_opened = False

    while True:
        start = time.time()
        current_price = float(handler.get_future_price())
        #print(f"got price after {time.time() - start} seconds")

        """CHECK TO OPEN POSITION -- reformat stoploss and target according to the order book"""
        if position_opened == False:
            if current_price >= long_open:
                handler.open_position_quantity_loaded('LONG')
                open_price = current_price
                dir = 'LONG'
                print(f"opened long at {current_price}")


            elif current_price <= short_open:
                handler.open_position_quantity_loaded('SHORT')
                open_price = current_price
                dir = 'SHORT'
                print(f"opened short at {current_price}")

            else:
                continue

            position_opened = True


        else:
            """If position opened then check for targets or stoploss, stoploss is always reference price"""
            if dir == 'LONG':
                if current_price >= long_target:
                    handler.close_all_positions()
                    close_price = current_price
                    result = 'won'
                    break

                if current_price <= reference_price:
                    handler.close_all_positions()
                    close_price = current_price
                    result = 'lost'
                    break

            elif dir == 'SHORT':
                if current_price <= short_target:
                    handler.close_all_positions()
                    close_price = current_price
                    result = 'won'
                    break
                if current_price >= reference_price:
                    handler.close_all_positions()
                    close_price = current_price
                    result = 'lost'
                    break


    print("\nACTUAL RESULTS:\n")
    print("ELORAS HELP SONLY WITH ENTER TILL NOW!!!!!")
    coin, actual_open, actual_close = mexcOficialAPI.history_positions()
    print(f"Opened at {actual_open} and closed at {close_price}")
    if dir=='LONG':
        print(f"We wanted to open at {long_open_theoretical} from theory. We adjusted to {long_open} according to orderbook. We ended up entering at {actual_open}")
    elif dir == 'SHORT':
        print(f"We wanted to open at {short_open_theoretical} from theory. We adjusted to {short_open} according to orderbook. We ended up entering at {actual_open}")
    print(f"Error in opening {abs(open_price-actual_open)/open_price*100}%")
    print(f"Error in closing {abs(close_price - actual_open) / close_price * 100}%")


def runMe():
    x = compile("TEST(2, 4, format=format)", 'runMe', 'exec')
    exec(x)

def main():
    runMe()

if __name__ == '__main__':
    main()







