from Futures_Statistics.Services.KServices import K_trading_grem_consistency_check as kfc
from Futures_Statistics.Wrappers import printc, show_framework_status
show_framework_status()

#---------------------------------------------------------------------------------------------------------------
rolling_config = {
        #model test config --fix them nesto
        'FEATURES_USED': ['close_mean', 'price_change_mean', 'price_change_std', 'macd', 'atr', 'vwap'],
        'AT_LEAST_PROFIT_THRESHOLD': 0.5,
        'CHANGING_THRESHOLD': 0.125,
        'CLOSE_CONDITION': 'on_eventual',
        'DEPTH':8,
        'LOOK_BACK': 180,
        'STOP-LOSS': 4,


        #model config
        'MODEL_ATTRIBUTE': 'predictive',
        'NORMALIZED_FEATURES': True,
        'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
        'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
        'ROLLING_TRAIN_DEBUG': True,
        'CUMULATIVE_TRAIN': True,
        'ANALYSIS_INTERVAL': (1, 'day'),
        'UPDATE_INTERVAL': (3, 'month'),
        'GENERAL_RANGE': ('2023-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
        'COIN': 'APT/USDT',
        'name': 'netor_trad_combination_default'
    }
#first rolling tests!!!
intervals = [
        # (True, 12, 'month', 1, 'month'),
        # (True, 12, 'month', 2, 'month'),
        # (True, 12, 'month', 3, 'month'),
        # (True, 12, 'month', 4, 'month'),

        (True, 10, 'month', 1, 'month'),
        (True, 10, 'month', 2, 'month'),
        (True, 10, 'month', 3, 'month'),
        (True, 10, 'month', 4, 'month'),

        (True, 7, 'month', 1, 'month'),
        (True, 7, 'month', 2, 'month'),
        (True, 7, 'month', 3, 'month'),
        (True, 7, 'month', 4, 'month'),

        (True, 3, 'month', 1, 'month'),
        (True, 3, 'month', 3, 'week'),
        (True, 3, 'month', 2, 'week'),
        (True, 3, 'month', 1, 'week'),

        (True, 1, 'month', 1, 'week'),
        (True, 1, 'month', 4, 'day'),
        (True, 1, 'month', 2, 'day'),
        (True, 1, 'month', 1, 'day')
    ]
# Create configurations for each interval
configs = []
for i, interval in enumerate(intervals):
    config = rolling_config.copy()
    config['USING_ROLLING_TRAIN'] = interval
    config['name'] = f"rolling_combination_{i + 1}"
    configs.append(config)

printc("Starting rolling train tests...", color='green')
for config in configs:
    printc(f"Running test for configuration: {config['name']}", color='green')
    kfc.main(configuration=config)

#---------------------------------------------------------------------------------------------------------------
#now cumulative tests
intervals = [
    (1, 'month'),
    (2, 'month'),
    (3, 'month'),
    (4, 'month'),
    (1, 'week'),
    (2, 'week'),
    (3, 'week'),
    (4, 'week'),
    (1, 'day'),
    (2, 'day'),
    (3, 'day'),
    (4, 'day'),
    ]
base_config = {
    # model test config --fix them nesto
    'FEATURES_USED': ['close_mean', 'price_change_mean', 'price_change_std', 'macd', 'atr', 'vwap'],
        'AT_LEAST_PROFIT_THRESHOLD': 0.5,
        'CHANGING_THRESHOLD': 0.125,
        'CLOSE_CONDITION': 'on_eventual',
        'DEPTH':8,
        'LOOK_BACK': 180,
        'STOP-LOSS': 4,

    # model config
    'MODEL_ATTRIBUTE': 'predictive',
    'NORMALIZED_FEATURES': True,
    'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
    'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
    'ROLLING_TRAIN_DEBUG': False,
    'CUMULATIVE_TRAIN': False,
    'ANALYSIS_INTERVAL': (1, 'day'),
    'UPDATE_INTERVAL': (3, 'month'),
    'GENERAL_RANGE': ('2024-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
    'COIN': 'APT/USDT',
    'name': 'netor_trad_combination_default'
}
configs = []
for i, interval in enumerate(intervals):
    config = base_config.copy()
    config['UPDATE_INTERVAL'] = interval
    config['name'] = f"base_combination_{i + 1}"
    configs.append(config)

printc("Starting base train tests...", color='green')
for config in configs:
    printc(f"Running test for configuration: {config['name']}", color='green')
    kfc.main(configuration=config)

# ---------------------------------------------------------------------------------------------------------------
# now cumulative tests
intervals = [
    (1, 'month'),
    (2, 'month'),
    (3, 'month'),
    (4, 'month'),
    (1, 'week'),
    (2, 'week'),
    (3, 'week'),
    (4, 'week'),
    (1, 'day'),
    (2, 'day'),
    (3, 'day'),
    (4, 'day'),
]
cumu_config = {
    # model test config --fix them nesto
'FEATURES_USED': ['close_mean', 'price_change_mean', 'price_change_std', 'macd', 'atr', 'vwap'],
        'AT_LEAST_PROFIT_THRESHOLD': 0.5,
        'CHANGING_THRESHOLD': 0.125,
        'CLOSE_CONDITION': 'on_eventual',
        'DEPTH':8,
        'LOOK_BACK': 180,
        'STOP-LOSS': 4,

    # model config
    'MODEL_ATTRIBUTE': 'predictive',
    'NORMALIZED_FEATURES': True,
    'USING_EXTRA_TRAINED_MODEL': (False, 'empty_data'),
    'USING_ROLLING_TRAIN': (False, 10, 'month', 2, 'month'),
    'ROLLING_TRAIN_DEBUG': False,
    'CUMULATIVE_TRAIN': True,
    'ANALYSIS_INTERVAL': (1, 'day'),
    'UPDATE_INTERVAL': (3, 'month'),
    'GENERAL_RANGE': ('2024-01-01T00:00:00Z', '2025-01-31T00:00:00Z'),
    'COIN': 'APT/USDT',
    'name': 'netor_trad_combination_default'
}

configs = []
for i, interval in enumerate(intervals):
    config = cumu_config.copy()
    config['UPDATE_INTERVAL'] = interval
    config['name'] = f"cumu_combination_{i + 1}"
    configs.append(config)

printc("Starting cumulative train tests...", color='green')
for config in configs:
    printc(f"Running test for configuration: {config['name']}", color='green')
    kfc.main(configuration=config)

