
import requests
import json

URL = "https://api.v3.aave.com/graphql"

query = """
query {
  market(request: {
    address: "0x6807dc923806fE8Fd134338EABCA509979a7e0cB"
    chainId: 56
  }) {
    name
    address
    chain {
      name
      chainId
    }
    totalMarketSize
    totalAvailableLiquidity
    reserves {
      underlyingToken {
        symbol
        address
        decimals
      }
      isFrozen
      isPaused
      flashLoanEnabled
      supplyInfo {
        liquidationThreshold {
          formatted
        }
        liquidationBonus {
          formatted
        }
        canBeCollateral
      }
      borrowInfo {
        availableLiquidity {
          amount {
            value
          }
          usd
        }
        borrowingState
        borrowCapReached
      }
    }
  }
}
"""

response = requests.post(
    URL,
    json={"query": query},
    timeout=40
)

response.raise_for_status()
result = response.json()

if "errors" in result:
    print(json.dumps(result["errors"], indent=2))
    raise SystemExit(1)

market = result["data"]["market"]

if market is None:
    raise SystemExit("Market not found")

print("MARKET:", market["name"])
print("CHAIN:", market["chain"])
print("POOL:", market["address"])
print("TOTAL SIZE:", market["totalMarketSize"])
print("AVAILABLE LIQUIDITY:", market["totalAvailableLiquidity"])

for reserve in market["reserves"]:
    token = reserve["underlyingToken"]
    print("\n-------------------------")
    print("TOKEN:", token["symbol"])
    print("ADDRESS:", token["address"])
    print("DECIMALS:", token["decimals"])
    print("FROZEN:", reserve["isFrozen"])
    print("PAUSED:", reserve["isPaused"])
    print("FLASH LOAN:", reserve["flashLoanEnabled"])
    print("LIQUIDATION THRESHOLD:",
          reserve["supplyInfo"]["liquidationThreshold"]["formatted"])
    print("LIQUIDATION BONUS:",
          reserve["supplyInfo"]["liquidationBonus"]["formatted"])
    print("COLLATERAL:",
          reserve["supplyInfo"]["canBeCollateral"])
    print("BORROWING STATE:",
          reserve["borrowInfo"]["borrowingState"])
    print("BORROW CAP REACHED:",
          reserve["borrowInfo"]["borrowCapReached"])
    print("AVAILABLE LIQUIDITY:",
          reserve["borrowInfo"]["availableLiquidity"]["amount"]["value"])

print("\nMARKET DETAILS CHECK: PASSED")
