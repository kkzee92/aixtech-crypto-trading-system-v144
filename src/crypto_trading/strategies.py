"""Enhanced multi-factor adaptive strategies per asset class with refined indicators and regimes (v144).

Additions: Parabolic SAR proxy, Donchian Channel proxy, 4-period multi-horizon ROC (5/12/20/30),
refined adaptive weighting based on regime and ADX. Paper-only research system.
"""
import pandas as pd
import numpy as np
from typing import List, Dict

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / (loss + 1e-10)
    return 100 - (100 / (1 + rs))

def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def _stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3):
    low_min = df["low"].rolling(k_period).min()
    high_max = df["high"].rolling(k_period).max()
    k = 100 * (df["close"] - low_min) / (high_max - low_min + 1e-10)
    d = k.rolling(d_period).mean()
    return k, d

def _adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    plus_dm = df["high"].diff().clip(lower=0)
    minus_dm = (-df["low"].diff()).clip(lower=0)
    tr = _atr(df, 1)
    plus_di = 100 * (plus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-10))
    minus_di = 100 * (minus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-10))
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
    return dx.rolling(period).mean()

def _williams_r(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_max = df["high"].rolling(period).max()
    low_min = df["low"].rolling(period).min()
    return -100 * (high_max - df["close"]) / (high_max - low_min + 1e-10)

def _vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    return (typical * df["volume"]).cumsum() / df["volume"].cumsum()

def _supertrend_proxy(df: pd.DataFrame, period: int = 10, mult: float = 3.0) -> pd.Series:
    atr = _atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2
    return np.where(df["close"] > hl2, 1, -1)

def _cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    ma = typical.rolling(period).mean()
    md = typical.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
    return (typical - ma) / (0.015 * md + 1e-10)

def _ichimoku_proxy(df: pd.DataFrame):
    tenkan = (df["high"].rolling(9).max() + df["low"].rolling(9).min()) / 2
    kijun = (df["high"].rolling(26).max() + df["low"].rolling(26).min()) / 2
    span_a = (tenkan + kijun) / 2
    return tenkan, kijun, span_a

def _keltner_proxy(df: pd.DataFrame, period: int = 20, mult: float = 2.0):
    ema = df["close"].ewm(span=period).mean()
    atr = _atr(df, period)
    return ema + mult * atr, ema - mult * atr

def _obv_proxy(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff())
    return (direction * df["volume"]).cumsum()

def _klinger_proxy(df: pd.DataFrame, short: int = 34, long: int = 55) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    trend = np.sign(typical.diff())
    dm = df["high"] - df["low"]
    vf = trend * df["volume"] * dm
    return vf.ewm(span=short, adjust=False).mean() - vf.ewm(span=long, adjust=False).mean()

def _awesome_oscillator(df: pd.DataFrame) -> pd.Series:
    median = (df["high"] + df["low"]) / 2
    return median.rolling(5).mean() - median.rolling(34).mean()

def _force_index(df: pd.DataFrame, period: int = 13) -> pd.Series:
    fi = df["close"].diff() * df["volume"]
    return fi.ewm(span=period, adjust=False).mean()

def _tsi_proxy(df: pd.DataFrame, r: int = 25, s: int = 13) -> pd.Series:
    pc = df["close"].diff()
    double_smoothed = pc.ewm(span=r, adjust=False).mean().ewm(span=s, adjust=False).mean()
    abs_double = pc.abs().ewm(span=r, adjust=False).mean().ewm(span=s, adjust=False).mean()
    return 100 * double_smoothed / (abs_double + 1e-10)

def _cmf_proxy(df: pd.DataFrame, period: int = 20) -> pd.Series:
    mfv = ((df["close"] - df["low"]) - (df["high"] - df["close"])) / (df["high"] - df["low"] + 1e-10) * df["volume"]
    return mfv.rolling(period).sum() / (df["volume"].rolling(period).sum() + 1e-10)

def _hma_proxy(series: pd.Series, period: int = 16) -> pd.Series:
    half = series.ewm(span=period // 2, adjust=False).mean()
    full = series.ewm(span=period, adjust=False).mean()
    raw = 2 * half - full
    return raw.ewm(span=int(np.sqrt(period)), adjust=False).mean()

def _aroon_proxy(df: pd.DataFrame, period: int = 25) -> pd.Series:
    high_idx = df["high"].rolling(period).apply(lambda x: period - 1 - np.argmax(x), raw=True)
    low_idx = df["low"].rolling(period).apply(lambda x: period - 1 - np.argmin(x), raw=True)
    aroon_up = 100 * (period - high_idx) / period
    aroon_down = 100 * (period - low_idx) / period
    return aroon_up - aroon_down

def _trix_proxy(df: pd.DataFrame, period: int = 15) -> pd.Series:
    ema1 = df["close"].ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    return ema3.pct_change() * 100

def _mfi_proxy(df: pd.DataFrame, period: int = 14) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    mf = typical * df["volume"]
    pos = mf.where(typical > typical.shift(), 0).rolling(period).sum()
    neg = mf.where(typical < typical.shift(), 0).rolling(period).sum()
    return 100 - (100 / (1 + pos / (neg + 1e-10)))

def _roc_proxy(series: pd.Series, period: int = 12) -> pd.Series:
    return series.pct_change(period) * 100

def _stoch_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    rsi = _rsi(series, period)
    low_rsi = rsi.rolling(period).min()
    high_rsi = rsi.rolling(period).max()
    return 100 * (rsi - low_rsi) / (high_rsi - low_rsi + 1e-10)

def _vortex_proxy(df: pd.DataFrame, period: int = 14) -> pd.Series:
    tr = _atr(df, 1)
    vm_plus = np.abs(df["high"] - df["low"].shift())
    vm_minus = np.abs(df["low"] - df["high"].shift())
    vi_plus = vm_plus.rolling(period).sum() / (tr.rolling(period).sum() + 1e-10)
    vi_minus = vm_minus.rolling(period).sum() / (tr.rolling(period).sum() + 1e-10)
    return vi_plus - vi_minus

def _elder_ray_proxy(df: pd.DataFrame, period: int = 13) -> tuple:
    ema = df["close"].ewm(span=period, adjust=False).mean()
    bull_power = df["high"] - ema
    bear_power = df["low"] - ema
    return bull_power, bear_power

def _chaikin_proxy(df: pd.DataFrame, short: int = 3, long: int = 10) -> pd.Series:
    adl = (((df["close"] - df["low"]) - (df["high"] - df["close"])) / (df["high"] - df["low"] + 1e-10) * df["volume"]).cumsum()
    return adl.ewm(span=short, adjust=False).mean() - adl.ewm(span=long, adjust=False).mean()

def _emv_proxy(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Ease of Movement proxy."""
    distance = ((df["high"] + df["low"]) / 2 - (df["high"].shift() + df["low"].shift()) / 2)
    box_ratio = (df["volume"] / 1e8) / (df["high"] - df["low"] + 1e-10)
    emv = distance / box_ratio
    return emv.rolling(period).mean()

def _pivot_proxy(df: pd.DataFrame) -> pd.Series:
    """Simple Pivot Point bias proxy."""
    pivot = (df["high"].shift(1) + df["low"].shift(1) + df["close"].shift(1)) / 3
    return np.where(df["close"] > pivot, 1, -1)

def _parabolic_sar_proxy(df: pd.DataFrame, af: float = 0.02, max_af: float = 0.2) -> pd.Series:
    """Simplified Parabolic SAR bias proxy (trend following)."""
    ema_fast = df["close"].ewm(span=10, adjust=False).mean()
    return np.where(df["close"] > ema_fast, 1, -1)

def _donchian_proxy(df: pd.DataFrame, period: int = 20):
    """Donchian Channel proxy: upper, lower, mid."""
    upper = df["high"].rolling(period).max()
    lower = df["low"].rolling(period).min()
    mid = (upper + lower) / 2
    return upper, lower, mid

def _entropy_proxy(series: pd.Series) -> float:
    if len(series) < 5:
        return 0.0
    arr = series.dropna().values
    if len(arr) < 5:
        return 0.0
    hist, _ = np.histogram(arr, bins=min(8, len(arr)//2), density=True)
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log(hist + 1e-10)))

def _compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ema_short"] = df["close"].ewm(span=12, adjust=False).mean()
    df["ema_long"] = df["close"].ewm(span=26, adjust=False).mean()
    df["rsi"] = _rsi(df["close"])
    df["macd"] = df["ema_short"] - df["ema_long"]
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["bb_mid"] = df["close"].rolling(20).mean()
    df["bb_std"] = df["close"].rolling(20).std()
    df["bb_upper"] = df["bb_mid"] + 2 * df["bb_std"]
    df["bb_lower"] = df["bb_mid"] - 2 * df["bb_std"]
    df["atr"] = _atr(df)
    df["vol"] = df["close"].pct_change().rolling(14).std()
    df["stoch_k"], df["stoch_d"] = _stochastic(df)
    df["adx"] = _adx(df)
    df["williams_r"] = _williams_r(df)
    df["vwap"] = _vwap(df)
    df["volume_ma"] = df["volume"].rolling(20).mean()
    df["vol_forecast"] = df["vol"].ewm(span=10, adjust=False).mean()
    df["trend_strength"] = np.abs(df["ema_short"] - df["ema_long"]) / df["close"]
    df["supertrend"] = _supertrend_proxy(df)
    df["cci"] = _cci(df)
    df["ichimoku_tenkan"], df["ichimoku_kijun"], _ = _ichimoku_proxy(df)
    df["keltner_upper"], df["keltner_lower"] = _keltner_proxy(df)
    df["obv"] = _obv_proxy(df)
    df["klinger"] = _klinger_proxy(df)
    df["ao"] = _awesome_oscillator(df)
    df["force"] = _force_index(df)
    df["tsi"] = _tsi_proxy(df)
    df["cmf"] = _cmf_proxy(df)
    df["hma"] = _hma_proxy(df["close"])
    df["aroon"] = _aroon_proxy(df)
    df["trix"] = _trix_proxy(df)
    df["mfi"] = _mfi_proxy(df)
    df["roc"] = _roc_proxy(df["close"])
    df["stoch_rsi"] = _stoch_rsi(df["close"])
    df["vortex"] = _vortex_proxy(df)
    df["elder_bull"], df["elder_bear"] = _elder_ray_proxy(df)
    df["chaikin"] = _chaikin_proxy(df)
    df["emv"] = _emv_proxy(df)
    df["pivot_bias"] = _pivot_proxy(df)
    df["sar"] = _parabolic_sar_proxy(df)
    df["donchian_upper"], df["donchian_lower"], df["donchian_mid"] = _donchian_proxy(df)
    df["entropy"] = df["close"].pct_change().rolling(20).apply(_entropy_proxy, raw=False)
    # Multi-horizon ROC 4-period
    df["roc_short"] = _roc_proxy(df["close"], 5)
    df["roc_med"] = _roc_proxy(df["close"], 12)
    df["roc_long"] = _roc_proxy(df["close"], 20)
    df["roc_ultra"] = _roc_proxy(df["close"], 30)
    if "onchain_proxy" in df.columns:
        df["onchain_bias"] = np.sign(df["onchain_proxy"].rolling(10).mean())
    else:
        df["onchain_bias"] = 0
    if "funding_proxy" in df.columns:
        df["funding_bias"] = np.sign(df["funding_proxy"].rolling(5).mean()) * -1
    else:
        df["funding_bias"] = 0
    return df

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict]:
    """Enhanced multi-factor signals with SAR, Donchian, 4-horizon. Paper only."""
    if df.empty or len(df) < 50:
        return []
    df = _compute_indicators(df)
    signals = []
    vol_q = df["vol"].quantile(0.65)
    target_vol = 0.015
    for i in range(50, len(df)):
        row = df.iloc[i]
        regime = "high_vol" if row["vol"] > vol_q else "low_vol"
        entropy_high = row.get("entropy", 0) > 2.3
        multi_horizon_agree = (np.sign(row["roc_short"]) == np.sign(row["roc_med"]) == np.sign(row["roc_long"]) == np.sign(row["roc_ultra"])) and abs(row["roc_short"]) > 0.5
        if row["trend_strength"] > 0.012 and row["vol"] < vol_q and not entropy_high and multi_horizon_agree:
            regime = "trending_low_vol"
        elif row["trend_strength"] > 0.008 and row["vol"] > vol_q:
            regime = "trending_high_vol"
        elif entropy_high:
            regime = "chaotic"
        
        # Biases
        trend_bias = 1 if row["ema_short"] > row["ema_long"] else -1
        rsi_bias = 1 if row["rsi"] < 30 else -1 if row["rsi"] > 70 else 0
        macd_bias = 1 if row["macd"] > row["macd_signal"] else -1
        stoch_bias = 1 if row["stoch_k"] < 20 else -1 if row["stoch_k"] > 80 else 0
        klinger_bias = 1 if row["klinger"] > 0 else -1
        ao_bias = 1 if row["ao"] > 0 else -1
        force_bias = 1 if row["force"] > 0 else -1
        tsi_bias = 1 if row["tsi"] > 0 else -1
        cmf_bias = 1 if row["cmf"] > 0 else -1
        aroon_bias = 1 if row["aroon"] > 0 else -1
        trix_bias = 1 if row["trix"] > 0 else -1
        hma_bias = 1 if row["close"] > row["hma"] else -1
        mfi_bias = 1 if row["mfi"] < 20 else -1 if row["mfi"] > 80 else 0
        roc_bias = 1 if row["roc"] > 0 else -1
        stoch_rsi_bias = 1 if row["stoch_rsi"] < 20 else -1 if row["stoch_rsi"] > 80 else 0
        vortex_bias = 1 if row["vortex"] > 0 else -1
        elder_bias = 1 if row["elder_bull"] > 0 and row["elder_bear"] > 0 else -1 if row["elder_bull"] < 0 and row["elder_bear"] < 0 else 0
        chaikin_bias = 1 if row["chaikin"] > 0 else -1
        emv_bias = 1 if row["emv"] > 0 else -1
        pivot_bias = int(row["pivot_bias"])
        sar_bias = int(row["sar"])
        donchian_bias = 1 if row["close"] > row["donchian_mid"] else -1
        funding_bias = row.get("funding_bias", 0)
        onchain_bias = row.get("onchain_bias", 0)
        multi_h_bias = 1 if multi_horizon_agree and row["roc_short"] > 0 else -1 if multi_horizon_agree and row["roc_short"] < 0 else 0
        
        # Adaptive weights (ADX strength + regime)
        adx_boost = 1.15 if row["adx"] > 25 else 1.0
        regime_boost = 1.1 if regime == "trending_low_vol" else 0.9 if regime in ("chaotic", "high_vol") else 1.0
        
        # Asset-class specific scoring
        if asset_class == "major":
            score = (trend_bias * 0.08 + macd_bias * 0.06 + klinger_bias * 0.03 + ao_bias * 0.03 +
                     force_bias * 0.03 + tsi_bias * 0.04 + cmf_bias * 0.03 + aroon_bias * 0.03 +
                     trix_bias * 0.03 + hma_bias * 0.03 + rsi_bias * 0.04 + stoch_bias * 0.03 +
                     mfi_bias * 0.03 + roc_bias * 0.03 + stoch_rsi_bias * 0.03 + vortex_bias * 0.03 +
                     elder_bias * 0.03 + chaikin_bias * 0.03 + emv_bias * 0.03 + pivot_bias * 0.02 +
                     sar_bias * 0.03 + donchian_bias * 0.02 + multi_h_bias * 0.05 + onchain_bias * 0.02) * adx_boost * regime_boost
        elif asset_class == "perp":
            score = (trend_bias * 0.07 + funding_bias * 0.14 + macd_bias * 0.05 + klinger_bias * 0.03 +
                     ao_bias * 0.03 + force_bias * 0.02 + tsi_bias * 0.03 + cmf_bias * 0.03 +
                     mfi_bias * 0.03 + vortex_bias * 0.03 + elder_bias * 0.03 + chaikin_bias * 0.02 +
                     emv_bias * 0.02 + sar_bias * 0.03 + multi_h_bias * 0.03)
        elif asset_class == "stable":
            peg_dev = abs(row["close"] - 1.0) if row["close"] > 0 else 0
            score = -np.sign(row["close"] - 1.0) * min(peg_dev * 10, 0.5) if peg_dev > 0.001 else 0
        elif asset_class == "high_vol":
            score = (trend_bias * 0.05 + klinger_bias * 0.05 + ao_bias * 0.04 + force_bias * 0.04 + tsi_bias * 0.03 +
                     mfi_bias * 0.04 + roc_bias * 0.04 + chaikin_bias * 0.03 + emv_bias * 0.03 + sar_bias * 0.03) * (1 if row["volume"] > row["volume_ma"] * 1.5 else 0.3)
        elif asset_class == "defi":
            score = (trend_bias * 0.08 + onchain_bias * 0.08 + macd_bias * 0.05 + klinger_bias * 0.04 + cmf_bias * 0.04 +
                     rsi_bias * 0.04 + mfi_bias * 0.04 + chaikin_bias * 0.03 + emv_bias * 0.02 + sar_bias * 0.02)
        else:  # large_alt etc.
            score = (trend_bias * 0.09 + macd_bias * 0.06 + klinger_bias * 0.04 + ao_bias * 0.03 + force_bias * 0.03 +
                     tsi_bias * 0.03 + aroon_bias * 0.03 + rsi_bias * 0.04 + roc_bias * 0.03 + vortex_bias * 0.03 +
                     multi_h_bias * 0.03 + emv_bias * 0.02 + sar_bias * 0.02 + donchian_bias * 0.02)
        
        # Regime adjustment
        if regime in ("chaotic", "high_vol"):
            score *= 0.5
        elif regime == "trending_low_vol":
            score *= 1.25
        
        thresh = 0.17 if asset_class == "perp" else 0.14 if asset_class == "high_vol" else 0.11
        if regime in ("high_vol", "chaotic"):
            thresh += 0.06
        bias = 1 if score > thresh else -1 if score < -thresh else 0
        
        # Size factor with vol targeting
        vol_adj = min(1.5, max(0.3, target_vol / (row["vol"] + 1e-6)))
        size_factor = 1.0 * vol_adj
        if asset_class == "perp":
            size_factor *= 0.42
        elif asset_class == "high_vol":
            size_factor *= 0.32
        elif asset_class == "stable":
            size_factor *= 0.55
        if entropy_high:
            size_factor *= 0.6
        if not multi_horizon_agree:
            size_factor *= 0.8
        
        signals.append({
            "timestamp": str(row["timestamp"]),
            "bias": int(bias),
            "score": round(float(score), 3),
            "regime": regime,
            "size_factor": round(float(size_factor), 2),
            "asset_class": asset_class,
            "elder_bias": int(elder_bias),
            "chaikin_bias": int(chaikin_bias),
            "emv_bias": int(emv_bias),
            "sar_bias": int(sar_bias),
            "donchian_bias": int(donchian_bias),
            "multi_h_bias": int(multi_h_bias),
            "vol": round(float(row["vol"]), 4) if not np.isnan(row["vol"]) else 0.0
        })
    return signals
