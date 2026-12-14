import numpy as np
import pandas as pd
import tqdm
from ta.trend import ADXIndicator
from ta.volatility import BollingerBands
from ta.momentum import RSIIndicator
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import  ANH_backTest
from Futures_Statistics.Tests.BackTesting.PureTA import poor_nesto_hedge as pnh
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
ANH = ANH_backTest()

def detect_market_condition(df, lookback=50, adx_threshold=25, bb_width_threshold=0.01, rsi_range=(40, 60)):
    """
    Identifies whether the market is ranging or trending based on:
    - ADX (Trend Strength)
    - Bollinger Band Width (Volatility)
    - RSI Range Behavior (Sideways Movement)

    Returns: 'range' or 'trend'
    """
    df = df.copy()
    # Compute indicators
    df['adx'] = ADXIndicator(df['high'], df['low'], df['close'], window=lookback).adx()
    bb = BollingerBands(df['close'], window=lookback, window_dev=2)
    df['bb_width'] = (bb.bollinger_hband() - bb.bollinger_lband()) / df['close']
    df['rsi'] = RSIIndicator(df['close'], window=lookback).rsi()

    # Get latest values
    latest_adx = df['adx'].iloc[-1]
    latest_bb_width = df['bb_width'].iloc[-1]
    latest_rsi = df['rsi'].iloc[-1]

    # Determine market condition
    is_ranging = (latest_adx < adx_threshold) and (latest_bb_width < bb_width_threshold) and (
                rsi_range[0] <= latest_rsi <= rsi_range[1])
    return 'range' if is_ranging else 'trend'


def adaptive_trading_strategy(df, takeouts, look_back=60, adx_threshold=25, bb_width_threshold=0.01, rsi_range=(40, 60), central_area=60, stop_loss_pct=1,
                              target_pct=4):
    """
    Uses hedge trading if range, and breakout hedge if trend.
    """
    total = []
    end_index = look_back
    start_index=look_back

    while end_index < len(df):

        market_condition = detect_market_condition(df, look_back, adx_threshold, bb_width_threshold, rsi_range)

        start_index = end_index
        if market_condition == 'range':
            # print("Market is ranging → Using NOOH Hedge Strategy")
            profits, end_index = ANH.NOOH_auto_adjsuted_SUS_CENTRIC_ONE_SESSION(df=df, current_i=start_index, how_many_targets=3, takeouts=takeouts, look_back=look_back, central_area=central_area)
        else:
            # print("Market is trending → Using Breakout Hedge Strategy")
            profits, end_index = pnh.poor_nesto_hedge_one_session(df, start_index, sl=-stop_loss_pct,tp=target_pct)

        total.append({
            'hedge_type': 'NOOH' if market_condition == 'range' else 'Breakout',
            'net': profits,
            'trade_duration': end_index - start_index,
        })
    if len(total) == 0:
        return 0, 0, 0, 0
    total = pd.DataFrame(total)
    total_net = total['net'].sum()
    total_trades = len(total)
    avg_net = total['net'].mean()
    win_rate = len(total[total['net'] > 0]) / total_trades
    return total_net, total_trades, avg_net, win_rate


def optimize_hedge_strategy(df):
    total = []
    lookback_values = [ 300, 600, 24*60]  # Different lookback periods
    adx_thresholds = [10, 20]  # ADX values to determine trend strength
    bb_width_thresholds = [0.01, 0.02, 0.03]  # Bollinger Band Width thresholds
    rsi_ranges = [(25, 75), (20, 80)]  # RSI Overbought/Oversold ranges
    central_areas = [25]  # Different central zone percentages
    breakout_stoplosses = [1]  # Stop-loss percentages for breakout hedge
    breakout_targets = [4]  # Target percentages for breakout hedge
    takeouts = [30,30,40]
    best_result = None
    best_performance = -np.inf
    pbar = tqdm.tqdm(total=len(lookback_values) * len(adx_thresholds) * len(bb_width_thresholds) * len(rsi_ranges) * len(central_areas) * len(breakout_stoplosses) * len(breakout_targets),desc='Optimizing Hedge Strategy')
    for lookback in lookback_values:
        for adx_threshold in adx_thresholds:
            for bb_width_threshold in bb_width_thresholds:
                for rsi_range in rsi_ranges:
                    for central_area in central_areas:
                        for stoploss in breakout_stoplosses:
                            for target in breakout_targets:
                                pbar.update(1)
                                total_net, total_trades, avg_net, win_rate = adaptive_trading_strategy(df, takeouts, look_back=lookback, adx_threshold=adx_threshold,
                                                          bb_width_threshold=bb_width_threshold, rsi_range=rsi_range, central_area=central_area,
                                                          stop_loss_pct=stoploss,
                                                          target_pct=target)
                                current_result = {
                                        'lookback': lookback,
                                        'adx_threshold': adx_threshold,
                                        'bb_width_threshold': bb_width_threshold,
                                        'rsi_range': rsi_range,
                                        'central_area': central_area,
                                        'breakout_stoploss': stoploss,
                                        'breakout_target': target,
                                        'profit': total_net,
                                        'trades': total_trades,
                                        'avg_net': avg_net,
                                        'win_rate': win_rate
                                    }
                                total.append(current_result)
                                if total_net > best_performance:
                                    best_performance = total_net
                                    print(f'New best performance: {best_performance}')


    total = pd.DataFrame(total)
    total.to_csv('hedge_strategy_optimization_results.csv', index=False)

df = mdfc.get_ohlcv_data('ADA/USDT',  '2024-06-01 00:00:00', '2025-02-27 00:00:00')
print(df.head())
optimize_hedge_strategy(df)
