from app.risk import validate_paper_order
from app.strategy import generate_momentum_signal, ema

def test_risk_caps_allocation_to_half_percent_loss():
    d=validate_paper_order(10,100,1,0.5)
    assert d.accepted and d.allocation_eur==5 and d.risk_eur==0.05

def test_risk_rejects_invalid_allocation():
    assert not validate_paper_order(10,120,1).accepted

def test_ema_requires_enough_data():
    assert ema([1,2,3],5) is None

def test_strategy_waits_for_50_candles():
    result=generate_momentum_signal([{"close":100} for _ in range(20)])
    assert result["signal"]=="WAIT"
