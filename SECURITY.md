# Security Policy (v144)

This is a paper-only research system. No live trading, no real funds, no private keys.

## Reporting
Report issues via GitHub Issues. Do not include secrets.

## Key Practices
- Rotate any demo HMAC/encryption keys immediately in production-like use.
- Never commit secrets.
- Use synthetic data by default.
- Review redaction and validation before any external data.
- Explicit key rotation guidance for HMAC and encryption stubs (see simulate_key_rotation).
- Expanded redaction patterns including exchange keys, Stripe/Twilio, and additional address formats.
