import pytest
from app import paper

def test_paper_stop_loss_is_simulated_on_market_refresh(tmp_path, monkeypatch):
    monkeypatch.setattr(paper, "DB_PATH", str(tmp_path / "paper.db"))
    paper.init_db()
    position = paper.open_position("BTC", "LONG", 100000, 5, 1, 2)
    closed = paper.monitor_positions(98900)
    assert len(closed) == 1
    assert closed[0]["id"] == position["id"]
    assert closed[0]["close_reason"] == "STOP_LOSS"
    assert paper.account()["open_positions"] == 0

def test_v1_allows_only_one_open_paper_position(tmp_path, monkeypatch):
    monkeypatch.setattr(paper, "DB_PATH", str(tmp_path / "paper.db"))
    paper.init_db()
    paper.open_position("BTC", "LONG", 100000, 5, 1, 2)
    with pytest.raises(ValueError):
        paper.open_position("BTC", "SHORT", 100000, 5, 1, 2)
