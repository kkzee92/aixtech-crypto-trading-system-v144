from crypto_trading.security import redact_secrets, simulate_key_rotation

def test_redact():
    text = "sk-abc123def456ghi789jkl012mno345pqr678"
    assert "***" in redact_secrets(text)
    assert "REDACTED" in redact_secrets("api_key=secret123")

def test_key_rotation():
    rotated = simulate_key_rotation("demo")
    assert len(rotated) == 32
