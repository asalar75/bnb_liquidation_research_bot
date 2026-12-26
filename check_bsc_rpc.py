
import json
import urllib.request

RPC = "https://bsc-dataseed.bnbchain.org"

def rpc_call(method):
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": [],
        "id": 1
    }

    request = urllib.request.Request(
        RPC,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read())

chain = rpc_call("eth_chainId")
block = rpc_call("eth_blockNumber")

if "error" in chain or "error" in block:
    raise RuntimeError(f"RPC error: {chain} {block}")

chain_id = int(chain["result"], 16)
block_number = int(block["result"], 16)

print("Chain ID:", chain_id)
print("Latest block:", block_number)

if chain_id == 56:
    print("SUCCESS: Connected to BNB Chain")
else:
    print("ERROR: Unexpected network")
