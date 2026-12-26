
from web3 import Web3

RPC = "https://bsc-dataseed.bnbchain.org"

PROVIDER = "0xff75B6da14FfbbfD355Daf7a2731456b3562Ba6D"

w3 = Web3(Web3.HTTPProvider(RPC))

if not w3.is_connected():
    raise RuntimeError("RPC connection failed")

if w3.eth.chain_id != 56:
    raise RuntimeError("Wrong network")

abi = [
    {
        "type": "function",
        "name": "getPool",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"type": "address"}]
    },
    {
        "type": "function",
        "name": "getAddress",
        "stateMutability": "view",
        "inputs": [{"name": "id", "type": "bytes32"}],
        "outputs": [{"type": "address"}]
    }
]

provider = w3.eth.contract(
    address=Web3.to_checksum_address(PROVIDER),
    abi=abi
)

pool = provider.functions.getPool().call()

data_provider_id = b"DATA_PROVIDER".ljust(32, b"\x00")

data_provider = provider.functions.getAddress(
    data_provider_id
).call()

print("BNB Chain:", w3.eth.chain_id)
print("Aave Pool:", pool)
print("Aave Data Provider:", data_provider)

if int(pool, 16) == 0:
    raise RuntimeError("Invalid Pool address")

if int(data_provider, 16) == 0:
    raise RuntimeError("Invalid Data Provider address")

print("SUCCESS: Aave contracts discovered")
