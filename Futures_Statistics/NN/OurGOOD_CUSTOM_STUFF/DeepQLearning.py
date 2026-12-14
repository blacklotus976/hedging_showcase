from tqdm import tqdm
import numpy as np
import pandas as pd
import gym
from gym import spaces
import tensorflow as tf
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Dense, Conv1D, Flatten
from tensorflow.keras.optimizers import Adam
from collections import deque
import random
import ccxt
import os

from Futures_Statistics.Services import UiUiTheAnalyser as uiui
from Futures_Statistics.Tests.BackTesting.BackTestingService import utilities

# Initialize exchange and utility
exchange = ccxt.binance()
util = utilities(exchange)

# Trading Environment
class TradingEnv(gym.Env):
    def __init__(self, df, initial_balance=10000, lookback_window_size=50):
        super(TradingEnv, self).__init__()

        self.df = df.copy()
        self.initial_balance = initial_balance
        self.lookback_window_size = lookback_window_size

        # Define action and observation space
        self.action_space = spaces.Discrete(3)  # 0: Hold, 1: Buy, 2: Sell
        self.observation_space = spaces.Box(low=-np.inf, high=np.inf, shape=(lookback_window_size, len(self.df.columns)), dtype=np.float32)

        self.reset()

    def reset(self):
        self.balance = self.initial_balance
        self.net_worth = self.initial_balance
        self.positions = []
        self.current_step = self.lookback_window_size
        self.total_pnl = 0
        self.trade_count = 0

        self.state = np.array(self.df.iloc[self.current_step - self.lookback_window_size:self.current_step])
        return self.state

    def step(self, action):
        current_price = self.df['close'].iloc[self.current_step]
        reward = 0

        if action == 1:  # Buy
            self.positions.append((current_price, self.df.index[self.current_step]))

        elif action == 2 and len(self.positions) > 0:  # Sell
            bought_price, bought_date = self.positions.pop(0)
            reward = max(current_price - bought_price, 0)
            self.balance += reward
            self.total_pnl += reward
            self.trade_count += 1

        self.net_worth = self.balance + sum([current_price - price for price, _ in self.positions])
        self.current_step += 1
        done = self.current_step >= len(self.df) - 1
        print(f"step: {self.current_step} out of {len(self.df) - 1}")

        obs = np.array(self.df.iloc[self.current_step - self.lookback_window_size:self.current_step])
        return obs, reward, done, {}

    def render(self, mode='human'):
        print(f"[RENDER] Step: {self.current_step}, Balance: {self.balance}, Net Worth: {self.net_worth}")

def build_dqn(input_shape, action_space):
    model = Sequential()
    model.add(Conv1D(32, kernel_size=3, activation='relu', input_shape=input_shape))
    model.add(Flatten())
    model.add(Dense(256, activation='relu'))
    model.add(Dense(action_space, activation='linear'))
    model.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
    print("[MODEL] DQN Model Built")
    return model

    # Training DQN
def train_dqn(env, model, episodes=1000, gamma=0.99, epsilon=1.0, epsilon_min=0.01, epsilon_decay=0.995):
    replay_buffer = deque(maxlen=1000)
    counter = 0
    for episode in range(episodes):
        counter += 1
        state = env.reset()
        state = state.reshape((1, state.shape[0], state.shape[1]))
        done = False
        total_reward = 0
        print(f"\n[EPISODE {episode + 1}] Starting new episode.")

        while not done:
            if np.random.rand() <= epsilon:
                action = random.randrange(env.action_space.n)
                print(f"[ACTION] Randomly chosen action: {action} (epsilon={epsilon})")
            else:
                q_values = model.predict(state)
                action = np.argmax(q_values[0])
                print(f"[ACTION] Model chose action: {action}")

            next_state, reward, done, _ = env.step(action)
            next_state = next_state.reshape((1, next_state.shape[0], next_state.shape[1]))
            replay_buffer.append((state, action, reward, next_state, done))
            state = next_state
            total_reward += reward

            print(f"[REWARD] Reward received: {reward}, Total reward: {total_reward}")

            if len(replay_buffer) > 32:
                minibatch = random.sample(replay_buffer, 32)
                mini_counter = 0
                total_trains = len(minibatch)
                for s, a, r, ns, d in minibatch:
                    mini_counter += 1
                    target = r
                    if not d:
                        target = r + gamma * np.amax(model.predict(ns)[0])
                    target_f = model.predict(s)
                    target_f[0][a] = target
                    model.fit(s, target_f, epochs=1, verbose=0)
                    print(
                        f"[TRAINING] Updated Q-network for action {a} with target {target} -- EPISODE: {counter} -- Train No: {mini_counter}/{total_trains}")

        epsilon = max(epsilon_min, epsilon * epsilon_decay)
        print(f"[EPISODE {episode + 1}] Total Reward: {total_reward}, Epsilon: {epsilon}")

    # Save the trained model
    model.save('dqn_model.h5')
    print("[MODEL] Trained model saved as 'dqn_model.h5'")

def load_model(filepath):
    if os.path.exists(filepath):
        model = tf.keras.models.load_model(filepath)
        print(f"[MODEL] Loaded model from '{filepath}'")
        return model
    else:
        print(f"[ERROR] No model found at '{filepath}'")
        return None


def backtest_dqn(env, model):
    state = env.reset()
    state = state.reshape((1, state.shape[0], state.shape[1]))
    done = False
    total_reward = 0
    print(f"\n[BACKTEST] Starting backtest.")

    while not done:
        q_values = model.predict(state)
        action = np.argmax(q_values[0])

        # Log the Q-values for debugging
        print(f"[Q-VALUES] {q_values[0]}")

        next_state, reward, done, _ = env.step(action)
        next_state = next_state.reshape((1, next_state.shape[0], next_state.shape[1]))
        state = next_state

        total_reward += reward

        print(f"[ACTION] Model chose action: {action}, [REWARD] Reward: {reward}, Net Worth: {env.net_worth}")
        env.render()

    print(
        f"\n[BACKTEST COMPLETE] Total PnL: {env.total_pnl}, Total Trades: {env.trade_count}, Total Reward: {total_reward}")

EPISODES = 1000
# Define the path for saving the model in the native Keras format
documents_path = os.path.join(os.path.expanduser("~"), "Documents")
model_path = os.path.join(documents_path, "dqn_model.keras")

# Fetch data and prepare the DataFrame
df, data_list = util.fetch_ohlcv('BTC/USDT', '1m', "2024-01-01T12:00:00Z", "2024-08-01T18:00:00Z")
df = df.drop(columns=['timestamp'])
df['dummy'] = 0.0
df = df.astype(np.float32)

# Build the model
model = build_dqn((50, df.shape[1]), 3)
env = TradingEnv(df)
#
# # Train the model
train_dqn(env, model, episodes=EPISODES)

# Save the trained model to the Documents directory using native Keras format
model.save(model_path, save_format='keras')
print(f"Model saved to {model_path}")

# Load the model from the Documents directory
model = load_model(model_path)
print(f"Model loaded from {model_path}")

# Backtest the model
if model:
    backtest_dqn(env, model)
else:
    print("Failed to load the model.")
