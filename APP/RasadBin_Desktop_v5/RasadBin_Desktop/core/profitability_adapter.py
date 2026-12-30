"""Profitability Adapter - connects to the profitability estimator from the main project.

This adapter wraps the profitability estimation logic in a way that the GUI
can use it without modifying the main project files.
"""
import logging
from typing import Dict
import sys
from pathlib import Path
from decimal import Decimal, InvalidOperation

from core.models import AccountData

logger = logging.getLogger("rasadbin.profitability_adapter")


class ProfitabilityAdapter:
    """Adapter for profitability estimation."""

    def __init__(self, main_project_path: str = None):
        self.main_project_path = main_project_path
        self._estimator = None
        self._available = False
        self._try_load()

    def _try_load(self):
        """Try to load the profitability estimator from the main project."""
        try:
            if self.main_project_path:
                sys.path.insert(0, str(Path(self.main_project_path).resolve()))
            from bot.profitability import Position, estimate
            self._estimator = estimate
            self._Position = Position
            self._available = True
            logger.info("Profitability estimator loaded from main project")
        except Exception as e:
            logger.warning(f"Profitability estimator not available: {e}")
            self._available = False

    def is_available(self) -> bool:
        return self._available

    def estimate_profitability(self, debt_usd: float, collateral_usd: float,
                               proposed_repay_usd: float = None,
                               close_factor: float = 0.5,
                               liquidation_bonus: float = 0.05,
                               execution_haircut: float = 0.01,
                               flash_fee_rate: float = 0.0005,
                               gas_usd: float = 2.0,
                               safety_buffer_usd: float = 5.0,
                               min_profit_usd: float = 5.0) -> Dict:
        """Estimate profitability of a liquidation.

        All values are ESTIMATED and non-definitive.
        """
        if not self._available:
            return {
                "decision": "REJECT",
                "reason": "Profitability estimator not available",
                "repay_usd": "0.000000",
                "seized_gross_usd": "0.000000",
                "seized_after_haircut_usd": "0.000000",
                "flash_fee_usd": "0.000000",
                "gas_usd": str(gas_usd),
                "safety_buffer_usd": str(safety_buffer_usd),
                "net_profit_usd": "0.000000",
                "estimated": True,
            }

        try:
            if proposed_repay_usd is None:
                proposed_repay_usd = debt_usd * close_factor

            pos = self._Position.from_dict({
                "debt_usd": str(debt_usd),
                "collateral_usd": str(collateral_usd),
                "proposed_repay_usd": str(proposed_repay_usd),
                "close_factor": str(close_factor),
                "liquidation_bonus": str(liquidation_bonus),
                "execution_haircut": str(execution_haircut),
                "flash_fee_rate": str(flash_fee_rate),
                "gas_usd": str(gas_usd),
                "safety_buffer_usd": str(safety_buffer_usd),
                "min_profit_usd": str(min_profit_usd),
            })
            result = self._estimator(pos)
            d = result.to_dict()
            d["estimated"] = True
            d["note"] = "Estimates only; exact transaction simulation required"
            return d
        except Exception as e:
            logger.exception("Profitability estimate failed")
            return {
                "decision": "REJECT",
                "reason": str(e),
                "estimated": True,
            }
