import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm


def spatial_derivatives(V, S, dS):
    """
    Compute first and second spatial derivatives of V w.r.t. S using finite differences.
    V: array of option prices at grid points S
    S: array of underlying prices (grid)
    dS: grid spacing
    """
    dVdS = np.zeros_like(V)
    d2VdS2 = np.zeros_like(V)
    N = len(V)

    # Central differences for interior points
    dVdS[1:-1] = (V[2:] - V[:-2]) / (2 * dS)
    d2VdS2[1:-1] = (V[2:] - 2 * V[1:-1] + V[:-2]) / (dS ** 2)

    # Forward/backward differences at boundaries (Neumann BC or extrapolation)
    dVdS[0] = (V[1] - V[0]) / dS
    dVdS[-1] = (V[-1] - V[-2]) / dS
    d2VdS2[0] = d2VdS2[1]
    d2VdS2[-1] = d2VdS2[-2]

    return dVdS, d2VdS2

def black_scholes_ode(V, t, S, r, sigma, dS):
    """
    Compute time derivative dV/dt for option prices V over grid S at time t.
    """
    dVdS, d2VdS2 = spatial_derivatives(V, S, dS)
    return - (0.5 * sigma ** 2 * S ** 2 * d2VdS2 + r * S * dVdS - r * V)



def black_scholes_call_price(S, K, T, r, sigma):
    """
    Black-Scholes formula for a European call option.

    Parameters:
    - S: Underlying asset price.
    - K: Strike price.
    - T: Time to maturity (in years).
    - r: Risk-free rate.
    - sigma: Volatility.

    Returns:
    - Call option price.
    """
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)



def estimate_underlying_price(option_price, K, T, r, sigma):
    """
    Estimate the underlying asset price from the option price.

    Parameters:
    - option_price: Observed option price.
    - K: Strike price.
    - T: Time to maturity (in years).
    - r: Risk-free rate.
    - sigma: Volatility.

    Returns:
    - Estimated underlying asset price.
    """
    def objective(S):
        return (black_scholes_call_price(S, K, T, r, sigma) - option_price) ** 2

    # Initial guess for the underlying price
    S_initial = K
    result = minimize(objective, S_initial, bounds=[(0.01, 10 * K)])
    return result.x[0]