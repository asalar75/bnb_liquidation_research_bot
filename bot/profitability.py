from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation

def dec(v):
    try: x = Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError) as e: raise ValueError(f"Invalid decimal: {v!r}") from e
    if not x.is_finite(): raise ValueError("Numeric inputs must be finite")
    return x

@dataclass(frozen=True)
class Position:
    debt_usd: Decimal
    collateral_usd: Decimal
    proposed_repay_usd: Decimal
    close_factor: Decimal = Decimal("0.5")
    liquidation_bonus: Decimal = Decimal("0.05")
    execution_haircut: Decimal = Decimal("0.01")
    flash_fee_rate: Decimal = Decimal("0.0005")
    gas_usd: Decimal = Decimal("2")
    safety_buffer_usd: Decimal = Decimal("5")
    min_profit_usd: Decimal = Decimal("3")
    @classmethod
    def from_dict(cls, data):
        extra = set(data) - set(cls.__dataclass_fields__)
        if extra: raise ValueError(f"Unknown fields: {sorted(extra)}")
        return cls(**{k: dec(v) for k,v in data.items()})

@dataclass(frozen=True)
class Estimate:
    decision: str
    repay_usd: str
    seized_gross_usd: str
    seized_after_haircut_usd: str
    flash_fee_usd: str
    gas_usd: str
    safety_buffer_usd: str
    net_profit_usd: str
    reason: str
    def to_dict(self): return asdict(self)

def fmt(x): return format(x.quantize(Decimal("0.000001")), "f")

def estimate(p):
    if any(x < 0 for x in (p.debt_usd,p.collateral_usd,p.proposed_repay_usd,p.gas_usd,p.safety_buffer_usd,p.min_profit_usd)):
        raise ValueError("Amounts and costs must be non-negative")
    if not Decimal("0") < p.close_factor <= Decimal("1"): raise ValueError("close_factor must be in (0,1]")
    if p.liquidation_bonus < 0 or p.flash_fee_rate < 0: raise ValueError("Bonus and fee cannot be negative")
    if not Decimal("0") <= p.execution_haircut < Decimal("1"): raise ValueError("execution_haircut must be in [0,1)")
    repay = min(p.proposed_repay_usd, p.debt_usd*p.close_factor, p.debt_usd)
    seized = min(p.collateral_usd, repay*(Decimal("1")+p.liquidation_bonus))
    realizable = seized*(Decimal("1")-p.execution_haircut)
    fee = repay*p.flash_fee_rate
    net = realizable-repay-fee-p.gas_usd-p.safety_buffer_usd
    if repay <= 0: decision, reason = "REJECT", "No repayable debt"
    elif seized <= 0: decision, reason = "REJECT", "No collateral"
    elif net < p.min_profit_usd: decision, reason = "REJECT", "Below minimum net-profit threshold"
    else: decision, reason = "PASS", "Threshold met; exact transaction simulation is still required"
    return Estimate(decision,fmt(repay),fmt(seized),fmt(realizable),fmt(fee),fmt(p.gas_usd),fmt(p.safety_buffer_usd),fmt(net),reason)
