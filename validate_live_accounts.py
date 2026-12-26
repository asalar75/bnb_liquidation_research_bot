
import os
import sys
import requests
from web3 import Web3

API_KEY = os.getenv("GRAPH_API_KEY")

if not API_KEY:
    sys.exit("GRAPH_API_KEY is not set")

SUBGRAPH_ID = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
GRAPH_URL = f"https://gateway.thegraph.com/api/{API_KEY}/subgraphs/id/{SUBGRAPH_ID}"

POOL_ADDRESS = Web3.to_checksum_address(
    "0x6807dc923806fE8Fd134338EABCA509979a7e0cB"
)

RPC_URL = "https://bsc-dataseed.bnbchain.org"

QUERY = """
query {
  positions(
    first: 20
    orderBy: id
    orderDirection: asc
    where: {
      market_in: [
        "0x00901a076785e0906d1028c7d6372d247bec7d61",
        "0x2e94171493fabe316b6205f1585779c887771e2f",
        "0x4199cc1f5ed0d796563d7ccb2e036253e2c18281",
        "0x56a7ddc4e848ebf43845854205ad71d5d5f72d3d",
        "0x75bd1a659bdc62e4c313950d44a2416fab43e785",
        "0x9b00a09492a626678e5a3009982191586c444df9",
        "0xa9251ca9de909cb71783723713b21e4233fbf1b1",
        "0xbdfd4e51d3c14a232135f04988a42576efb31519"
      ]
      side: BORROWER
      balance_gt: "0"
      hashClosed: null
    }
  ) {
    account {
      id
    }
  }
}
"""

POOL_ABI = [
    {
        "inputs": [
            {"internalType": "address", "name": "user", "type": "address"}
        ],
        "name": "getUserAccountData",
        "outputs": [
            {"internalType": "uint256", "name": "totalCollateralBase", "type": "uint256"},
            {"internalType": "uint256", "name": "totalDebtBase", "type": "uint256"},
            {"internalType": "uint256", "name": "availableBorrowsBase", "type": "uint256"},
            {"internalType": "uint256", "name": "currentLiquidationThreshold", "type": "uint256"},
            {"internalType": "uint256", "name": "ltv", "type": "uint256"},
            {"internalType": "uint256", "name": "healthFactor", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

try:
    graph_response = requests.post(
        GRAPH_URL,
        json={"query": QUERY},
        timeout=45
    )
    graph_response.raise_for_status()
    graph_data = graph_response.json()

    if "errors" in graph_data:
        raise RuntimeError(graph_data["errors"])

    positions = graph_data["data"]["positions"]

    # Deduplicate wallet addresses
    accounts = sorted({
        Web3.to_checksum_address(p["account"]["id"])
        for p in positions
    })

    print("Candidate positions:", len(positions))
    print("Unique accounts:", len(accounts))

    w3 = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={"timeout": 30}))

    if not w3.is_connected():
        raise RuntimeError("BNB RPC connection failed")

    print("Chain ID:", w3.eth.chain_id)
    print("Latest block:", w3.eth.block_number)

    pool = w3.eth.contract(address=POOL_ADDRESS, abi=POOL_ABI)

    print("\nLIVE ACCOUNT DATA")

    for account in accounts:
        try:
            data = pool.functions.getUserAccountData(account).call()

            collateral, debt, available, threshold, ltv, hf = data

            hf_display = (
                "INFINITE"
                if hf == 2**256 - 1
                else f"{hf / 10**18:.8f}"
            )

            print("\nAccount:", account)
            print("Collateral USD:", collateral / 10**8)
            print("Debt USD:", debt / 10**8)
            print("Liquidation Threshold:", threshold)
            print("Health Factor:", hf_display)

            if debt == 0:
                print("Status: NO CURRENT DEBT")
            elif hf < 10**18:
                print("Status: LIQUIDATION CANDIDATE")
            else:
                print("Status: NOT LIQUIDATABLE NOW")

        except Exception as account_error:
            print("\nAccount read failed:", account)
            print(type(account_error).__name__, str(account_error))

    print("\nLIVE VALIDATION COMPLETED")

except Exception as error:
    print("\nLIVE VALIDATION FAILED")
    print(type(error).__name__, str(error))
    sys.exit(1)
