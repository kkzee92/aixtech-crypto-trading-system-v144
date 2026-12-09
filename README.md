# AIxTech Crypto Trading System v144

> Enhanced paper-only automated cryptocurrency trading information system with advanced multi-factor adaptive strategies per asset class (incl. Parabolic SAR proxy, Donchian Channel proxy, enhanced 4-period multi-horizon ROC, adaptive weighting, refined indicators from prior versions), and strengthened zero-trust cyber and data security architecture with expanded redaction, multi-stat + correlation + autocorrelation + velocity anomaly detection, improved Merkle audits, HMAC with rotation sim, and AI-agent harness principles for safe development.

**Disclaimer:** Research and educational purposes only. No live order execution, no withdrawal permissions, no financial advice. Cryptocurrency trading involves substantial risk of loss. This is a paper-only information and signal system.

## Overview
Builds on previous versions (v11–v143) and the AI coding-agent harness from [zeekiankok92/aixtech-agent-harness-demo](https://github.com/zeekiankok92/aixtech-agent-harness-demo). Features:

- Asset-class specific strategies: Majors (BTC/ETH), Large Alts, DeFi tokens, Stablecoins, High-Volatility alts, Perpetual Futures
- Advanced multi-factor signals: EMA, RSI, MACD, BB, Stoch, Williams, VWAP, ADX, ATR, Supertrend, Ichimoku, CCI, Keltner, OBV, Klinger, Awesome Oscillator, Force Index, TSI, CMF, HMA, Aroon, TRIX, MFI, ROC, StochRSI, Vortex, Elder Ray, Chaikin, EMV, Pivot, Parabolic SAR, Donchian proxies, multi-window regime with entropy/volume, multi-horizon (5/12/20/30) consensus, vol forecasting + targeting
- Adaptive sizing based on volatility targeting, regime, trend strength, anomalies, multi-horizon agreement, and asset class
- Advanced risk gates with anomaly veto (z-score, MAD, IQR, skewness, kurtosis, multi-window, correlation, autocorrelation, velocity)
- Zero-trust security: expanded redaction (incl. OpenAI, Anthropic, xAI keys, ETH/Solana/BTC/Tron addresses, JWTs, PEM keys, Telegram/Discord/Slack, GitHub tokens, Stripe/Twilio, additional exchange patterns), hash-chained audits with improved Merkle root simulation, HMAC, rate limiting, DP noise simulation, sanitization, data integrity, encryption stubs, key rotation simulation
- Synthetic data mode by default for CI and safe agent development

## Quick Start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m crypto_trading demo
PYTHONPATH=src python -m crypto_trading demo --asset-class perp
PYTHONPATH=src python -m crypto_trading demo --asset-class high_vol
```

## Architecture
See docs/ for details.

## Strategies
See [docs/trading-strategies.md](docs/trading-strategies.md).

## Security
See [SECURITY.md](SECURITY.md).

## Licence
MIT
