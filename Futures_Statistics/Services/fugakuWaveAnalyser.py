import itertools
import time

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np

# Function to calculate the profit for ENH
def profit_ENH(targets, takeouts, n):
    if n ==0 :
        return targets[0]*takeouts[0]/100


    profit = 0
    amount_removed = 0
    if n == len(targets):
        profit = 0
        for i in range(n):
            profit = profit + targets[i]*takeouts[i]


        print("lalal")
        profit = profit / 100
        return (profit - targets[n-1])


    #calculate max reached
    for i in range(n+1):

        profit = profit +targets[i]*takeouts[i]
        #print(f"secured {profit/100}")
        amount_removed = amount_removed +takeouts[i]
    #add remainign realizing
    profit = profit + (100-amount_removed)/100*targets[n-1]
    #print(f"adding remaining : {(100-amount_removed)/100*targets[n-1]/100}")
    #add remainig opoosite realizing
    profit = profit / 100
    profit = profit - targets[n-1]
    #print(f"removing from other {targets[n-1]}")
    return profit

# Function to generate dynamic targets
def generate_targets(n):
    targets = []
    for comb in itertools.combinations(range(5, 51, 5), n-1):
        target = list(comb) + [50]
        if all(target[i] >= target[i-1] + 5 for i in range(1, len(target))):
            targets.append(target)
    return targets

# Function to generate takeouts
def generate_takeouts(n):
    return [combo for combo in itertools.combinations(range(1, 101), n) if sum(combo) == 100 and all(x >= 10 for x in combo)]

# Function to plot the profit
def plot_profit(n,x):
    X = generate_targets(n)

    # X = [
    #     # first all with target 1 = 5
    #     [2.5, 5, 7.5, 10, 20],
    #     [2.5, 5, 7.5, 10, 30],
    #     [2.5, 5, 7.5, 10, 40],
    #     [2.5, 5, 7.5, 10, 50],
    #     [5, 10, 15, 20, 25],
    #     [5, 10, 15, 20, 30],
    #     [5, 10, 15, 20, 35],
    #     [5, 10, 15, 20, 40],
    #     [5, 10, 15, 20, 45],
    #     [5, 10, 15, 20, 50],
    #     [5, 7.5, 15, 20, 30],
    #     [5, 7.5, 15, 20, 40],
    #     [5, 7.5, 15, 20, 50]
    #
    # ]
    Y = generate_takeouts(n)

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')

    profits = np.zeros((len(X), len(Y)))
    for i, x_combination in enumerate(X):
        for j, y_combination in enumerate(Y):
            profits[i, j] = profit_ENH(x_combination, y_combination, x)
            #print(f"targets {x_combination} and takeouts {y_combination} gives profit {profits[i, j]}")
            #time.sleep(20)
    counter = 0
    for i in range(len(profits)):
        for j in range(len(profits[i])):
            counter = counter+1
    print(counter)
    print(len(X)*len(Y))
    # Step 3: Plot a 3D diagram
    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')
    X=sorted(X)
    Y=sorted(Y)
    # Create grid coordinates for x and y
    X, Y = np.meshgrid(np.arange(len(X)), np.arange(len(Y)))
    profits = profits.T

    # Plot the surface
    ax.plot_surface(X, Y, profits, cmap='viridis')

    # Customize the plot
    ax.set_xlabel('X combinations')
    ax.set_ylabel('Y combinations')
    ax.set_zlabel('Profits')

    # Show the plot
    plt.show()



# Plotting profit for n = 4
plot_profit(4,4)
