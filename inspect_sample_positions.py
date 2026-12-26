
import os
import sys
import requests
import json

api_key = os.getenv("GRAPH_API_KEY")

if not api_key:
    sys.exit("GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
url = f"https://gateway.thegraph.com/api/{api_key}/subgraphs/id/{subgraph_id}"

query = """
query {
  sideEnum: __type(name: "PositionSide") {
    kind
    enumValues {
      name
    }
  }

  accounts(first: 3) {
    id
    positionCount
    openPositionCount
    closedPositionCount
    positions(first: 5) {
      id
      side
      balance
      principal
      isCollateral
      isIsolated
      hashClosed
      blockNumberClosed
      asset {
        id
        symbol
        decimals
      }
      market {
        id
      }
    }
  }
}
"""

try:
    response = requests.post(
        url,
        json={"query": query},
        timeout=45
    )

    print("HTTP:", response.status_code)
    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        print("GraphQL ERRORS:")
        print(json.dumps(result["errors"], indent=2))
        sys.exit(1)

    data = result["data"]

    print("\nPOSITION SIDE ENUM:")
    print(data["sideEnum"]["enumValues"])

    print("\nSAMPLE ACCOUNTS:")
    print(json.dumps(data["accounts"], indent=2))

    print("\nSAMPLE POSITION CHECK: PASSED")

except Exception as error:
    print("SAMPLE POSITION CHECK: FAILED")
    print(type(error).__name__, str(error))
    sys.exit(1)
