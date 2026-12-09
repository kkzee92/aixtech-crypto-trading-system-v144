"""Enhanced zero-trust security helpers: expanded redaction, multi-stat + correlation + autocorr + velocity anomaly, Merkle audits, HMAC, DP noise, key rotation sim (v144)."""
import hashlib
import hmac
import json
import re
from typing import Dict, Any, List
from cryptography.fernet import Fernet
import os
import time
from datetime import datetime
import numpy as np

def get_fernet() -> Fernet:
    key = os.environ.get("ENCRYPTION_KEY")
    if not key:
        key = Fernet.generate_key().decode()
    return Fernet(key.encode() if isinstance(key, str) else key)

def encrypt_data(data: str) -> str:
    return get_fernet().encrypt(data.encode()).decode()

def decrypt_data(token: str) -> str:
    return get_fernet().decrypt(token.encode()).decode()

class AuditLog:
    def __init__(self):
        self.chain: List[str] = []

    def log(self, event: Dict[str, Any]) -> str:
        event = {**event, "timestamp": datetime.utcnow().isoformat() + "Z"}
        payload = json.dumps(event, sort_keys=True)
        prev = self.chain[-1] if self.chain else "genesis"
        digest = hashlib.sha256(f"{prev}:{payload}".encode()).hexdigest()
        self.chain.append(digest)
        return digest

    def merkle_root(self) -> str:
        if not self.chain:
            return "empty"
        hashes = self.chain[:]
        while len(hashes) > 1:
            if len(hashes) % 2:
                hashes.append(hashes[-1])
            hashes = [hashlib.sha256(f"{hashes[i]}{hashes[i+1]}".encode()).hexdigest()
                      for i in range(0, len(hashes), 2)]
        return hashes[0]

def _stats(arr: np.ndarray):
    if len(arr) < 5:
        return 0, 0, 0
    mean = np.mean(arr)
    std = np.std(arr)
    skew = float(np.mean(((arr - mean) / (std + 1e-10))**3)) if std > 0 else 0
    kurt = float(np.mean(((arr - mean) / (std + 1e-10))**4)) if std > 0 else 0
    return skew, kurt, std

def detect_anomaly(values: List[float], threshold: float = 3.0, multi_window: bool = True) -> bool:
    if len(values) < 5:
        return False
    arr = np.array(values)
    mean = np.mean(arr)
    std = np.std(arr)
    mad = np.median(np.abs(arr - np.median(arr)))
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    z = abs(values[-1] - mean) / (std + 1e-10)
    mad_z = abs(values[-1] - np.median(arr)) / (1.4826 * mad + 1e-10)
    iqr_out = values[-1] < (q1 - 1.5 * iqr) or values[-1] > (q3 + 1.5 * iqr)
    skew, kurt, _ = _stats(arr)
    extreme_skew = abs(skew) > 2.5
    extreme_kurt = kurt > 8.0
    anomaly = z > threshold or mad_z > threshold or iqr_out or extreme_skew or extreme_kurt
    if multi_window and len(values) >= 20:
        short = values[-10:]
        short_z = abs(short[-1] - np.mean(short)) / (np.std(short) + 1e-10)
        anomaly = anomaly or short_z > threshold * 0.7
    # Correlation anomaly proxy
    if len(values) >= 10:
        corr_proxy = np.corrcoef(values[-10:], range(10))[0, 1]
        if abs(corr_proxy) < 0.1 and z > 2.0:
            anomaly = True
    # Autocorrelation proxy (lag-1)
    if len(values) >= 8:
        ac = np.corrcoef(values[:-1], values[1:])[0, 1]
        if abs(ac) < 0.05 and z > 2.5:
            anomaly = True
    # Velocity (rate of change) anomaly
    if len(values) >= 6:
        diffs = np.diff(values[-6:])
        vel_z = abs(diffs[-1] - np.mean(diffs)) / (np.std(diffs) + 1e-10)
        if vel_z > threshold * 0.8:
            anomaly = True
    return anomaly

def redact_secrets(text: str) -> str:
    patterns = [
        (r'(api[_-]?key|secret|private[_-]?key|seed|mnemonic|token|password|session|openai|bearer|sk-|xai-|anthropic)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'\b[0-9a-fA-F]{64}\b', '***PRIVATE_KEY_REDACTED***'),
        (r'\b([a-z]+\s+){11,23}[a-z]+\b', '***MNEMONIC_REDACTED***'),
        (r'AKIA[0-9A-Z]{16}', '***AWS_KEY_REDACTED***'),
        (r'ghp_[0-9a-zA-Z]{36}', '***GITHUB_PAT_REDACTED***'),
        (r'sk-[0-9a-zA-Z]{48}', '***OPENAI_KEY_REDACTED***'),
        (r'eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+', '***JWT_REDACTED***'),
        (r'(0x[a-fA-F0-9]{40})', '***ETH_ADDRESS_REDACTED***'),
        (r'(bc1[a-zA-Z0-9]{25,39})', '***BTC_ADDRESS_REDACTED***'),
        (r'([1-9A-HJ-NP-Za-km-z]{32,44})', '***SOL_ADDRESS_REDACTED***'),
        (r'(sess_[a-zA-Z0-9]{20,})', '***SESSION_REDACTED***'),
        (r'(-----BEGIN [A-Z ]+PRIVATE KEY-----)', '***PEM_KEY_REDACTED***'),
        (r'(xai-[0-9a-zA-Z]{20,})', '***XAI_KEY_REDACTED***'),
        (r'(sk-ant-[0-9a-zA-Z-]{40,})', '***ANTHROPIC_KEY_REDACTED***'),
        (r'(AIza[0-9A-Za-z\-_]{35})', '***GOOGLE_API_KEY_REDACTED***'),
        (r'(\d{8,10}:[A-Za-z0-9_-]{35})', '***TELEGRAM_BOT_TOKEN_REDACTED***'),
        (r'(MT[A-Za-z0-9]{20,}\.[A-Za-z0-9_-]{10,})', '***DISCORD_TOKEN_REDACTED***'),
        (r'(xox[baprs]-[0-9a-zA-Z-]{10,})', '***SLACK_TOKEN_REDACTED***'),
        (r'(ghp_[0-9a-zA-Z]{36}|github_pat_[0-9a-zA-Z_]{82})', '***GITHUB_TOKEN_REDACTED***'),
        (r'(binance|bybit|okx|kraken|coinbase|hyperliquid|kucoin|gate|bitget)[_-]?key[=:]\s*[a-zA-Z0-9]{20,}', '***EXCHANGE_KEY_REDACTED***'),
        (r'(T[A-Za-z0-9]{33})', '***TRON_ADDRESS_REDACTED***'),
        (r'(sk_live_[0-9a-zA-Z]{24,})', '***STRIPE_KEY_REDACTED***'),
        (r'(AC[a-zA-Z0-9]{32})', '***TWILIO_SID_REDACTED***'),
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text, flags=re.I)
    return text

def sanitize_input(value: Any) -> Any:
    if isinstance(value, str):
        return re.sub(r'[<>\"\';]', '', value)[:500]
    if isinstance(value, (int, float)):
        return float(np.clip(value, -1e9, 1e9))
    return value

class RateLimiter:
    def __init__(self, max_calls: int = 10, window_sec: float = 60.0):
        self.max_calls = max_calls
        self.window_sec = window_sec
        self.calls: List[float] = []

    def allow(self) -> bool:
        now = time.time()
        self.calls = [t for t in self.calls if now - t < self.window_sec]
        if len(self.calls) >= self.max_calls:
            return False
        self.calls.append(now)
        return True

def sign_signal(signal: Dict[str, Any], key: str = "demo_hmac_key") -> str:
    payload = json.dumps(signal, sort_keys=True)
    return hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()

def add_dp_noise(value: float, epsilon: float = 1.0) -> float:
    scale = 1.0 / epsilon
    return value + np.random.laplace(0, scale)

def simulate_key_rotation(old_key: str) -> str:
    """Simulate key rotation for HMAC/encryption stubs. Research only."""
    return hashlib.sha256((old_key + "rotated_v144").encode()).hexdigest()[:32]
