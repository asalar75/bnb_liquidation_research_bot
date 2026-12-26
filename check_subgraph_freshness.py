
import os
import sys
import requests
from web3 import Web3

key = os.getenv("GRAPH_API_KEY")
if not key:
    sys.exit("GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
url = f"https://gateway.thegraph.com/api/{key}/subgraphs/id/{subgraph_id}"

query = """
query {
    _meta {
        block {
            number
        }
        hasIndexingErrors
    }
}
"""

response = requests.post(url, json={"query": query}, timeout=30)
print("Graph HTTP:", response.status_code)
response.raise_for_status()

result = response.json()

if "errors" in result:
    print(result["errors"])
    sys.exit(1)

meta = result["data"]["_meta"]
graph_block = int(meta["block"]["number"])

rpc = Web3(Web3.HTTPProvider(
    "https://bsc-dataseed.bnbchain.org",
    request_kwargs={"timeout": 30}
))

if not rpc.is_connected():
    sys.exit("RPC connection failed")

rpc_block = rpc.eth.block_number
lag = rpc_block - graph_block

print("\nSubgraph block:", graph_block)
print("BNB RPC block:", rpc_block)
print("Block lag:", lag)
print("Indexing errors:", meta["hasIndexingErrors"])

if lag < 0:
    print("WARNING: Unexpected block comparison")
elif lag > 10000:
    print("WARNING: SUBGRAPH IS TOO STALE FOR LIVE DISCOVERY")
elif lag > 1000:
    print("WARNING: Subgraph lag is significant")
else:
    print("Subgraph freshness looks acceptable")

print("\nFRESHNESS CHECK: COMPLETED")
