import itertools
import math
from datetime import datetime
import numpy as np
import matplotlib.pyplot as plt
import ccxt
import seaborn as sns
import time
import pandas as pd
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
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities

class LarwseBrokolokoMouThaPaixoumeKynhgitoAmaMePiaseisThaSteilwGrammaElori:
    def __init__(self, exchange=None, priceConfig='default', fees=0.01):  # running on default mexc futures fees, default price = close
        self.priceConfig = priceConfig
        self.fees = fees
        self.exchange = exchange
        if self.exchange is None:
            print("Exchange not provided. If you run functions that depend on it, it will break down...")
        else:
            if type(exchange) == type(str):
                exchange_class = getattr(ccxt, self.exchange)
                self.exchange = exchange_class({
                    'enableRateLimit': True,  # required by the Manual
                })
        # self.evalService = eval.targetEvaluationlgorithmsCollection(self.exchange, self.symbol, self.leverage, self.priceConfig)

    def change_targets_weighted_decay(self, current_price, open_price, avg_percentage_change,
                                      long_price_targets, short_price_targets, alpha=0.5, z=5):
        """
        Adjust both long and short targets with weighted decay based on distance and percentage change.
        Parameters:
            current_price: Current market price
            open_price: Initial hedge price
            avg_percentage_change: Average percentage change in price
            long_price_targets: Array of long-side price targets
            short_price_targets: Array of short-side price targets
            alpha: Decay rate for adjustment
            z: Scaling factor for adjustment
        """
        # Determine stretching or de-stretching direction

        direction = 1 if avg_percentage_change > 0 else -1  # Stretch or de-stretch

        # Process both long and short targets
        for i in range(len(long_price_targets)):
            # Long target adjustment
            long_distance = abs(current_price - long_price_targets[i]) / long_price_targets[i]
            long_decay_factor = 1 - math.exp(-alpha * long_distance)
            long_adjustment = direction * abs(avg_percentage_change) * long_price_targets[
                i] / 100 * long_decay_factor / z

            if direction == -1:  # De-stretching
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            else:  # Stretching
                long_price_targets[i] += long_adjustment

            # Short target adjustment
            short_distance = abs(current_price - short_price_targets[i]) / short_price_targets[i]
            short_decay_factor = 1 - math.exp(-alpha * short_distance)
            short_adjustment = direction * abs(avg_percentage_change) * short_price_targets[
                i] / 100 * short_decay_factor / z

            if direction == -1:  # De-stretching
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            else:  # Stretching
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_adaptive_tolerance(self, df, look_back, open_price, long_price_targets, short_price_targets,
                                          beta=1.5, z=5):
        """
        Adjust both long and short targets based on adaptive tolerance thresholds.
        Parameters:
            df: DataFrame containing price data
            long_price_targets: Array of long-side price targets
            short_price_targets: Array of short-side price targets
            beta: Multiplier for tolerance calculation
            z: Scaling factor for adjustment
            open_price: Initial hedge price
            look_back: Rolling window size for standard deviation calculation
        """
        # Calculate tolerance based on rolling standard deviation
        percentage_change = self.avg_percentage_change(df, look_back) * 100
        tolerance = beta * df['close'].rolling(look_back).std().iloc[-1]


        # Determine direction (stretch or de-stretch)
        direction = 1 if percentage_change > 0 else -1

        # Adjust both long and short targets
        for i in range(len(long_price_targets)):
            # Long target adjustment
            long_adjustment = direction * abs(percentage_change) * long_price_targets[i] / 100 / z
            if direction == -1:  # De-stretching
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            elif abs(df['close'].iloc[-1] - long_price_targets[i]) >= tolerance:  # Stretching
                long_price_targets[i] += long_adjustment

            # Short target adjustment
            short_adjustment = direction * abs(percentage_change) * short_price_targets[i] / 100 / z
            if direction == -1:  # De-stretching
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            elif abs(df['close'].iloc[-1] - short_price_targets[i]) >= tolerance:  # Stretching
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_energy_cost(self, df, open_price, long_price_targets, short_price_targets, k=0.01, energy_threshold=1.0, look_back=20):
        """
        Adjust targets based on energy cost framework.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            k: Energy cost multiplier
            energy_threshold: Minimum energy for stretching
            open_price: Initial hedge price
            look_back: Rolling window size for percentage change
        """
        percentage_change = self.avg_percentage_change(df, look_back) * 100
        direction = 1 if percentage_change > 0 else -1

        for i in range(len(long_price_targets)):
            # Energy cost for long targets
            long_energy_cost = k * ((df['close'].iloc[-1] - long_price_targets[i]) ** 2)
            long_adjustment = direction * abs(percentage_change) * long_price_targets[i] / 100 / max(1,
                                                                                                     long_energy_cost)
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            elif long_energy_cost >= energy_threshold:
                long_price_targets[i] += long_adjustment

            # Energy cost for short targets
            short_energy_cost = k * ((df['close'].iloc[-1] - short_price_targets[i]) ** 2)
            short_adjustment = direction * abs(percentage_change) * short_price_targets[i] / 100 / max(1,
                                                                                                       short_energy_cost)
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            elif short_energy_cost >= energy_threshold:
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_momentum_based(self, df, long_price_targets, short_price_targets, momentum_window=5,
                                      momentum_threshold=0.1, z=5, open_price=100):
        """
        Adjust targets based on momentum.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            momentum_window: Window size for momentum calculation
            momentum_threshold: Threshold for significant momentum
            z: Scaling factor for adjustment
            open_price: Initial hedge price
        """
        momentum = df['close'].diff().tail(momentum_window).sum()
        direction = 1 if momentum > momentum_threshold else -1 if momentum < -momentum_threshold else 0

        for i in range(len(long_price_targets)):
            # Long target adjustment
            long_adjustment = direction * abs(momentum) * long_price_targets[i] / 100 / z
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            elif direction == 1:
                long_price_targets[i] += long_adjustment

            # Short target adjustment
            short_adjustment = direction * abs(momentum) * short_price_targets[i] / 100 / z
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            elif direction == 1:
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_multi_layer(self, open_price,  avg_percentage_change, long_price_targets, short_price_targets, layer_count=3, scaling_factor=2):
        """
        Adjust targets using multi-layer logic.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            layer_count: Number of layers for adjustment
            scaling_factor: Scaling factor for adjustment
            open_price: Initial hedge price
        """

        direction = 1 if avg_percentage_change > 0 else -1

        for i in range(len(long_price_targets)):
            # Layered weight
            layer_weight = scaling_factor / (layer_count + 1)
            long_adjustment = direction * abs(avg_percentage_change) * layer_weight
            short_adjustment = direction * abs(avg_percentage_change) * layer_weight

            # Long targets
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            else:
                long_price_targets[i] += long_adjustment

            # Short targets
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            else:
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_bayesian(self, df, open_price, long_price_targets, short_price_targets, prior_mean=0.0, prior_std=1.0, look_back=20):
        """
        Adjust targets using Bayesian inference based on price movement uncertainty.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            prior_mean: Prior mean for Bayesian adjustment
            prior_std: Prior standard deviation for Bayesian adjustment
            open_price: Initial hedge price
        """
        percentage_change = self.avg_percentage_change(df, look_back) * 100
        price_std = df['close'].rolling(look_back).std().iloc[-1]

        # Bayesian posterior calculations
        posterior_mean = (prior_mean / prior_std ** 2 + percentage_change / price_std ** 2) / (
                    1 / prior_std ** 2 + 1 / price_std ** 2)
        posterior_std = (1 / (1 / prior_std ** 2 + 1 / price_std ** 2)) ** 0.5
        direction = 1 if percentage_change > 0 else -1

        for i in range(len(long_price_targets)):
            # Long targets
            long_adjustment = direction * posterior_mean * long_price_targets[i] / 100
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            else:
                long_price_targets[i] += long_adjustment

            # Short targets
            short_adjustment = direction * posterior_mean * short_price_targets[i] / 100
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            else:
                short_price_targets[i] -= short_adjustment

        return long_price_targets, short_price_targets
    def change_targets_elastic_band(self, df, open_price, long_price_targets, short_price_targets, elasticity=0.2, tension_threshold=0.05,
                                    look_back=5):
        """
        Adjust targets using an elastic band model.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            elasticity: Stretch factor for targets
            tension_threshold: Minimum price tension to trigger adjustment
            open_price: Initial hedge price
        """
        percentage_change = self.avg_percentage_change(df, look_back) * 100
        tension = abs(df['close'].iloc[-1] - open_price) / open_price
        direction = 1 if percentage_change > 0 else -1

        for i in range(len(long_price_targets)):
            # Adjustment based on tension
            long_adjustment = direction * elasticity * tension * long_price_targets[
                i] if tension > tension_threshold else 0
            short_adjustment = direction * elasticity * tension * short_price_targets[
                i] if tension > tension_threshold else 0

            # Long targets
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            else:
                long_price_targets[i] += long_adjustment

            # Short targets
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            else:
                short_price_targets[i] -= short_adjustment
        return long_price_targets, short_price_targets

    def change_targets_proximity(self, current_price, open_price, long_price_targets, short_price_targets, proximity_threshold=0.02,
                                 adjustment_factor=0.1):
        """
        Adjust targets based on the proximity of the price to the targets.

        Parameters:
            df: DataFrame containing price data
            long_price_targets, short_price_targets: Target arrays
            proximity_threshold: Distance to target that triggers adjustment
            adjustment_factor: Scaling factor for target changes
            open_price: Initial hedge price
        """

        direction = 1 if current_price > open_price else -1

        for i in range(len(long_price_targets)):
            # Proximity-based adjustment
            long_proximity = abs(current_price - long_price_targets[i]) / long_price_targets[i]
            short_proximity = abs(current_price - short_price_targets[i]) / short_price_targets[i]

            long_adjustment = direction * adjustment_factor * long_price_targets[
                i] if long_proximity < proximity_threshold else 0
            short_adjustment = direction * adjustment_factor * short_price_targets[
                i] if short_proximity < proximity_threshold else 0

            # Long targets
            if direction == -1:
                long_price_targets[i] = max(long_price_targets[i] + long_adjustment, open_price * (1 + i * 0.01))
            else:
                long_price_targets[i] += long_adjustment

            # Short targets
            if direction == -1:
                short_price_targets[i] = min(short_price_targets[i] - short_adjustment, open_price * (1 - i * 0.01))
            else:
                short_price_targets[i] -= short_adjustment

        return long_price_targets, short_price_targets
    def avg_percentage_change(self, df, n):
        # Calculate the percentage change in close prices
        df['pct_change'] = df['close'].pct_change() * 100

        # Select the last n percentage changes
        last_n_pct_changes = df['pct_change'].tail(n)

        # Compute the average percentage change
        avg_pct_change = last_n_pct_changes.mean()
        return avg_pct_change
    def toleration_check(self, target, current_price, open_price, side='LONG', toleration=5):
        if side=='LONG':
            general_progress = (target - open_price) / open_price * 100
            current_progress = (current_price - open_price) / open_price * 100
            return general_progress - current_progress < toleration
        if side=='SHORT':
            general_progress = (open_price - target) / open_price * 100
            current_progress = (open_price - current_price) / open_price * 100
            return general_progress - current_progress < toleration
    def change_targets(self, data, long_price_targets, short_price_targets, percentage_cahange, current_price, open_price, look_back,df):
        if data is not None:
            method_to_use = data['function']
            if method_to_use == 'change_targets_weighted_decay':
                alpha = data['parameters']['alpha']
                z = data['parameters']['z']
                x, y = self.change_targets_weighted_decay(current_price, open_price, percentage_cahange, long_price_targets, short_price_targets, alpha, z)
            elif method_to_use == 'change_targets_adaptive_tolerance':
                beta = data['parameters']['beta']
                z = data['parameters']['z']
                x, y = self.change_targets_adaptive_tolerance(df, look_back, open_price, long_price_targets, short_price_targets, beta, z)
            elif method_to_use == 'change_targets_energy_cost':
                k = data['parameters']['k']
                energy_threshold = data['parameters']['energy_threshold']
                x, y = self.change_targets_energy_cost(df, open_price, long_price_targets, short_price_targets, k, energy_threshold, look_back)
            elif method_to_use == 'change_targets_momentum_based':
                momentum_window = data['parameters']['momentum_window']
                momentum_threshold = data['parameters']['momentum_threshold']
                z = data['parameters']['z']
                x, y = self.change_targets_momentum_based(df, long_price_targets, short_price_targets, momentum_window, momentum_threshold, z, open_price)
            elif method_to_use == 'change_targets_multi_layer':
                layer_count = data['parameters']['layer_count']
                scaling_factor = data['parameters']['scaling_factor']
                x, y = self.change_targets_multi_layer(open_price, percentage_cahange, long_price_targets, short_price_targets, layer_count, scaling_factor)
            elif method_to_use == 'change_targets_bayesian':
                prior_mean = data['parameters']['prior_mean']
                prior_std = data['parameters']['prior_std']
                x, y = self.change_targets_bayesian(df, open_price, long_price_targets, short_price_targets, prior_mean, prior_std, look_back)
            elif method_to_use == 'change_targets_elastic_band':
                elasticity = data['parameters']['elasticity']
                tension_threshold = data['parameters']['tension_threshold']
                x, y = self.change_targets_elastic_band(df, open_price, long_price_targets, short_price_targets, elasticity, tension_threshold, look_back)
            elif method_to_use == 'change_targets_proximity':
                proximity_threshold = data['parameters']['proximity_threshold']
                adjustment_factor = data['parameters']['adjustment_factor']
                x, y = self.change_targets_proximity(current_price, open_price, long_price_targets, short_price_targets, proximity_threshold, adjustment_factor)
            return x, y
        else:
            print("No method provided--targets not changed")
            return long_price_targets, short_price_targets

    def NOOH_KYNIGITO(self, df, targets, takeouts, leverage, look_back=5, print_statements=False, targets_change_info=None):
        if print_statements: print("begann")
        if print_statements: print(
            f"Parameters Used: LEVERAGE={leverage}, TARGETS={targets}, TAKEOUTS={takeouts}, PRINT_STATEMENTS={print_statements}")
        opened_hedge = False
        trading_amount = 100
        ltp1 = False
        ltp2 = False
        ltp3 = False
        ltp4 = False
        stp1 = False
        stp2 = False
        stp3 = False
        stp4 = False

        extreme_cases_counter = 0
        returns_to_open_counter = 0
        returns_to_1_counter = 0
        returns_to_2_counter = 0
        returns_to_3_counter = 0

        cases_counter = 0

        profits = 0

        for i in range(len(df)):
            if i == len(df) - 1:
                if print_statements: print("\tOut of prices, last trade isn't getting counted...")
                break
            current_price = df['close'].iloc[i]
            if i%look_back == 0 and opened_hedge:
                # print("Gonna call for a target change with method : {} and params : {}".format(targets_change_info['function'], targets_change_info['parameters']))
                # print(f'targets before change: {long_price_targets}, {short_price_targets}')

                if print_statements: print(f"Gonna call for a target change with method : {targets_change_info['function']} and params : {targets_change_info['parameters']}")
                long_price_targets, short_price_targets = self.change_targets(targets_change_info, long_price_targets, short_price_targets, self.avg_percentage_change(df, look_back), current_price, open_price, look_back, df)
                if print_statements: print("Targets changed to: \n\tLONG: {}\n\tSHORT: {}".format(long_price_targets, short_price_targets))
                # print(f"Targets changed to: \n\tLONG: {long_price_targets}\n\tSHORT: {short_price_targets}\n\n")
            if opened_hedge == False:
                if print_statements: print(f"Opening new position, {cases_counter}st/nd/rd/th position")
                if cases_counter > 0:
                    if print_statements: print("TOTAL TILL NOW: {}".format(profits))
                open_price = current_price
                #open_time = datetime.utcfromtimestamp(df['timestamp'].iloc[i] / 1000)

                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)

                if print_statements: print(f'\tTargets Configured with open price [{open_price}]'), print(
                    f'\t[LONG] {long_price_targets}'), print(f'\t[SHORT] {short_price_targets}')

                cases_counter += 1
                ltp1 = False
                ltp2 = False
                ltp3 = False
                ltp4 = False
                ltp5 = False
                stp1 = False
                stp2 = False
                stp3 = False
                stp4 = False
                stp5 = False
                long_amount = trading_amount
                short_amount = trading_amount
                opened_hedge = True
                hedge_profit = 0

            else:

                if current_price > open_price:

                    if stp1 == True:  # if returning from aan already winning short position, close
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        if print_statements: print(
                            "Returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                short_realizing,
                                long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                        hedge_profit += short_realizing + long_realizing  # log them

                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")

                        returns_to_open_counter += 1

                        opened_hedge = False  # we are about to close this trade
                        profits += hedge_profit
                        continue

                    if current_price <= long_price_targets[0]:  # 0]:
                        if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            if print_statements: print(
                                "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            if print_statements: print("Inner Hedge ended! stats:\n")
                            if print_statements: print("total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        # if ltp1 == False and toleration_check(long_price_targets[0]):
                        #     change_targets(0, 'LONG')

                    if current_price > long_price_targets[0] and current_price < long_price_targets[1]:  # register first target and check if second was achieved (eea close)

                        if ltp3 == True:  # and pnl<=7.5:  # eea close
                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            if print_statements: print(
                                "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))

                            if print_statements: print("Inner Hedge ended! stats:\n")
                            if print_statements: print("total: {}".format(hedge_profit))

                            if print_statements: print("==============\n")

                            returns_to_2_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            continue

                        if ltp1 == False:
                            ltp1 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * takeouts[0] / 100
                            long_amount = long_amount - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            if print_statements: print(
                                "Long target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100, long_realizing, long_amount))
                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if current_price > long_price_targets[1] and current_price < long_price_targets[2]:

                        if ltp4 == True:  # and pnl<=7.5:  # eea close

                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100

                            if print_statements: print(
                                "Long retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! stats:\n")
                            if print_statements: print("total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")

                            returns_to_3_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                long_amount = long_amount - takeouts[1] - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                if print_statements: print(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))

                                hedge_profit = hedge_profit + long_realizing
                                continue

                            else:
                                ltp2 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                    takeouts[1]) / 100

                                long_amount = long_amount - takeouts[
                                    1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                if print_statements: print(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing
                                continue



                    if current_price > long_price_targets[2] and current_price < long_price_targets[3]:
                        if ltp3 == False:  # we hit third long tp
                            if ltp2 == False:
                                if ltp1 == False:
                                    ltp3 = True  # target hit
                                    ltp2 = True
                                    ltp1 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[0]
                                    if print_statements: print(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))

                                    hedge_profit = hedge_profit + long_realizing

                                    continue
                                else:
                                    ltp2 = True
                                    ltp3 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1]
                                    if print_statements: print(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))
                                    hedge_profit = hedge_profit + long_realizing

                                    continue

                            else:

                                ltp3 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                    takeouts[2]) / 100
                                long_amount = long_amount - takeouts[2]

                                if print_statements: print(
                                    "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing
                                continue



                    if current_price >= long_price_targets[3] and current_price <= long_price_targets[4]:
                        if ltp4 == False:
                            ltp4 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * (takeouts[3]) / 100
                            long_amount = long_amount - takeouts[3]
                            if print_statements: print(
                                "Long target 4 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100, long_realizing, long_amount))
                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if current_price >= long_price_targets[4]:  # worst case, f it we roll failled miserably
                        ltp5 = True
                        if print_statements: print("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        if print_statements: print(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing

                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")
                        extreme_cases_counter += 1
                        opened_hedge = False
                        profits = profits + hedge_profit
                        continue

                if current_price < open_price:

                    if ltp1 == True:  # position has wins from long and eea closes us
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        if print_statements: print(
                            "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                short_realizing,
                                long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))

                        if print_statements: print("==============\n")

                        returns_to_open_counter += 1
                        profits += hedge_profit
                        opened_hedge = False  # we are about to close this trade
                        continue

                    if current_price > short_price_targets[0]:  # 0]: #TODO: it was < and was making big gs for some reason, changed to >=
                        if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            if print_statements: print(
                                "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))

                            if print_statements: print("==============\n")

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        # if stp1 == False and toleration_check(short_price_targets[0], 'SHORT'):
                        #     change_targets(0, 'SHORT')

                    if current_price < short_price_targets[0] and current_price > short_price_targets[1]:
                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            # we exit
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            if print_statements: print(
                                "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")
                            returns_to_2_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        if stp1 == False:
                            stp1 = True  # target hit
                            short_realizing = (open_price - current_price) / open_price * 100 * takeouts[0] / 100
                            short_amount = short_amount - takeouts[0]
                            if print_statements: print(
                                "Short target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (open_price - current_price) / open_price * 100, short_realizing, short_amount))
                            hedge_profit = hedge_profit + short_realizing
                            continue


                    if current_price < short_price_targets[1] and current_price > short_price_targets[2]:

                        if stp4 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            if print_statements: print(
                                "Short retraced to previous target (4->3), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")

                            returns_to_3_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                short_amount = short_amount - takeouts[1] - takeouts[0]
                                if print_statements: print(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue

                            else:
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[1]) / 100

                                short_amount = short_amount - takeouts[1]
                                if print_statements: print(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))

                                hedge_profit = hedge_profit + short_realizing
                                continue


                    if current_price < short_price_targets[2] and current_price > short_price_targets[3]:
                        if stp3 == False:  # we hit third long tp
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = (open_price - current_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[
                                        0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    if print_statements: print(
                                        "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (open_price - current_price) / open_price * 100,
                                            short_realizing,
                                            short_amount))
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                                else:
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = (open_price - current_price) / open_price * 100 * (
                                            takeouts[1] + takeouts[2]) / 100
                                    short_amount = short_amount - takeouts[2] - takeouts[1]
                                    if print_statements: print(
                                        "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (open_price - current_price) / open_price * 100,
                                            short_realizing,
                                            short_amount))
                                    hedge_profit = hedge_profit + short_realizing
                                    continue
                            else:

                                stp3 = True  # target hit

                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                    takeouts[2]) / 100
                                short_amount = short_amount - takeouts[2]
                                if print_statements: print(
                                    "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue


                    if current_price <= short_price_targets[3] and current_price >= short_price_targets[4]:
                        if stp4 == False:
                            stp4 = True  # target hit
                            short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[3]) / 100
                            short_amount = short_amount - takeouts[3]
                            if print_statements: print(
                                "Short target 4 hit with pnl {}, realized {}  and continued with {}".format(
                                    (open_price - current_price) / open_price * 100, short_realizing, short_amount))
                            # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl
                            hedge_profit = hedge_profit + short_realizing
                            continue


                    if current_price <= short_price_targets[3]:
                        stp5 = True
                        if print_statements: print("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        if print_statements: print(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing

                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")
                        extreme_cases_counter += 1
                        opened_hedge = False
                        profits = profits + hedge_profit
                        continue

        if print_statements:
            print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter,
                                                                                         cases_counter, (
                                                                                                 cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                         extreme_cases_counter / cases_counter * 100))

            print(
                f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, returns to 3rd tp {returns_to_3_counter}, extreme case: {extreme_cases_counter}")
            print(
                f"general cases %:\n returns to open: {returns_to_open_counter / cases_counter * 100}, return to first tp: {returns_to_1_counter / cases_counter * 100}, returns to second tp{returns_to_2_counter / cases_counter * 100}, returns to 3rd tp {returns_to_3_counter / cases_counter * 100},  extreme case: {extreme_cases_counter / cases_counter * 100}")

            print("after all: we got total profit of {}".format(profits))

            print("calculating total fees:\n")
            fee = self.fees * cases_counter * leverage
            print("total fees are: {}".format(fee))
            print("final profit = {}".format(profits - fee))

        gross = profits * leverage
        net = profits - self.fees
        avg_profit_per_trade = profits / cases_counter
        avg_trade_duration = 0
        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        statistics = {
            "cases": cases_counter,
            "extreme_cases": extreme_cases_counter,
            "returns_to_open": returns_to_open_counter,
            "returns_to_1": returns_to_1_counter,
            "returns_to_2": returns_to_2_counter,
            "returns_to_3": returns_to_3_counter,
        }
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics

    def NOOH4_KYNIGITO(self, df, targets, takeouts, leverage, look_back=5, print_statements=False, targets_change_info=None):
        if print_statements: print("begann")
        if print_statements: print(
            f"Parameters Used: LEVERAGE={leverage}, TARGETS={targets}, TAKEOUTS={takeouts}, PRINT_STATEMENTS={print_statements}")
        opened_hedge = False
        trading_amount = 100
        ltp1 = False
        ltp2 = False
        ltp3 = False
        stp1 = False
        stp2 = False
        stp3 = False


        extreme_cases_counter = 0
        returns_to_open_counter = 0
        returns_to_1_counter = 0
        returns_to_2_counter = 0
        cases_counter = 0
        profits = 0
        for i in range(len(df)):
            if i == len(df) - 1:
                if print_statements: print("\tOut of prices, last trade isn't getting counted...")
                break
            current_price = df['close'].iloc[i]
            if i%look_back == 0 and opened_hedge:
                # print("Gonna call for a target change with method : {} and params : {}".format(targets_change_info['function'], targets_change_info['parameters']))
                # print(f'targets before change: {long_price_targets}, {short_price_targets}')

                if print_statements: print(f"Gonna call for a target change with method : {targets_change_info['function']} and params : {targets_change_info['parameters']}")
                long_price_targets, short_price_targets = self.change_targets(targets_change_info, long_price_targets, short_price_targets, self.avg_percentage_change(df, look_back), current_price, open_price, look_back, df)
                if print_statements: print("Targets changed to: \n\tLONG: {}\n\tSHORT: {}".format(long_price_targets, short_price_targets))
                # print(f"Targets changed to: \n\tLONG: {long_price_targets}\n\tSHORT: {short_price_targets}\n\n")
            if opened_hedge == False:
                if print_statements: print(f"Opening new position, {cases_counter}st/nd/rd/th position")
                if cases_counter > 0:
                    if print_statements: print("TOTAL TILL NOW: {}".format(profits))
                open_price = current_price
                #open_time = datetime.utcfromtimestamp(df['timestamp'].iloc[i] / 1000)

                long_price_targets = list()
                short_price_targets = list()
                for target in targets:
                    long_price_targets.append(open_price + target * open_price / 100)
                    short_price_targets.append(open_price - target * open_price / 100)

                if print_statements: print(f'\tTargets Configured with open price [{open_price}]'), print(
                    f'\t[LONG] {long_price_targets}'), print(f'\t[SHORT] {short_price_targets}')

                cases_counter += 1
                ltp1 = False
                ltp2 = False
                ltp3 = False
                stp1 = False
                stp2 = False
                stp3 = False

                long_amount = trading_amount
                short_amount = trading_amount
                opened_hedge = True
                hedge_profit = 0

            else:

                if current_price > open_price:

                    if stp1 == True:  # if returning from aan already winning short position, close
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        if print_statements: print(
                            "Returning to long after a winning short position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                short_realizing,
                                long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                        hedge_profit += short_realizing + long_realizing  # log them

                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")

                        returns_to_open_counter += 1

                        opened_hedge = False  # we are about to close this trade
                        profits += hedge_profit
                        continue

                    if current_price <= long_price_targets[0]:  # 0]:
                        if ltp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            if print_statements: print(
                                "Long retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            if print_statements: print("Inner Hedge ended! stats:\n")
                            if print_statements: print("total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                    if current_price > long_price_targets[0] and current_price < long_price_targets[1]:  # register first target and check if second was achieved (eea close)

                        if ltp3 == True:  # and pnl<=7.5:  # eea close
                            # we exit
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them

                            if print_statements: print(
                                "Long retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))

                            if print_statements: print("Inner Hedge ended! stats:\n")
                            if print_statements: print("total: {}".format(hedge_profit))

                            if print_statements: print("==============\n")

                            returns_to_2_counter += 1

                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit

                            continue

                        if ltp1 == False:
                            ltp1 = True  # target hit
                            long_realizing = (current_price - open_price) / open_price * 100 * takeouts[0] / 100
                            long_amount = long_amount - takeouts[
                                0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                            if print_statements: print(
                                "Long target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (current_price - open_price) / open_price * 100, long_realizing, long_amount))
                            hedge_profit = hedge_profit + long_realizing
                            continue

                    if current_price > long_price_targets[1] and current_price < long_price_targets[2]:

                        if ltp2 == False:  # we hit second long tp
                            if ltp1 == False:
                                ltp1 = True
                                ltp2 = True
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                long_amount = long_amount - takeouts[1] - takeouts[
                                    0]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                if print_statements: print(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))

                                hedge_profit = hedge_profit + long_realizing
                                continue

                            else:
                                ltp2 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                    takeouts[1]) / 100

                                long_amount = long_amount - takeouts[
                                    1]  # reoved 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                if print_statements: print(
                                    "Long target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing
                                continue

                    if current_price > long_price_targets[2] and current_price < long_price_targets[3]:
                        if ltp3 == False:  # we hit third long tp
                            if ltp2 == False:
                                if ltp1 == False:
                                    ltp3 = True  # target hit
                                    ltp2 = True
                                    ltp1 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1] - takeouts[0]
                                    if print_statements: print(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))

                                    hedge_profit = hedge_profit + long_realizing

                                    continue
                                else:
                                    ltp2 = True
                                    ltp3 = True
                                    long_realizing = (current_price - open_price) / open_price * 100 * (
                                            takeouts[1] + takeouts[2]) / 100
                                    long_amount = long_amount - takeouts[2] - takeouts[1]
                                    if print_statements: print(
                                        "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (current_price - open_price) / open_price * 100,
                                            long_realizing,
                                            long_amount))
                                    hedge_profit = hedge_profit + long_realizing

                                    continue

                            else:

                                ltp3 = True  # target hit
                                long_realizing = (current_price - open_price) / open_price * 100 * (
                                    takeouts[2]) / 100
                                long_amount = long_amount - takeouts[2]

                                if print_statements: print(
                                    "Long target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (current_price - open_price) / open_price * 100,
                                        long_realizing,
                                        long_amount))
                                hedge_profit = hedge_profit + long_realizing
                                continue



                    if current_price >= long_price_targets[3]:
                        if print_statements: print("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        if print_statements: print(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")
                        extreme_cases_counter += 1
                        opened_hedge = False
                        profits = profits + hedge_profit

                if current_price < open_price:

                    if ltp1 == True:  # position has wins from long and eea closes us
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100

                        if print_statements: print(
                            "returning to short after a winning long position! Realized remaining short amount : {} and whole long {} (profits view)".format(
                                short_realizing,
                                long_realizing))  # TODO: EEA attribute could perhaps allow long to go on while above entry price

                        hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))

                        if print_statements: print("==============\n")

                        returns_to_open_counter += 1
                        profits += hedge_profit
                        opened_hedge = False  # we are about to close this trade
                        continue

                    if current_price > short_price_targets[0]:  # 0]: #TODO: it was < and was making big gs for some reason, changed to >=
                        if stp2 == True:  # eea close, means it had gotten further and returned to previous step
                            # we exit
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            if print_statements: print(
                                "Short retraced to previous target (2->1), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))

                            if print_statements: print("==============\n")

                            returns_to_1_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue


                    if current_price < short_price_targets[0] and current_price > short_price_targets[1]:
                        if stp3 == True:  # and pnl>=-7.5:  # eea close
                            # we exit
                            long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                            short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                            if print_statements: print(
                                "Short retraced to previous target (3->2), EEA closes the hedge. Realized {} from long and {} from short".format(
                                    long_realizing, short_realizing))
                            hedge_profit = hedge_profit + short_realizing + long_realizing  # log them
                            if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                            if print_statements: print("==============\n")
                            returns_to_2_counter += 1
                            opened_hedge = False  # set itto false, as we closed and it needs to open anew
                            profits += hedge_profit
                            continue

                        if stp1 == False:
                            stp1 = True  # target hit
                            short_realizing = (open_price - current_price) / open_price * 100 * takeouts[0] / 100
                            short_amount = short_amount - takeouts[0]
                            if print_statements: print(
                                "Short target 1 hit with pnl {}, realized {} and continued with {}".format(
                                    (open_price - current_price) / open_price * 100, short_realizing, short_amount))
                            hedge_profit = hedge_profit + short_realizing
                            continue


                    if current_price < short_price_targets[1] and current_price > short_price_targets[2]:
                        if stp2 == False:
                            if stp1 == False:
                                stp1 = True
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                        takeouts[0] + takeouts[1]) / 100
                                short_amount = short_amount - takeouts[1] - takeouts[0]
                                if print_statements: print(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue

                            else:
                                stp2 = True
                                short_realizing = (open_price - current_price) / open_price * 100 * (takeouts[1]) / 100

                                short_amount = short_amount - takeouts[1]
                                if print_statements: print(
                                    "Short target 2 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))

                                hedge_profit = hedge_profit + short_realizing
                                continue


                    if current_price < short_price_targets[2] and current_price > short_price_targets[3]:
                        if stp3 == False:  # we hit third long tp
                            if stp2 == False:
                                if stp1 == False:
                                    stp1 = True
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = (open_price - current_price) / open_price * 100 * (
                                            takeouts[0] + takeouts[1] + takeouts[2]) / 100
                                    short_amount = short_amount - takeouts[2] - takeouts[1] - takeouts[
                                        0]  # removed 1/4 of initial position, also that means 1/4 of the unrealized positive pnl

                                    if print_statements: print(
                                        "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (open_price - current_price) / open_price * 100,
                                            short_realizing,
                                            short_amount))
                                    hedge_profit = hedge_profit + short_realizing
                                    continue

                                else:
                                    stp2 = True
                                    stp3 = True  # target hit
                                    short_realizing = (open_price - current_price) / open_price * 100 * (
                                            takeouts[1] + takeouts[2]) / 100
                                    short_amount = short_amount - takeouts[2] - takeouts[1]
                                    if print_statements: print(
                                        "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                            (open_price - current_price) / open_price * 100,
                                            short_realizing,
                                            short_amount))
                                    hedge_profit = hedge_profit + short_realizing
                                    continue
                            else:

                                stp3 = True  # target hit

                                short_realizing = (open_price - current_price) / open_price * 100 * (
                                    takeouts[2]) / 100
                                short_amount = short_amount - takeouts[2]
                                if print_statements: print(
                                    "Short target 3 hit with pnl {}, realized {} and continued with {}".format(
                                        (open_price - current_price) / open_price * 100,
                                        short_realizing,
                                        short_amount))
                                hedge_profit = hedge_profit + short_realizing
                                continue


                    if current_price <= short_price_targets[3]:
                        if print_statements: print("\nWorst case scenario!")
                        long_realizing = (current_price - open_price) / open_price * 100 * long_amount / 100
                        short_realizing = (open_price - current_price) / open_price * 100 * short_amount / 100
                        if print_statements: print(
                            "fast realizing from long {} and from short {}".format(long_realizing, short_realizing))
                        hedge_profit = hedge_profit + long_realizing + short_realizing
                        if print_statements: print("Inner Hedge ended! total: {}".format(hedge_profit))
                        if print_statements: print("total: {}".format(hedge_profit))
                        if print_statements: print("==============\n")
                        extreme_cases_counter += 1
                        opened_hedge = False
                        profits = profits + hedge_profit
                        continue


        if print_statements:
            print("{} extreme cases out of {}. That means {} success and {} fail".format(extreme_cases_counter,
                                                                                         cases_counter, (
                                                                                                 cases_counter - extreme_cases_counter) / cases_counter * 100,
                                                                                         extreme_cases_counter / cases_counter * 100))
            print(
                f"general cases:\n returns to open: {returns_to_open_counter}, return to first tp: {returns_to_1_counter}, returns to second tp{returns_to_2_counter}, extreme case: {extreme_cases_counter}")
            print(
                f"general cases %:\n returns to open: {returns_to_open_counter / cases_counter * 100}, return to first tp: {returns_to_1_counter / cases_counter * 100}, returns to second tp{returns_to_2_counter / cases_counter * 100},  extreme case: {extreme_cases_counter / cases_counter * 100}")

            print("after all: we got total profit of {}".format(profits))

            print("calculating total fees:\n")
            fee = self.fees * cases_counter * leverage
            print("total fees are: {}".format(fee))
            print("final profit = {}".format(profits - fee))

        gross = profits * leverage
        net = profits - self.fees
        avg_profit_per_trade = profits / cases_counter
        avg_trade_duration = 0
        win_rate = (cases_counter - extreme_cases_counter) / cases_counter * 100
        statistics = {
            "cases": cases_counter,
            "extreme_cases": extreme_cases_counter,
            "returns_to_open": returns_to_open_counter,
            "returns_to_1": returns_to_1_counter,
            "returns_to_2": returns_to_2_counter,
        }
        return gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics



import json
# GENERAL DECLARATIONS
COIN = 'APT/USDT'
start_date = '2024-12-01 00:00:00'
start_date_ccxt = '2024-10-01T00:00:00Z'
end_date = '2024-12:31 00:00:00'
end_date_ccxt = '2025-01-01T00:00:00Z'
timeframe = '1m'
ANH = ANH_backTest(fees=0)
kynhgito = LarwseBrokolokoMouThaPaixoumeKynhgitoAmaMePiaseisThaSteilwGrammaElori(fees=0)
try:
    ohlcv_data = mdfc.get_ohlcv_data(COIN, start_date, end_date)
    df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
except Exception as e:
    exit(1)



# try:
#     exc = ccxt.binance()
#     util = utilities(exc)
#     ohlcv_data,_ = util.fetch_ohlcv(symbol=COIN, timeframe='1h', start_date=start_date_ccxt, end_date=end_date_ccxt)
#     df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
#     print('fetched')
# except Exception as e:
#     print(e)
#     exit(1)
# look_backs = [5,10,20,30,45,60,90,120,180]
# look_backs = [30,60,90,120]
# takeouts = []
# for combo in itertools.product([1, 2, 3, 4, 0], repeat=4):
#     if sum(combo) == 10.0:
#         takeouts.append(tuple(x * 10 for x in combo))
# profits = np.arange(0.25, 5, 0.75)
# targets = uiui.generate_combinations_GENERAL(profits, 0.49, n=4)
#
#
# print(f"Testing with {COIN} from {start_date} to {end_date} with timeframe {timeframe} --> with mode: change_targets_proximity")
# results=[]
# proximity_thresholds = [0.01,0.02,0.03,0.04,0.05,0.06]
# proximity_thresholds = [0.02,0.04,0.06]
# adjustment_factots = [0.05,0.1,0.15,0.2,0.25,0.3]
# adjustment_factots = [0.1,0.15,0.2,0.25,0.3]
#
# best_net = 0
# best_row =[]
# total_iterations = len(proximity_thresholds) * len(adjustment_factots) * len(takeouts)*len(targets)
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for look_back in look_backs:
#         for proximity_threshold in proximity_thresholds:
#             for adjustment_factor in adjustment_factots:
#                 for takeout in takeouts:
#                     for target in targets:
#                         target_change_functions_json = f'''
#                             {{
#                                 "function": "change_targets_proximity",
#                                 "parameters": {{
#                                     "proximity_threshold": {proximity_threshold},
#                                     "adjustment_factor": {adjustment_factor}
#                                 }}
#                             }}
#                         '''
#                         target_change_data = json.loads(target_change_functions_json)
#                         gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = kynhgito.NOOH4_KYNIGITO(
#                             df=df.copy(),
#                             targets=target,
#                             takeouts=takeout,
#                             leverage=1,
#                             look_back=look_back,
#                             print_statements=False,
#                             targets_change_info=target_change_data
#                         )
#                         results.append({
#                             'proximity_threshold': proximity_threshold,
#                             'adjustment_factor': adjustment_factor,
#                             'look_back': look_back,
#                             'takeouts': takeout,
#                             'targets': target,
#                             'gross': gross,
#                             'net': net,
#                             'cases_counter': cases_counter,
#                             'avg_profit_per_trade': avg_profit_per_trade,
#                             'win_rate': win_rate,
#                             'statistics': statistics
#                         })
#                         if net > best_net:
#                             best_net = net
#                             best_row = [proximity_threshold, adjustment_factor, takeout]
#                             print(f"New Best Net: {best_net}, avg_profit_per_trade: {avg_profit_per_trade}, cases: {cases_counter}")
#                         pbar.update(1)
# results_df = pd.DataFrame(results)
# results_df.to_csv('nooh_kinigito_proximity.csv', index=False)
# with open('nooh_kinigito_proximity.txt', 'w') as f:
#     f.write(results_df.to_string(index=False))
# results_df = pd.read_csv('nooh_kinigito_proximity.csv')
# sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
# print(top_results)
#
#
# print(f"Testing with {COIN} from {start_date} to {end_date} with timeframe {timeframe} --> with mode: bayesian")
# results = []
# prior_means = [0.0, 0.5, 1.5, 2.5]
# prior_stds = [1.0, 2.0, 0.5, 1.5, 2.5]
#
# best_net = 0
# best_row = []
# total_iterations = len(prior_means) * len(prior_stds) * len(takeouts) * len(targets)
# with tqdm(total=total_iterations, desc="Processing Combinations") as pbar:
#     for look_back in look_backs:
#         for prior_mean in prior_means:
#             for prior_std in prior_stds:
#                 for takeout in takeouts:
#                     for target in targets:
#                         target_change_functions_json = f'''
#                             {{
#                                 "function": "change_targets_bayesian",
#                                 "parameters": {{
#                                     "prior_mean": {prior_mean},
#                                     "prior_std": {prior_std}
#                                 }}
#                             }}
#                         '''
#                         target_change_data = json.loads(target_change_functions_json)
#                         gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = kynhgito.NOOH4_KYNIGITO(
#                             df=df.copy(),
#                             targets=target,
#                             takeouts=takeout,
#                             leverage=1,
#                             look_back=look_back,
#                             print_statements=False,
#                             targets_change_info=target_change_data
#                         )
#                         results.append({
#                             'prior_mean': prior_mean,
#                             'prior_std': prior_std,
#                             'look_back': look_back,
#                             'takeouts': takeout,
#                             'targets': target,
#                             'gross': gross,
#                             'net': net,
#                             'cases_counter': cases_counter,
#                             'avg_profit_per_trade': avg_profit_per_trade,
#                             'win_rate': win_rate,
#                             'statistics': statistics
#                         })
#                         if net > best_net:
#                             best_net = net
#                             best_row = [prior_mean, prior_std, takeout]
#                             print(f"New Best Net: {best_net}, avg_profit_per_trade: {avg_profit_per_trade}, cases: {cases_counter}")
#                         pbar.update(1)
# results_df = pd.DataFrame(results)
# results_df.to_csv('nooh_kinigito_bayesian.csv', index=False)
# with open('nooh_kinigito_bayesian.txt', 'w') as f:
#     f.write(results_df.to_string(index=False))
# results_df = pd.read_csv('nooh_kinigito_bayesian.csv')
# sorted_df = results_df.sort_values(by=['avg_profit_per_trade', 'net'], ascending=[False, False])
# top_results = sorted_df.head(20)
# print("Top Simulations Based on Average Profit Per Trade and Net Profit:")
# print(top_results)



#add rest
import ta
from ta import trend, momentum, volatility
print("started")



# Initialize variables macd macd_singal rsi atr sma
# initial_balance = 10000  # Starting balance
# balance = initial_balance
# position = None
# entry_price = 0
# stop_loss = 0
# take_profit = 0
# trade_log = []
#
# # Parameters
# sma_period = 20
# atr_period = 14
# risk_reward_ratio = 2
#
# # Iterate through the DataFrame
# with tqdm(total=len(df), desc="Processing Candles") as pbar:
#     for i in range(sma_period, len(df)):
#         pbar.update(1)
#
#         # Calculate indicators dynamically
#         df['SMA'] = df['close'].rolling(window=sma_period).mean()
#         df['MACD'] = ta.trend.macd(df['close'][:i])
#         df['MACD_signal'] = ta.trend.macd_signal(df['close'][:i])
#         df['RSI'] = ta.momentum.rsi(df['close'][:i])
#         df['ATR'] = ta.volatility.average_true_range(df['high'][:i], df['low'][:i], df['close'][:i], window=atr_period)
#
#         # Check for buy signal
#         if df['MACD'][i-1] > df['MACD_signal'][i-1] and df['RSI'][i-1] < 30 and df['close'][i-1] > df['SMA'][i-1] and position is None:
#             position = 'long'
#             entry_price = df['close'][i]
#             stop_loss = entry_price - df['ATR'][i-1]
#             take_profit = entry_price + (df['ATR'][i-1] * risk_reward_ratio)
#             trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#
#         # Check for sell signal
#         elif df['MACD'][i-1] < df['MACD_signal'][i-1] and df['RSI'][i-1] > 70 and df['close'][i-1] < df['SMA'][i-1] and position is None:
#             position = 'short'
#             entry_price = df['close'][i]
#             stop_loss = entry_price + df['ATR'][i-1]
#             take_profit = entry_price - (df['ATR'][i-1] * risk_reward_ratio)
#             trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
#
#         # Check if position should be closed
#         if position == 'long':
#             if df['close'][i] <= stop_loss or df['close'][i] >= take_profit:
#                 balance += (df['close'][i] - entry_price)
#                 trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#                 close_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#                 print(f"we are currently at {close_time.strftime('%Y-%m-%d %H:%M:%S')}")
#         elif position == 'short':
#             if df['close'][i] >= stop_loss or df['close'][i] <= take_profit:
#                 balance += (entry_price - df['close'][i])
#                 trade_log.append({'Type': 'Buy', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#                 close_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#                 print(f"we are currently at {close_time.strftime('%Y-%m-%d %H:%M:%S')}")
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")


# Initialize variables
# initial_balance = 10000  # Starting balance
# balance = initial_balance
# position = None
# entry_price = 0
# stop_loss = 0
# take_profit = 0
# trade_log = []
#
# # Parameters
# sma_short = 4
# sma_mid = 9
# sma_long = 18
# sma_main = 100
# kama_period = 25
#
# # Calculate indicators
# df['SMA_short'] = df['close'].rolling(window=sma_short).mean()
# df['SMA_mid'] = df['close'].rolling(window=sma_mid).mean()
# df['SMA_long'] = df['close'].rolling(window=sma_long).mean()
# df['SMA_main'] = df['close'].rolling(window=sma_main).mean()
# df['KAMA'] = ta.momentum.kama(df['close'], window=kama_period, pow1=2, pow2=30)
#
# with tqdm(total=len(df), desc="Processing Candles") as pbar:
# # Iterate through the DataFrame
#     for i in range(max(sma_long, sma_main, kama_period), len(df)):
#         pbar.update(1)
#         # Check for entry condition (long)
#         if (df['SMA_short'][i] > df['SMA_mid'][i] and
#                 df['SMA_mid'][i] > df['SMA_long'][i] and
#                 df['close'][i] > df['SMA_main'][i] and
#                 df['close'][i] > df['KAMA'][i] and
#                 position is None):
#             position = 'long'
#             open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#             print(f"we open currently at {open_time}")
#             entry_price = df['close'][i]
#             stop_loss = entry_price * 0.98  # Example: 2% stop loss
#             take_profit = entry_price * 1.05  # Example: 5% take profit
#             trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#
#         # Check for exit condition
#         if position == 'long':
#             if (df['SMA_short'][i] < df['SMA_mid'][i] or
#                     df['close'][i] <= stop_loss or
#                     df['close'][i] >= take_profit):
#                 # Update balance and log trade
#                 balance += (df['close'][i] - entry_price)
#                 trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")







# # Initialize variables
# initial_balance = 10000  # Starting balance
# balance = initial_balance
# position = None
# entry_price = 0
# stop_loss = 0
# take_profit = 0
# trade_log = []
#
# # Parameters
# atr_period = 14
# atr_multiplier = 2
#
# # Calculate indicators
# df['ATR'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=atr_period)
#
# # Iterate through the DataFrame
# with tqdm(total=len(df), desc="Processing Candles") as pbar:
#     for i in range(1, len(df)):
#         # Calculate price change
#         pbar.update(1)
#         price_change = df['close'][i] - df['close'][i - 1]
#
#         # Calculate thresholds
#         volatility_threshold = df['ATR'][i] * atr_multiplier
#
#         # Check for long entry
#         if price_change > volatility_threshold and position is None:
#             position = 'long'
#             open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#             print(f"we open currently at {open_time}")
#             entry_price = df['close'][i]
#             stop_loss = entry_price - df['ATR'][i]  # Example: ATR-based stop loss
#             take_profit = entry_price + (df['ATR'][i] * 2)  # Example: 2x ATR take profit
#             trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#
#         # Check for short entry
#         elif price_change < -volatility_threshold and position is None:
#             position = 'short'
#             open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#             print(f"we open currently at {open_time}")
#             entry_price = df['close'][i]
#             stop_loss = entry_price + df['ATR'][i]  # Example: ATR-based stop loss
#             take_profit = entry_price - (df['ATR'][i] * 2)  # Example: 2x ATR take profit
#             trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
#
#         # Check for long position exit
#         if position == 'long':
#             if df['close'][i] <= stop_loss or df['close'][i] >= take_profit:
#                 balance += (df['close'][i] - entry_price)
#                 trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#
#         # Check for short position exit
#         elif position == 'short':
#             if df['close'][i] >= stop_loss or df['close'][i] <= take_profit:
#                 balance += (entry_price - df['close'][i])
#                 trade_log.append({'Type': 'Buy', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")


# Initialize variables --usefull!!!!
# initial_balance = 10000  # Starting balance
# balance = initial_balance
# position = None
# entry_price = 0
# trade_log = []
#
# # Parameters
# linreg_length = 55
# hma_period = 400
# band_multiplier = -0.02
#
#
# # Calculate Linear Regression Line
# def calculate_linear_regression(series, window):
#     return series.rolling(window=window).apply(
#         lambda x: np.polyval(np.polyfit(range(len(x)), x, 1), len(x) - 1), raw=True)
#
#
# df['linreg'] = calculate_linear_regression(df['close'], linreg_length)
#
# # Calculate the Lower Band (Band2)
# df['band2'] = df['linreg'] * (1 + band_multiplier)
#
#
# # Calculate Hull Moving Average (HMA)
# def hull_moving_average(series, period):
#     wma_half = series.rolling(window=int(period / 2)).mean()
#     wma_full = series.rolling(window=period).mean()
#     raw_hma = 2 * wma_half - wma_full
#     return raw_hma.rolling(window=int(np.sqrt(period))).mean()
#
#
# df['HMA'] = hull_moving_average(df['close'], hma_period)
#
# # Backtesting
# with tqdm(total=len(df), desc="Processing Candles") as pbar:
#     for i in range(max(linreg_length, hma_period), len(df)):
#         pbar.update(1)
#         # Entry Condition: Long position
#         if df['close'][i] < df['band2'][i] and df['HMA'][i] < df['close'][i] and position is None:
#             position = 'long'
#             open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#             print(f"we open currently at {open_time}")
#             entry_price = df['close'][i]
#             trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#
#         # Exit Condition: Close long position
#         elif position == 'long' and df['close'][i] > df['linreg'][i]:
#             balance += (df['close'][i] - entry_price)  # Update balance with profit/loss
#             trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#             position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")

















# Initialize variables
# initial_balance = 10000  # Starting balance
# balance = initial_balance
# position = None
# entry_price = 0
# trade_log = []
#
# # Parameters
# sma_period = 100
# body_multiplier = 3.0
#
# # Calculate candle body lengths
# df['body_length'] = abs(df['close'] - df['open'])
#
# # Calculate the 100-period SMA of body lengths
# df['SMA_body_length'] = df['body_length'].rolling(window=sma_period).mean()
#
# # Calculate the threshold value for entry
# df['threshold'] = df['SMA_body_length'] * body_multiplier
#
# # Backtesting
# with tqdm(total=len(df), desc="Processing Candles") as pbar:
#     for i in range(sma_period, len(df)):
#         pbar.update(1)
#         # Entry Condition: Long position
#         if df['body_length'][i] > df['threshold'][i] and position is None:
#             position = 'long'
#             entry_price = df['close'][i]
#             trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#
#         # Exit Condition: Close long position
#         if position == 'long' and df['close'][i] > df['open'][i]:
#             balance += (df['close'][i] - entry_price)  # Update balance with profit/loss
#             trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#             position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")








# short_ema_period = 2
# long_ema_period = 20
# bull_power_sma_period = 15
# sell_level = 1.0  # Adjustable level for Bull Power
#
# # Initialize variables
# initial_balance = 10000
# balance = initial_balance
# position = None
# entry_price = 0
# trade_log = []
#
# # Calculate EMAs
# df['EMA_2'] = df['close'].ewm(span=short_ema_period, adjust=False).mean()
# df['EMA_20'] = df['close'].ewm(span=long_ema_period, adjust=False).mean()
#
# # Calculate Bull Power
# df['Bull_Power'] = df['high'] - df['close'].rolling(window=bull_power_sma_period).mean()
#
# # Backtesting
# for i in range(max(long_ema_period, bull_power_sma_period), len(df)):
#     # Entry Condition: Long position
#     if (
#         df['close'][i] > df['EMA_2'][i]
#         and df['close'][i] > df['EMA_20'][i]
#         and df['Bull_Power'][i] > sell_level
#         and position is None
#     ):
#         position = 'long'
#         open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#         print(f"we open currently at {open_time}")
#         entry_price = df['close'][i]
#         trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance, 'Index': i})
#
#     # Entry Condition: Short position
#     if (
#         df['close'][i] < df['EMA_2'][i]
#         and df['close'][i] < df['EMA_20'][i]
#         and df['Bull_Power'][i] < -sell_level
#         and position is None
#     ):
#         position = 'short'
#         open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#         print(f"we open currently at {open_time}")
#         entry_price = df['close'][i]
#         trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance, 'Index': i})
#
#     # Exit Condition
#     if position == 'long' and (
#         df['close'][i] <= df['EMA_2'][i] or df['close'][i] <= df['EMA_20'][i] or df['Bull_Power'][i] <= sell_level
#     ):
#         balance += (df['close'][i] - entry_price)  # Update balance with profit/loss
#         trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance, 'Index': i})
#         position = None
#
#     if position == 'short' and (
#         df['close'][i] >= df['EMA_2'][i] or df['close'][i] >= df['EMA_20'][i] or df['Bull_Power'][i] >= -sell_level
#     ):
#         balance += (entry_price - df['close'][i])  # Update balance with profit/loss
#         trade_log.append({'Type': 'Buy', 'Price': df['close'][i], 'Balance': balance, 'Index': i})
#         position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")





# Parameters
# sma_period = 200
# rsi_period = 2
# rsi_entry_threshold = 40
# rsi_exit_threshold = 60
# sma_exit_threshold = 0.3
#
# # Initialize variables
# initial_balance = 10000
# balance = initial_balance
# position = None
# entry_price = 0
# trade_log = []
#
# # Calculate indicators
# df['SMA_200'] = df['close'].rolling(window=sma_period).mean()
# df['RSI_2'] = ta.momentum.rsi(df['close'], window=rsi_period)
#
# # Backtesting
# for i in range(sma_period, len(df)):
#     # Entry Condition: Trend-following
#     if df['close'][i] > df['SMA_200'][i] and position is None:
#         position = 'long'
#         open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#         print(f"we open currently at {open_time}")
#         entry_price = df['close'][i]
#         trade_log.append({'Type': 'Buy (Trend)', 'Price': entry_price, 'Balance': balance, 'Index': i})
#
#     # Entry Condition: Mean reversion
#     elif df['RSI_2'][i] < rsi_entry_threshold and position is None:
#         position = 'long'
#         open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#         print(f"we open currently at {open_time}")
#         entry_price = df['close'][i]
#         trade_log.append({'Type': 'Buy (Reversion)', 'Price': entry_price, 'Balance': balance, 'Index': i})
#
#     # Exit Condition: Trend-following
#     if position == 'long' and df['close'][i] < df['SMA_200'][i] * sma_exit_threshold:
#         balance += (df['close'][i] - entry_price)  # Update balance with profit/loss
#         trade_log.append({'Type': 'Sell (Trend Exit)', 'Price': df['close'][i], 'Balance': balance, 'Index': i})
#         position = None
#
#     # Exit Condition: Mean reversion
#     if position == 'long' and df['RSI_2'][i] > rsi_exit_threshold:
#         balance += (df['close'][i] - entry_price)  # Update balance with profit/loss
#         trade_log.append({'Type': 'Sell (Reversion Exit)', 'Price': df['close'][i], 'Balance': balance, 'Index': i})
#         position = None
#
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
#
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")




# Parameters
# ema_period = 100
# atr_period = 14
# rsi_period = 2
# atr_multiplier = 2
# scaling_factor = 0.618
# initial_balance = 10000
# 
# # Initialize variables
# balance = initial_balance
# position = None
# entry_price = 0
# stop_loss = 0
# take_profit = 0
# trade_log = []
# 
# # Calculate indicators
# df['EMA_100'] = ta.trend.ema_indicator(df['close'], window=ema_period)
# df['ATR'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=atr_period)
# df['RSI_2'] = ta.momentum.rsi(df['close'], window=rsi_period)
# 
# # Backtesting
# for i in range(ema_period, len(df)):
#     current_close = df['close'][i]
#     atr = df['ATR'][i]
#     rsi = df['RSI_2'][i]
#     ema = df['EMA_100'][i]
#     prev_high = max(df['high'][i-1:i])
#     prev_low = min(df['low'][i-1:i])
# 
#     # Entry Condition: Long
#     if current_close > ema and current_close > prev_high + atr * atr_multiplier and rsi < 75 and position is None:
#         position = 'long'
#         entry_price = current_close
#         stop_loss = entry_price - atr
#         take_profit = entry_price + atr * atr_multiplier
#         trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance, 'Index': i})
# 
#     # Entry Condition: Short
#     elif current_close < ema and current_close < prev_low - atr * atr_multiplier and rsi > 25 and position is None:
#         position = 'short'
#         entry_price = current_close
#         stop_loss = entry_price + atr
#         take_profit = entry_price - atr * atr_multiplier
#         trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance, 'Index': i})
# 
#     # Exit Condition: Long
#     if position == 'long' and (current_close < stop_loss or rsi > 80):
#         balance += (current_close - entry_price)
#         trade_log.append({'Type': 'Sell', 'Price': current_close, 'Balance': balance, 'Index': i})
#         position = None
# 
#     # Exit Condition: Short
#     if position == 'short' and (current_close > stop_loss or rsi < 20):
#         balance += (entry_price - current_close)
#         trade_log.append({'Type': 'Buy', 'Price': current_close, 'Balance': balance, 'Index': i})
#         position = None
# 
# # Convert trade log to DataFrame
# trade_log_df = pd.DataFrame(trade_log)
# 
# # Print the trade log and final balance
# print(trade_log_df)
# print(f"Final Balance: {balance}")










#
# def fibonacci_retracement_levels(df):
#     max_price = df['close'].max()
#     min_price = df['close'].min()
#     diff = max_price - min_price
#
#     levels = {
#         '0%': min_price,
#         '23.6%': min_price + 0.236 * diff,
#         '38.2%': min_price + 0.382 * diff,
#         '50%': min_price + 0.5 * diff,
#         '61.8%': min_price + 0.618 * diff,
#         '78.6%': min_price + 0.786 * diff,
#         '100%': max_price
#     }
#     return levels
#
# # Backtest strategy
# def backtest_fibonacci(df):
#     print(f"len of df is {len(df)}")
#     fib_levels = fibonacci_retracement_levels(df)
#     balance = 100
#     position = None
#     entry_price = 0
#     trade_log = []
#
#     for i in range(1, len(df)):
#         if position is None:
#             if df['close'][i] <= fib_levels['38.2%']:
#                 position = 'long'
#                 open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#                 print(f"we open currently at {open_time}")
#                 entry_price = df['close'][i]
#                 trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#             elif df['close'][i] >= fib_levels['61.8%']:
#                 position = 'short'
#                 open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
#                 print(f"we open currently at {open_time}")
#                 entry_price = df['close'][i]
#                 trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
#         elif position == 'long':
#             if df['close'][i] >= fib_levels['61.8%']:
#                 balance += (df['close'][i] - entry_price)/entry_price*100
#                 trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#         elif position == 'short':
#             if df['close'][i] <= fib_levels['38.2%']:
#                 balance += (entry_price - df['close'][i])/entry_price*100
#                 trade_log.append({'Type': 'Buy', 'Price': df['close'][i], 'Balance': balance})
#                 position = None
#
#     trade_log_df = pd.DataFrame(trade_log)
#     return trade_log_df, balance
#
# trade_log_df, final_balance = backtest_fibonacci(df)
# print(trade_log_df)
# print(f"Final Balance: {final_balance}")



# Identify potential Elliott Wave patterns
# def identify_elliott_wave(df):
#     waves = []
#     for i in range(1, len(df) - 1):
#         if df['close'][i] > df['close'][i - 1] and df['close'][i] > df['close'][i + 1]:
#             waves.append(('Peak', df['close'][i], i))
#         elif df['close'][i] < df['close'][i - 1] and df['close'][i] < df['close'][i + 1]:
#             waves.append(('Trough', df['close'][i], i))
#     return waves
#
# # Backtest strategy
# def backtest_elliott_wave(df):
#     waves = identify_elliott_wave(df)
#     balance = 10000
#     position = None
#     entry_price = 0
#     trade_log = []
#
#     for wave in waves:
#         if position is None:
#             if wave[0] == 'Trough':
#                 position = 'long'
#                 entry_price = wave[1]
#                 trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#             elif wave[0] == 'Peak':
#                 position = 'short'
#                 entry_price = wave[1]
#                 trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
#         elif position == 'long':
#             if wave[0] == 'Peak':
#                 balance += (wave[1] - entry_price)
#                 trade_log.append({'Type': 'Sell', 'Price': wave[1], 'Balance': balance})
#                 position = None
#         elif position == 'short':
#             if wave[0] == 'Trough':
#                 balance += (entry_price - wave[1])
#                 trade_log.append({'Type': 'Buy', 'Price': wave[1], 'Balance': balance})
#                 position = None
#
#     trade_log_df = pd.DataFrame(trade_log)
#     return trade_log_df, balance
#
# trade_log_df, final_balance = backtest_elliott_wave(df)
# print(trade_log_df)
# print(f"Final Balance: {final_balance}")



# Calculate Fibonacci retracement levels
def fibonacci_retracement_levels(df):
    max_price = df['close'].max()
    min_price = df['close'].min()
    diff = max_price - min_price

    levels = {
        '0%': min_price,
        '23.6%': min_price + 0.236 * diff,
        '38.2%': min_price + 0.382 * diff,
        '50%': min_price + 0.5 * diff,
        '61.8%': min_price + 0.618 * diff,
        '78.6%': min_price + 0.786 * diff,
        '100%': max_price
    }
    return levels

# Backtest strategy with stop-loss
def backtest_fibonacci_with_stoploss(df):
    print(f"len of df is {len(df)}")
    fib_levels = fibonacci_retracement_levels(df)
    balance = 100
    position = None
    entry_price = 0
    trade_log = []

    for i in range(1, len(df)):
        if position is None:
            if df['close'][i] <= fib_levels['38.2%']:
                position = 'long'
                # open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
                # print(f"we open currently at {open_time}")
                entry_price = df['close'][i]
                stop_loss = fib_levels['23.6%']
                trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
            elif df['close'][i] >= fib_levels['61.8%']:
                position = 'short'
                # open_time = datetime.utcfromtimestamp(df['timestamp'][i] / 1000)
                # print(f"we open currently at {open_time}")
                entry_price = df['close'][i]
                stop_loss = fib_levels['78.6%']
                trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
        elif position == 'long':
            if df['close'][i] >= fib_levels['61.8%'] or df['close'][i] <= stop_loss:
                balance += (df['close'][i] - entry_price) / entry_price * 100
                trade_log.append({'Type': 'Sell', 'Price': df['close'][i], 'Balance': balance})
                position = None
        elif position == 'short':
            if df['close'][i] <= fib_levels['38.2%'] or df['close'][i] >= stop_loss:
                balance += (entry_price - df['close'][i]) / entry_price * 100
                trade_log.append({'Type': 'Buy', 'Price': df['close'][i], 'Balance': balance})
                position = None

    trade_log_df = pd.DataFrame(trade_log)
    return trade_log_df, balance

trade_log_df, final_balance = backtest_fibonacci_with_stoploss(df)
print(trade_log_df)
print(f"Final Balance: {final_balance}")

# Calculate Fibonacci retracement levels
# def fibonacci_retracement_levels(df):
#     max_price = df['close'].max()
#     min_price = df['close'].min()
#     diff = max_price - min_price
#
#     levels = {
#         '0%': min_price,
#         '23.6%': min_price + 0.236 * diff,
#         '38.2%': min_price + 0.382 * diff,
#         '50%': min_price + 0.5 * diff,
#         '61.8%': min_price + 0.618 * diff,
#         '78.6%': min_price + 0.786 * diff,
#         '100%': max_price
#     }
#     return levels
#
# # Identify potential Elliott Wave patterns
# def identify_elliott_wave(df):
#     waves = []
#     for i in range(1, len(df) - 1):
#         if df['close'][i] > df['close'][i - 1] and df['close'][i] > df['close'][i + 1]:
#             waves.append(('Peak', df['close'][i], i))
#         elif df['close'][i] < df['close'][i - 1] and df['close'][i] < df['close'][i + 1]:
#             waves.append(('Trough', df['close'][i], i))
#     print(f"returning  {len(waves)} waves")
#     return waves
#
# # Backtest strategy
# def backtest_combined(df):
#     fib_levels = fibonacci_retracement_levels(df)
#     waves = identify_elliott_wave(df)
#     balance = 100
#     position = None
#     entry_price = 0
#     trade_log = []
#
#     for wave in waves:
#         if position is None:
#             if wave[0] == 'Trough' and df['close'][wave[2]] <= fib_levels['38.2%']:
#                 position = 'long'
#                 entry_price = wave[1]
#                 trade_log.append({'Type': 'Buy', 'Price': entry_price, 'Balance': balance})
#             elif wave[0] == 'Peak' and df['close'][wave[2]] >= fib_levels['61.8%']:
#                 position = 'short'
#                 entry_price = wave[1]
#                 trade_log.append({'Type': 'Sell', 'Price': entry_price, 'Balance': balance})
#         elif position == 'long':
#             if wave[0] == 'Peak' and df['close'][wave[2]] >= fib_levels['61.8%']:
#                 balance += (wave[1] - entry_price)/entry_price * 100
#                 trade_log.append({'Type': 'Sell', 'Price': wave[1], 'Balance': balance})
#                 position = None
#         elif position == 'short':
#             if wave[0] == 'Trough' and df['close'][wave[2]] <= fib_levels['38.2%']:
#                 balance += (entry_price - wave[1])/entry_price * 100
#                 trade_log.append({'Type': 'Buy', 'Price': wave[1], 'Balance': balance})
#                 position = None
#
#     trade_log_df = pd.DataFrame(trade_log)
#     return trade_log_df, balance
#
# trade_log_df, final_balance = backtest_combined(df)
# print(trade_log_df)
# print(len(trade_log_df))
# print(f"Final Balance: {final_balance}")
#


# TARGETS = (1.0, 1.5, 3.0, 4.5, 5.0)
# TAKEOUTS = (40, 30, 10, 10, 10)# (40, 30, 20, 10, 0)
# print(f'Fetched total {len(df)} candles')
# print("Best combinations for enh eea static 5 NOOH applied:")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = ANH.ENH_EEA_static_5_NOOH(df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, print_statements=False)
# print(f"Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")

# # JSON array of target change functions
# target_change_functions_json = '''
# [
#     {
#         "function": "change_targets_weighted_decay",
#         "parameters": {
#             "alpha": 0.5,
#             "z": 5
#         }
#     },
#     {
#         "function": "change_targets_adaptive_tolerance",
#         "parameters": {
#             "beta": 1.5,
#             "z": 5
#         }
#     },
#     {
#         "function": "change_targets_energy_cost",
#         "parameters": {
#             "k": 0.01,
#             "energy_threshold": 1.0
#         }
#     },
#     {
#         "function": "change_targets_momentum_based",
#         "parameters": {
#             "momentum_window": 5,
#             "momentum_threshold": 0.1,
#             "z": 5
#         }
#     },
#     {
#         "function": "change_targets_multi_layer",
#         "parameters": {
#             "layer_count": 3,
#             "scaling_factor": 2
#         }
#     },
#     {
#         "function": "change_targets_bayesian",
#         "parameters": {
#             "prior_mean": 0.0,
#             "prior_std": 1.0
#         }
#     },
#     {
#         "function": "change_targets_elastic_band",
#         "parameters": {
#             "elasticity": 0.2,
#             "tension_threshold": 0.05
#         }
#     },
#     {
#         "function": "change_targets_proximity",
#         "parameters": {
#             "proximity_threshold": 0.02,
#             "adjustment_factor": 0.1
#         }
#     }
# ]
# '''

# Parse the JSON array
# target_change_functions_json ='''{
#         "function": "change_targets_proximity",
#         "parameters": {
#             "proximity_threshold": 0.06,
#             "adjustment_factor": 0.1
#         }
#     }'''
# data = json.loads(target_change_functions_json)

# Run the kynhgito NOOH for each target change function
# for target_change_info in target_change_functions:
# print(f"\nRunning NOOH_KYNIGITO with function: {data['function']}")
# gross, net, cases_counter, avg_profit_per_trade, avg_trade_duration, win_rate, statistics = kynhgito.NOOH_KYNIGITO(
#     df=df.copy(),
#     targets=TARGETS,
#     takeouts=TAKEOUTS,
#     leverage=1,
#     look_back=10,
#     print_statements=False,
#     targets_change_info=data
# )
# print(f"Function: {data['function']}, Gross: {gross}, Net: {net}, Cases Counter: {cases_counter}, Average Profit Per Trade: {avg_profit_per_trade}, Average Trade Duration: {avg_trade_duration}, Win Rate: {win_rate}, Statistics: {statistics}")
