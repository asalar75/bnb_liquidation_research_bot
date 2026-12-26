
import requests

URL = "https://api.v3.aave.com/graphql"

query = """
query {
  markets(request: {chainIds: [56]}) {
    name
    address
    chain {
      name
      chainId
    }
  }
}
"""

response = requests.post(
    URL,
    json={"query": query},
    timeout=30
)

response.raise_for_status()
result = response.json()

if "errors" in result:
    print("GraphQL errors:", result["errors"])
    raise SystemExit(1)

markets = result.get("data", {}).get("markets", [])

print("BNB CHAIN MARKETS:", len(markets))

for market in markets:
    print("-------------------------")
    print("Name:", market["name"])
    print("Chain:", market["chain"]["name"])
    print("Chain ID:", market["chain"]["chainId"])
    print("Market address:", market["address"])

print("-------------------------")
print("AAVE MARKET API CHECK: PASSED")
