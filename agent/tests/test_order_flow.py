import pytest

from app.order_flow import get_cvd_summary, normalize_trade, record_trade


def trade(tid, side, px, sz, time_ms=1_700_000_000_000):
    return {
        "coin": "BTC", "tid": tid, "side": side,
        "px": str(px), "sz": str(sz), "time": time_ms,
    }


def test_normalize_buy_and_sell_signs():
    buy = normalize_trade(trade(1, "B", 50_000, 0.2))
    sell = normalize_trade(trade(2, "A", 50_010, 0.1))
    assert buy["signed_size"] == pytest.approx(0.2)
    assert buy["signed_notional"] == pytest.approx(10_000)
    assert sell["signed_size"] == pytest.approx(-0.1)
    assert sell["signed_notional"] == pytest.approx(-5_001)


def test_persists_cvd_and_ignores_duplicate_trade_ids(tmp_path):
    db = tmp_path / "order_flow.sqlite3"
    assert record_trade(trade(10, "B", 50_000, 0.2), db) is True
    assert record_trade(trade(11, "A", 50_100, 0.05), db) is True
    assert record_trade(trade(10, "B", 50_000, 0.2), db) is False

    result = get_cvd_summary("BTC", db_path=db)
    assert result["trade_count"] == 2
    assert result["buy_volume_btc"] == pytest.approx(0.2)
    assert result["sell_volume_btc"] == pytest.approx(0.05)
    assert result["cvd_btc"] == pytest.approx(0.15)
    assert result["cvd_usd"] == pytest.approx(7_495)
    assert result["coverage"] == "local_capture_only"


def test_since_ms_filters_window(tmp_path):
    db = tmp_path / "order_flow.sqlite3"
    record_trade(trade(20, "B", 100, 1, 1000), db)
    record_trade(trade(21, "A", 110, 0.5, 2000), db)
    result = get_cvd_summary("BTC", since_ms=1500, db_path=db)
    assert result["trade_count"] == 1
    assert result["cvd_btc"] == pytest.approx(-0.5)


@pytest.mark.parametrize(
    "payload",
    [
        {"coin": "BTC", "side": "X", "px": "1", "sz": "1", "time": 1, "tid": 1},
        {"coin": "BTC", "side": "B", "px": "0", "sz": "1", "time": 1, "tid": 1},
        {"coin": "BTC", "side": "B", "px": "1", "sz": "-1", "time": 1, "tid": 1},
    ],
)
def test_rejects_invalid_trades(payload):
    with pytest.raises(ValueError):
        normalize_trade(payload)
