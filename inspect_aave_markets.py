
import os
import sys
import requests
import json

key = os.getenv("GRAPH_API_KEY")
if not key:
    sys.exit("GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
url = f"https://gateway.thegraph.com/api/{key}/subgraphs/id/{subgraph_id}"

query = """
query {
  markets(first: 50) {
    id
    name
    isActive
    protocol {
      name
    }
    totalBorrowBalanceUSD
    borrowingPositionCount
    openPositionCount
  }
}
"""

response = requests.post(url, json={"query": query}, timeout=45)

print("HTTP:", response.status_code)
response.raise_for_status()

result = response.json()

if "errors" in result:
    print(json.dumps(result["errors"], indent=2))
    sys.exit(1)

markets = result["data"]["markets"]

for market in markets:
    print("\n-------------------------")
    print("Name:", market["name"])
    print("ID:", market["id"])
    print("Protocol:", market["protocol"]["name"] if market["protocol"] else None)
    print("Active:", market["isActive"])
    print("Borrow USD:", market["totalBorrowBalanceUSD"])
    print("Borrow positions:", market["borrowingPositionCount"])
    print("Open positions:", market["openPositionCount"])

print("\nMARKET DISCOVERY: PASSED")
