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
