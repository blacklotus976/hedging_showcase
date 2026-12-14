import itertools
import math
from datetime import datetime
import random
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt
import ccxt
import seaborn as sns
import time
import pandas as pd
from itertools import combinations
from tqdm import tqdm

'''PANDAS CONFIGURATION FOR SHOWING DATA'''
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.colheader_justify', 'left')
pd.set_option('display.precision', 7)
pd.set_option('display.max_colwidth', None)

from Futures_Statistics.Services import itachiTheCombsCalculator
from Futures_Statistics.Wrappers import printf
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
ANH_normal_service = ANH_backTest(fees=0)
# GENERAL DECLARATIONS
COIN = 'APT/USDT'
start_date = '2024-06-01 00:00:00'
start_date_ccxt = '2025-01-01T04:31:00Z'
end_date = '2024-12-31 00:00:00'
end_date_ccxt = '2025-01-01T20:00:00Z'
timeframe = '1m'
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(1)
class ZRA_IMPLEMENTATIONS:


    def LONG_ONLY(self, df, targets, takeouts, opposite_activation_points, short_stoploss, print_statements=False):
        def printg(string):
            if print_statements: printg(string)
        """GENERAL DECLARATIONS"""
        profits_from_clear_targets = 0 #clear direction win
        losses_from_reinitializng_shorts = 0 #losses from opposite (short) re-initializations
        losses_from_acceptance = 0 #losses from accepting the loss (stop-loss)
        profits_from_magic = 0 #scenarios where opposite shorts outweigh longs and profit exceeds targets[0]
        total_trades = 0
        one_side_open = False
        hedge_open = False
        shorts = []  # Track all open short positions
        pnl = 0  # Running profit and loss tracker
        open_price = None  # To track the price where the initial position was opened
        targets_achieved = []  # To track achieved targets
    
        for i in range(len(df)):
            current_price = df['close'].iloc[i]
            # If we run out of prices, stop the last trade
            if i == len(df) - 1:
                printg("Reached the end of price data. Stopping last trade.")
                break
    
            # 1. Open the initial long position
            if not one_side_open:
                open_price = current_price
                # Calculate long and opposite targets
                long_price_targets = [target / 100 * open_price + open_price for target in targets]
                opposite_price_targets = [open_price - target / 100 * open_price for target in opposite_activation_points]
                targets_achieved = [False] * len(targets)
                # Open the long position
                printg(f"\n\nOpened LONG at {open_price}")
                printg(f"total till now : {pnl}")
                one_side_open = True
                total_trades += 1
                continue
    
            # 2. Check if a long target is achieved
            if one_side_open and not hedge_open:  # good svenario
                if current_price < open_price:
                    if targets_achieved[0]:  # Close long if the first target was achieved but price dropped
                        printg("Closing LONG after hitting target and returning to open state")
                        one_side_open = False
                        continue
    
                else:
                    for j, target in enumerate(long_price_targets):
                        if not targets_achieved[j] and current_price >= target:
                            printg(f"Target {target} achieved.")
                            printg(
                                f"Realizing : {(target - open_price) / open_price * 100 * takeouts[j] / 100}")
                            pnl += (target - open_price) / open_price * 100 * takeouts[j] / 100
                            profits_from_clear_targets += (target - open_price) / open_price * 100 * takeouts[j] / 100
                            targets_achieved[j] = True
                            if j == len(targets) - 1:  # If all targets are achieved, close long
                                printg("Achieved all targets, closing LONG")
                                one_side_open = False
                                continue
    
            # 3. Handle the price dropping below the first opposite activation point
            if one_side_open and not hedge_open and current_price < opposite_price_targets[0]:
                hedge_open = True
                short_entry_price = current_price
                shorts.append({"size": 1, "entry_price": short_entry_price})
                printg(f"Opened SHORT at {short_entry_price}.")
    
            # 4. Handle additional short positions as price keeps dropping
            if hedge_open and shorts:
                for k, activation_point in enumerate(opposite_price_targets[1:], start=1):
                    if current_price < activation_point:
                        printg(f"Opened additional {k} SHORT at {current_price} with weight {k + 2}.")
                        shorts.append(
                            {"size": k + 2, "entry_price": current_price})  # Scale the size geometrically
                        break
    
            # 5. Manage rebounds - closing shorts
            if hedge_open and shorts:
                for short in shorts[:]:  # Iterate over a copy of the list to safely modify it
                    if (short["entry_price"] - current_price) / short["entry_price"] * 100 * short[
                        "size"] < -short_stoploss:  # if current_price >= short["entry_price"]:
                        printg(
                            f"Closing SHORT at {current_price} with loss : {(short["entry_price"] - current_price) / short["entry_price"] * 100 * short["size"]}.")
                        pnl += (short["entry_price"] - current_price) / short["entry_price"] * 100 * short["size"]
                        losses_from_reinitializng_shorts += (short["entry_price"] - current_price) / short[
                            "entry_price"] * 100 * short["size"]
                        shorts.remove(short)
    
                # If no shorts are left, reset hedge
                if not shorts:
                    hedge_open = False
    
            # 6. Check if shorts outweigh the long and profit exceeds targets[0]
            if hedge_open and shorts:
                short_profit = sum(
                    (short["entry_price"] - current_price) / short["entry_price"] * 100 * short["size"] for short in shorts)
                long_loss = (current_price - open_price) / open_price * 100
                if short_profit + long_loss > targets[0]:
                    printg(
                        f"Shorts {short_profit} outweigh long {long_loss} with profit > {short_profit + long_loss} target[0]. Closing all positions.")
                    pnl += short_profit + long_loss
                    profits_from_magic += short_profit + long_loss
                    shorts.clear()
                    hedge_open = False
                    one_side_open = False
                    continue
    
            # 7. Check if cumulative loss exceeds 10% and close everything
            if hedge_open and shorts:
                cumulative_loss = sum(
                    (short["entry_price"] - current_price) / short["entry_price"] * 100 * short["size"] for short in
                    shorts) + (current_price - open_price) / open_price * 100
                if cumulative_loss < -targets[len(targets) - 1]:
                    printg(
                        f"Cumulative loss {cumulative_loss} exceeds {-targets[len(targets) - 1]}%. Closing all positions and realizing loss.")
                    pnl += cumulative_loss
                    losses_from_acceptance += cumulative_loss
                    shorts.clear()
                    hedge_open = False
                    one_side_open = False
                    continue
    
            # 8. Restart the system after closing all positions
            if not one_side_open and i < len(df) - 1:
                printg("Restarting system after closing all positions.")
                printg(f"total pnl till now :{pnl}")
                open_price = current_price
                long_price_targets = [target / 100 * open_price + open_price for target in targets]
                opposite_price_targets = [open_price - target / 100 * open_price for target in opposite_activation_points]
                targets_achieved = [False] * len(targets)
                printg(f"\n\nOpened LONG at {open_price}")
                one_side_open = True
                total_trades += 1
    
        # printg final PnL
        printg(f"Final PnL: {pnl}")
        printg(f"Total trades : {total_trades}")
        printg(f"Profits from clear targets : {profits_from_clear_targets}")
        printg(f"Losses from reinitializing shorts : {losses_from_reinitializng_shorts}")
        printg(f"Losses from acceptance : {losses_from_acceptance}")
        printg(f"Profits from magic : {profits_from_magic}")
        printg(
            f"Extra check : {profits_from_clear_targets + losses_from_reinitializng_shorts + losses_from_acceptance + profits_from_magic} should be equal to {pnl}")
        statistics= {
            'clear direction win': profits_from_clear_targets,
            'losses from opposite (short) re-initializations': losses_from_reinitializng_shorts,
            'losses from accepting the loss (stop-loss)': losses_from_acceptance,
            'scenarios where opposite shorts outweigh longs and profit exceeds targets[0]': profits_from_magic
        }
        return pnl, total_trades, statistics

    def SHORT_ONLY(self, df, targets, takeouts, opposite_activation_points, long_stoploss, print_statements=False):
        def printg(string):
            if print_statements: printg(string)

        """GENERAL DECLARATIONS"""
        profits_from_clear_targets = 0  # clear direction win
        losses_from_reinitializng_longs = 0  # losses from opposite (short) re-initializations
        losses_from_acceptance = 0  # losses from accepting the loss (stop-loss)
        profits_from_magic = 0  # scenarios where opposite shorts outweigh longs and profit exceeds targets[0]
        total_trades = 0
        one_side_open = False
        hedge_open = False
        longs = []  # Track all open short positions
        pnl = 0  # Running profit and loss tracker
        open_price = None  # To track the price where the initial position was opened
        targets_achieved = []  # To track achieved targets

        for i in range(len(df)):
            current_price = df['close'].iloc[i]
            # If we run out of prices, stop the last trade
            if i == len(df) - 1:
                printg("Reached the end of price data. Stopping last trade.")
                break

            # 1. Open the initial long position
            if not one_side_open:
                open_price = current_price
                # Calculate long and opposite targets
                short_price_targets = [open_price - target / 100 * open_price for target in targets]
                opposite_price_targets = [target / 100 * open_price + open_price for target in opposite_activation_points]
                targets_achieved = [False] * len(targets)
                # Open the short position
                printg(f"\n\nOpened Short at {open_price}")
                printg(f"total till now : {pnl}")
                one_side_open = True
                total_trades += 1
                continue

            # 2. Check if a long target is achieved
            if one_side_open and not hedge_open:  # good scenario
                if current_price > open_price:
                    if targets_achieved[0]:  # Close short if the first target was achieved but price dropped
                        printg("Closing SHORT after hitting target and returning to open price")
                        one_side_open = False
                        continue

                else:
                    for j, target in enumerate(short_price_targets):
                        if not targets_achieved[j] and current_price <= target:
                            printg(f"Target {target} achieved.")
                            short_realizing = (open_price - target) / open_price * 100 * takeouts[j] / 100
                            printg(
                                f"Realizing : {short_realizing}")
                            pnl += short_realizing
                            profits_from_clear_targets += short_realizing
                            targets_achieved[j] = True
                            if j == len(targets) - 1:  # If all targets are achieved, close long
                                printg("Achieved all targets, closing SHORT")
                                one_side_open = False
                                continue

            # 3. Handle the price dropping below the first opposite activation point
            if one_side_open and not hedge_open and current_price > opposite_price_targets[0]:
                hedge_open = True
                long_entry_price = current_price
                longs.append({"size": 1, "entry_price": long_entry_price})
                printg(f"Opened LONG at {long_entry_price}.")

            # 4. Handle additional short positions as price keeps dropping
            if hedge_open and longs:
                for k, activation_point in enumerate(opposite_price_targets[1:], start=1):
                    if current_price > activation_point:
                        printg(f"Opened additional {k} LONG at {current_price} with weight {k + 2}.")
                        longs.append(
                            {"size": k + 2, "entry_price": current_price})  # Scale the size geometrically
                        break

            # 5. Manage rebounds - closing shorts
            if hedge_open and longs:
                for long in longs[:]:  # Iterate over a copy of the list to safely modify it
                    long_pnl = (current_price - long["entry_price"]) / long["entry_price"] * 100 * long["size"]
                    if long_pnl < -long_stoploss:  # if current_price >= short["entry_price"]:
                        printg(
                            f"Closing LONG at {current_price} with loss : {long_pnl}.")
                        pnl += long_pnl
                        losses_from_reinitializng_longs += long_pnl
                        longs.remove(long)

                # If no shorts are left, reset hedge
                if not longs:
                    hedge_open = False

            # 6. Check if shorts outweigh the long and profit exceeds targets[0]
            if hedge_open and longs:
                long_profit = sum(
                    (current_price - long["entry_price"]) / long["entry_price"] * 100 * long["size"] for long in longs)
                short_loss = (open_price - current_price) / open_price * 100
                if long_profit + short_loss > targets[0]:
                    printg(
                        f"Longs' profits : {long_profit} outweigh short loss : {short_loss} with profit > {long_profit + short_loss} target[0]. Closing all positions.")
                    pnl += long_profit + short_loss
                    profits_from_magic += long_profit + short_loss
                    longs.clear()
                    hedge_open = False
                    one_side_open = False
                    continue

            # 7. Check if cumulative loss exceeds 10% and close everything
            if hedge_open and longs:
                cumulative_loss = sum(
                    (current_price - long["entry_price"]) / long["entry_price"] * 100 * long["size"] for long in
                    longs) + (open_price - current_price) / open_price * 100
                if cumulative_loss < -targets[len(targets) - 1]:
                    printg(
                        f"Cumulative loss {cumulative_loss} exceeds {-targets[len(targets) - 1]}%. Closing all positions and realizing loss.")
                    pnl += cumulative_loss
                    losses_from_acceptance += cumulative_loss
                    longs.clear()
                    hedge_open = False
                    one_side_open = False
                    continue

            # 8. Restart the system after closing all positions
            if not one_side_open and i < len(df) - 1:
                printg("Restarting system after closing all positions.")
                printg(f"total pnl till now :{pnl}")
                open_price = current_price
                short_price_targets = [open_price - target / 100 * open_price for target in targets]
                opposite_price_targets = [open_price + target / 100 * open_price for target in
                                          opposite_activation_points]
                targets_achieved = [False] * len(targets)
                printg(f"\n\nOpened SHORT at {open_price}")
                one_side_open = True
                total_trades += 1

        # printg final PnL
        printg(f"Final PnL: {pnl}")
        printg(f"Total trades : {total_trades}")
        printg(f"Profits from clear targets : {profits_from_clear_targets}")
        printg(f"Losses from reinitializing longs : {losses_from_reinitializng_longs}")
        printg(f"Losses from acceptance : {losses_from_acceptance}")
        printg(f"Profits from magic : {profits_from_magic}")
        printg(
            f"Extra check : {profits_from_clear_targets + losses_from_reinitializng_longs + losses_from_acceptance + profits_from_magic} should be equal to {pnl}")
        statistics = {
            'clear direction win': profits_from_clear_targets,
            'losses from opposite (long) re-initializations': losses_from_reinitializng_longs,
            'losses from accepting the loss (stop-loss)': losses_from_acceptance,
            'scenarios where opposite longs outweigh short and profit exceeds targets[0]': profits_from_magic
        }
        return pnl, total_trades, statistics

    def BASIC_MODEL(self, df, targets, takeouts, opposite_activation_points, stoploss, print_statements=False, mode='random', level_to_close=None):

        def printg(string):
            if print_statements: print(string)

        def update_pnl_line(pnl, prev_pnl):
            profits_line.append(pnl - prev_pnl)
            prev_pnl = pnl
            return prev_pnl

        profits_line = list()

        """GENERAL DECLARATIONS"""
        profits_from_clear_targets = 0  # clear direction win
        losses_from_reinitializng_shorts = 0  # losses from opposite (short) re-initializations
        losses_from_acceptance = 0  # losses from accepting the loss (stop-loss)
        profits_from_magic = 0  # scenarios where opposite shorts outweigh longs and profit exceeds targets[0]

        pnl = 0  # Running profit and loss tracker
        prev_pnl = 0
        total_trades = 0
        mini_trades_counter = 0
        successful_direction_trades_counter = 0
        other_pos_outweighs_initial_trades_counter = 0
        eventually_lost_trades_counter = 0
        one_side_open = False
        hedge_open = False
        positions = []  # Track all open positions
        open_price = None  # To track the price where the initial position was opened
        targets_achieved = []  # To track achieved targets

        i = 0
        while i < len(df):
            current_price = df['close'].iloc[i]
            # If we run out of prices, stop the last trade
            if i == len(df) - 1:
                printg("Reached the end of price data. Stopping last trade.")
                break

            # 1. Open the initial position
            if not one_side_open:
                if mode=='random':
                    position_type = random.choice(['long', 'short'])
                elif mode=='LONG':
                    position_type = 'long'
                elif mode=='SHORT':
                    position_type = 'short'
                else:
                    exit("Bad mode call")
                open_price=current_price

                price_targets = [target / 100 * current_price + current_price for target in targets] if position_type == 'long' else [
                    current_price - target / 100 * current_price for target in targets]
                if level_to_close is None:level_to_close = targets[0]
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                printg(f"Opened {position_type.upper()} at {open_price}")
                one_side_open = True
                total_trades += 1
                continue

            # 2. Check if a target is achieved
            if one_side_open and not hedge_open:
                if position_type == 'long' and current_price < open_price:
                    if targets_achieved[0]:  # Close long if the first target was achieved but price dropped
                        printg("MAIN:Closing LONG after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets += 0
                        successful_direction_trades_counter += 1
                        continue
                elif position_type == 'short' and current_price > open_price:
                    if targets_achieved[0]:  # Close short if the first target was achieved but price rose
                        printg("MAIN:Closing SHORT after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets += 1
                        continue
                else:
                    for j, target in enumerate(price_targets):
                        if not targets_achieved[j] and ((position_type == 'long' and current_price >= target) or (
                                position_type == 'short' and current_price <= target)):
                            printg(f"MAIN:Target {target} achieved.")
                            pnl += (target - open_price) / open_price * 100 * takeouts[
                                j] / 100 if position_type == 'long' else (open_price - target) / open_price * 100 * \
                                                                         takeouts[j] / 100
                            prev_pnl = update_pnl_line(pnl, prev_pnl)
                            targets_achieved[j] = True
                            if j == len(price_targets) - 1:  # If all targets are achieved, close position
                                printg(f"MAIN:Achieved all targets, closing {position_type.upper()}")
                                one_side_open = False
                                profits_from_clear_targets += 0
                                successful_direction_trades_counter += 1
                                continue

            # 3. Handle the price moving to the opposite activation point
            if one_side_open and not hedge_open and (
                    (position_type == 'long' and current_price < opposite_price_targets[0]) or (
                    position_type == 'short' and current_price > opposite_price_targets[0])):
                hedge_open = True
                opposite_entry_price = current_price
                mini_trades_counter += 1
                positions.append(
                    {"type": "short" if position_type == 'long' else "long", "entry_price": opposite_entry_price,
                     "size": 1, 'id': 0})
                printg(f"SIDE:Opened {'SHORT' if position_type == 'long' else 'LONG'} at {opposite_entry_price}.")
                opposite_opened[0] = True
                printg(f"SIDE: side opened = {opposite_opened}")

            # 4. Handle additional positions as price keeps moving
            if hedge_open and positions:
                counter = 0
                for k, activation_point in enumerate(opposite_price_targets[1:], start=1):
                    counter += 1
                    if ((position_type == 'long' and current_price < activation_point) or (
                            position_type == 'short' and current_price > activation_point)) and opposite_opened[
                        k - 1] == False:
                        printg(
                            f"SIDE:Opened additional {counter} {'SHORT' if position_type == 'long' else 'LONG'} at {current_price} with weight {counter}.")
                        opposite_opened[counter - 1] = True
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.append(
                            {"type": "short" if position_type == 'long' else "long", "entry_price": current_price,
                             "size": counter, 'id': counter - 1})  # Scale the size geometrically
                        mini_trades_counter += 1
                        break

            # 5. Manage rebounds - closing positions
            if hedge_open and positions:
                for pos in positions[:]:  # Iterate over a copy of the list to safely modify it
                    pos_pnl = (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                                   "type"] == 'short' else (
                            (current_price - pos["entry_price"]) / pos["entry_price"] * 100 * pos["size"])
                    if pos_pnl < -stoploss:
                        printg(
                            f"SIDE:Closing {pos['id'] + 1}nd/rd/th {pos['type'].upper()} at {current_price} with loss : {pos_pnl}.")
                        pnl += pos_pnl
                        prev_pnl = update_pnl_line(pnl, prev_pnl)
                        opposite_opened[pos['id']] = False
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.remove(pos)
                        losses_from_reinitializng_shorts += pnl
                        # total_trades+=1

                # If no positions are left, reset hedge
                if not positions:
                    hedge_open = False

            # 6. Check if opposite positions outweigh the initial and profit exceeds targets[0]
            if hedge_open and positions:
                opposite_profit = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                         current_price -
                                                                                                                                         pos[
                                                                                                                                             "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions)
                initial_loss = (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                                       open_price - current_price) / open_price * 100
                check_condition = abs((price_targets[0] - open_price) / open_price * 100)
                if opposite_profit + initial_loss > check_condition:
                    printg(
                        f"Opposite positions' profit {opposite_profit} outweigh initial loss {initial_loss} with profit > {opposite_profit + initial_loss} target[0]. Closing all positions.")
                    pnl += opposite_profit + initial_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    profits_from_magic += pnl
                    other_pos_outweighs_initial_trades_counter += 1
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    continue

            # 7. Check if cumulative loss exceeds the last target and close everything
            if hedge_open and positions:
                cumulative_loss = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                         current_price -
                                                                                                                                         pos[
                                                                                                                                             "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions) + (
                                      (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                                              open_price - current_price) / open_price * 100)
                if cumulative_loss < -level_to_close:
                    printg(
                        f"Cumulative loss {cumulative_loss} exceeds {-level_to_close}%. Closing all positions and realizing loss.")
                    pnl += cumulative_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    losses_from_acceptance += pnl
                    eventually_lost_trades_counter += 1
                    continue

            # 8. Restart the system after closing all positions
            if not one_side_open and i < len(df) - 1:
                printg("Restarting system after closing all positions.")
                printg(f"total pnl till now :{pnl}")
                if mode=='random':
                    position_type = random.choice(['long', 'short'])
                elif mode=='LONG':
                    position_type = 'long'
                elif mode=='SHORT':
                    position_type = 'short'
                else:
                    exit("Bad mode call")
                open_price = current_price
                price_targets = [target / 100 * current_price + current_price for target in
                                 targets] if position_type == 'long' else [
                    current_price - target / 100 * current_price for target in targets]
                if level_to_close is None: level_to_close = targets[0]
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                printg(f"Opened {position_type.upper()} at {open_price}")
                one_side_open = True
                total_trades += 1
                continue



            i += 1  # Move to the next price

        printg("Out of prices!!!")

        # printg final PnL
        printg(f"Final PnL: {pnl}")
        printg(f"Total trades : {total_trades}")
        statistics = {
            'total_pnl': pnl,
            'total_trades': total_trades,
            'opposite failed hegdes': mini_trades_counter,
            'successful direction trades': successful_direction_trades_counter,
            'other pos outweighs initial trades': other_pos_outweighs_initial_trades_counter,
            'eventually lost trades': eventually_lost_trades_counter,
            'profits from clear targets': 'not fixed for calculations yet',
            'losses from reinitializing shorts': losses_from_reinitializng_shorts,
            'losses from acceptance': losses_from_acceptance,
            'profits from magic': profits_from_magic
        }
        return pnl, total_trades, statistics, profits_line

    """Currently tvp is useless, since it will quit on inner conditon, updating it to quit on tvp"""

    def ONOH5(self, df, targets_for_onoh, oh_targets_for_onoh, tvp, oh_takeouts, opposite_activation_points, stoploss,
              print_statements=False):
        
        
        def printg(string):
            if print_statements: print(string)
        def update_pnl_line(pnl, prev_pnl):
            profits_line.append(pnl - prev_pnl)
            prev_pnl = pnl
            return prev_pnl
        
        profits_line = list()
        
        """GENERAL DECLARATIONS"""
        profits_from_clear_targets = 0  # clear direction win
        losses_from_reinitializng_shorts = 0  # losses from opposite (short) re-initializations
        losses_from_acceptance = 0  # losses from accepting the loss (stop-loss)
        profits_from_magic = 0  # scenarios where opposite shorts outweigh longs and profit exceeds targets[0]

        pnl = 0  # Running profit and loss tracker
        prev_pnl = 0
        total_trades = 0
        mini_trades_counter = 0
        successful_direction_trades_counter = 0
        other_pos_outweighs_initial_trades_counter = 0
        eventually_lost_trades_counter = 0
        one_side_open = False
        hedge_open = False
        positions = []  # Track all open positions
        open_price = None  # To track the price where the initial position was opened
        targets_achieved = []  # To track achieved targets

        i = 0
        while i < len(df):
            current_price = df['close'].iloc[i]
            # If we run out of prices, stop the last trade
            if i == len(df) - 1:
                printg("Reached the end of price data. Stopping last trade.")
                break

            # 1. Open the initial position
            if not one_side_open:
                response = ANH_normal_service.ONOH5_INDEXONLY(df=df.iloc[i:], targets=targets_for_onoh,
                                                              oh_level=oh_targets_for_onoh, tvp=tvp)
                direction = response['dir']
                if direction == 'LONG':
                    position_type = 'long'
                elif direction == 'SHORT':
                    position_type = 'short'
                else:
                    printg("out of the prices")
                    break
                price_targets = response['targets']
                df_checked_prices = response['ilocator_value']  # Get the number of prices checked

                printg(f"\n\n{response['msg']}")
                printg(f"total till now : {pnl}")
                open_price = response['open_price']
                takeouts = oh_takeouts

                level_to_close = abs((open_price - tvp) / open_price * 100)
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                # positions.append({"type": position_type, "entry_price": open_price, "size": 1})
                printg(f"Opened {position_type.upper()} at {open_price}")

                one_side_open = True
                total_trades += 1
                i += df_checked_prices  # Move the index forward by the number of prices checked
                continue

            # 2. Check if a target is achieved
            if one_side_open and not hedge_open:
                if position_type == 'long' and current_price < open_price:
                    if targets_achieved[0]:  # Close long if the first target was achieved but price dropped
                        printg("MAIN:Closing LONG after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets+= 0
                        successful_direction_trades_counter+=1
                        continue
                elif position_type == 'short' and current_price > open_price:
                    if targets_achieved[0]:  # Close short if the first target was achieved but price rose
                        printg("MAIN:Closing SHORT after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets += 1
                        continue
                else:
                    for j, target in enumerate(price_targets):
                        if not targets_achieved[j] and ((position_type == 'long' and current_price >= target) or (
                                position_type == 'short' and current_price <= target)):
                            printg(f"MAIN:Target {target} achieved.")
                            pnl += (target - open_price) / open_price * 100 * takeouts[
                                j] / 100 if position_type == 'long' else (open_price - target) / open_price * 100 * \
                                                                         takeouts[j] / 100
                            prev_pnl = update_pnl_line(pnl, prev_pnl)
                            targets_achieved[j] = True
                            if j == len(price_targets) - 1:  # If all targets are achieved, close position
                                printg(f"MAIN:Achieved all targets, closing {position_type.upper()}")
                                one_side_open = False
                                profits_from_clear_targets += 0
                                successful_direction_trades_counter+=1
                                continue

            # 3. Handle the price moving to the opposite activation point
            if one_side_open and not hedge_open and (
                    (position_type == 'long' and current_price < opposite_price_targets[0]) or (
                    position_type == 'short' and current_price > opposite_price_targets[0])):
                hedge_open = True
                opposite_entry_price = current_price
                mini_trades_counter+=1
                positions.append(
                    {"type": "short" if position_type == 'long' else "long", "entry_price": opposite_entry_price,
                     "size": 1, 'id':0})
                printg(f"SIDE:Opened {'SHORT' if position_type == 'long' else 'LONG'} at {opposite_entry_price}.")
                opposite_opened[0]=True
                printg(f"SIDE: side opened = {opposite_opened}")

            # 4. Handle additional positions as price keeps moving
            if hedge_open and positions:
                counter = 0
                for k, activation_point in enumerate(opposite_price_targets[1:], start=1):
                    counter+=1
                    if ((position_type == 'long' and current_price < activation_point) or (
                            position_type == 'short' and current_price > activation_point)) and opposite_opened[k-1] == False:
                        printg(
                            f"SIDE:Opened additional {counter} {'SHORT' if position_type == 'long' else 'LONG'} at {current_price} with weight {counter}.")
                        opposite_opened[counter-1] = True
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.append(
                            {"type": "short" if position_type == 'long' else "long", "entry_price": current_price,
                             "size": counter, 'id': counter-1})  # Scale the size geometrically
                        mini_trades_counter+=1
                        break

            # 5. Manage rebounds - closing positions
            if hedge_open and positions:
                for pos in positions[:]:  # Iterate over a copy of the list to safely modify it
                    pos_pnl = (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos["type"] == 'short' else (
                            (current_price - pos["entry_price"]) / pos["entry_price"] * 100 * pos["size"])
                    if pos_pnl < -stoploss:
                        printg(f"SIDE:Closing {pos['id']+1}nd/rd/th {pos['type'].upper()} at {current_price} with loss : {pos_pnl}.")
                        pnl += pos_pnl
                        prev_pnl = update_pnl_line(pnl, prev_pnl)
                        opposite_opened[pos['id']] = False
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.remove(pos)
                        losses_from_reinitializng_shorts+=pnl
                        # total_trades+=1

                # If no positions are left, reset hedge
                if not positions:
                    hedge_open = False

            # 6. Check if opposite positions outweigh the initial and profit exceeds targets[0]
            if hedge_open and positions:
                opposite_profit = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                             current_price -
                                                                                                                                             pos[
                                                                                                                                                 "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions)
                initial_loss = (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                          open_price - current_price) / open_price * 100
                check_condition = abs((price_targets[0] - open_price) / open_price * 100)
                if opposite_profit + initial_loss > check_condition:
                    printg(
                        f"Opposite positions' profit {opposite_profit} outweigh initial loss {initial_loss} with profit > {opposite_profit + initial_loss} target[0]. Closing all positions.")
                    pnl += opposite_profit + initial_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    profits_from_magic+=pnl
                    other_pos_outweighs_initial_trades_counter+=1
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    continue

            # 7. Check if cumulative loss exceeds the last target and close everything
            if hedge_open and positions:
                cumulative_loss = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                             current_price -
                                                                                                                                             pos[
                                                                                                                                                 "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions) + (
                                      (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                                                  open_price - current_price) / open_price * 100)
                if cumulative_loss < -level_to_close:
                    printg(
                        f"Cumulative loss {cumulative_loss} exceeds {-level_to_close}%. Closing all positions and realizing loss.")
                    pnl += cumulative_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    losses_from_acceptance+=pnl
                    eventually_lost_trades_counter+=1
                    continue

            # 8. Restart the system after closing all positions
            if not one_side_open and i < len(df) - 1:
                printg("Restarting system after closing all positions.")
                printg(f"total pnl till now :{pnl}")
                response = ANH_normal_service.ONOH5_INDEXONLY(df=df.iloc[i:], targets=targets_for_onoh,
                                                              oh_level=oh_targets_for_onoh, tvp=tvp)
                direction = response['dir']
                if direction == 'LONG':
                    position_type = 'long'
                elif direction == 'SHORT':
                    position_type = 'short'
                else:
                    printg("out of the prices")
                    break
                price_targets = response['targets']
                df_checked_prices = response['ilocator_value']  # Get the number of prices checked

                printg(response['msg'])
                open_price = response['open_price']
                takeouts = oh_takeouts

                level_to_close = abs((open_price - tvp) / open_price * 100)
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                # positions.append({"type": position_type, "entry_price": open_price, "size": 1})
                printg(f"\n\nOpened {position_type.upper()} at {open_price}")
                one_side_open = True
                total_trades += 1
                i += df_checked_prices  # Move the index forward by the number of prices checked
                continue

            i += 1  # Move to the next price

        printg("Out of prices!!!")

        # printg final PnL
        printg(f"Final PnL: {pnl}")
        printg(f"Total trades : {total_trades}")
        statistics = {
            'total_pnl': pnl,
            'total_trades': total_trades,
            'opposite failed hegdes': mini_trades_counter,
            'successful direction trades': successful_direction_trades_counter,
            'other pos outweighs initial trades': other_pos_outweighs_initial_trades_counter,
            'eventually lost trades': eventually_lost_trades_counter,
            'profits from clear targets': 'not fixed for calculations yet',
            'losses from reinitializing shorts': losses_from_reinitializng_shorts,
            'losses from acceptance': losses_from_acceptance,
            'profits from magic': profits_from_magic
        }
        return pnl, total_trades, statistics, profits_line

    def SIBA5(self, df, targets_for_siba, takeouts4, opposite_activation_points, stoploss, max_drow_down,
              print_statements=False):

        def printg(string):
            if print_statements: print(string)

        def update_pnl_line(pnl, prev_pnl):
            profits_line.append(pnl - prev_pnl)
            prev_pnl = pnl
            return prev_pnl

        profits_line = list()

        """GENERAL DECLARATIONS"""
        profits_from_clear_targets = 0  # clear direction win
        losses_from_reinitializng_shorts = 0  # losses from opposite (short) re-initializations
        losses_from_acceptance = 0  # losses from accepting the loss (stop-loss)
        profits_from_magic = 0  # scenarios where opposite shorts outweigh longs and profit exceeds targets[0]

        pnl = 0  # Running profit and loss tracker
        prev_pnl = 0
        total_trades = 0
        mini_trades_counter = 0
        successful_direction_trades_counter = 0
        other_pos_outweighs_initial_trades_counter = 0
        eventually_lost_trades_counter = 0
        one_side_open = False
        hedge_open = False
        positions = []  # Track all open positions
        open_price = None  # To track the price where the initial position was opened
        targets_achieved = []  # To track achieved targets

        i = 0
        while i < len(df):
            current_price = df['close'].iloc[i]
            # If we run out of prices, stop the last trade
            if i == len(df) - 1:
                printg("Reached the end of price data. Stopping last trade.")
                break

            # 1. Open the initial position
            if not one_side_open:
                response = ANH_normal_service.SIBA5_INDICATOR(df=df.iloc[i:], targets=targets_for_siba)
                direction = response['dir']
                if direction == 'LONG':
                    position_type = 'long'
                elif direction == 'SHORT':
                    position_type = 'short'
                else:
                    printg("out of the prices")
                    break
                price_targets = response['targets']
                df_checked_prices = response['ilocator_value']  # Get the number of prices checked

                printg(f"\n\n{response['msg']}")
                printg(f"total till now : {pnl}")
                open_price = response['open_price']
                takeouts = takeouts4

                level_to_close = abs((open_price - max_drow_down) / open_price * 100)
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                # positions.append({"type": position_type, "entry_price": open_price, "size": 1})
                printg(f"Opened {position_type.upper()} at {open_price}")

                one_side_open = True
                total_trades += 1
                i += df_checked_prices  # Move the index forward by the number of prices checked
                continue

            # 2. Check if a target is achieved
            if one_side_open and not hedge_open:
                if position_type == 'long' and current_price < open_price:
                    if targets_achieved[0]:  # Close long if the first target was achieved but price dropped
                        printg("MAIN:Closing LONG after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets += 0
                        successful_direction_trades_counter += 1
                        continue
                elif position_type == 'short' and current_price > open_price:
                    if targets_achieved[0]:  # Close short if the first target was achieved but price rose
                        printg("MAIN:Closing SHORT after hitting target and returning to open state")
                        one_side_open = False
                        profits_from_clear_targets += 1
                        continue
                else:
                    for j, target in enumerate(price_targets):
                        if not targets_achieved[j] and ((position_type == 'long' and current_price >= target) or (
                                position_type == 'short' and current_price <= target)):
                            printg(f"MAIN:Target {target} achieved.")
                            pnl += (target - open_price) / open_price * 100 * takeouts[
                                j] / 100 if position_type == 'long' else (open_price - target) / open_price * 100 * \
                                                                         takeouts[j] / 100
                            prev_pnl = update_pnl_line(pnl, prev_pnl)
                            targets_achieved[j] = True
                            if j == len(price_targets) - 1:  # If all targets are achieved, close position
                                printg(f"MAIN:Achieved all targets, closing {position_type.upper()}")
                                one_side_open = False
                                profits_from_clear_targets += 0
                                successful_direction_trades_counter += 1
                                continue

            # 3. Handle the price moving to the opposite activation point
            if one_side_open and not hedge_open and (
                    (position_type == 'long' and current_price < opposite_price_targets[0]) or (
                    position_type == 'short' and current_price > opposite_price_targets[0])):
                hedge_open = True
                opposite_entry_price = current_price
                mini_trades_counter += 1
                total_trades+=1
                positions.append(
                    {"type": "short" if position_type == 'long' else "long", "entry_price": opposite_entry_price,
                     "size": 1, 'id': 0})
                printg(f"SIDE:Opened {'SHORT' if position_type == 'long' else 'LONG'} at {opposite_entry_price}.")
                opposite_opened[0] = True
                printg(f"SIDE: side opened = {opposite_opened}")

            # 4. Handle additional positions as price keeps moving
            if hedge_open and positions:
                counter = 0
                for k, activation_point in enumerate(opposite_price_targets[1:], start=1):
                    counter += 1
                    if ((position_type == 'long' and current_price < activation_point) or (
                            position_type == 'short' and current_price > activation_point)) and opposite_opened[
                        k - 1] == False:
                        printg(
                            f"SIDE:Opened additional {counter} {'SHORT' if position_type == 'long' else 'LONG'} at {current_price} with weight {counter}.")
                        opposite_opened[counter - 1] = True
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.append(
                            {"type": "short" if position_type == 'long' else "long", "entry_price": current_price,
                             "size": counter, 'id': counter - 1})  # Scale the size geometrically
                        mini_trades_counter += 1
                        break

            # 5. Manage rebounds - closing positions
            if hedge_open and positions:
                for pos in positions[:]:  # Iterate over a copy of the list to safely modify it
                    pos_pnl = (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                                   "type"] == 'short' else (
                            (current_price - pos["entry_price"]) / pos["entry_price"] * 100 * pos["size"])
                    if pos_pnl < -stoploss:
                        printg(
                            f"SIDE:Closing {pos['id'] + 1}nd/rd/th {pos['type'].upper()} at {current_price} with loss : {pos_pnl}.")
                        pnl += pos_pnl
                        prev_pnl = update_pnl_line(pnl, prev_pnl)
                        opposite_opened[pos['id']] = False
                        printg(f"SIDE: side opened = {opposite_opened}")
                        positions.remove(pos)
                        losses_from_reinitializng_shorts += pnl
                        # total_trades+=1

                # If no positions are left, reset hedge
                if not positions:
                    hedge_open = False

            # 6. Check if opposite positions outweigh the initial and profit exceeds targets[0]
            if hedge_open and positions:
                opposite_profit = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                         current_price -
                                                                                                                                         pos[
                                                                                                                                             "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions)
                initial_loss = (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                                       open_price - current_price) / open_price * 100
                check_condition = abs((price_targets[0] - open_price) / open_price * 100)
                if opposite_profit + initial_loss > check_condition:
                    printg(
                        f"Opposite positions' profit {opposite_profit} outweigh initial loss {initial_loss} with profit > {opposite_profit + initial_loss} target[0]. Closing all positions.")
                    pnl += opposite_profit + initial_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    profits_from_magic += pnl
                    other_pos_outweighs_initial_trades_counter += 1
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    continue

            # 7. Check if cumulative loss exceeds the last target and close everything
            if hedge_open and positions:
                cumulative_loss = sum(
                    (pos["entry_price"] - current_price) / pos["entry_price"] * 100 * pos["size"] if pos[
                                                                                                         "type"] == 'short' else (
                                                                                                                                         current_price -
                                                                                                                                         pos[
                                                                                                                                             "entry_price"]) /
                                                                                                                                 pos[
                                                                                                                                     "entry_price"] * 100 *
                                                                                                                                 pos[
                                                                                                                                     "size"]
                    for pos in positions) + (
                                      (current_price - open_price) / open_price * 100 if position_type == 'long' else (
                                                                                                                              open_price - current_price) / open_price * 100)
                if cumulative_loss < -level_to_close:
                    printg(
                        f"Cumulative loss {cumulative_loss} exceeds {-level_to_close}%. Closing all positions and realizing loss.")
                    pnl += cumulative_loss
                    prev_pnl = update_pnl_line(pnl, prev_pnl)
                    positions.clear()
                    hedge_open = False
                    one_side_open = False
                    losses_from_acceptance += pnl
                    eventually_lost_trades_counter += 1
                    continue

            # 8. Restart the system after closing all positions
            if not one_side_open and i < len(df) - 1:
                printg("Restarting system after closing all positions.")
                printg(f"total pnl till now :{pnl}")
                response = ANH_normal_service.SIBA5_INDICATOR(df=df.iloc[i:], targets=targets_for_siba)
                direction = response['dir']
                if direction == 'LONG':
                    position_type = 'long'
                elif direction == 'SHORT':
                    position_type = 'short'
                else:
                    printg("out of the prices")
                    break
                price_targets = response['targets']
                df_checked_prices = response['ilocator_value']  # Get the number of prices checked

                printg(response['msg'])
                open_price = response['open_price']
                takeouts = takeouts4

                level_to_close = abs((open_price - max_drow_down) / open_price * 100)
                if position_type == 'long':
                    opposite_price_targets = [open_price - target / 100 * open_price for target in
                                              opposite_activation_points]
                else:
                    opposite_price_targets = [target / 100 * open_price + open_price for target in
                                              opposite_activation_points]
                targets_achieved = [False] * len(price_targets)
                opposite_opened = [False] * len(opposite_activation_points)
                # positions.append({"type": position_type, "entry_price": open_price, "size": 1})
                printg(f"\n\nOpened {position_type.upper()} at {open_price}")
                one_side_open = True
                total_trades += 1
                i += df_checked_prices  # Move the index forward by the number of prices checked
                continue

            i += 1  # Move to the next price

        printg("Out of prices!!!")

        # printg final PnL
        printg(f"Final PnL: {pnl}")
        printg(f"Total trades : {total_trades}")
        statistics = {
            'total_pnl': pnl,
            'total_trades': total_trades,
            'opposite failed hegdes': mini_trades_counter,
            'successful direction trades': successful_direction_trades_counter,
            'other pos outweighs initial trades': other_pos_outweighs_initial_trades_counter,
            'eventually lost trades': eventually_lost_trades_counter,
            'profits from clear targets': 'not fixed for calculations yet',
            'losses from reinitializing shorts': losses_from_reinitializng_shorts,
            'losses from acceptance': losses_from_acceptance,
            'profits from magic': profits_from_magic
        }
        return pnl,  pnl/total_trades if total_trades!=0 else 0, total_trades, statistics, profits_line


zra__SERVICE = ZRA_IMPLEMENTATIONS()
max_drowdowns = [1,1.5,2,2.5,3,3.5,4,4.5,5]
for max_drawdown in max_drowdowns:
    pnl, avg, total_trades, statistics, profits_line = zra__SERVICE.SIBA5(df=df, targets_for_siba=(1.0, 2.0, 2.5, 5.0, 5.5), takeouts4=(10, 10, 40, 40),
                                                                     opposite_activation_points=(0.5, 0.75, 1.0),
                                                                     stoploss= 3, max_drow_down=max_drawdown)
    print(f"Total Profit: {pnl}, Total Trades: {total_trades}, Statistics: {statistics}")

# total_profit, total_trades, statistics = zra__SERVICE.LONG_ONLY(df, [1, 2, 3, 4, 5], [30, 25, 25, 10, 10], [1, 2, 3, 4, 5], 1)
# print(f"LONG_ONLY: Total Profit: {total_profit}, Total Trades: {total_trades}, Statistics: {statistics}")
# total_profit, total_trades, statistics,x = zra__SERVICE.BASIC_MODEL(df, [1, 2, 3, 4, 5], [30, 25, 25, 10, 10], [1, 2, 3, 4, 5], 1,  mode='LONG')
# print(f"LONG_ONLY: Total Profit: {total_profit}, Total Trades: {total_trades}, Statistics: {statistics}")
# total_profit, total_trades, statistics = zra__SERVICE.SHORT_ONLY(df, [1, 2, 3, 4, 5], [30, 25, 25, 10, 10], [1, 2, 3, 4, 5], 1)
# print(f"SHORT_ONLY: Total Profit: {total_profit}, Total Trades: {total_trades}, Statistics: {statistics}")
# total_profit, total_trades, statistics = zra__SERVICE.RANDOM(df, [1, 2, 3, 4, 5], [30, 25, 25, 10, 10], [1, 2, 3, 4, 5], 1)
# print(f"RANDOM: Total Profit: {total_profit}, Total Trades: {total_trades}, Statistics: {statistics}")

# gross, cases_counter, trades_to_return = ANH_normal_service.ENH_EEA_static_5_OHONLY_BACKEND_VERSIONA(df, [0.5, 1.0, 2.0, 2.5, 3.0], 1, [6.0, 6.5], [25, 75], 5, print_statements=False)
# print(f"While original retured: {gross}, {cases_counter}")


# total_profit, total_cases, statistics, x = zra__SERVICE.ONOH5(df, [0.5, 1.0, 2.0, 2.5, 3.0], [6.0, 6.5], 5, [25, 75], [1.0, 1.5, 2.0], 1.4, print_statements=True)
# print(f"Total Profit: {total_profit}, Total Cases: {total_cases}, Statistics: {statistics}")

#
# cumulative_pnl = [sum(x[:i+1]) for i in range(len(x))]
# # Plot the histogram of PnLs
# plt.figure(figsize=(12, 6))
# sns.histplot(x, bins=30, kde=True)
# plt.title('Histogram of PnLs')
# plt.xlabel('PnL')
# plt.ylabel('Frequency')
# plt.show()
# # Plot the cumulative sum of PnLs
# plt.figure(figsize=(12, 6))
# plt.plot(cumulative_pnl, marker='o')
# plt.title('Cumulative PnL Over Time')
# plt.xlabel('Log Entry')
# plt.ylabel('Cumulative PnL')
# plt.show()
# profits = np.arange(0.5, 5, 0.5)
# def generate_combinations_3(array, distance, n=None):
#     valid_combinations = []
#     for comb in combinations(array, 3):
#         if all(comb[i] < comb[i + 1] and comb[i + 1] - comb[i] >= distance for i in range(2)):
#             valid_combinations.append(comb)
#     if n is not None:
#         return valid_combinations[:n]
#     return valid_combinations
#
# opposite_targets = generate_combinations_3(profits, 0.49)
# short_stoplosses = np.arange(0.1, 3, 0.1)
# oh_takeouts = [[50, 50], [25, 75], [75, 25]]
# oh_levels = np.arange(2, 7.5, 0.5)
# oh_levels = uiui.generate_combinations_GENERAL(oh_levels, 0.49, n=2)
# results = []
# profits = np.arange(0.25, 5, 0.75)
# targets = uiui.generate_combinations(profits, 0.49)
#
#
# tvd = [3, 4, 5]
# best_net = 0
# best_row = []
# results = []
# total_combinations = len(opposite_targets) * len(short_stoplosses) * len(oh_takeouts) * len(oh_levels)*len(tvd)
# with tqdm(total=total_combinations, desc="Processing Combinations") as pbar:
#     for target in opposite_targets:
#         for stoploss in short_stoplosses:
#             for takeout in oh_takeouts:
#                 for level in oh_levels:
#                     for tvp in tvd:
#                         for target1 in targets:
#                             total_profit, total_trades, statistics, extra = zra__SERVICE.ONOH5(df, target1, level, tvp,
#                                                                             takeout, opposite_activation_points=target, stoploss=stoploss)
#                             results.append({
#                                 'net': total_profit,
#                                 'total_trades': total_trades,
#                                 'statistics': statistics,
#                                 'opposite_targets': target,
#                                 'takeouts': takeout,
#                                 'oh_level': level,
#                                 'tvp': tvp,
#                                 'short_stoploss': stoploss,
#                                 'oh_targets': target1,
#                                 'oh_takeouts': takeout
#
#                             })
#                             if total_profit > best_net:
#                                 best_net = total_profit
#                                 best_row = results[-1]
#                                 print(f"New Best Net: {best_net}, Best Row: {best_row}")
#                             pbar.update(1)



# zra_test(df, [1, 2, 3, 4, 5], [30, 25, 25, 10, 10], [1, 2, 3, 4, 5], 1)
#
# profits = np.arange(0.5, 5, 0.5)
# takeouts = []
# for combo in itertools.product([1, 2, 3, 4], repeat=5):
#     if sum(combo) == 10.0:
#         takeouts.append(tuple(x * 10 for x in combo))
#
#
# def generate_combinations_3(array, distance, n=None):
#     valid_combinations = []
#
#     for comb in combinations(array, 3):
#         if all(comb[i] < comb[i + 1] and comb[i + 1] - comb[i] >= distance for i in range(2)):
#             valid_combinations.append(comb)
#
#     if n is not None:
#         return valid_combinations[:n]
#
#     return valid_combinations
#
#
# targets = generate_combinations_3(profits, 0.49)
# short_stoplosses = np.arange(0.1, 2, 0.1)
# best_net = 0
# best_row = []
# results = []
#
# total_iterations = len(takeouts) * len(targets) * len(short_stoplosses)
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for target in targets:
#         for stoploss in short_stoplosses:
#             for takeout in takeouts:
#                 pnl, total_trades, statistics, profits_line = zra__SERVICE.BASIC_MODEL(df=df, targets=target, takeouts=takeout, opposite_activation_points=target, stoploss=stoploss, print_statements=False, mode='LONG')
#                 results.append({
#                     'net': pnl,
#                     'total_trades': total_trades,
#                     'statistics': statistics,
#                     'targets': target,
#                     'takeouts': takeout,
#                     'opposite_activation_points': target,
#                     'short_stoploss': stoploss
#                 })
#                 if pnl > best_net:
#                     best_net = pnl
#                     best_row = results[-1]
#                     print(f"New Best Net: {best_net}, Best Row: {best_row}")
#                 pbar.update(1)
#                 # print(f"Function: {target_change_info['function']}, Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
#
# results_df = pd.DataFrame(results)
#
# # Save the entire DataFrame to a CSV file
# results_df.to_csv('zra_temp.csv', index=False)
#
# # Save the entire DataFrame to a text file
# with open('zra_temp.txt', 'w') as f:
#     f.write(results_df.to_string(index=False))
#
# # Example usage
# results_df = pd.read_csv('zra_temp.csv')
# sorted_df = results_df.sort_values(by=['net'], ascending=[False])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Net Profit:")
# print(top_results)
#
# results_df = pd.read_csv('zra_temp.csv')
# sorted_df = results_df.sort_values(by=['net','total_trades'], ascending=[False,True])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Net Profit:")
# print(top_results)
#
# results_df = pd.read_csv('zra_temp.csv')
# sorted_df = results_df.sort_values(by=['net', 'losses_from_reinitializng_shorts'], ascending=[False, True])
# top_results = sorted_df.head(20)
# print(top_results)



print(f"starting supportive test for siba5, adding zra")
targets = (1.0, 2.0, 2.5, 5.0, 5.5)
def generate_combinations_takeouts():
    combinations = []
    for combo in itertools.product([1, 2, 3, 4], repeat=4):
        if sum(combo) == 10.0:
            combinations.append(tuple(x * 10 for x in combo))
    return combinations

takeouts = generate_combinations_takeouts()

def generate_combinations(n, step=0.25, max_value=1.0):
    values = [round(i * step, 2) for i in range(1, int(max_value / step) + 1)]
    return list(combinations(values, n))

def merge_combinations(*args):
    merged_list = []
    for comb_list in args:
        merged_list.extend(comb_list)
    return merged_list

# Generate combinations for 3, 4, and 5 digits
combinations_3 = generate_combinations(3)
combinations_4 = generate_combinations(4)
combinations_5 = generate_combinations(5)

# Merge all combinations into a single list
all_combinations = merge_combinations(combinations_3, combinations_4, combinations_5)
stoplosses = [0.01, 0.05, 0.1, 0.2, 0.5, 1, 1.25, 1.5, 2 , 2.5, 3]


best_net = 0
best_row = []
results=[]
counter = 0
max_drowdowns = [1,1.5,2,2.5,3,3.5,4,4.5,5]
total_iterations =  len(all_combinations) * len(takeouts) * len(stoplosses)*len(max_drowdowns)
zra__SERVICE = ZRA_IMPLEMENTATIONS()
#
with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
    for takeout in takeouts:
        for oppoite_combo in all_combinations:
            for stoploss in stoplosses:
                for max_drowdown in max_drowdowns:
                    pnl, avg_pnl, total_trades, statistics, profits_line = zra__SERVICE.SIBA5(df=df, targets_for_siba=targets, takeouts4=takeout, opposite_activation_points=oppoite_combo, stoploss=stoploss, max_drow_down=max_drowdown)
                    results.append({
                        'net': pnl,
                        'avg_pnl': avg_pnl,
                        'total_trades': total_trades,
                        'statistics': statistics,
                        'targets': targets,
                        'takeouts': takeout,
                        'opposite_activation_points': oppoite_combo,
                        'short_stoploss': stoploss
                    })
                    if pnl > best_net:
                        best_net = pnl
                        best_row = results[-1]
                        print(f"New Best Net: {best_net}, Best Row: {best_row}")
                    pbar.update(1)
results_df = pd.DataFrame(results)

# Save the entire DataFrame to a CSV file
results_df.to_csv('zra_temp.csv', index=False)

# Save the entire DataFrame to a text file
with open('zra_temp.txt', 'w') as f:
    f.write(results_df.to_string(index=False))

# Example usage
results_df = pd.read_csv('zra_temp.csv')
sorted_df = results_df.sort_values(by=['net'], ascending=[False])
top_results = sorted_df.head(20)
print("Top Simulations Based on Net Profit:")
print(top_results)

results_df = pd.read_csv('zra_temp.csv')
sorted_df = results_df.sort_values(by=['avg_pnl'], ascending=[False])
top_results = sorted_df.head(20)
print(top_results)
