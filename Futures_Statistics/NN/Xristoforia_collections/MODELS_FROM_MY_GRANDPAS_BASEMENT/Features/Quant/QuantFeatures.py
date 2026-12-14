import torch
import numpy as np
from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant import RK4, CrankNikolson
from Futures_Statistics.Services import UiUiTheAnalyser as uiui
import statsmodels.api as sm
# from torchquantlib.core.risk.greeks.greeks for OPTIONS
from scipy.stats import skew, kurtosis
from scipy.optimize import minimize
import QuantLib as ql
from datetime import datetime, timedelta
import pandas as pd
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
import os
os.environ["GEOMLOSS_DISABLE_KEOPS"] = "1"
import geomloss

# gold_df = pd.read_csv('C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Clients/gold_1min_2023_2025.csv')
# gold_df = mdfc.aggregate_ohlcv(gold_df, '1h')
# def get_gold_metafeature(start, end, aggregate_to_timeframe='1h'):
#     df = gold_df[(gold_df['timestamp'] >= start) & (gold_df['timestamp'] <= end)]
#     df = mdfc.aggregate_ohlcv(df, aggregate_to_timeframe)
#     df = df[(df['timestamp'] >= start) & (df['timestamp'] <= end)]
#     # print(f'gold df available:\n{df.head()}\n, filtering  from {start} to {end}.\n')
#     return np.log(df['close'].iloc[-1] / df['close'].iloc[0])  # Log return from start to end






def estimate_ou_params(prices, delta_t=1.0):
    """
    Estimate Ornstein-Uhlenbeck parameters from price series.

    Parameters:
    - prices: np.array of prices (e.g., close prices)
    - delta_t: time step size (default 1, e.g., daily)

    Returns:
    - kappa: speed of mean reversion
    - theta: long-term mean
    - sigma: volatility
    """
    S = prices[:-1]
    S_next = prices[1:]
    dS = S_next - S
    X = sm.add_constant(S)  # regression with intercept
    model = sm.OLS(dS, X).fit()
    alpha = model.params[0]
    beta = model.params[1]
    residuals = model.resid
    kappa = -beta / delta_t
    theta = alpha / (1 - beta)
    sigma = np.std(residuals) / np.sqrt(delta_t)
    return kappa, theta, sigma

def generate_quant_meta_features(window_df, norm_price, timestamp, mode='futures', risk_free_rate=0.01, n=1, dt=1/365/24, return_list=False):
    """
    Generate meta-features from quant models for one sample window.

    Parameters:
    - window_df: pd.DataFrame with market data for the sample window
    - risk_free_rate: float, used in Vasicek and risk calculations
    - n: how many predicted prices ahead for the PDE solver
    - dt: timestep (manually set to hourly)
    - return_list: True to return meta features in list form, False to get a dict with their names

    Returns:
    - meta_features: np.array of concatenated meta-features
    """
    # market_strikes, market_maturities, market_prices,
    # historical_returns,
    if mode == 'futures':
        if 'close' not in window_df.columns:
            raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' is set to 'futures' and parameter 'window_df' has no column 'close' to use as prices")
        close_prices = window_df['close'].values.astype(np.float32)
        historical_returns = np.diff(np.log(close_prices)).astype(np.float32)
        sigma_volatility = np.std(historical_returns)


    elif mode == 'options':
        # Require market option data tensors
        required_cols = ['market_strikes', 'market_maturities', 'market_prices']
        missing_cols = [col for col in required_cols if col not in window_df.columns]
        if missing_cols:
            raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' is set to 'options' and parameter 'window_df' lacks either column: 'market_strikes', or 'market_maturities' or 'market_prices'.\n\tFor help: Current window_df's columns: {window_df.columns}")


        market_strikes = window_df['market_strikes'].values.astype(np.float32)
        market_maturities = window_df['market_maturities'].values.astype(np.float32)
        market_prices = window_df['market_prices'].values.astype(np.float32)


        # For options, historical_returns must be provided externally or computed separately
        if 'historical_returns' in window_df.columns:
            historical_returns = window_df['historical_returns'].values.astype(np.float32)
            sigma_volatility = np.std(historical_returns)
        else:
            raise ValueError(
                "Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: For mode='options', 'historical_returns' must be provided in 'window_df' or externally."
            )
    else:
        raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' needs to be either 'futures' or 'options'")


    standard_prices = close_prices if mode == 'futures' else market_prices
    sigma_volatility = float(sigma_volatility)
    # print(f'sigma volatility is : {sigma_volatility}')
    # --- 1. Calibrate Heston Model (options only) ---
    if mode == 'options':
        # QuantLib environment setup
        calendar = ql.TARGET()
        day_count = ql.Actual365Fixed()
        settlement_date = ql.Date.todaysDate()
        ql.Settings.instance().evaluationDate = settlement_date

        risk_free_curve = ql.FlatForward(settlement_date, risk_free_rate, day_count)
        risk_free_handle = ql.YieldTermStructureHandle(risk_free_curve)

        # Market data for calibration
        strikes = window_df['market_strikes'].values
        maturities = window_df['market_maturities'].values
        prices = window_df['market_prices'].values

        # Convert maturities (in years) to QuantLib Dates
        maturities_ql = [settlement_date + int(m * 365) for m in maturities]

        # Initial Heston parameters
        init_params = [1.0, 0.04, 0.5, -0.5, 0.04]  # [kappa, theta, sigma, rho, v0]

        # Prepare options for calibration
        options = []
        spot_price = 100.0  # Replace with actual spot price if available

        for strike, maturity, market_price in zip(strikes, maturities_ql, prices):
            payoff = ql.PlainVanillaPayoff(ql.Option.Call, strike)
            exercise = ql.EuropeanExercise(maturity)
            option = ql.VanillaOption(payoff, exercise)
            options.append((option, market_price))

        # Define the Heston cost function
        def heston_cost(params):
            kappa, theta, sigma, rho, v0 = params
            heston_process = ql.HestonProcess(
                risk_free_handle,
                ql.YieldTermStructureHandle(),
                ql.QuoteHandle(ql.SimpleQuote(spot_price)),
                v0, kappa, theta, sigma, rho
            )
            model = ql.HestonModel(heston_process)
            engine = ql.AnalyticHestonEngine(model)
            error = 0.0
            for option, market_price in options:
                option.setPricingEngine(engine)
                model_price = option.NPV()
                error += (model_price - market_price) ** 2
            return error

        # Parameter bounds for optimization
        bounds = [
            (0.01, 10),  # kappa
            (0.001, 1),  # theta
            (0.01, 2),  # sigma
            (-0.99, 0.99),  # rho
            (0.001, 1)  # v0
        ]

        # Optimize Heston parameters
        res = minimize(heston_cost, np.array(init_params), bounds=bounds, method='L-BFGS-B')

        # Extract calibrated parameters
        kappa, theta, sigma, rho, v0 = res.x
        mu = 0.0  # Drift (mu) is not explicitly calibrated in the Heston model

    else:
        # Default values for non-options mode
        kappa = theta = sigma = rho = v0 = mu = 0.0

    # --- 2. Calibrate SABR Model (options only) ---
    if mode == 'options':
        # Market data for calibration
        strikes = window_df['market_strikes'].values
        maturities = window_df['market_maturities'].values
        prices = window_df['market_prices'].values

        F0 = strikes.mean()  # Approximate forward price

        # Hagan's SABR formula for implied volatility
        def sabr_implied_vol(alpha, beta, rho, nu, K, F, T):
            from math import log, sqrt

            if K == F:
                return alpha / (F ** (1 - beta))

            z = (nu / alpha) * (F * K) ** ((1 - beta) / 2) * log(F / K)
            x_z = log((sqrt(1 - 2 * rho * z + z ** 2) + z - rho) / (1 - rho))
            return alpha * z / ((F * K) ** ((1 - beta) / 2) * x_z)

        # Cost function for SABR calibration
        def sabr_cost(params):
            alpha, beta, rho_sabr, nu = params
            error = 0.0
            T = 1.0  # Assume 1-year maturity for simplicity
            for K, market_price in zip(strikes, prices):
                implied_vol = sabr_implied_vol(alpha, beta, rho_sabr, nu, K, F0, T)
                error += (implied_vol - market_price) ** 2
            return error

        # Initial parameters and bounds
        init_sabr = [0.3, 0.5, 0.0, 0.2]  # [alpha, beta, rho, nu]
        bounds_sabr = [
            (0.01, 2),  # alpha
            (0.0, 1),  # beta
            (-0.99, 0.99),  # rho
            (0.01, 2)  # nu
        ]

        # Optimize SABR parameters
        res_sabr = minimize(sabr_cost, init_sabr, bounds=bounds_sabr, method='L-BFGS-B')

        # Extract calibrated parameters
        alpha, beta, rho_sabr, nu = res_sabr.x

    else:
        # Default values for non-options mode
        alpha = beta = rho_sabr = nu = 0.0



    # --- 3. Calibrate Vasicek Model (both modes) ---
    # Ensure standard_prices is a NumPy array
    standard_prices_np = np.array(standard_prices) if not isinstance(standard_prices, np.ndarray) else standard_prices

    # Vasicek zero-coupon bond price formula
    def vasicek_model_price(params, r0, T):
        a, b, sigma = params
        B = (1 - np.exp(-a * T)) / a
        A = np.exp((b - sigma ** 2 / (2 * a ** 2)) * (B - T) - (sigma ** 2) * B ** 2 / (4 * a))
        return A * np.exp(-B * r0)

    # Cost function for Vasicek calibration
    def vasicek_cost(params):
        T = 1.0  # Assume 1-year maturity for simplicity
        errors = [
            (vasicek_model_price(params, r, T) - r) ** 2 for r in standard_prices_np
        ]
        return np.mean(errors)

    # Initial parameters and bounds
    init_vasicek = [0.1, 0.05, 0.01]  # [kappa, theta, sigma]
    bounds_vasicek = [
        (0.001, 10),  # kappa
        (0.0, 1),  # theta
        (0.001, 1)  # sigma
    ]

    # Optimize Vasicek parameters
    res_vasicek = minimize(vasicek_cost, init_vasicek, bounds=bounds_vasicek, method='L-BFGS-B')

    # Extract calibrated parameters
    vas_kappa, vas_theta, vas_sigma = res_vasicek.x
    vas_r0 = standard_prices_np[-1] if len(standard_prices_np) > 0 else 0.03

    # --- 4. Calibration residuals (fit quality) ---
    def compute_residuals(model_cost_func, params):
        """
        Compute residuals for a given model cost function and parameters.

        Parameters:
        - model_cost_func: The cost function of the model
        - params: The calibrated parameters

        Returns:
        - Residual value
        """
        return model_cost_func(params)

    if mode == 'options':
        heston_residual = compute_residuals(heston_cost, res.x)
        sabr_residual = compute_residuals(sabr_cost, res_sabr.x)
    else:
        heston_residual = sabr_residual = 0.0

    vasicek_residual = compute_residuals(vasicek_cost, res_vasicek.x)





    # --- 5. Runge-Kutta solution to Black-Scholes ODE ---
    rk_predictions = RK4.RK4(initial_prices=standard_prices, sigma=sigma_volatility, n=n, dt=dt, return_estimated_prices=False)

    # --- 6. Crank-Nicolson solution to Black-Scholes PDE
    cn_predictions = CrankNikolson.crank_nicolson(initial_prices=standard_prices, sigma=sigma_volatility, n_steps=n, dt=dt)

    # --- 7. QuantLib PDE solver (Crank–Nicolson engine) ---
    if mode =='options':
        calendar = ql.NullCalendar()  # No holidays/weekends
        day_count = ql.Actual365Fixed()

        # Parse the timestamp and calculate settlement date
        spot_date = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
        settlement_date = spot_date + timedelta(days=7)  # Settlement date is 1 week after the timestamp
        settlement_date_ql = ql.Date(settlement_date.day, settlement_date.month, settlement_date.year)

        # Create the BlackConstantVol object
        vol_handle = ql.BlackVolTermStructureHandle(
            ql.BlackConstantVol(settlement_date_ql, calendar, sigma_volatility, day_count)
        )

        # Risk-free rate curve
        risk_free_curve = ql.FlatForward(settlement_date_ql, risk_free_rate, day_count)
        risk_free_handle = ql.YieldTermStructureHandle(risk_free_curve)

        # Spot price
        spot = standard_prices[-1]
        if spot is None or not isinstance(spot, (float, int, np.number)):
            raise ValueError(f"Invalid spot price: {spot}. It must be a float or int.")
        spot = float(spot)

        # Strike price
        strike_price = np.mean(standard_prices)
        if strike_price is None or not isinstance(strike_price, (float, int, np.number)):
            raise ValueError(f"Invalid strike price: {strike_price}. It must be a float or int.")
        strike_price = float(strike_price)

        # Define option payoff and exercise
        payoff = ql.PlainVanillaPayoff(ql.Option.Call, strike_price)
        spot_handle = ql.QuoteHandle(ql.SimpleQuote(spot))

        # Predictions using QuantLib PDE solver
        ql_predictions = []
        ql_charm = []  # To store Charm values


        for i in range(1, n + 1):
            # Calculate maturity date
            maturity_in_days = i * dt * 365 *24 # Fractional days
            maturity_date = settlement_date + timedelta(days=int(np.floor(maturity_in_days)))
            maturity_date_ql = ql.Date(maturity_date.day, maturity_date.month, maturity_date.year)

            # Define option payoff and exercise
            exercise = ql.EuropeanExercise(maturity_date_ql)
            option = ql.VanillaOption(payoff, exercise)

            # Black-Scholes process and Crank–Nicolson engine
            bsm_process = ql.BlackScholesProcess(spot_handle, risk_free_handle, vol_handle)

            # Ensure timeSteps and gridPoints are valid integers
            timeSteps = 100
            gridPoints = 100

            # Create the FdBlackScholesVanillaEngine
            engine = ql.FdBlackScholesVanillaEngine(bsm_process, timeSteps, gridPoints)
            option.setPricingEngine(engine)

            # Calculate option price
            price = option.NPV()
            ql_predictions.append(price)

            # Calculate Charm (rate of change of delta with respect to time)
            delta_t = 1e-4  # Small time increment
            ql.Settings.instance().evaluationDate = settlement_date_ql - int(np.floor(delta_t * 365))
            delta_before = option.delta()

            ql.Settings.instance().evaluationDate = settlement_date_ql
            delta_after = option.delta()

            charm = (delta_after - delta_before) / delta_t
            ql_charm.append(charm)

        # Reset evaluation date
        ql.Settings.instance().evaluationDate = settlement_date_ql




    # --- 8. Volatility surface features ---
    vol_skew = skew(standard_prices)
    vol_kurtosis = kurtosis(standard_prices)


    # --- 9. Risk measures from historical returns ---
    VaR_95 = np.percentile(historical_returns, 5)
    Expected_Shortfall_95 = historical_returns[historical_returns <= VaR_95].mean()

    # --- 10. Rolling Vasicek parameter ---
    rolling_kappa_mean = vas_kappa


    # --- 11.  Ornstein-Uhlenbeck mean-reverting model parameters ---
    close_prices_np = close_prices if isinstance(close_prices, np.ndarray) else close_prices.numpy()
    ou_kappa, ou_theta, ou_sigma = estimate_ou_params(close_prices_np)

    # --- 11.5
    RHI, RLI, ACR, ACC = uiui.retracement_index(window_df)

    # --- 12. Combine all meta-features ---
    meta_features_dict = {
        "vasicek_kappa": vas_kappa,
        "vasicek_theta": vas_theta,
        "vasicek_sigma": vas_sigma,
        "vasicek_residual": vasicek_residual,
        "ou_kappa": ou_kappa,
        "ou_theta": ou_theta,
        "ou_sigma": ou_sigma,
        "vol_skew": vol_skew,
        "vol_kurtosis": vol_kurtosis,
        "VaR_95": VaR_95,
        "Expected_Shortfall_95": Expected_Shortfall_95,
        "rolling_kappa_mean": rolling_kappa_mean,
        "RHI":RHI,
        "RLI":RLI,
        "ACR":ACR,
        "ACC":ACC,
        # 'gold': get_gold_metafeature(window_df['timestamp'].iloc[0], window_df['timestamp'].iloc[-1], aggregate_to_timeframe='1h'),
    }

    if mode == 'options':
        meta_features_dict.update({
            "heston_kappa": kappa,
            "heston_theta": theta,
            "heston_sigma_v": sigma,
            "heston_rho": rho,
            "heston_v0": v0,
            "sabr_alpha": alpha,
            "sabr_beta": beta,
            "sabr_rho": rho_sabr,
            "sabr_nu": nu,
            "heston_residual": heston_residual,
            "sabr_residual": sabr_residual,
        })
        for i, price in enumerate(ql_predictions):  # Use QuantLib predictions as an example
            meta_features_dict[f"ql_pde_price_t+{i + 1}"] = price

    # Add PDE solver predicted prices for next n steps with explicit keys
    for i, price in enumerate(rk_predictions):  # Use RK4 predictions as an example
        meta_features_dict[f"rk4_price_t+{i + 1}"] = price

    for i, price in enumerate(cn_predictions):  # Use Crank-Nicolson predictions as an example
        meta_features_dict[f"crank_nicolson_price_t+{i + 1}"] = np.log(price/norm_price)



    # Return as list or dict
    if return_list:
        return list(meta_features_dict.values())
    return meta_features_dict


#TODO: MAKE THE HEDGE VARIATION TRY PREDICITNG THE HEDGE PARAMETERS TO BE COMPLETE
def generate_quant_meta_features_hedge(window_df, mode='futures', return_list=False):
    """
    Generate meta-features from quant models for one sample window.

    Parameters:
    - window_df: pd.DataFrame with market data for the sample window
    - risk_free_rate: float, used in Vasicek and risk calculations
    - n: how many predicted prices ahead for the PDE solver
    - dt: timestep (manually set to hourly)
    - return_list: True to return meta features in list form, False to get a dict with their names

    Returns:
    - meta_features: np.array of concatenated meta-features
    """
    close_prices = window_df['close']
    # market_strikes, market_maturities, market_prices,
    # historical_returns,
    if mode == 'futures':
        if 'close' not in window_df.columns:
            raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' is set to 'futures' and parameter 'window_df' has no column 'close' to use as prices")
        # close_prices = window_df['close'].values.astype(np.float32)
        historical_returns = np.diff(np.log(close_prices.values.tolist())).astype(np.float32)
        sigma_volatility = np.std(historical_returns)


    elif mode == 'options':
        # Require market option data tensors
        required_cols = ['market_strikes', 'market_maturities', 'market_prices']
        missing_cols = [col for col in required_cols if col not in window_df.columns]
        if missing_cols:
            raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' is set to 'options' and parameter 'window_df' lacks either column: 'market_strikes', or 'market_maturities' or 'market_prices'.\n\tFor help: Current window_df's columns: {window_df.columns}")


        market_strikes = window_df['market_strikes'].values.astype(np.float32)
        market_maturities = window_df['market_maturities'].values.astype(np.float32)
        market_prices = window_df['market_prices'].values.astype(np.float32)


        # For options, historical_returns must be provided externally or computed separately
        if 'historical_returns' in window_df.columns:
            historical_returns = window_df['historical_returns'].values.astype(np.float32)
            sigma_volatility = np.std(historical_returns)
        else:
            raise ValueError(
                "Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: For mode='options', 'historical_returns' must be provided in 'window_df' or externally."
            )
    else:
        raise ValueError(f"Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT/QuantFeatures.py/generate_quant_meta_features: parameter 'mode' needs to be either 'futures' or 'options'")


    standard_prices = close_prices if mode == 'futures' else market_prices
    sigma_volatility = float(sigma_volatility)
    # print(f'sigma volatility is : {sigma_volatility}')
    # --- 1. Calibrate Heston Model (options only) ---

    kappa = theta = sigma = rho = v0 = mu = 0.0

    # Default values for non-options mode
    alpha = beta = rho_sabr = nu = 0.0



    # --- 3. Calibrate Vasicek Model (both modes) ---
    # Ensure standard_prices is a NumPy array
    standard_prices_np = np.array(standard_prices) if not isinstance(standard_prices, np.ndarray) else standard_prices

    # Vasicek zero-coupon bond price formula
    def vasicek_model_price(params, r0, T):
        a, b, sigma = params
        B = (1 - np.exp(-a * T)) / a
        A = np.exp((b - sigma ** 2 / (2 * a ** 2)) * (B - T) - (sigma ** 2) * B ** 2 / (4 * a))
        return A * np.exp(-B * r0)

    # Cost function for Vasicek calibration
    def vasicek_cost(params):
        T = 1.0  # Assume 1-year maturity for simplicity
        errors = [
            (vasicek_model_price(params, r, T) - r) ** 2 for r in standard_prices_np
        ]
        return np.mean(errors)

    # Initial parameters and bounds
    init_vasicek = [0.1, 0.05, 0.01]  # [kappa, theta, sigma]
    bounds_vasicek = [
        (0.001, 10),  # kappa
        (0.0, 1),  # theta
        (0.001, 1)  # sigma
    ]

    # Optimize Vasicek parameters
    res_vasicek = minimize(vasicek_cost, init_vasicek, bounds=bounds_vasicek, method='L-BFGS-B')

    # Extract calibrated parameters
    vas_kappa, vas_theta, vas_sigma = res_vasicek.x
    vas_r0 = standard_prices_np[-1] if len(standard_prices_np) > 0 else 0.03

    # --- 4. Calibration residuals (fit quality) ---
    def compute_residuals(model_cost_func, params):
        """
        Compute residuals for a given model cost function and parameters.

        Parameters:
        - model_cost_func: The cost function of the model
        - params: The calibrated parameters

        Returns:
        - Residual value
        """
        return model_cost_func(params)


    heston_residual = sabr_residual = 0.0

    vasicek_residual = compute_residuals(vasicek_cost, res_vasicek.x)


    # --- 8. Volatility surface features ---
    vol_skew = skew(standard_prices)
    vol_kurtosis = kurtosis(standard_prices)


    # --- 9. Risk measures from historical returns ---
    VaR_95 = np.percentile(historical_returns, 5)
    Expected_Shortfall_95 = historical_returns[historical_returns <= VaR_95].mean()

    # --- 10. Rolling Vasicek parameter ---
    rolling_kappa_mean = vas_kappa


    # --- 11.  Ornstein-Uhlenbeck mean-reverting model parameters ---
    # Python
    close_prices_np = close_prices if isinstance(close_prices, np.ndarray) else np.array(close_prices.values.tolist())
    # ou_kappa, ou_theta, ou_sigma = estimate_ou_params(close_prices_np)

    # --- 11.5
    RHI, RLI, ACR, ACC = uiui.retracement_index(window_df)

    # --- 12. Combine all meta-features ---
    meta_features_dict = {
        "vasicek_kappa": vas_kappa,
        "vasicek_theta": vas_theta,
        "vasicek_sigma": vas_sigma,
        "vasicek_residual": vasicek_residual,
        # "ou_kappa": ou_kappa,
        # "ou_theta": ou_theta,
        # "ou_sigma": ou_sigma,
        "vol_skew": vol_skew,
        "vol_kurtosis": vol_kurtosis,
        "VaR_95": VaR_95,
        "Expected_Shortfall_95": Expected_Shortfall_95,
        "rolling_kappa_mean": rolling_kappa_mean,
        "RHI":RHI,
        "RLI":RLI,
        "ACR":ACR,
        "ACC":ACC,
        # 'gold': get_gold_metafeature(window_df['timestamp'].iloc[0], window_df['timestamp'].iloc[-1], aggregate_to_timeframe='1h'),
    }


    # Return as list or dict
    if return_list:
        return list(meta_features_dict.values())
    return meta_features_dict

def get_manually_set_useful_indices_to_names_dict(starts_from=0, mode='futures', n_used=1):
    """
    Parameters:
    - starts_from: Offset for the indices in the keys, useful if other meta features are used first.
    - mode: Specifies the market type ('futures' or 'options').
    - n_used: Number of predictions returned by the PDE solver.

    Returns:
    - Dictionary mapping indices to feature names.
    """
    if mode not in ['futures', 'options']:
        raise ValueError("Parameter 'mode' must be either 'futures' or 'options'.")

    # Base features
    obj = {
        0 + starts_from: 'vasicek_kappa',
        1 + starts_from: 'vasicek_theta',
        2 + starts_from: 'vasicek_sigma',
        3 + starts_from: 'vasicek_residual',
        4 + starts_from: 'ou_kappa',
        5 + starts_from: 'ou_theta',
        6 + starts_from: 'ou_sigma',
        7 + starts_from: 'vol_skew',
        8 + starts_from: 'vol_kurtosis',
        9 + starts_from: 'VaR_95',
        10 + starts_from: 'Expected_Shortfall_95',
        11 + starts_from: 'rolling_kappa_mean',
        12+starts_from: "RHI",
        13+starts_from: "RLI",
        14+starts_from: "ACR",
        15+starts_from: "ACC",
        # 16 + starts_from: "gold",
    }

    # Add features specific to 'options' mode
    if mode == 'options':
        obj.update({
            17 -1+ starts_from: "heston_kappa",
            18 -1+ starts_from: "heston_theta",
            19 -1+ starts_from: "heston_sigma_v",
            20 -1+ starts_from: "heston_rho",
            21 -1+ starts_from: "heston_v0",
            22 -1+ starts_from: "sabr_alpha",
            23 -1+ starts_from: "sabr_beta",
            24 -1+ starts_from: "sabr_rho",
            25 -1+ starts_from: "sabr_nu",
            26-1 + starts_from: "heston_residual",
            27 -1+ starts_from: "sabr_residual",
        })

        # Add PDE solver predictions (QuantLib, RK4, Crank-Nicolson)
        pde_prices_start = 28 -1+ starts_from
        for i in range(n_used):
            obj[pde_prices_start + i] = f"ql_pde_price_t+{i + 1}"
        for i in range(n_used):
            obj[pde_prices_start + n_used + i] = f"rk4_price_t+{i + 1}"
        for i in range(n_used):
            obj[pde_prices_start + 2 * n_used + i] = f"crank_nicolson_price_t+{i + 1}"
    else:
        # Add only RK4 and Crank-Nicolson predictions for 'futures' mode
        pde_prices_start = 17 -1+ starts_from
        for i in range(n_used):
            obj[pde_prices_start + i] = f"rk4_price_t+{i + 1}"
        for i in range(n_used):
            obj[pde_prices_start + n_used + i] = f"crank_nicolson_price_t+{i + 1}"

    return obj

def get_manually_set_useful_indices_to_names_dict_hedge(starts_from=0, mode='futures'):
    """
    Parameters:
    - starts_from: Offset for the indices in the keys, useful if other meta features are used first.
    - mode: Specifies the market type ('futures' or 'options').
    - n_used: Number of predictions returned by the PDE solver.

    Returns:
    - Dictionary mapping indices to feature names.
    """
    if mode not in ['futures', 'options']:
        raise ValueError("Parameter 'mode' must be either 'futures' or 'options'.")

    # Base features
    obj = {
        0 + starts_from: 'vasicek_kappa',
        1 + starts_from: 'vasicek_theta',
        2 + starts_from: 'vasicek_sigma',
        3 + starts_from: 'vasicek_residual',
        # 4 + starts_from: 'ou_kappa',
        # 5 + starts_from: 'ou_theta',
        # 6 + starts_from: 'ou_sigma',
        7 + starts_from: 'vol_skew',
        8 + starts_from: 'vol_kurtosis',
        9 + starts_from: 'VaR_95',
        10 + starts_from: 'Expected_Shortfall_95',
        11 + starts_from: 'rolling_kappa_mean',
        12+starts_from: "RHI",
        13+starts_from: "RLI",
        14+starts_from: "ACR",
        15+starts_from: "ACC",
        # 16 + starts_from: "gold",
    }

    return obj



#EXAMPLE --- KEEP ALWAYS IN COMMENTS AFTER TESTING --- IMPORTATION FROM OTHER MODULES WILL LEAD TO CYCLICAL IMPORTATIONS AND MISUSES
# from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
# start_date = '2025-01-01 00:00:00'
# end_date = '2025-01-07 00:00:00'
# ohlcv_data = mdfc.get_ohlcv_data(coin='BTC/USDT', start_date=start_date, end_date=end_date)
# ohlcv_data = ohlcv_data[ohlcv_data['timestamp'].apply(lambda x: (x.split(' ')[1]).split(':')[1] == '00')]
# print(f'last close price = {ohlcv_data['close'].iloc[-1]}')
# data_names = get_manually_set_useful_indices_to_names_dict(starts_from=10, n_used=3)
# print(f"Testing function'get_manually_set_usefull_indices_to_names_dict(starts_from=10, n_used=5)'.\nResult:\n{data_names}\n\n\n")
#
# data_qf = generate_quant_meta_features(window_df=ohlcv_data, norm_price=ohlcv_data['close'].iloc[-1], timestamp=ohlcv_data['timestamp'].iloc[-1], n=1, return_list=False)
# print(f"Testing function 'generate_quant_meta_features(window_df=ohlcv_data, n=5, return_list=False)'.\nResult:\n{data_qf}")