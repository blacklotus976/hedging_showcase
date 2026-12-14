import pandas as pd
import numpy as np
from timesfm import TimesFMPreprocessor, TimesFM


def predict_pretrained_pct_change(df, horizon_len=1):
    """
    Predict the next pct change using pretrained TimesFM.
    Assumes 'close' column exists in df.
    """
    assert 'close' in df.columns, "DataFrame must include 'close' column"

    close_prices = df['close'].values[-96:]  # last 96 values
    if len(close_prices) < 96:
        raise ValueError("Not enough data (need at least 96 rows)")

    # Format Input
    history = close_prices.reshape(1, -1)  # shape (1, 96)
    preprocessor = TimesFMPreprocessor()
    scaler, scaled_history = preprocessor.fit_transform(history)

    # Load Pretrained Model
    model = TimesFM(
        context_len=96,
        horizon_len=horizon_len,
        num_samples=1,
        device='cpu'  # change to 'cuda' if available
    )

    # Predict next value(s)
    forecast = model.generate(scaled_history)
    predicted_price = preprocessor.inverse_transform(forecast)[0][0]

    # Calculate pct change vs last known close
    last_close = close_prices[-1]
    pct_change = (predicted_price - last_close) / last_close * 100

    return {
        'predicted_price': predicted_price,
        'last_close': last_close,
        'pct_change': pct_change
    }
