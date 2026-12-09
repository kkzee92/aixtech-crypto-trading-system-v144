import pandas as pd
from crypto_trading.strategies import generate_signals
from crypto_trading.data import generate_synthetic_candles

def test_generate_signals():
    df = generate_synthetic_candles(n=100)
    signals = generate_signals(df, "major")
    assert isinstance(signals, list)
    assert len(signals) >= 1
    assert "bias" in signals[0]
    assert "score" in signals[0]
