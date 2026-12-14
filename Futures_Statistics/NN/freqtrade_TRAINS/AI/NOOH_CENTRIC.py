# --- Do not remove these libs ---
from freqtrade.strategy.interface import IStrategy
from pandas import DataFrame
from freqtrade.strategy import IntParameter, DecimalParameter, CategoricalParameter
import numpy as np
import talib as ta
# --------------------------------

class NOOHAdaptiveHedgingAI(IStrategy):
    """
    Adaptive Hedging Strategy with AI:
    - Dynamically adjusts `look_back`, `central_area`, and `takeouts` using AI predictions.
    - Learns from historical data using a wide range of indicators.
    """

    # Default timeframe for the strategy
    timeframe = "1m"

    # AI parameter ranges for training
    look_back = IntParameter(30, 120, default=60, space="buy")
    central_area = IntParameter(20, 80, default=60, space="buy")
    takeouts = CategoricalParameter(
        [(40, 20, 20, 20), (25, 25, 25, 25), (30, 30, 20, 20), (50, 30, 10, 10), (40, 30, 20, 10)],
        default=(25, 25, 25, 25), space="buy"
    )

    # Set these attributes to focus on net profit optimization
    sell_profit_only = True
    ignore_roi_if_buy_signal = True

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Define features for AI model training.
        """
        # Core price features
        dataframe["volatility"] = dataframe["high"] - dataframe["low"]
        dataframe["price_change"] = dataframe["close"].pct_change()
        dataframe["volume_change"] = dataframe["volume"].pct_change()

        # Rolling statistics
        dataframe["rolling_mean"] = dataframe["close"].rolling(window=14).mean()
        dataframe["rolling_std"] = dataframe["close"].rolling(window=14).std()

        # Additional indicators
        dataframe["price_momentum"] = dataframe["close"] - dataframe["close"].shift(14)
        dataframe["rolling_max"] = dataframe["high"].rolling(window=14).max()
        dataframe["rolling_min"] = dataframe["low"].rolling(window=14).min()
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        dataframe["macd"], dataframe["macd_signal"], dataframe["macd_hist"] = ta.MACD(dataframe)
        dataframe["ema_50"] = ta.EMA(dataframe, timeperiod=50)
        dataframe["ema_200"] = ta.EMA(dataframe, timeperiod=200)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Define entry conditions using AI-predicted parameters.
        """
        # AI predictions for parameters
        dataframe["ai_look_back"] = self.ai_predict(dataframe, "look_back")
        dataframe["ai_central_area"] = self.ai_predict(dataframe, "central_area")
        dataframe["ai_takeouts"] = self.ai_predict(dataframe, "takeouts")

        dataframe["open_hedge"] = 0  # Initialize column
        dataframe["step"] = np.nan
        dataframe["targets"] = None

        for index in range(len(dataframe)):
            look_back = int(dataframe["ai_look_back"].iloc[index])
            central_area = dataframe["ai_central_area"].iloc[index]
            takeouts = eval(dataframe["ai_takeouts"].iloc[index])  # Convert to list

            if index < look_back:
                continue  # Skip if not enough data for the look-back period

            # Define look-back window
            last_rows = dataframe.iloc[index - look_back:index]

            # Calculate price range
            highest = last_rows["high"].max()
            lowest = last_rows["low"].min()
            total_range = highest - lowest

            # Calculate central area bounds
            lower_bound = lowest + total_range * (1 - central_area / 100) / 2
            upper_bound = highest - total_range * (1 - central_area / 100) / 2

            # Check if current price is within the central zone
            current_price = dataframe["close"].iloc[index]
            in_central_zone = lower_bound <= current_price <= upper_bound

            if in_central_zone:
                # Calculate distance to extremes
                distance_to_lowest = (current_price - lowest) / current_price * 100
                distance_to_highest = (highest - current_price) / current_price * 100

                # Step size: max of distances
                step = max(distance_to_lowest, distance_to_highest)

                # Calculate target levels
                targets = [step * t for t in range(1, len(takeouts) + 1)]

                # Store targets for analysis
                dataframe.loc[index, "step"] = step
                dataframe.loc[index, "targets"] = str(targets)
                dataframe.loc[index, "open_hedge"] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Define exit conditions using AI predictions.
        """
        dataframe["close_hedge"] = 0  # Initialize column
        dataframe["net_profit"] = 0  # Initialize column for net profit

        for index in range(len(dataframe)):
            if dataframe["open_hedge"].iloc[index] == 1:
                # Retrieve stored targets
                step = dataframe["step"].iloc[index]
                targets = eval(dataframe["targets"].iloc[index])  # Convert string back to list
                takeouts = eval(dataframe["ai_takeouts"].iloc[index])  # Convert string back to list
                open_price = dataframe["close"].iloc[index]

                # Define long and short targets
                long_targets = [open_price + (t * open_price / 100) for t in targets]
                short_targets = [open_price - (t * open_price / 100) for t in targets]

                # Track realized amounts
                long_realized = [False] * len(long_targets)
                short_realized = [False] * len(short_targets)
                net_profit = 0

                for i in range(index, len(dataframe)):
                    current_price = dataframe["close"].iloc[i]

                    # Check for long targets
                    for j in range(len(long_targets)):
                        if current_price >= long_targets[j] and not long_realized[j]:
                            net_profit += (long_targets[j] - open_price) * (takeouts[j] / 100)
                            long_realized[j] = True

                    # Check for short targets
                    for j in range(len(short_targets)):
                        if current_price <= short_targets[j] and not short_realized[j]:
                            net_profit += (open_price - short_targets[j]) * (takeouts[j] / 100)
                            short_realized[j] = True

                    # Close hedge if returning to open price or previous target
                    if (any(long_realized) and current_price <= open_price) or \
                       (any(short_realized) and current_price >= open_price):
                        dataframe.loc[i, "close_hedge"] = 1
                        dataframe.loc[i, "net_profit"] = net_profit
                        break

                    for j in range(1, len(long_targets)):
                        if long_realized[j] and current_price <= long_targets[j - 1]:
                            dataframe.loc[i, "close_hedge"] = 1
                            dataframe.loc[i, "net_profit"] = net_profit
                            break

                    for j in range(1, len(short_targets)):
                        if short_realized[j] and current_price >= short_targets[j - 1]:
                            dataframe.loc[i, "close_hedge"] = 1
                            dataframe.loc[i, "net_profit"] = net_profit
                            break

        return dataframe

    def custom_stoploss(self, pair: str, trade: "Trade", current_time: "datetime", current_rate: float,
                        current_profit: float, **kwargs) -> float:
        """
        Custom stoploss logic to maximize net profit.
        """
        return 1  # No stoploss, let the strategy handle exits

    def custom_sell(self, pair: str, trade: "Trade", current_time: "datetime", current_rate: float,
                    current_profit: float, **kwargs) -> bool:
        """
        Custom sell logic to maximize net profit.
        """
        return False  # No custom sell logic, let the strategy handle exits