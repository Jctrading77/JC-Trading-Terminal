import pytest

from app.order_flow import calculate_order_flow


def test_order_book_imbalance_and_spread():
    book = {
        "time": 123,
        "levels": [
            [{"px": "100", "sz": "2"}, {"px": "99", "sz": "1"}],
            [{"px": "101", "sz": "1"}, {"px": "102", "sz": "1"}],
        ],
    }
    result = calculate_order_flow(book, [], depth=2)
    assert result["bid_depth_quote"] == pytest.approx(299)
    assert result["ask_depth_quote"] == pytest.approx(203)
    assert result["book_imbalance"] == pytest.approx((299 - 203) / 502)
    assert result["spread_bps"] == pytest.approx((1 / 100.5) * 10000)


def test_recent_trade_delta_uses_aggressor_side_and_ignores_unknown():
    book = {"levels": [[], []]}
    trades = [
        {"side": "B", "px": "100", "sz": "2"},
        {"side": "A", "px": "101", "sz": "1"},
        {"side": "X", "px": "99", "sz": "50"},
    ]
    result = calculate_order_flow(book, trades)
    assert result["recent_trade_count"] == 2
    assert result["recent_delta_base"] == pytest.approx(1)
    assert result["recent_delta_quote"] == pytest.approx(99)
    assert result["cumulative_cvd_available"] is False


def test_rejects_invalid_depth_and_book_shape():
    with pytest.raises(ValueError):
        calculate_order_flow({"levels": [[], []]}, [], depth=0)
    with pytest.raises(ValueError):
        calculate_order_flow({"levels": [[]]}, [])
