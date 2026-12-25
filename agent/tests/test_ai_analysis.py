from app.ai_analysis import ai_status

import pytest

@pytest.mark.asyncio
async def test_ai_status_reports_disabled_provider(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "disabled")
    result = await ai_status()
    assert result["available"] is False
    assert result["provider"] == "disabled"

@pytest.mark.asyncio
async def test_ai_status_rejects_unknown_provider(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "unknown")
    result = await ai_status()
    assert result["available"] is False
    assert "Unsupported" in result["reason"]


from app.strategy import generate_momentum_signal


def test_strategy_does_not_claim_uncalibrated_confidence():
    candles = []
    # Smooth rising series creates a bullish EMA alignment and positive RSI.
    for i in range(80):
        close = 100 + i * 1.5
        candles.append({"close": close})
    result = generate_momentum_signal(candles, "BTC")
    assert result["confidence"] is None
    assert result["confidence_status"] == "not_calibrated"
