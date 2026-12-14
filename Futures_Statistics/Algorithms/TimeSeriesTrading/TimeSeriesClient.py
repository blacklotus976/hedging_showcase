import pmdarima as pm
import matplotlib.pyplot as plt
import pandas as pd
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities
import ccxt
from datetime import datetime, timedelta
from datetime import datetime, timezone

now = pd.to_datetime('now', utc=True)  # Update the current time

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Algorithms.TimeSeriesTrading import ArimaParameterOptimizer as APO


log_file = "ARIMA_BACKTEST_RESULT.txt"
def create_trade_log_file(filename, comment):
    # Create or overwrite the log file with the header
    with open(filename, 'w') as file:
        file.write("Comment: "+comment+'\n\n\n')
        file.write("number | start | end | candles used (1m timeframe) | last_real_price (entry price) | forecast time (1m timeframe) | forecast price | forecast error | actual price | simulated profit -- actual - last real --no fees  |  comment\n")
        file.write("----------------------------------------------------------------------------------------\n")
def add_forecast(filename, number, start, end, candles_used, last_real_price, forecast_time, forecast_price, forecast_error, actual_price, simulated_profit, comment):
    with open(filename, 'a') as file:
        file.write(f"{number} | {start} | {end} | {candles_used} | {last_real_price} | {forecast_time} | {forecast_price} | {forecast_error}% | {actual_price} | {simulated_profit}% | {comment}\n")




class TimeSeriesClient:
    def __init__(self, p, q, testMode='adf', max_p=3, max_q=3, m=1, error_action='ignore', suppress_warnings=True, stepwise=True, exchange='binance'):
        self.p = p
        self.q = q
        self.testMode = testMode
        self.max_p = max_p
        self.max_q = max_q
        self.m = m
        self.error_action = error_action
        self.suppress_warnings = suppress_warnings
        self.stepwise = stepwise
        exchange_class = getattr(ccxt, exchange)
        exchange = exchange_class({
            'enableRateLimit': True,  # required by the Manual
        })
        self.data_retrieval = utilities(exchange)

    """The following 3 functions should be moved in some service or utilities class."""
    def add_minutes_to_date_ymdhmz(self, date_str, minutes):
        """
        Adds minutes to a given date string and returns the new date string.
        """
        date = pd.to_datetime(date_str, utc=True)
        new_date = date + timedelta(minutes=minutes)
        return new_date.strftime('%Y-%m-%dT%H:%M:%SZ')
    def add_minutes_to_date(self, date, minutes):
        # Check if `date` is a string or a Timestamp
        if isinstance(date, str):
            # Convert string to Timestamp
            date = pd.to_datetime(date, utc=True)

        # Add minutes to the Timestamp
        new_date = date + pd.Timedelta(minutes=minutes)
        return new_date

    def is_past_date(self, date):
        now = pd.to_datetime('now', utc=True)
        return now > pd.to_datetime(date, utc=True)

    def is_past_another_date(self, since, till):
        now = pd.to_datetime('now', utc=True)
        return now > pd.to_datetime(till, utc=True) and pd.to_datetime(since, utc=True) <= pd.to_datetime(now, utc=True)

    """
    Parameter -> role
        data ->  required, it's the dataset on which the timeseries gets applied
        coin -> required for printing purposes
        forecast_timeframe -> by default min, you can change it to hour
        forecast -> by default 30 minutes/hours, you can change it to nay integer
        mode -> sets the output:
            dev_forecast -> returns just numbers, is used for later functions
            all -> summary, graphs and forecast
            explanatory -> summary, graphs
            graphs -> graphs only
            forecast -> forecast only    
            summary -> summary only   
    DEV's Note: the prediction depends solely on the data, feed it current data nad it will make a current prediction,
    feed it with past data that end in the past and it will make a forecast about how things have already gone, I use it so in later functions 
    """

    def arima(self, data, coin, forecast_timeframe='min', forecast=30, mode='all'):
        try:
            data = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            data['timestamp'] = pd.to_datetime(data['timestamp'], unit='ms')
            data.set_index('timestamp', inplace=True)
            data.sort_index(inplace=True)
            data = data['close']
            #data = ( data['open'] + data['close'])/2
            print(len(data))
            """initialize model according to parameters"""
            model = pm.auto_arima(data, start_p=self.p, start_q=self.q,
                                  test=self.testMode,  # use adftest to find optimal 'd'
                                  max_p=self.max_p, max_q=self.max_q,  # maximum p and q
                                  m=self.m,  # frequency of series
                                  d=None,  # let model determine 'd'
                                  seasonal=False,  # No Seasonality
                                  start_P=0,
                                  D=0,
                                  trace=True,
                                  error_action=self.error_action,
                                  suppress_warnings=self.suppress_warnings,
                                  stepwise=self.stepwise)
            if mode == 'all':
                print(model.summary())

                model.plot_diagnostics(figsize=(7, 5))
                plt.show()

                # Forecast
                if forecast_timeframe == 'min':
                    n_periods = forecast
                    fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                    index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]

                    # make series for plotting purpose
                    fc_series = pd.Series(fc, index=index_of_fc)
                    lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                    upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                    # Plot
                    plt.figure(figsize=(10, 5))
                    plt.plot(data, label='Observed')
                    plt.plot(fc_series, color='darkgreen', label='Forecast')
                    plt.fill_between(lower_series.index,
                                     lower_series,
                                     upper_series,
                                     color='k', alpha=.15)
                    plt.legend()
                    plt.title(f"{coin} Price Forecast for Next {forecast} Minutes")
                    plt.show()

                    forecasted_prices = list()

                    # Print the price estimation for the next 10 minutes
                    print(f"Forecast for Next {forecast} Minutes")
                    for i, (time, price) in enumerate(fc_series.items()):
                        print(f"Minute {i + 1} ({time}): {price} USDT")
                        forecasted_prices.append(price)

                    print(f"Highest forecast in next {forecast/60} hours: {max(forecasted_prices)}")
                    print(f"Lowest forecast in next {forecast/60} hours: {min(forecasted_prices)}")

                    return forecasted_prices, max(forecasted_prices), min(forecasted_prices), forecasted_prices[len(forecasted_prices)-1]


                elif forecast_timeframe == 'hour':

                    n_periods = forecast*60
                    fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                    index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]

                    # make series for plotting purpose
                    fc_series = pd.Series(fc, index=index_of_fc)
                    lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                    upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                    # Plot
                    plt.figure(figsize=(10, 5))
                    plt.plot(data, label='Observed')
                    plt.plot(fc_series, color='darkgreen', label='Forecast')
                    plt.fill_between(lower_series.index,
                                     lower_series,
                                     upper_series,
                                     color='k', alpha=.15)
                    plt.legend()
                    plt.title(f"{coin} Price Forecast for Next {forecast} hours")
                    plt.show()

                    forecasted_prices = list()
                    # Print the price estimation for the next 10 minutes
                    print(f"Forecast for Next {forecast} hours --in 1m timeframe --hard view")
                    for i, (time, price) in enumerate(fc_series.items()):
                        print(f"Minute {i + 1} ({time}): {price} USDT")
                        forecasted_prices.append(price)

                    print(f"Highest forecast in next {forecast} hours: {max(forecasted_prices)}")
                    print(f"Lowest forecast in next {forecast} hours: {min(forecasted_prices)}")

                    return forecasted_prices, max(forecasted_prices), min(forecasted_prices), forecasted_prices[len(forecasted_prices)-1]

                else:
                    exit("Bad forecast_timeframe parameter --supports only 'min' or 'hour' as parameter")
            elif mode == 'explanatory':
                print(model.summary())
                model.plot_diagnostics(figsize=(7, 5))
                plt.show()
                return None
            elif mode == 'summary':
                print(model.summary())
                return None
            elif mode == 'graphs':
                model.plot_diagnostics(figsize=(7, 5))
                plt.show()
                return None
            elif mode == 'forecast':
                # Forecast
                if forecast_timeframe == 'min':
                    n_periods = forecast
                    fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                    index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]

                    # make series for plotting purpose
                    fc_series = pd.Series(fc, index=index_of_fc)
                    lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                    upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                    # Plot
                    plt.figure(figsize=(10, 5))
                    plt.plot(data, label='Observed')
                    plt.plot(fc_series, color='darkgreen', label='Forecast')
                    plt.fill_between(lower_series.index,
                                     lower_series,
                                     upper_series,
                                     color='k', alpha=.15)
                    plt.legend()
                    plt.title(f"{coin} Price Forecast for Next {forecast} Minutes")
                    plt.show()

                    forecasted_prices = list()

                    # Print the price estimation for the next 10 minutes
                    print(f"Forecast for Next {forecast} Minutes")
                    for i, (time, price) in enumerate(fc_series.items()):
                        print(f"Minute {i + 1} ({time}): {price} USDT")
                        forecasted_prices.append(price)

                    print(f"Highest forecast in next {forecast} hours: {max(forecasted_prices)}")
                    print(f"Lowest forecast in next {forecast} hours: {min(forecasted_prices)}")

                    return forecasted_prices, max(forecasted_prices), min(forecasted_prices), forecasted_prices[len(forecasted_prices)-1]
                elif forecast_timeframe == 'hour':

                    n_periods = forecast * 60
                    fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                    index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]

                    # make series for plotting purpose
                    fc_series = pd.Series(fc, index=index_of_fc)
                    lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                    upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                    # Plot
                    plt.figure(figsize=(10, 5))
                    plt.plot(data, label='Observed')
                    plt.plot(fc_series, color='darkgreen', label='Forecast')
                    plt.fill_between(lower_series.index,
                                     lower_series,
                                     upper_series,
                                     color='k', alpha=.15)
                    plt.legend()
                    plt.title(f"{coin} Price Forecast for Next {forecast} hours")
                    plt.show()

                    forecasted_prices = list()
                    # Print the price estimation for the next 10 minutes
                    print(f"Forecast for Next {forecast} hours --in 1m timeframe --hard view")
                    for i, (time, price) in enumerate(fc_series.items()):
                        print(f"Minute {i + 1} ({time}): {price} USDT")
                        forecasted_prices.append(price)

                    print(f"Highest forecast in next {forecast} hours: {max(forecasted_prices)}")
                    print(f"Lowest forecast in next {forecast} hours: {min(forecasted_prices)}")

                    return forecasted_prices, max(forecasted_prices), min(forecasted_prices)

                else:
                    exit("Bad forecast_timeframe parameter --supports only 'min' or 'hour' as parameter")


            elif mode =='dev_forecast':
                    print("devarima mentioned")
                    # Forecast
                    if forecast_timeframe == 'min':
                        n_periods = forecast
                        fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                        index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]


                        # make series for plotting purpose
                        fc_series = pd.Series(fc, index=index_of_fc)
                        lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                        upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                        forecasted_prices = list()


                        for i, (time, price) in enumerate(fc_series.items()):
                            forecasted_prices.append(price)
                        print(f"devarima returning: {forecasted_prices} { max(forecasted_prices)} { min(forecasted_prices)} { forecasted_prices[len(forecasted_prices)-1]}")
                        return forecasted_prices, max(forecasted_prices), min(forecasted_prices), forecasted_prices[len(forecasted_prices)-1]
                    elif forecast_timeframe == 'hours':
                        n_periods = forecast
                        fc, confint = model.predict(n_periods=n_periods, return_conf_int=True)
                        index_of_fc = pd.date_range(start=data.index[-1], periods=n_periods + 1, freq='min')[1:]

                        # make series for plotting purpose
                        fc_series = pd.Series(fc, index=index_of_fc)
                        lower_series = pd.Series(confint[:, 0], index=index_of_fc)
                        upper_series = pd.Series(confint[:, 1], index=index_of_fc)

                        forecasted_prices = list()
                        # Print the price estimation for the next 10 minutes
                        #print(f"Forecast for Next {forecast} hours --in 1m timeframe --hard view")
                        for i, (time, price) in enumerate(fc_series.items()):
                            # print(f"Minute {i + 1} ({time}): {price} USDT")
                            forecasted_prices.append(price)

                        # print(f"Highest forecast in next {forecast} hours: {max(forecasted_prices)}")
                        # print(f"Lowest forecast in next {forecast} hours: {min(forecasted_prices)}")

                        return forecasted_prices, max(forecasted_prices), min(forecasted_prices), forecasted_prices[
                            len(forecasted_prices) - 1]

        except Exception as e:
            print(f"ARIMA model fitting/prediction failed: {e}")
            return [None], None, None, None


    """
    Parameter -> role
        coin -> required, coin to use (to collect data)
        gap ->  required, time gap (in minutes) after the end of each forecast
        since -> required, since when to check
        data_minutes -> how many minute candles to use for the series' calculations 
        till -> optional, till when to check
        forecast -> optional, by default 30, how many minutes to forecast   
        toleration -> optional, by default 1.5, how many times the forecast minutes to tolerate Verspaetung in hitting forecasted price     
    DEV's Note: the function calls the above one for forecasting. It then checks if that forecast was met or not.
    """

    def arima_backTest(self, coin, gap, since, data_minutes, till=None, forecast=30, toleration=2):
        temp_since = since

        # Initialize logging
        create_trade_log_file(log_file,
                              f"ARIMA forecast backTest results, from {since} to {till}, gap {gap} minutes and forecasting {forecast} minutes, all that on coin {coin}")

        # if gap < forecast:
        #     exit(
        #         "Gap (interval) between continuous checks can't be less than forecast --raises conflicts --please retry with different params")

        # Convert `since` and `till` to datetime objects
        since = pd.to_datetime(since, utc=True)
        if till is not None:
            till = pd.to_datetime(till, utc=True)

        now = pd.to_datetime('now', utc=True)
        counter = -1
        while True:
            counter += 1
            if till is not None and now >= till:
                print("Program terminated, reached the 'till' date.")
                break
            if now >= since:
                start = since
                temp_start = temp_since
                temp_end = self.add_minutes_to_date_ymdhmz(temp_since, data_minutes)
                end = self.add_minutes_to_date(since, data_minutes)
                end_of_forecast = self.add_minutes_to_date(end, round(forecast * toleration))
                temp_end_of_forecast = self.add_minutes_to_date_ymdhmz(temp_end, round(forecast * toleration))

                if end_of_forecast > now:
                    print("Program closing, reason: reached current time. View results in your .txt file")
                    break

                print(f"\n\nChecking ARIMA from {start} till {end}\n\n")
                data_for_analysis_pd, data_for_analysis = self.data_retrieval.fetch_ohlcv(coin, '1m', temp_start, temp_end)

                if len(data_for_analysis_pd) < data_minutes:
                    print(
                        f"Insufficient data for analysis. Required: {data_minutes}, Available: {len(data_for_analysis)}")
                    since = self.add_minutes_to_date(end_of_forecast, gap)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap)
                    print(f"Updated 'since' to {since}")
                    continue

                forecasted_prices, max_forecast, min_forecast, last_forecasted_price = self.arima(
                    data=data_for_analysis_pd,
                    coin=coin,
                    forecast_timeframe='min',
                    forecast=forecast,
                    mode='dev_forecast'
                )

                same = True
                for i in range(len(forecasted_prices)-1):
                    if forecasted_prices[i] != forecasted_prices[i+1]:
                        same = False
                        break
                if same == True:
                    comment = "flat, holds no value"
                else:
                    comment = "normal forecasting"

                if last_forecasted_price is None or last_forecasted_price == 'nan' or pd.isna(last_forecasted_price):
                    print("Forecast failed, continuing to next")
                    since = self.add_minutes_to_date(end_of_forecast, gap)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap)
                    print(f"Updated 'since' to {since}")
                    continue

                print("Getting current price")
                current_price = data_for_analysis_pd.iloc[-1]['close']  # Assuming 'close' is the correct field

                pos = 'long' if last_forecasted_price > current_price else 'short'
                actual_data, actual_data_no_panda = self.data_retrieval.fetch_ohlcv(coin, '1m', temp_end, temp_end_of_forecast)
                target_hit = False

                for candle in actual_data_no_panda:
                    t, o, h, l, c, v = candle
                    if pos == 'long' and h > max_forecast:
                        pnl = (max_forecast - current_price) / current_price * 100
                        target_hit = True
                        break
                    elif pos == 'short' and l < min_forecast:
                        pnl = -(min_forecast - current_price) / current_price * 100
                        target_hit = True
                        break

                if target_hit:
                    if pos == 'long':
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     max_forecast, 0, h, pnl, comment)
                    else:
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     min_forecast, 0, l, pnl, comment)
                else:
                    for candle in actual_data_no_panda:
                        t, o, h, l, c, v = candle
                        if pos == 'long' and h > last_forecasted_price:
                            pnl = (last_forecasted_price - current_price) / current_price * 100
                            target_hit = True
                            break
                        elif pos == 'short' and l < last_forecasted_price:
                            pnl = -(last_forecasted_price - current_price) / current_price * 100
                            target_hit = True
                            break

                    if target_hit:
                        if pos == 'long':
                            add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                         last_forecasted_price, 0, h, pnl, comment)
                        else:
                            add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                         last_forecasted_price, 0, l, pnl, comment)
                    else:
                        close_price = actual_data.iloc[-1]['close']
                        pnl = (close_price - current_price) / current_price * 100 if pos == 'long' else -(
                                    close_price - current_price) / current_price * 100
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     last_forecasted_price,
                                     (close_price - last_forecasted_price) / last_forecasted_price * 100, close_price,
                                     pnl, comment)

                # Update dates for the next iteration
                since = self.add_minutes_to_date(end_of_forecast, gap)
                temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap)
                print(f"Updated 'since' to {since}")


    """SAME AS ABOVE BUT FOR HOURS --TO MERGE WITH ABOVE BY ADDING PARAMETER TIME_CONTROL"""
    def arima_backTest_hourly(self, coin, gap, since, data_hours, till=None, forecast=10, toleration=2):
        temp_since = since

        # Initialize logging
        create_trade_log_file(log_file,
                              f"ARIMA forecast backTest results, from {since} to {till}, gap {gap} hours and forecasting {forecast} hours, all that on coin {coin}")

        # if gap < forecast:
        #     exit(
        #         "Gap (interval) between continuous checks can't be less than forecast --raises conflicts --please retry with different params")

        # Convert `since` and `till` to datetime objects
        since = pd.to_datetime(since, utc=True)
        if till is not None:
            till = pd.to_datetime(till, utc=True)

        now = pd.to_datetime('now', utc=True)
        counter = -1
        while True:
            counter += 1
            if till is not None and now >= till:
                print("Program terminated, reached the 'till' date.")
                break
            if now >= since:
                start = since
                temp_start = temp_since
                temp_end = self.add_minutes_to_date_ymdhmz(temp_since, data_hours*60)
                end = self.add_minutes_to_date(since, data_hours*60)
                end_of_forecast = self.add_minutes_to_date(end, round(forecast*60*toleration))
                temp_end_of_forecast = self.add_minutes_to_date_ymdhmz(temp_end, round(forecast * 60 * toleration))

                if end_of_forecast > now:
                    print("Program closing, reason: reached current time. View results in your .txt file")
                    break

                print(f"\n\nChecking ARIMA from {start} till {end}\n\n")
                data_for_analysis_pd, data_for_analysis = self.data_retrieval.fetch_ohlcv(coin, '1h', temp_start,
                                                                                          temp_end)

                if len(data_for_analysis_pd) < data_hours:
                    print(
                        f"Insufficient data for analysis. Required: {data_hours}, Available: {len(data_for_analysis)}")
                    since = self.add_minutes_to_date(end_of_forecast, gap*60)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap*60)
                    print(f"Updated 'since' to {since}")
                    continue

                # Ensure data is not empty or contains NaNs
                if data_for_analysis_pd.isnull().values.any():
                    print(f"Data contains NaNs:\n{data_for_analysis_pd}")
                    since = self.add_minutes_to_date(end_of_forecast, gap * 60)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap * 60)
                    continue
                if data_for_analysis_pd.empty:
                    print("Data is empty, skipping this iteration.")
                    since = self.add_minutes_to_date(end_of_forecast, gap * 60)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap * 60)
                    continue

                forecasted_prices, max_forecast, min_forecast, last_forecasted_price = self.arima(
                    data=data_for_analysis_pd,
                    coin=coin,
                    forecast_timeframe='min',
                    forecast=forecast,
                    mode='dev_forecast'
                )

                same = True
                for i in range(len(forecasted_prices) - 1):
                    if forecasted_prices[i] != forecasted_prices[i + 1]:
                        same = False
                        break
                if same == True:
                    comment = "flat, holds no value"
                else:
                    comment = "normal forecasting"

                if last_forecasted_price is None or last_forecasted_price == 'nan' or pd.isna(last_forecasted_price):
                    print("Forecast failed, continuing to next")
                    since = self.add_minutes_to_date(end_of_forecast, gap*60)
                    temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap*60)
                    print(f"Updated 'since' to {since}")
                    continue

                print("Getting current price")
                current_price = data_for_analysis_pd.iloc[-1]['close']  # Assuming 'close' is the correct field

                pos = 'long' if last_forecasted_price > current_price else 'short'
                actual_data, actual_data_no_panda = self.data_retrieval.fetch_ohlcv(coin, '1h', temp_end,
                                                                                    temp_end_of_forecast)
                target_hit = False

                for candle in actual_data_no_panda:
                    t, o, h, l, c, v = candle
                    if pos == 'long' and h > max_forecast:
                        pnl = (max_forecast - current_price) / current_price * 100
                        target_hit = True
                        break
                    elif pos == 'short' and l < min_forecast:
                        pnl = -(min_forecast - current_price) / current_price * 100
                        target_hit = True
                        break

                if target_hit:
                    if pos == 'long':
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     max_forecast, 0, h, pnl, comment)
                    else:
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     min_forecast, 0, l, pnl, comment)
                else:
                    for candle in actual_data_no_panda:
                        t, o, h, l, c, v = candle
                        if pos == 'long' and h > last_forecasted_price:
                            pnl = (last_forecasted_price - current_price) / current_price * 100
                            target_hit = True
                            break
                        elif pos == 'short' and l < last_forecasted_price:
                            pnl = -(last_forecasted_price - current_price) / current_price * 100
                            target_hit = True
                            break

                    if target_hit:
                        if pos == 'long':
                            add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                         last_forecasted_price, 0, h, pnl, comment)
                        else:
                            add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                         last_forecasted_price, 0, l, pnl, comment)
                    else:
                        close_price = actual_data.iloc[-1]['close']
                        pnl = (close_price - current_price) / current_price * 100 if pos == 'long' else -(
                                close_price - current_price) / current_price * 100
                        add_forecast(log_file, counter, start, end, len(data_for_analysis), current_price, forecast,
                                     last_forecasted_price,
                                     (close_price - last_forecasted_price) / last_forecasted_price * 100, close_price,
                                     pnl, comment)

                # Update dates for the next iteration
                since = self.add_minutes_to_date(end_of_forecast, gap*60)
                temp_since = self.add_minutes_to_date_ymdhmz(temp_end_of_forecast, gap*60)
                print(f"Updated 'since' to {since}")

    """
    Parameter -> role
        initial_amount -> required, initial amount of wallet
        leverage -> required, leverage with which user is trading
        coin -> required, coin to use (to collect data)
        gap ->  required, time gap (in minutes) after the end of each forecast
        since -> required, since when to check
        data_minutes -> how many minute candles to use for the series' calculations 
        till -> optional, till when to check
        forecast -> optional, by default 30, how many minutes to forecast   
        toleration -> optional, by default 1.5, how many times the forecast minutes to tolerate Verspaetung in hitting forecasted price  
    DEV's Note: the function returns the wallet difference one would have had we started with initial_amount and followed the strategy for as long as he declared above
    """
    def arima_wallet_diff(self, initial_amount, leverage, coin, gap, since, data_minutes, till=None, forecast=30, toleration=2):
        return NotImplemented
        #total = 0
        #TODO : IMPLEMENT ABOVE FUNCTION WITH TOTAL UPDATING INSTEAD OF LOGGING
        # print(f"Calculated profit or loss of {total}%. That means that user's wallet (initial: {initial_amount} now should be {initial_amount*(pnl - counter * 0.01)*leverage}")
        # return initial_amount*(pnl - counter * 0.01)*leverage


# exchange_class = getattr(ccxt, 'binance')
# exchange = exchange_class({
#             'enableRateLimit': True,  # required by the Manual
#         })
# data_retrieval = utilities(exchange)
# actual_data, actual_data_no_panda = data_retrieval.fetch_ohlcv('BTC/USDT', '1h', start,
#                                                                                     end)
# print(len(ohlcv))
# optimizer = APO.ARIMAParameterOptimizer(max_p=5, max_q=5)
# data = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
# data = data['close']
# optimizer.check_stationarity(data)
# p, q = optimizer.find_optimal_parameters(data)
# print(f"Found best q {q} and best p {p}")









"""RUN LINE 660 OR 663: first one does a live forecast right now based on ohlcv gathered below, second does back test based on start, end dates"""
arima_service = TimeSeriesClient(1, 1)
ohlcv = uiui.fetch_ohlcv('BTC/USDT', timeframe='1m', hours=10)
#arima_service.arima(ohlcv, 'BTC/USDT', 'min', forecast=30, mode='all')
start = '2023-07-18T00:00:00Z'
end = '2024-07-18T00:00:00Z'
arima_service.arima_backTest('BTC/USDT', gap=10, since=start, till=None, data_minutes=10*60, forecast=10)


