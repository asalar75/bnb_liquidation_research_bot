
from bot.profitability import Position, estimate

position = Position.from_dict({
    "debt_usd": "1000",
    "collateral_usd": "2000",
    "proposed_repay_usd": "500",
    "close_factor": "0.5",
    "liquidation_bonus": "0.10",
    "execution_haircut": "0.01",
    "flash_fee_rate": "0.001",
    "gas_usd": "2",
    "safety_buffer_usd": "5",
    "min_profit_usd": "3"
})

result = estimate(position)

print("Decision:", result.decision)
print("Repay:", result.repay_usd)
print("Estimated net profit:", result.net_profit_usd, "USD")
print("Reason:", result.reason)
