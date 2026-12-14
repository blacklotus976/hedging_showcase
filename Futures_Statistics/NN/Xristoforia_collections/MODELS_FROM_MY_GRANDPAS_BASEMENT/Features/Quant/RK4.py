import numpy as np

from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.Features.Quant.BlackScholesModule import black_scholes_ode, estimate_underlying_price


def rk4_step(f, V, t, dt, *args):
    k1 = f(V, t, *args)
    k2 = f(V + 0.5 * dt * k1, t + 0.5 * dt, *args)
    k3 = f(V + 0.5 * dt * k2, t + 0.5 * dt, *args)
    k4 = f(V + dt * k3, t + dt, *args)
    return V + (dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)



def RK4(initial_prices, sigma, r=0.01, dt=1/365/24, n=1, grid_points=100, return_estimated_prices=False):
    """
    Runge-Kutta 4th order solution to the Black-Scholes PDE.

    Parameters:
    - initial_prices: list or array of initial underlying prices (used for grid and strike)
    - sigma: volatility estimate (per time step)
    - r: risk free rate
    - dt: time step size (default 1 hour)
    - n: number of future time steps to predict
    - grid_points: number of spatial grid points

    Returns:
    - List of np.arrays of option prices at each predicted time step (length n)
    """
    # Define spatial grid around last price
    S_min, S_max = 0.8 * initial_prices[-1], 1.2 * initial_prices[-1]
    S_grid = np.linspace(S_min, S_max, grid_points)
    dS = S_grid[1] - S_grid[0]

    # Initial option prices: European call payoff at maturity
    K = initial_prices[-1]  # strike price
    V = np.maximum(S_grid - K, 0)

    t = 0
    predictions = []

    for _ in range(n):
        V = rk4_step(black_scholes_ode, V, t, dt, S_grid, r, sigma, dS)
        t += dt
        predicted_price = V[np.abs(S_grid - K).argmin()]
        predictions.append(predicted_price)  # store a copy of the option price vector

    if return_estimated_prices:
        underlying_prices = [estimate_underlying_price(V, K, T=dt, r=r, sigma=sigma) for V in predictions]
        return underlying_prices
    return  predictions