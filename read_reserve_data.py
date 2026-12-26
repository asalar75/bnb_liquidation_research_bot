
from web3 import Web3

RPC = "https://bsc-dataseed.bnbchain.org"

w3 = Web3(Web3.HTTPProvider(RPC, request_kwargs={"timeout": 20}))
assert w3.is_connected()
assert w3.eth.chain_id == 56

data_provider = w3.eth.contract(
    address=Web3.to_checksum_address(
        "0xc90Df74A7c16245c5F5C5870327Ceb38Fe5d5328"
    ),
    abi=[{
        "inputs": [{"name": "asset", "type": "address"}],
        "name": "getReserveConfigurationData",
        "outputs": (
            [{"type": "uint256"}] * 5
            + [{"type": "bool"}] * 5
        ),
        "stateMutability": "view",
        "type": "function",
    }]
)

oracle = w3.eth.contract(
    address=Web3.to_checksum_address(
        "0x39bc1bfDa2130d6Bb6DBEfd366939b4c7aa7C697"
    ),
    abi=[{
        "inputs": [{"name": "asset", "type": "address"}],
        "name": "getAssetPrice",
        "outputs": [{"type": "uint256"}],
        "stateMutability": "view",
        "type": "function",
    }]
)

tokens = {
    "CAKE": "0x0E09FaBB73Bd3Ade0a17ECC321fD13a19e81cE82",
    "WBNB": "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c",
    "BTCB": "0x7130d2A12B9BCbFAe4f2634d864A1Ee1Ce3Ead9c",
    "ETH": "0x2170Ed0880ac9A755fd29B2688956BD959F933F8",
    "USDC": "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d",
    "USDT": "0x55d398326f99059fF775485246999027B3197955",
    "FDUSD": "0xc5f0f7b66764F6ec8C8Dff7BA683102295E16409",
    "wstETH": "0x26c5e01524d2E6280A48F2c50fF6De7e52E9611C",
}

print("Network:", w3.eth.chain_id)
print("Latest block:", w3.eth.block_number)

for symbol, address in tokens.items():
    address = Web3.to_checksum_address(address)

    config = data_provider.functions.getReserveConfigurationData(
        address
    ).call()

    price = oracle.functions.getAssetPrice(address).call()

    print("\n", symbol)
    print("Decimals:", config[0])
    print("LTV:", config[1])
    print("Liquidation Threshold:", config[2])
    print("Liquidation Bonus:", config[3])
    print("Reserve Factor:", config[4])
    print("Collateral Enabled:", config[5])
    print("Borrowing Enabled:", config[6])
    print("Active:", config[8])
    print("Frozen:", config[9])
    print("Oracle Price:", price)

print("\nALL RESERVE DATA READ: PASSED")
