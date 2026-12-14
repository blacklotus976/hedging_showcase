import time
from datetime import datetime
from Futures_Statistics.Clients import MXC_Client as service
from Futures_Statistics.liveRunningImplementations import ferrari_supportive_functions as scudaria_wallbangers


LEVERAGE, TRADING_VOLUME, CONFIGURATIONS = scudaria_wallbangers.get_configs()
n= 24*4

class current_set():
    def __init__(self, acc_index, current_config_index, current_status_index, config, status, trading_volume=None):
        self.acc_index = acc_index
        self.config_index = current_config_index
        self.status_index = current_status_index
        self.id = config['id']
        self.coin = config['coin']
        self.takeouts = config['takeouts']
        self.look_back = config['look_back']
        self.central_area = config['central_area']
        self.mode = config['mode']
        self.minamreq = config['minimum_amount_required_in_coin_units']
        self.status = status['status']
        self.lth = status['long_targets_hit']
        self.sth = status['short_targets_hit']
        self.lt = status['long_targets']
        self.st = status['short_targets']
        self.open_price = status['open_price']
        self.active_roi = status['active_roi']
        self.trading_volume = trading_volume
        self.client = config['api_assembled']
        
class supportive_functions(current_set):

    def reset_status_on_config(self):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['status'] = 'not opened'
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['long_targets_hit'] = [False] * len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['short_targets_hit'] = [False] * len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['long_targets'] = [None] * len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['short_targets'] = [None] * len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['open_price'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['active_roi'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['trading_vol'] = None

    def switch_to_SIMULATION(self):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['mode'] = 'SIMULATION'
        self.mode = 'SIMULATION'
        self.update_trading_volume(100)

    def switch_to_open(self, long_targets, short_targets, open_price, trading_volume):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['status'] = 'opened'
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['long_targets'] = long_targets
        self.lt = long_targets
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['short_targets'] = short_targets
        self.st = short_targets
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['open_price'] = open_price
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['trading_vol'] = trading_volume if self.mode == 'LIVE' else 100

    def update_roi(self, active_roi):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['active_roi'] = active_roi

    def update_lth(self, i):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['long_targets_hit'][i] = True

    def update_sth(self, i):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index]['short_targets_hit'][i] = True
        
    def update_trading_volume(self, amount):
        CONFIGURATIONS["accounts"][self.acc_index]['running_configs_current_status'][self.status_index][ 'trading_volume'][i] = amount
        self.trading_volume = amount
        
        
accounts = CONFIGURATIONS["accounts"]
for i, account in enumerate(accounts):
    this_client = service.mexcClient(api_key=account['api_key'], secret_key=account['api_secret'], webToken=account['webToken'])
    CONFIGURATIONS["accounts"][i]['api_assembled'] = this_client


def live_hedge_loop():
    mmsg = f'Καλησπέρα μάγκες, μην δίνετε σημασία κάτι δικά μου εδώ, προσπαθώ να ξεκινήσω την διαδικασία, εεε Φρίμπες μόνο και ο Χρήστος δεν ξέρει να παίζει Παλέρμο (ούτε γενικά οτιδήποτε με λογική)!!!!'
    scudaria_wallbangers.logger(mmsg, color='blue')
    run = True
    time_allows=True
    duration_seconds = 1440 * n
    general_starter_time = time.time()
    while run:
        time.sleep(1)
        time_condition = (time.time() - general_starter_time < duration_seconds)
        if not time_condition and not any(x['status']=='opened' for x in y['running_configs'] for y in CONFIGURATIONS['accounts']):

            run = False
            mssg = f'Program Terminated\n\t{n} hours passed and last trade closed\n\tGoing to sleep, hope your trades were successful!<3'
            scudaria_wallbangers.logger(mssg, color='green')
            mssg = f'Bevor ich es vergesse:\nBye<3!'
            scudaria_wallbangers.logger(mssg, color='green')
            break


    # try:
        accounts = CONFIGURATIONS["accounts"]
        for account_index, account in enumerate(accounts):
            this_client = account["api_assembled"]
            run_configs = account["running_configs"]
            configs_statuses = account['running_configs_current_status']

            for run_config_index, x in enumerate(run_configs):
                status=None
                status_id=None
                id = x['id']
                for y in configs_statuses:
                    if id == y['id']:
                        status = y
                        status_id = configs_statuses.index(y)
                        break
                if status is None:
                    scudaria_wallbangers.custom_exit(f'Configuration for coin {x['coin']} not found in current statuses, exiting...')

                current_setup = current_set(acc_index=account_index, current_config_index=run_config_index,
                                            current_status_index=status_id, config=x, status=status)
                support = supportive_functions(current_setup)


                current_price = scudaria_wallbangers.get_live_price(this_client, current_setup.coin)
                if current_setup.mode=='LIVE':
                    trade_possible, amount_to_enter, corrected_takeouts = scudaria_wallbangers.calculate_open_volume(minimum_amount_of_coin_units=current_setup.minamreq, current_coin_price=current_price,wanted_amount_in_usdt=TRADING_VOLUME, desired_takeouts=current_setup.takeouts)
                    if not trade_possible:
                        support.switch_to_SIMULATION()
                        mode = "SIMULATION"
                        mssg = f'Trade isn\'t possible because desired trading amount in usdt is less than current coin price times minimum allowed order coin units. Gonna switch the mode to simulation.'
                        scudaria_wallbangers.logger(mssg, current_setup)
                        trading_volume = None
                    else:
                        trading_volume = amount_to_enter
                        support.update_trading_volume(trading_volume)
                        mssg = f'Trade is possible. Adjusted volume is {amount_to_enter} {current_setup.coin} units, which is about: {amount_to_enter*current_price} usdt.\nLet\'s hope there are sufficient funds for both short and long (in later versions this shal lbe updated to do the check automatically [mexc api see wallet error].\nThe takeouts were adjusted due to the rounding proccess, so now they will be like this: {corrected_takeouts}'
                        scudaria_wallbangers.logger(mssg, current_setup)

                condition_to_check_for_opening = (current_setup.status == 'not opened') and time_condition #and (not any(long_targets_hit)) and (not any(short_targets_hit)) and (any(long_targets) is None) and (any(short_targets) is None) and (active_roi is None) and (open_price is None and (volume_to_trade is None)

                if condition_to_check_for_opening:
                    # Calculate bounds from candles
                    candles = scudaria_wallbangers.client_caller(
                        this_client.get_last_prices(current_setup.coin, timeframe='1m', how_many=current_setup.look_back+50), this_client)
                    highs = candles["high"]
                    lows = candles['low']
                    highest = max(highs)
                    lowest = min(lows)
                    total_range = highest - lowest
                    lb = lowest + total_range * (1 - current_setup.central_area/100) / 2
                    ub = highest - total_range * (1 - current_setup.central_area/100) / 2

                    if lb <= current_price <= ub:
                        dist_to_high = (highest - current_price) / current_price * 100
                        dist_to_low = (current_price - lowest) / current_price * 100
                        step = max(dist_to_high, dist_to_low)

                        long_targets = [current_price + (step * i / 100 * current_price) for i in range(1, len(current_setup.takeouts)+1)]
                        short_targets = [current_price - (step * i / 100 * current_price) for i in range(1, len(current_setup.takeouts)+1)]

                        support.switch_to_open(long_targets=long_targets, short_targets=short_targets, open_price=current_price, trading_volume=current_setup.trading_volume if current_setup.mode=='LIVE' else None)


                        mssg = f'Opening position at price: {current_price}\n\tLong Targets: {long_targets}\n\tShort Targets: {short_targets}\n{f'in SIMULATION MODE' if current_setup.mode=='SIMULATION' else ''}'
                        scudaria_wallbangers.logger(mssg, current_setup, color='blue')

                        if current_setup.mode=='LIVE':
                            response, faulted = scudaria_wallbangers.OPEN_HEDGE_POSITION(current_setup, current_setup.open_price)
                            if response:
                                continue
                            else:
                                if faulted==1:
                                    mssg =f'Hedge Position failed to open, neither side made it, switching to SIMULATION'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                    support.switch_to_SIMULATION()
                                    continue
                                elif faulted==2:
                                    mssg=f'LONG opened successfully but SHORT failed, trying to close LONG and switch to SIMULATION, if this fails we exit'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                    response = scudaria_wallbangers.CLOSE_PARTIALLY(current_setup, current_side='SHORT', volume_to_close=current_setup.trading_volume)
                                    if response:
                                        mssg=f'Successfully closed the opened side, switching to SIMULATION'
                                        scudaria_wallbangers.logger(mssg, current_setup)
                                        support.switch_to_SIMULATION()
                                        continue
                                    else:
                                        mssg=f'Failed to fix the problem, exiting, PLEASE GO SEE WHAT\'S GOING ON'
                                        scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                        scudaria_wallbangers.custom_exit(f'CLOSING DUE TO UNEXPECTED BEHAVIOUR DURING OPENING HEDGE POSITION. POSITIONS ARE POSSIBLY LEFT OPEN', current_setup)


                    else:
                        continue

                else: #consider already opened

                    for i, target in enumerate(current_setup.lt):
                        if i == len(current_setup.lt):
                            profit = (current_price - current_setup.open_price) / current_setup.open_price * current_setup.takeouts[i] / 100 + (
                                current_setup.open_price - current_price) / current_setup.open_price
                            current_setup.active_roi += profit
                            support.update_roi(current_setup.active_roi)



                            mssg = f'Extreme case leider. go cry closing everything. total RoI: {current_setup.active_roi}%'
                            scudaria_wallbangers.logger(mssg, current_setup)
                            if current_setup.mode=='LIVE':
                                response = scudaria_wallbangers.TERMINATE_HEDGE_POSITION(current_setup, case='EXTREME')
                                if not response:
                                    mssg=f'Error in closing both Positions in Extreme Case. TAKE A LOOK'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                            else:
                                scudaria_wallbangers.log_action(current_setup, side='LONG', order='CLOSE', price_of_order=current_price, amount=current_setup.takeouts[-1], time=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"))
                                scudaria_wallbangers.log_action(current_setup, side='SHORT', order='CLOSE', price_of_order=current_price, amount=current_setup.takeouts[-1], time=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"))
                                scudaria_wallbangers.log_position(current_setup, case='EXTREME', net=CONFIGURATIONS["accounts"][account_index]['running_configs_current_status'][run_config_index]['active_roi'])

                            support.reset_status_on_config()
                            continue

                        if current_price >= target and not current_setup.lth[i]:
                            current_setup.lth[i] = True
                            support.update_lth(i)

                            #update CONFIGURATIONS
                            volume_to_close = current_setup.trading_volume * current_setup.takeouts[i] / 100
                            profit = (current_price - current_setup.open_price) / current_setup.open_price * current_setup.takeouts[i]
                            mssg = f"Hit LONG target {i + 1}, +{profit:.4f}"
                            scudaria_wallbangers.logger(mssg, current_setup, color='blue')
                            if current_setup.mode=='LIVE':
                                response = scudaria_wallbangers.CLOSE_PARTIALLY(current_setup, current_side='LONG', volume_to_close=volume_to_close)
                                if not response:
                                    mssg=f'Error in partially closing after hitting target: {i+1}. Please take a look!'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')

                            current_setup.active_roi += profit
                            support.update_roi(current_setup.active_roi)
                            continue

                        if i != len(current_setup.lt)-1 :
                            if current_price < target and current_setup.lth[i+1]:
                                #we close
                                remaining_amount = sum([current_setup.takeouts[i] for i in range(len(current_setup.takeouts)) if current_setup.lth[i]==False])
                                profit = remaining_amount*(current_price-current_setup.open_price)/current_setup.open_price*100 + (current_setup.open_price-current_price)/current_setup.open_price
                                mssg = f"Reverted after hitting LONG target {i + 1}. profit: {profit}"
                                scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                current_setup.active_roi+=profit
                                support.update_roi(current_setup.active_roi)

                                response = scudaria_wallbangers.TERMINATE_HEDGE_POSITION(current_setup)
                                if not response:
                                    mssg=f'Failed to close upon reverting to previous. Pls take a look'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                    scudaria_wallbangers.custom_exit(mssg, current_setup)
                                support.reset_status_on_config()
                                continue
                            continue




                    for i, target in enumerate(current_setup.st):
                        if i == len(current_setup.st):
                            profit = (current_setup.open_price - current_price) / current_setup.open_price * current_setup.takeouts[i] / 100 + (
                                        current_price - current_setup.open_price) / current_setup.open_price
                            current_setup.active_roi += profit
                            support.update_roi(current_setup.active_roi)


                            mssg = f'Extreme case leider. go cry closing everything. total RoI: {current_setup.active_roi}%'
                            scudaria_wallbangers.logger(mssg, current_setup)
                            if current_setup.mode=='LIVE':
                                response = scudaria_wallbangers.TERMINATE_HEDGE_POSITION(current_setup)
                                if not response:
                                    mssg=f'Error in closing both Positions in Extreme Case. TAKE A LOOK'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                            continue

                        if current_price <= target and not current_setup.sth[i]:
                            current_setup.sth[i] = True
                            support.update_sth(i)
                            #update CONFIGURATIONS
                            volume_to_close = current_setup.trading_volume * current_setup.takeouts[i] / 100
                            profit = (current_setup.open_price - current_price) / current_setup.open_price * current_setup.takeouts[i]
                            mssg = f"Hit SHORT target {i + 1}, +{profit:.4f}"
                            scudaria_wallbangers.logger(mssg, current_setup, color='blue')
                            if current_setup.mode=='LIVE':
                                response = scudaria_wallbangers.CLOSE_PARTIALLY(current_setup, current_side='SHORT', volume_to_close=volume_to_close)
                                if not response:
                                    mssg=f'Error in partially closing after hitting target: {i+1}. Please take a look!'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')

                            current_setup.active_roi += profit
                            support.update_roi(current_setup.active_roi)
                            continue

                        if i != len(current_setup.st)-1:
                            if current_price > target and current_setup.sth[i+1]:
                                #we close
                                remaining_amount = sum([current_setup.takeouts[i] for i in range(len(current_setup.takeouts)) if current_setup.sth[i]==False])
                                profit = remaining_amount*(current_setup.open_price - current_price)/current_setup.open_price*100 + (current_price - current_setup.open_price)/current_setup.open_price
                                mssg = f"Reverted after hitting SHORT target {i + 1}. profit: {profit}"
                                current_setup.active_roi+=profit
                                support.update_roi(current_setup.active_roi)
                                scudaria_wallbangers.logger(mssg, current_setup, color='red')
                                response = scudaria_wallbangers.TERMINATE_HEDGE_POSITION(current_setup)
                                if not response:
                                    mssg=f'Failed to close upon reverting to previous. Pls take a look'
                                    scudaria_wallbangers.logger(mssg, current_setup, 'red')
                                support.reset_status_on_config()
                                continue
                            continue

                    # If reversal to entry without full custom_exit — close
                    if (any(current_setup.lth) and current_price <=current_setup.open_price) or (any(current_setup.sth) and current_price >= current_setup.open_price):
                        mssg = f"Returned to open, danke dem Allmächtigen."
                        scudaria_wallbangers.logger(mssg, current_setup, color='red')
                        response = scudaria_wallbangers.TERMINATE_HEDGE_POSITION(current_setup)
                        if not response:
                            mssg = f'Failed to close upon returning to open. Pls take a look'
                            scudaria_wallbangers.logger(mssg, current_setup, 'red')
                        support.reset_status_on_config()

        # except Exception as e:
        #     mssg = f'ACHTUNG: Error in main loop!\nReason : {e}'
        #     logger(mssg, color='red')
        #     warnings.warn(mssg)
        #     custom_exit(mssg)

live_hedge_loop()