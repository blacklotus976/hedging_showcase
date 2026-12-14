from Futures_Statistics.secrets_config import SECRETS
import time
from datetime import datetime

import pandas as pd
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MXC_Client as service
from Futures_Statistics.liveRunningImplementations import ferrari_supportive_functions as scudaria_wallbangers
from Futures_Statistics.Wrappers import printc
from Futures_Statistics.Services import MeiMeiLiveReport as meimei

logger_discord = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_5"])
error_logger = meimei.MeiMei_Informs(SECRETS["DISCORD_WEBHOOK_2"])

coins_to_use = [
    "SOL/USDT",
    "ADA/USDT",
    "LTC/USDT",
    "DOGE/USDT",
    "XRP/USDT",
    "YFI/USDT",
    "PENGU/USDT",
    "MEME/USDT",
    "CHILLGUY/USDT",
    "WIF/USDT",
    "DOGS/USDT",
    "MUBARAK/USDT",
    "NOT/USDT",
    "POPCAT/USDT",
    "MELANIA/USDT",
    "BRETT/USDT",
    "AI16Z/USDT",
    # "FLOKI/USDT",
    # "MOODENG/USDT",
    # "GOAT/USDT",
    # "SONIC/USDT",
    # "VIRTUAL/USDT",
    # "TURBO/USDT",
    # "USUAL/USDT",
    # "BEAMX/USDT",
    "PEPE/USDT",
    # "PONKE/USDT",
    # "ZK/USDT",
    # "KAIA/USDT",
    # "VINE/USDT",
    # "TST/USDT",
    # "TOKEN/USDT",
    # "CKB/USDT",
    # "AIXBT/USDT",
    # "POL/USDT",
    # "EIGEN/USDT",
    # "FLOKI/USDT",
    # "CHZ/USDT",
    # "LINK/USDT"
]
n=2
CONFIGURATIONS = {
    "accounts":
        [
#             {
#                 'account_id': 0,
#                 'api_key': SECRETS["MEXC_HGV1_API_KEY"],
#                 'api_secret': SECRETS["MEXC_HGV1_SECRET_KEY"],
#                 'webToken': None,
#                 'stoploss_adjustment': 3,
#                 'target_multiplier': 3,
#                 'active_coins':
#                 [
#                 ]
#             },
# {
#                 'account_id': 1,
#                 'api_key': SECRETS["MEXC_HGV1_API_KEY"],
#                 'api_secret': SECRETS["MEXC_HGV1_SECRET_KEY"],
#                 'webToken': None,
#                 'stoploss_adjustment': 2.5,
#                 'target_multiplier': 2.5,
#                 'active_coins':
#                 [
#                 ]
#             },
{
                'account_id': 2,
                'api_key': SECRETS["MEXC_HGV1_API_KEY"],
                'api_secret': SECRETS["MEXC_HGV1_SECRET_KEY"],
                'webToken': None,
                'stoploss_adjustment': 2,
                'target_multiplier': 2,
                'active_coins':
                [
                ]
            },
{
                'account_id': 3,
                'api_key': SECRETS["MEXC_HGV1_API_KEY"],
                'api_secret': SECRETS["MEXC_HGV1_SECRET_KEY"],
                'webToken': None,
                'stoploss_adjustment': 1.5,
                'target_multiplier': 1.5,
                'active_coins':
                [
                ]
            },


        ]
}

def get_current_vol(current_setup):
    time.sleep(1)
    return 'fill later'
    # return current_setup.this_client.get_last_prices(current_setup.coin, how_many=5, timeframe='1m')['volume'].iloc[-1]

actions_df = pd.DataFrame(columns=['coin', 'mode', 'side', 'order', 'price_of_order', 'amount', 'timestamp', 'on_account', 'volume_at_moment'])
positions_df = pd.DataFrame(columns=['coin', 'mode', 'case', 'net', 'on_account'])

console_logs = True
discord_logs = False
def logger(mssg, current_setup=None, color='green'):
    if current_setup is not None: mssg = f'Logs for: {current_setup.coin}\nOn Account: {current_setup.acc_index}\n' + mssg
    if console_logs:
        printc('\n ' +mssg, color=color)
    if discord_logs:
        if color == 'red':
            error_logger.send_message(f'At: [{datetime.now().strftime("%d/%m/%Y, %H:%M:%S")}]:\nFrom nooh_central_v1\n```{mssg}```')
            logger_discord.send_message(f'```{mssg}```')
        else:
            logger_discord.send_message(f'At: [{datetime.now().strftime("%d/%m/%Y, %H:%M:%S")}]:\n```{mssg}```')

def log_action(current_setup, side, order, price_of_order, amount, time=None, actions_df=actions_df, vol=None):
    obj = {
        'coin' :current_setup.coin,
        'mode' :current_setup.mode,
        'side' :side,
        'order' :order,
        'price_of_order' :price_of_order,
        'amount' :amount,
        'timestamp' :datetime.now().strftime("%d/%m/%Y, %H:%M:%S") if time is None else None,
        'on_account': current_setup.acc_index,
        'volume_at_moment': vol
    }
    actions_df = uiui.append(actions_df, obj)
    actions_df.to_csv('actions_df.csv', mode='a')

def log_position(current_setup, case, net, positions_df=positions_df):
    obj = {
        'coin': current_setup.coin,
        'mode': current_setup.mode,
        'case': case,
        'net' :net,
        'on_account': current_setup.acc_index
    }
    positions_df = uiui.append(positions_df, obj)
    positions_df.to_csv('positions_df.csv', mode='a')


class current_set():
    def __init__(self, account_id, coin_set_index, coin_obj):
        self.coin_index = coin_set_index
        self.acc_index = account_id
        self.takeouts = coin_obj['takeouts']
        self.coin=coin_obj['coin']
        self.status=coin_obj['status']
        self.open_price=coin_obj['open_price']
        self.long_targets=coin_obj['lt']
        self.short_targets=coin_obj['st']
        self.targets_hit = coin_obj['targets_hit']
        self.long_breakout=coin_obj['l_breakout']
        self.short_breakout=coin_obj['s_breakout']
        self.side=coin_obj['side']
        self.mode=coin_obj['mode']
        self.active_roi = coin_obj['active_roi']
        self.this_client = CONFIGURATIONS["accounts"][self.acc_index]['api_assembled']
        self.brokeout = coin_obj['brokeout']
        self.trading_amount = coin_obj['trading_vol']
        self.stop = coin_obj['stop']

class supportive_functions(current_set):

    def reset_status_on_config(self):
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['status'] = 'waiting'
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['open_price'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['lt'] = [None]*len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['targets_hit'] = [False]*len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['st'] = [None]*len(self.takeouts)
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['active_roi'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['side'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['trading_vol'] = 100
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['brokeout'] = False
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['s_breakout'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['l_breakout'] = None
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['stop'] = 0



    def reset_statuses_on_coin(self, this_coin)->bool:
        ok_to_reopen=True
        for account_index, account in enumerate(CONFIGURATIONS['accounts']):
            for coin_index, coin in enumerate(CONFIGURATIONS['accounts'][account_index]['active_coins']):
                if coin['coin'] == this_coin:
                    if CONFIGURATIONS['accounts'][account_index]['active_coins'][coin_index]['status'] !='waiting':
                        ok_to_reopen=False

        if ok_to_reopen:
            for account_index, account in enumerate(CONFIGURATIONS['accounts']):
                for coin_index, coin in enumerate(CONFIGURATIONS['accounts'][account_index]['active_coins']):
                    if coin['coin'] == this_coin:
                        CONFIGURATIONS['accounts'][account_index]['active_coins'][coin_index]['status'] = 'ok to open'
            mssg = f'Coin: {this_coin} is ready to restart all positions'
            logger(mssg, self, 'blue')
            return True
        else:
            mssg = f'Coin: {this_coin} must wait other positions to end'
            logger(mssg, self, 'blue')
            return False

    def check_to_open(self)->bool:
        if self.status == 'ok to open': return True
        return False



    def switch_to_SIMULATION(self):
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['mode'] = 'SIMULATION'
        self.mode = 'SIMULATION'
        self.update_trading_volume(100)

    def switch_to_open(self, long_targets, short_targets, long_breakout, short_breakout, open_price, trading_volume=100):
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['status'] = 'open'
        self.status='open'
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['lt'] = long_targets
        self.lt = long_targets
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['st'] = short_targets
        self.st = short_targets
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['open_price'] = open_price
        self.open_price = open_price
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['trading_vol'] = trading_volume
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['brokeout'] = False
        self.brokeout = False
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['l_breakout'] = long_breakout
        self.long_breakout=long_breakout
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['s_breakout'] = short_breakout
        self.short_breakout = short_breakout
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['side'] = 'undefined'
        self.side='undefined'
        self.short_targets_hit = [False]*len(self.takeouts)
        self.active_roi = 0
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['active_roi'] = self.active_roi


    def get_config(self):
        print(CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index])

    def switch_to_side(self,side):
        self.side = side
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['side'] = side
    def close(self, final_roi,case, ):
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['status'] = 'waiting'
        self.status = 'waiting'
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['active_roi'] = final_roi
        self.active_roi=final_roi
        log_position(self, case=case, net=self.active_roi, positions_df=positions_df)
        self.reset_status_on_config()

    def update_roi(self, active_roi):
        self.active_roi = active_roi
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['active_roi'] = active_roi


    def update_targets_hit(self, i):
        self.targets_hit[i] = True
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['targets_hit'][i] = True


    def update_trading_volume(self, amount):
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index][ 'trading_volume'] = amount
        self.trading_volume = amount

    def update_brokeout_and_side(self, side):
        self.brokeout = True
        self.side=side
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['brokeout'] = self.brokeout
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['side'] = self.side

    def update_stop(self, stop):
        self.stop = stop
        CONFIGURATIONS["accounts"][self.acc_index]['active_coins'][self.coin_index]['stop'] = self.stop

accounts = CONFIGURATIONS["accounts"]
for i, account in enumerate(accounts):
    this_client = service.mexcClient(api_key=account['api_key'], secret_key=account['api_secret'], webToken=account['webToken'])
    CONFIGURATIONS["accounts"][i]['api_assembled'] = this_client
    for coin in coins_to_use:
        CONFIGURATIONS["accounts"][i]['active_coins'].append(
            {
                'coin': f'{coin.replace('/','_')}',
                'status': 'ok to open',
                'open_price': None,
                'takeouts':[0,50,30,20],
                'lt': [None]*4,
                'st': [None]*4,
                'targets_hit': [False]*4,
                's_breakout': None,
                'l_breakout': None,
                'side': None,
                'mode': 'SIMULATION',
                'active_roi': 0,
                'trading_vol': 100,
                'brokeout': False,
                'stop': 0
            },
        )


def live_obh_loop():
    mmsg = f'Eddie Dark: Μην μπερδεύεστε,  μην ελπίζετε και μην απελπίζεστε, το παρακάτω αποτελεί προσομοίωση!!!'
    logger(mmsg, color='blue')
    run = True
    time_allows = True
    duration_seconds = 1440 * n * 60
    general_starter_time = time.time()
    while run:

        time_condition = (time.time() - general_starter_time < duration_seconds)
        if not time_condition and not any(
                x['status'] == 'open' for x in y['active_coins'] for y in CONFIGURATIONS['accounts']):
            run = False
            mssg = f'Program Terminated\n\t{n} hours passed and last trade closed\n\tGoing to sleep, hope your trades were successful!<3'
            logger(mssg, color='green')
            mssg = f'Bevor ich es vergesse:\nBye<3!'
            logger(mssg, color='green')
            break

        if not time_condition:
            time_allows=False
        # try:
        accounts = CONFIGURATIONS["accounts"]
        for account_index, account in enumerate(accounts):
            # this_client = account["api_assembled"]
            using_coins = account['active_coins']
            target_multiplier = account['target_multiplier']
            stoploss_adjustment = account['stoploss_adjustment']


            for coin_index, coin_obj in enumerate(using_coins):
                time.sleep(1)

                current_setup = current_set(account_id=account_index, coin_set_index=coin_index, coin_obj=coin_obj)
                support = supportive_functions(account_id=account_index, coin_set_index=coin_index, coin_obj=coin_obj)
                current_price = scudaria_wallbangers.get_live_price(current_setup.this_client, current_setup.coin)
                # support.get_config()

                #each status circles through 'ok to open'->'open'->'waiting'->'ok to open'
                #'ok to open' only if all have closed, 'waiting' if closed and waiting others, 'open' if open, and 'waiting' if waiting fo others to finish
                condition_to_open = support.check_to_open() and time_allows
                if condition_to_open:
                    open_price=current_price
                    try:
                        last_day_data_df = current_setup.this_client.get_last_prices(current_setup.coin, how_many=60*24+1, timeframe='1m')
                    except  Exception as e:
                        print(e)
                        continue
                    last_day_data_df['close'].apply(lambda x: float(x))
                    last_day_data_df['pnl_change'] = (last_day_data_df['close'] - open_price) / open_price * 100
                    highest_pnl = min(last_day_data_df['pnl_change'].max(), 5) if last_day_data_df['pnl_change'].max() > 0 else 5
                    lowest_pnl = max(last_day_data_df['pnl_change'].min(), -5) if last_day_data_df['pnl_change'].min() < 0 else -5
                    long_targets = [highest_pnl * i * target_multiplier for i in range(1, 5)]
                    short_targets = [abs(lowest_pnl * i * target_multiplier) for i in range(1, 5)]
                    long_breakout = long_targets[0]
                    short_breakout = short_targets[0]
                    support.switch_to_open(long_targets=long_targets, short_targets=short_targets, long_breakout=long_breakout, short_breakout=short_breakout, open_price=open_price)
                    log_action(current_setup=current_setup, side='LONG', order='OPEN', price_of_order=open_price, amount=current_setup.trading_amount, vol='not logged yet')
                    log_action(current_setup=current_setup, side='SHORT', order='OPEN', price_of_order=open_price, amount=current_setup.trading_amount, vol='not logged yet')
                    mssg = f'Position opened at price: {open_price}, with long targets :{long_targets}, short targets: {short_targets}, long_breakout at :{long_breakout} and short breakout at: {short_breakout}, at volume: {'not logged yet'}' #last_day_data_df['volume'].iloc[-1]
                    logger(mssg, current_setup, 'blue')
                    continue

                else:
                    if current_setup.status == 'open': #handle open position logic
                        long_current_pnl = (current_price - current_setup.open_price) / current_setup.open_price * 100
                        short_current_pnl = (current_setup.open_price - current_price) / current_setup.open_price * 100
                        if not current_setup.brokeout:
                            if long_current_pnl > current_setup.long_breakout:
                                side = 'LONG'
                                support.update_brokeout_and_side(side)
                                current_pnl = current_setup.active_roi
                                current_pnl += short_current_pnl
                                support.update_roi(current_pnl)
                                if stoploss_adjustment is not None:
                                    stop = current_setup.long_breakout / stoploss_adjustment
                                else:
                                    stop = 0
                                support.update_stop(stop)
                                mssg = f'Hedge broke out, side: {side}, with stop at pnl: {stop}. Realized opposite: {current_pnl}%'
                                logger(mssg, current_setup, 'blue')
                                log_action(current_setup, side='SHORT', order='CLOSE', price_of_order=current_price, amount=100, vol=get_current_vol(current_setup))

                                continue

                            if short_current_pnl > current_setup.short_breakout:
                                side = 'SHORT'
                                current_pnl = current_setup.active_roi
                                current_pnl += long_current_pnl
                                support.update_roi(current_pnl)
                                if stoploss_adjustment is not None:
                                    stop = current_setup.short_breakout / stoploss_adjustment
                                else:
                                    stop = 0
                                support.update_stop(stop)
                                mssg = f'Hedge broke out, side: {side}, with stop at pnl: {stop}. Realized opposite: {current_pnl}%'
                                logger(mssg, current_setup, 'blue')
                                log_action(current_setup, side='LONG', order='CLOSE', price_of_order=current_price, amount=100, vol=get_current_vol(current_setup))

                                continue
                            continue
                        else:
                            if current_setup.side == 'LONG':
                                if long_current_pnl <= current_setup.stop:
                                    remaining_amount = sum(
                                        [current_setup.takeouts[i] for i in range(len(current_setup.long_targets)) if current_setup.targets_hit[i] is False])
                                    total_pnl = current_setup.active_roi
                                    total_pnl += long_current_pnl * remaining_amount / 100
                                    support.update_roi(total_pnl)
                                    mssg = f'STOP HIT, currently realising: {long_current_pnl * remaining_amount / 100} that was remaining active'
                                    logger(mssg, current_setup, 'blue')
                                    mssg = f'Position closing with total profit: {current_setup.active_roi} or  ({total_pnl})%.'
                                    logger(mssg, current_setup, 'blue')
                                    log_action(current_setup, side='LONG', order='CLOSE', price_of_order=current_price,amount=remaining_amount, vol=get_current_vol(current_setup))

                                    support.close(final_roi=total_pnl, case='LONG STOP')
                                    support.reset_statuses_on_coin(current_setup.coin)
                                    continue


                                for tarindex in range(1, len(current_setup.long_targets)):
                                    if long_current_pnl >= current_setup.long_targets[tarindex] and current_setup.targets_hit[tarindex] == False:
                                        support.update_targets_hit(tarindex)
                                        total_pnl = current_setup.active_roi
                                        total_pnl += long_current_pnl * current_setup.takeouts[tarindex] / 100
                                        support.update_roi(total_pnl)
                                        mssg = f'LONG hit target: {tarindex}, secured: {long_current_pnl * current_setup.takeouts[tarindex] / 100}%'
                                        logger(mssg, current_setup, 'blue')
                                        log_action(current_setup, side='LONG', order='CLOSE', price_of_order=current_price, amount=current_setup.takeouts[tarindex], vol=get_current_vol(current_setup))
                                        if tarindex == len(current_setup.long_targets) - 1:
                                            mssg = f'LONG ACED. Total profit = {current_setup.active_roi}'
                                            logger(mssg, current_setup, 'blue')
                                            support.close(final_roi=total_pnl, case='LONG ACE')
                                            support.reset_statuses_on_coin(current_setup.coin)
                                        continue


                                for tarindex in range(1, len(current_setup.long_targets) - 1):
                                    if long_current_pnl <= current_setup.long_targets[tarindex] and current_setup.targets_hit[tarindex + 1] == True:
                                        remaining_long_takeouts = sum(
                                            [current_setup.takeouts[i] for i in range(len(current_setup.long_targets)) if current_setup.targets_hit[i] == False])
                                        total_pnl = current_setup.active_roi
                                        total_pnl += long_current_pnl * remaining_long_takeouts / 100
                                        support.update_roi(total_pnl)
                                        mssg = f'LONG returns to previous target : {tarindex}. Closed with total pnl of {current_setup.active_roi}'
                                        logger(mssg, current_setup, 'blue')
                                        log_action(current_setup, side='LONG', order='CLOSE', price_of_order=current_price, amount=remaining_long_takeouts, vol=get_current_vol(current_setup))
                                        support.close(final_roi=total_pnl, case=f'LONG Reverts to previous [{tarindex}]')
                                        support.reset_statuses_on_coin(current_setup.coin)
                                        continue

                            elif current_setup.side == 'SHORT':
                                if short_current_pnl <= current_setup.stop:
                                    remaining_amount = sum(
                                        [current_setup.takeouts[i] for i in range(len(current_setup.short_targets)) if current_setup.targets_hit[i] is False])
                                    total_pnl = current_setup.active_roi
                                    total_pnl += short_current_pnl * remaining_amount / 100
                                    support.update_roi(total_pnl)
                                    mssg = f'STOP HIT, currently realising: {short_current_pnl * remaining_amount / 100} that was remaining active'
                                    logger(mssg, current_setup, 'blue')
                                    mssg = f'Position closing with total profit: {current_setup.active_roi}%.'
                                    logger(mssg, current_setup, 'blue')
                                    log_action(current_setup, side='SHORT', order='CLOSE', price_of_order=current_price,amount=remaining_amount, vol=get_current_vol(current_setup))

                                    support.close(final_roi=total_pnl, case='SHORT STOP')
                                    support.reset_statuses_on_coin(current_setup.coin)
                                    continue


                                for tarindex in range(1, len(current_setup.short_targets)):
                                    if short_current_pnl >= current_setup.short_targets[tarindex] and current_setup.targets_hit[tarindex] == False:
                                        support.update_targets_hit(tarindex)
                                        total_pnl = current_setup.active_roi
                                        total_pnl += short_current_pnl * current_setup.takeouts[tarindex] / 100
                                        support.update_roi(total_pnl)
                                        mssg = f'SHORT hit target: {tarindex}, secured: {short_current_pnl * current_setup.takeouts[tarindex] / 100}%'
                                        logger(mssg, current_setup, 'blue')
                                        log_action(current_setup, side='SHORT', order='CLOSE', price_of_order=current_price, amount=current_setup.takeouts[tarindex], vol=get_current_vol(current_setup))
                                        if tarindex == len(current_setup.short_targets) - 1:
                                            mssg = f'SHORT ACED. Total profit = {current_setup.active_roi}'
                                            logger(mssg, current_setup, 'blue')
                                            support.close(final_roi=total_pnl, case='SHORT ACE')
                                            support.reset_statuses_on_coin(current_setup.coin)
                                        continue


                                for tarindex in range(1, len(current_setup.short_targets) - 1):
                                    if short_current_pnl <= current_setup.short_targets[tarindex] and current_setup.targets_hit[tarindex + 1] == True:
                                        remaining_long_takeouts = sum(
                                            [current_setup.takeouts[i] for i in range(len(current_setup.short_targets)) if current_setup.targets_hit[i] == False])
                                        total_pnl = current_setup.active_roi
                                        total_pnl += short_current_pnl * remaining_long_takeouts / 100
                                        support.update_roi(total_pnl)
                                        mssg = f'SHORT returns to previous target : {tarindex}. Closed with total pnl of {current_setup.active_roi}'
                                        logger(mssg, current_setup, 'blue')
                                        log_action(current_setup, side='SHORT', order='CLOSE', price_of_order=current_price, amount=remaining_long_takeouts, vol=get_current_vol(current_setup))
                                        support.close(final_roi=total_pnl, case=f'SHORT Reverts to previous [{tarindex}]')
                                        support.reset_statuses_on_coin(current_setup.coin)
                                        continue
                        continue
                    else: #we wait for its cousins
                        continue
        # except Exception as e:
        #     print(e)
        #     actions_df.to_csv('actions_df.csv')
        #     positions_df.to_csv('positions_df.csv')



live_obh_loop()