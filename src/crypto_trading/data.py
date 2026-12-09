"""Synthetic data generator for paper-only research (v144)."""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_synthetic_candles(n: int = 200, asset_class: str = "major", seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    start = datetime.utcnow() - timedelta(hours=n)
    timestamps = [start + timedelta(hours=i) for i in range(n)]
    base = 60000 if asset_class == "major" else 100 if asset_class in ("large_alt", "high_vol") else 1.0 if asset_class == "stable" else 2000 if asset_class == "defi" else 30000
    vol_scale = 0.001 if asset_class == "stable" else 0.015 if asset_class == "major" else 0.025
    returns = np.random.normal(0.00005, vol_scale, n)
    close = base * np.exp(np.cumsum(returns))
    open_ = np.roll(close, 1)
    open_[0] = close[0]
    high = np.maximum(open_, close) * (1 + np.abs(np.random.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * (1 - np.abs(np.random.normal(0, 0.008, n)))
    volume = np.random.lognormal(10, 1.2, n)
    df = pd.DataFrame({
        "timestamp": timestamps,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume
    })
    df["onchain_proxy"] = np.random.normal(0, 0.5, n).cumsum()
    df["funding_proxy"] = np.random.normal(0, 0.0005, n)
    return df
