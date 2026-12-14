from Futures_Statistics.Services.EVA01.predictive_approaches.MonteCarlo import MonteCarloCollection_NOTEXECUTABLE as mc

mc.backtest_with_parsar("2024-08-01T00:00:00Z", 1, 'BTCUSDT', 'BTC/USDT', past_hours=6, timeframe='1m')
mc.backtest_with_parsar_applied("2024-08-01T00:00:00Z", 1, 'BTCUSDT', 'BTC/USDT', past_hours=6, timeframe='1m')
#mc.backtest_same_exchange("2024-08-25T00:00:00Z", 1, 'BTCUSDT', 'BTC/USDT', past_hours=6, timeframe='1m')