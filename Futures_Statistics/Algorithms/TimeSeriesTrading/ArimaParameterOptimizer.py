import pandas as pd
from pmdarima import auto_arima
from statsmodels.tsa.stattools import adfuller
import numpy as np

class ARIMAParameterOptimizer:
    def __init__(self, max_p=5, max_q=5, seasonal=False, m=1):
        """
        Initializes the ARIMA parameter optimizer.

        :param max_p: Maximum value of p to test
        :param max_q: Maximum value of q to test
        :param seasonal: Boolean indicating if the model should consider seasonality
        :param m: Number of periods in each season (only used if seasonal=True)
        """
        self.max_p = max_p
        self.max_q = max_q
        self.seasonal = seasonal
        self.m = m

    def check_stationarity(self, data):
        result = adfuller(data)
        print(f'p-value of ADF test: {result[1]}')
        if result[1] < 0.05:
            print("Data is stationary")
        else:
            print("Data is not stationary. Consider differencing.")

    def find_optimal_parameters(self, data):
        """
        Finds the optimal p and q parameters for the ARIMA model.

        :param data: A pandas Series or DataFrame column containing the time series data.
        :return: A tuple (optimal_p, optimal_q)
        """
        # Ensure data is a pandas Series
        if isinstance(data, pd.DataFrame):
            data = data.iloc[:, 0]
        if not isinstance(data, pd.Series):
            raise ValueError("Data should be a pandas Series or a DataFrame with a single column")

        # Fit auto_arima model
        model_auto = auto_arima(
            data,
            start_p=1,
            start_q=1,
            max_p=self.max_p,
            max_q=self.max_q,
            seasonal=self.seasonal,
            m=self.m,
            trace=True,
            error_action='ignore',
            suppress_warnings=True,
            stepwise=True
        )

        # Print the model summary
        #print(model_auto.summary())

        # Extract optimal p and q
        optimal_p = model_auto.order[0]
        optimal_d = model_auto.order[1]
        optimal_q = model_auto.order[2]

        return optimal_p, optimal_q

#
