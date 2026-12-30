"""Account analyzer for Aave V3 accounts."""
import logging
from decimal import Decimal, InvalidOperation

from core.models import AccountData

logger = logging.getLogger("rasadbin.account_analyzer")


class AccountAnalyzer:
    """Analyzes Aave account data to determine risk status.

    Health Factor Classification (FINAL CONTRACT):
      - hf is None       → status="unknown", is_error=True  (validation error)
      - hf == 0          → status="liquidatable"           (liquidatable, not liquidated)
      - 0 < hf < 1       → status="liquidatable"
      - 1 <= hf < 1.05   → status="near_liquidation"
      - hf >= 1.05       → status="healthy"

    Critical Rules:
      - hf is NEVER silently replaced by a default 1.0
      - hf == 0 is LIQUIDATABLE (not liquidated, not unknown) when account data is valid
      - If debt == 0 and hf is provided, still classify by HF value (liquidatable if hf<1)
      - If hf is None and debt is provided → unknown (validation error)
      - If hf is None and debt is None  → unknown (validation error)
"""
    NEAR_LIQUIDATION_THRESHOLD = Decimal("1.05")

    def __init__(self, health_factor_threshold: float = 1.0):
        # Backwards-compat field; the contract above is authoritative.
        self.health_factor_threshold = Decimal(str(health_factor_threshold))

    def analyze(self, address: str, health_factor: Decimal | None,
                deposited_usd: Decimal, borrowed_usd: Decimal,
                liquidation_threshold: Decimal,
                block_number: int) -> AccountData:
        """Analyze an account and return its status.

        Rules (apply in order):
          1. health_factor is None → unknown, is_error=True, never default to 1.0
          2. hf == 0               → liquidatable (even with debt==0, per spec)
          3. hf < 1               → liquidatable
          4. 1 <= hf < 1.05       → near_liquidation
          5. hf >= 1.05           → healthy
        """
        # Rule 1: HF is None → unknown, validation error
        if health_factor is None:
            return AccountData(
                address=address,
                block_number=block_number,
                timestamp=0,
                health_factor=None,  # Never default to 1.0 or 0
                deposited_usd=deposited_usd,
                borrowed_usd=borrowed_usd,
                liquidation_threshold=liquidation_threshold,
                status="unknown",
                is_error=True,
                error_message="Missing health factor data",
            )

        hf = health_factor  # Valid Decimal; may be zero or negative

        # Rule 2: hf == 0 → liquidatable (not liquidated, not unknown)
        if hf == Decimal("0"):
            return AccountData(
                address=address,
                block_number=block_number,
                timestamp=0,
                health_factor=Decimal("0"),
                deposited_usd=deposited_usd,
                borrowed_usd=borrowed_usd,
                liquidation_threshold=liquidation_threshold,
                status="liquidatable",
                is_error=False,
                error_message="",
            )

        # Rule 3: 0 < hf < 1 → liquidatable
        if hf < Decimal("1"):
            status = "liquidatable"
        # Rule 4: 1 <= hf < 1.05 → near_liquidation
        elif hf < self.NEAR_LIQUIDATION_THRESHOLD:
            status = "near_liquidation"
        # Rule 5: hf >= 1.05 → healthy
        else:
            status = "healthy"

        return AccountData(
            address=address,
            block_number=block_number,
            timestamp=0,
            health_factor=hf,
            deposited_usd=deposited_usd,
            borrowed_usd=borrowed_usd,
            liquidation_threshold=liquidation_threshold,
            status=status,
        )

    def is_error(self, error_message: str) -> AccountData:
        """Create an error account entry."""
        return AccountData(
            address="",
            status="error",
            is_error=True,
            error_message=error_message,
        )

    @property
    def hf_below_threshold(self) -> bool:
        """True only when a valid HF exists and is below 1.0."""
        if self.health_factor is None:
            return False  # Unknown HF not classified as below-threshold
        return self.health_factor < Decimal("1.0")
