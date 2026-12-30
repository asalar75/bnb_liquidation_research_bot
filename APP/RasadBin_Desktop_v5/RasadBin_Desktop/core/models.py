"""Data models for RasadBin Desktop."""
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from decimal import Decimal


@dataclass
class AccountData:
    """Data model for an Aave account.

    health_factor: Optional[Decimal] - None represents missing HF (unknown),
    distinct from Decimal("0") which is a real value (liquidatable).
    """
    address: str = ""
    block_number: int = 0
    timestamp: int = 0
    health_factor: Optional[Decimal] = None
    deposited_usd: Decimal = Decimal("0")
    borrowed_usd: Decimal = Decimal("0")
    liquidation_threshold: Decimal = Decimal("0.8")
    liquidation_bonus: Decimal = Decimal("0.05")
    status: str = "healthy"
    is_error: bool = False
    error_message: str = ""

    def to_dict(self):
        d = asdict(self)
        # health_factor: None stays None; otherwise string
        if self.health_factor is not None:
            d["health_factor"] = str(self.health_factor)
        else:
            d["health_factor"] = None
        d["deposited_usd"] = str(self.deposited_usd)
        d["borrowed_usd"] = str(self.borrowed_usd)
        d["liquidation_threshold"] = str(self.liquidation_threshold)
        d["liquidation_bonus"] = str(self.liquidation_bonus)
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AccountData":
        d = dict(d)
        for key in ("deposited_usd", "borrowed_usd",
                    "liquidation_threshold", "liquidation_bonus"):
            if key in d and d[key] is not None:
                d[key] = Decimal(str(d[key]))
            elif key in d:
                d[key] = Decimal("0")
        if "health_factor" in d:
            hf = d["health_factor"]
            if hf is not None:
                d["health_factor"] = Decimal(str(hf))
            # else remains None
        return cls(**d)

    @property
    def is_risky(self) -> bool:
        return self.status in ("risky", "near_liquidation", "liquidated",
                               "liquidatable", "unknown", "error")

    @property
    def hf_below_threshold(self) -> bool:
        """True only when a valid HF exists and is below 1.0."""
        if self.health_factor is None:
            return False  # Unknown HF not classified as below-threshold
        return self.health_factor < Decimal("1.0")


@dataclass
class ScanResult:
    """Result of a scan operation."""
    scan_id: str = ""
    block_number: int = 0
    timestamp: int = 0
    total_accounts: int = 0
    healthy_accounts: int = 0
    risky_accounts: int = 0
    near_liquidation: int = 0
    liquidated_accounts: int = 0
    execution_time: float = 0.0
    status: str = "pending"
    opportunities: List[AccountData] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def to_dict(self):
        return {
            "scan_id": self.scan_id,
            "block_number": self.block_number,
            "timestamp": self.timestamp,
            "total_accounts": self.total_accounts,
            "healthy_accounts": self.healthy_accounts,
            "risky_accounts": self.risky_accounts,
            "near_liquidation": self.near_liquidation,
            "liquidated_accounts": self.liquidated_accounts,
            "execution_time": self.execution_time,
            "status": self.status,
            "opportunities": [o.to_dict() for o in self.opportunities],
            "errors": self.errors,
        }


@dataclass
class ScanHistoryEntry:
    """Entry in scan history."""
    scan_id: str = ""
    block_number: int = 0
    timestamp: int = 0
    total_accounts: int = 0
    risky_accounts: int = 0
    opportunities_found: int = 0
    status: str = "pending"
    duration: float = 0.0
