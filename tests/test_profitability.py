import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bot.profitability import Position, estimate

class ProfitTests(unittest.TestCase):
 def make(self,**kw):
  d=dict(debt_usd="1000",collateral_usd="2000",proposed_repay_usd="500",close_factor="0.5",liquidation_bonus="0.10",execution_haircut="0.01",flash_fee_rate="0.001",gas_usd="2",safety_buffer_usd="5",min_profit_usd="3"); d.update(kw); return Position.from_dict(d)
 def test_profitable(self): self.assertEqual(estimate(self.make()).decision,"PASS")
 def test_unprofitable(self): self.assertEqual(estimate(self.make(liquidation_bonus="0.01",gas_usd="20",safety_buffer_usd="20")).decision,"REJECT")
 def test_close_cap(self): self.assertEqual(estimate(self.make(proposed_repay_usd="900")).repay_usd,"500.000000")
 def test_collateral_cap(self): self.assertEqual(estimate(self.make(collateral_usd="510")).seized_gross_usd,"510.000000")
 def test_zero_debt(self): self.assertEqual(estimate(self.make(debt_usd="0")).decision,"REJECT")
 def test_bad_factor(self):
  with self.assertRaises(ValueError): estimate(self.make(close_factor="1.2"))
 def test_negative_cost(self):
  with self.assertRaises(ValueError): estimate(self.make(gas_usd="-1"))
 def test_nan(self):
  with self.assertRaises(ValueError): Position.from_dict({"debt_usd":"NaN"})
if __name__=="__main__": unittest.main()
