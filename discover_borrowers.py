
import os
import sys
import json
import requests

API_KEY = os.getenv("GRAPH_API_KEY")

if not API_KEY:
    sys.exit("ERROR: GRAPH_API_KEY is not set")

SUBGRAPH_ID = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
URL = f"https://gateway.thegraph.com/api/{API_KEY}/subgraphs/id/{SUBGRAPH_ID}"

MARKET_IDS = [
    "0x00901a076785e0906d1028c7d6372d247bec7d61",
    "0x2e94171493fabe316b6205f1585779c887771e2f",
    "0x4199cc1f5ed0d796563d7ccb2e036253e2c18281",
    "0x56a7ddc4e848ebf43845854205ad71d5d5f72d3d",
    "0x75bd1a659bdc62e4c313950d44a2416fab43e785",
    "0x9b00a09492a626678e5a3009982191586c444df9",
    "0xa9251ca9de909cb71783723713b21e4233fbf1b1",
    "0xbdfd4e51d3c14a232135f04988a42576efb31519",
]

QUERY = """
query($markets: [String!]!) {
  positions(
    first: 20
    orderBy: id
    orderDirection: asc
    where: {
      market_in: $markets
      side: BORROWER
      balance_gt: "0"
      hashClosed: null
    }
  ) {
    id
    side
    balance
    principal
    hashClosed
    account {
      id
    }
    asset {
      id
      symbol
      decimals
    }
    market {
      id
      name
    }
  }
}
"""

try:
    response = requests.post(
        URL,
        json={
            "query": QUERY,
            "variables": {"markets": MARKET_IDS}
        },
        timeout=45
    )

    print("HTTP:", response.status_code)
    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        print("GRAPHQL ERRORS:")
        print(json.dumps(result["errors"], indent=2))
        sys.exit(1)

    positions = result["data"]["positions"]

    print("\nBORROWER POSITIONS FOUND:", len(positions))

    for item in positions:
        print("\n-------------------------")
        print("Account:", item["account"]["id"])
        print("Asset:", item["asset"]["symbol"])
        print("Asset address:", item["asset"]["id"])
        print("Balance:", item["balance"])
        print("Principal:", item["principal"])
        print("Market:", item["market"]["name"])
        print("Position ID:", item["id"])

    print("\nBORROWER DISCOVERY SAMPLE: PASSED")

except Exception as error:
    print("\nBORROWER DISCOVERY: FAILED")
    print(type(error).__name__, str(error))
    sys.exit(1)
