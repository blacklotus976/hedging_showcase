import numpy as np
from scipy.interpolate import interp1d

def crank_nicolson(initial_prices, sigma, r=0.01, dt=1/365/24, n_steps=1, grid_points=100, strike_price=None):
    """
    Crank-Nicolson finite difference solver for the Black-Scholes PDE.

    Parameters:
    - initial_prices: 1D array-like of initial option prices (e.g., payoff at maturity)
    - sigma: volatility estimate per time step (must match dt)
    - r: risk-free interest rate (default 1%)
    - dt: time step size (default 1 hour = 1/365/24 years)
    - n_steps: number of time steps to advance (default 1)
    - grid_points: number of spatial grid points (default 100)
    - strike_price: Strike price to extract the option price (default: last price in initial_prices)

    Returns:
    - List of option prices at the strike price for each time step.
    """
    # Prepare spatial grid based on initial_prices range
    price_min, price_max = 0.8 * np.min(initial_prices), 1.2 * np.max(initial_prices)
    S_grid = np.linspace(price_min, price_max, grid_points)
    dS = S_grid[1] - S_grid[0]

    # Interpolate initial_prices onto the spatial grid
    interp_func = interp1d(np.linspace(0, 1, len(initial_prices)), initial_prices, kind='cubic', fill_value="extrapolate")
    V = interp_func(np.linspace(0, 1, grid_points))

    # Default strike price is the last price in initial_prices
    if strike_price is None:
        strike_price = initial_prices[-1]

    N = grid_points
    alpha = 0.25 * dt * (sigma ** 2) / (dS ** 2)
    beta = 0.25 * dt * r / dS

    # Construct tridiagonal matrices A and B for Crank-Nicolson scheme
    A = np.zeros((N, N))
    B = np.zeros((N, N))

    for i in range(1, N - 1):
        A[i, i - 1] = -alpha + beta
        A[i, i] = 1 + 2 * alpha + r * dt / 2
        A[i, i + 1] = -alpha - beta

        B[i, i - 1] = alpha - beta
        B[i, i] = 1 - 2 * alpha - r * dt / 2
        B[i, i + 1] = alpha + beta

    # Boundary conditions (Dirichlet)
    A[0, 0] = A[-1, -1] = 1
    B[0, 0] = B[-1, -1] = 1

    # Time stepping loop
    predictions = []
    for _ in range(n_steps):
        rhs = B @ V
        V = np.linalg.solve(A, rhs)
        # Extract the price corresponding to the strike price
        predicted_price = V[np.abs(S_grid - strike_price).argmin()]
        predictions.append(predicted_price)

    return predictions