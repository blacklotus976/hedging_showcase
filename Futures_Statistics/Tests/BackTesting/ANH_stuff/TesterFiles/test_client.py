from Futures_Statistics.secrets_config import SECRETS
from Futures_Statistics.Clients import bybit_Client_hosted


def test_bybit(bybit_api):
    print("BYBIT CLIENT TEST:")
    print(bybit_api.get_future_price("BTCUSDT"))
    # bybit_api.get_spot_price("BTCUSDT")
    # bybit_api.get_wallet_balance()
    # print("one position test:")
    # bybit_api.get_future_position_info("1000TURBOUSDT")
    # bybit_api.get_future_position_info("1000RATSUSDT")
    # print("\nnow all positions test:")
    # positions = bybit_api.get_all_futures_positions()
    # if positions is not None:
    #     for position in positions:
    #         print("Position Info:", position)

    print()

    # levResponse=bybit_api.set_leverage("WAVESUSDT", '15', '15')
    # print(levResponse)





    # bybit_api.get_future_position_info("WAVESUSDT")
    # bybit_api.get_future_price("10000WENUSDT")
    # ask, bid = bybit_api.get_orderbook("1000RATSUSDT", "linear", "200")
    # if ask != None and bid != None:
    #     print(ask)
    #     print(bid)
    # else:
    #     print("error")
    # ask, bid = bybit_api.get_orderbook("10000WENUSDT", "linear", "200")
    # if ask != None and bid !=None:
    #     print(ask)
    #     print(bid)
    # else:
    #     print("error")




    # print("close by amount test\n\n")
    # qty = 5 / float(bybit_api_nestor.get_future_price("DOGEUSDT")) +1
    # qty_to_close_3_4 = qty * 3 / 4
    # qty_to_close_3_4 = str(qty_to_close_3_4)
    # qty = str(qty)
    # print("will opne short with {} and then long with {}".format(qty,qty_to_close_3_4))
    # list = qty.split('.')
    # qty = list[0]
    # list1 = qty_to_close_3_4.split('.')
    # qty_to_close_3_4 = list1[0]
    # try:
    #
    #
    #     openPositionResponse = bybit_api.open_futures_position("DOGEUSDT", "short",qty)
    #     print(openPositionResponse)
    #     bybit_api.get_future_position_info("DOGEUSDT")
    # except Exception as e:
    #     print(e)
    # time.sleep(20)
    # print("\n\n")

    x= 5/1.596
    # try:
    #     closeHalfPositionResponse = bybit_api.open_futures_position("AEVOUSDT", "long","10")
    #     print(closeHalfPositionResponse)
    #     bybit_api.get_future_position_info("AEVOUSDT")
    # except Exception as e:
    #     print(e)
    #
    # bybit_api.open_futures_position("AEVOUSDT", "short", "10.5")


if __name__ == "__main__":
    # Initialize API instances
    bybit_api = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_MAIN_API_KEY"], api_secret=SECRETS["BYBIT_MAIN_API_SECRET"])
    bybit_api_nestor = bybit_Client.BybitClient(api_key=SECRETS["BYBIT_NESTOR_API_KEY"], api_secret=SECRETS["BYBIT_NESTOR_API_SECRET"])


    # Test each API
    test_bybit(bybit_api)




