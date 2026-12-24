"""Hard-coded v1 risk checks. The AI model cannot override these rules."""
from dataclasses import dataclass

@dataclass(frozen=True)
class RiskDecision:
    accepted: bool
    allocation_eur: float
    risk_eur: float
    reason: str

def validate_paper_order(equity_eur: float, allocation_pct: float, stop_loss_pct: float, max_risk_pct: float = 0.5) -> RiskDecision:
    if equity_eur <= 0: return RiskDecision(False,0,0,"Paper equity must be positive.")
    if not 0 < allocation_pct <= 100: return RiskDecision(False,0,0,"Allocation must be between 0 and 100%.")
    if not 0 < stop_loss_pct <= 10: return RiskDecision(False,0,0,"Stop distance must be greater than 0 and no more than 10%.")
    risk_budget = equity_eur * (max_risk_pct / 100)
    requested = equity_eur * (allocation_pct / 100)
    allocation = min(requested, risk_budget / (stop_loss_pct / 100), equity_eur)
    actual_risk = allocation * (stop_loss_pct / 100)
    if allocation <= 0 or actual_risk > risk_budget + 1e-9:
        return RiskDecision(False,0,0,"Order exceeds configured risk budget.")
    return RiskDecision(True,round(allocation,4),round(actual_risk,4),"Accepted by deterministic paper risk engine.")
