import asyncio

from app.ai_analysis import ai_status
from app.strategy import generate_momentum_signal


def test_ai_status_reports_disabled_provider(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "disabled")
    result = asyncio.run(ai_status())
    assert result["available"] is False
    assert result["provider"] == "disabled"


def test_ai_status_rejects_unknown_provider(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "unknown")
    result = asyncio.run(ai_status())
    assert result["available"] is False
    assert "Unsupported" in result["reason"]


def test_strategy_does_not_claim_uncalibrated_confidence():
    candles = [{"close": 100 + i * 1.5} for i in range(80)]
    result = generate_momentum_signal(candles, "BTC")
    assert result["confidence"] is None
    assert result["confidence_status"] == "not_calibrated"
