#!/usr/bin/env python3

# File: gpt_crypto_lstm_predictor_direction_v3.py

# Description:

#   Αυτό το script φορτώνει ιστορικά δεδομένα κρυπτονομισμάτων (1H TF),

#   παράγει εκτενές feature engineering,

#   εκπαιδεύει ένα μοντέλο LSTM με Attention για binary πρόβλεψη κατεύθυνσης (Long=1 / Short=0),

#   και πραγματοποιεί backtest όλων των προβλέψεων.

#   Το target ορίζεται ως:

#     target = 1 αν close[t+1] > close[t], αλλιώς 0



import argparse

import numpy as np

import pandas as pd

import matplotlib.pyplot as plt

import tensorflow as tf

from tensorflow.keras import layers, models, callbacks, optimizers

from sklearn.preprocessing import StandardScaler

from sklearn.metrics import classification_report, confusion_matrix, precision_score, recall_score, f1_score

from sklearn.utils import class_weight



# reproducibility

np.random.seed(42)

tf.random.set_seed(42)



# ---------- Feature Engineering Helpers ----------

def compute_atr(df, window=14):

    high_low = df['high'] - df['low']

    high_close = (df['high'] - df['close'].shift()).abs()

    low_close = (df['low'] - df['close'].shift()).abs()

    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

    return tr.rolling(window).mean()



# ---------- Data Loading & Preparation ----------

def load_and_prepare(path, seq_len, body_filter=0.003, from_date=None, val_split_date=None):

    df = pd.read_csv(path, sep='\t', parse_dates=['Open time'])

    df.sort_values('Open time', inplace=True)

    df.drop_duplicates(subset='Open time', inplace=True)

    df.reset_index(drop=True, inplace=True)



    if from_date:

        df = df[df['Open time'] >= pd.to_datetime(from_date)]



    # Technical indicators

    df['ema_cross_down'] = (df['ema_50'] < df['ema_200']).astype(int)

    df['ema_cross_up'] = (df['ema_50'] > df['ema_200']).astype(int)

    df['macd_below_zero'] = (df['macd'] < 0).astype(int)

    df['macd_above_zero'] = (df['macd'] >= 0).astype(int)

    df['rsi_below_45'] = (df['rsi'] < 45).astype(int)

    df['rsi_above_55'] = (df['rsi'] > 55).astype(int)

    # Candle features

    df['bear_candle'] = (df['close'] < df['open']).astype(int)

    df['bull_candle'] = (df['close'] > df['open']).astype(int)

    df['bear_strength'] = (df['open'] - df['close']) / (df['high'] - df['low'] + 1e-9)

    df['bull_strength'] = (df['close'] - df['open']) / (df['high'] - df['low'] + 1e-9)

    # ATR & volatility

    df['atr'] = compute_atr(df)

    df['volatility'] = df['close'].rolling(window=seq_len).std()

    # Time features

    df['hour'] = df['Open time'].dt.hour

    df['dow'] = df['Open time'].dt.dayofweek

    df['hour_sin'] = np.sin(2 * np.pi * df['hour']/24)

    df['hour_cos'] = np.cos(2 * np.pi * df['hour']/24)

    df['dow_sin'] = np.sin(2 * np.pi * df['dow']/7)

    df['dow_cos'] = np.cos(2 * np.pi * df['dow']/7)

    # Candle body

    df['candle_body'] = (df['close'] - df['open']).abs()

    df['candle_direction'] = (df['close'] > df['open']).astype(int)

    df['body_pct'] = df['candle_body'] / df['open']



    # Binary target: based on threshold < -0.3% (Short=1 if price drops more than 0.3%)

    df['target'] = ((df['close'].shift(-1) - df['close']) / df['close'] < -0.003).astype(int)

    df.dropna(subset=['target', 'atr', 'volatility'], inplace=True)



    feature_cols = [

        'close','volume','ema_50','ema_200','rsi','macd',

        'ema_cross_down','ema_cross_up','macd_below_zero','macd_above_zero',

        'rsi_below_45','rsi_above_55','bear_candle','bull_candle',

        'bear_strength','bull_strength','atr','volatility',

        'hour_sin','hour_cos','dow_sin','dow_cos',

        'candle_body','candle_direction'

    ]



    if val_split_date:

        split_date = pd.to_datetime(val_split_date)

        df_train = df[df['Open time'] < split_date]

        df_val = df[df['Open time'] >= split_date]

    else:

        split_idx = int(len(df) * 0.8)

        df_train, df_val = df.iloc[:split_idx], df.iloc[split_idx:]



    def make_sequences(df_sub):

        Xs, ys, bodies = [], [], []

        X = df_sub[feature_cols].values

        y = df_sub['target'].values

        body = df_sub['body_pct'].values

        scaler = StandardScaler()

        Xscl = scaler.fit_transform(X)

        Xscl = np.clip(Xscl, -5, 5)

        for i in range(seq_len, len(Xscl)):

            Xs.append(Xscl[i-seq_len:i])

            ys.append(y[i])

            bodies.append(body[i])

        return np.array(Xs), np.array(ys), np.array(bodies)



    X_train, y_train, body_train = make_sequences(df_train)

    X_val, y_val, _ = make_sequences(df_val)

    mask = body_train > body_filter

    X_train, y_train = X_train[mask], y_train[mask]

    return X_train, X_val, y_train, y_val



# ---------- Attention Block ----------

def attention_block(inputs):

    score = layers.Dense(1, activation='tanh')(inputs)

    weights = layers.Softmax(axis=1)(score)

    context = layers.Multiply()([inputs, weights])

    return layers.Lambda(lambda x: tf.reduce_sum(x, axis=1))(context)



# ---------- Model Definition ----------

def build_model(input_shape, lr):

    inp = layers.Input(shape=input_shape)

    x = layers.LSTM(64, return_sequences=True)(inp)

    x = layers.Dropout(0.2)(x)

    x = attention_block(x)

    x = layers.Dense(32, activation='relu')(x)

    x = layers.Dropout(0.2)(x)

    out = layers.Dense(1, activation='sigmoid')(x)

    model = models.Model(inputs=inp, outputs=out)

    model.compile(optimizer=optimizers.Adam(learning_rate=lr), loss='binary_crossentropy', metrics=['accuracy'])

    return model



# ---------- Training & Evaluation ----------

def train_and_backtest(args):

    seq_len = args.seq_length

    X_train, X_val, y_train, y_val = load_and_prepare(

        args.data_path, seq_len, args.body_filter,

        from_date=args.from_date, val_split_date=args.val_split_date

    )

    model = build_model(X_train.shape[1:], args.learning_rate)

    cw = dict(enumerate(class_weight.compute_class_weight('balanced', classes=np.unique(y_train), y=y_train)))

    es = callbacks.EarlyStopping(monitor='val_loss', patience=args.patience, restore_best_weights=True)

    mc = callbacks.ModelCheckpoint(filepath=args.checkpoint, save_best_only=True, monitor='val_loss')

    history = model.fit(

        X_train, y_train,

        validation_data=(X_val, y_val),

        epochs=args.epochs,

        batch_size=args.batch_size,

        callbacks=[es, mc],

        class_weight=cw

    )

    plt.figure(figsize=(12,4))

    plt.subplot(1,2,1)

    plt.plot(history.history['accuracy'], label='Train Acc')

    plt.plot(history.history['val_accuracy'], label='Val Acc')

    plt.title('Accuracy'); plt.legend()

    plt.subplot(1,2,2)

    plt.plot(history.history['loss'], label='Train Loss')

    plt.plot(history.history['val_loss'], label='Val Loss')

    plt.title('Loss'); plt.legend()

    plt.show()



    # Predictions for confident short only

    y_prob = model.predict(X_val).ravel()

    conf_mask = y_prob < (1 - args.confidence_threshold)

    y_pred = (y_prob[conf_mask] < 0.5).astype(int)

    y_true = y_val[conf_mask]

    print(f"Predictions (Confident Short): {len(y_pred)} / {len(y_val)}")

    if len(y_pred) > 0:

        print(classification_report(y_true, y_pred, target_names=['No Spike','Short Spike']))

        cm = confusion_matrix(y_true, y_pred)

        print('Confusion matrix:' + str(cm))

        print('Precision:', precision_score(y_true, y_pred))

        print('Recall:', recall_score(y_true, y_pred))

        print('F1 Score:', f1_score(y_true, y_pred))

        plt.figure(figsize=(5,4))

        import seaborn as sns

        sns.heatmap(cm, annot=True, fmt='d')

        plt.title('Confident Short Matrix'); plt.xlabel('Predicted'); plt.ylabel('Actual')

        plt.show()

    else:

        print('No confident short predictions.')



    # Backtest save

    df_all = pd.read_csv(args.data_path, sep='\t', parse_dates=['Open time'])

    df_all.sort_values('Open time', inplace=True)

    df_all.drop_duplicates(subset='Open time', inplace=True)

    if args.from_date:

        df_all = df_all[df_all['Open time'] >= pd.to_datetime(args.from_date)]

    if args.val_split_date:

        df_back = df_all[df_all['Open time'] >= pd.to_datetime(args.val_split_date)]

    else:

        df_back = df_all.iloc[-len(y_val):]

    df_res = pd.DataFrame({

        'Open time': df_back['Open time'].iloc[seq_len:],

        'open': df_back['open'].iloc[seq_len:],

        'high': df_back['high'].iloc[seq_len:],

        'low': df_back['low'].iloc[seq_len:],

        'close': df_back['close'].iloc[seq_len:],

        'prediction': y_pred,

        'actual': y_true

    })

    df_res.to_csv('backtest_v3.csv', index=False)

    print('Backtest saved to backtest_v3.csv')



if __name__ == '__main__':

    parser = argparse.ArgumentParser()

    # Confidence threshold for filtering confident short predictions

    parser.add_argument('--confidence_threshold', type=float, default=0.6,

                        help='Confidence threshold for confident short prediction (default: 0.6)')

    parser.add_argument('--data_path', default='btc_1h_features.txt')

    parser.add_argument('--seq_length', type=int, default=20)

    parser.add_argument('--epochs', type=int, default=30)

    parser.add_argument('--batch_size', type=int, default=32)

    parser.add_argument('--learning_rate', type=float, default=1e-4)

    parser.add_argument('--patience', type=int, default=10)

    parser.add_argument('--body_filter', type=float, default=0.003)

    parser.add_argument('--from_date', type=str, default='2023-01-01')

    parser.add_argument('--val_split_date', type=str, default='2024-01-01')

    parser.add_argument('--checkpoint', default='model_v3.keras')

    args = parser.parse_args()

    train_and_backtest(args)