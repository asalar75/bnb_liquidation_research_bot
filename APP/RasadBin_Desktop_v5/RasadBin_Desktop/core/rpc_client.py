"""RPC Client for BNB Chain connectivity."""
import logging
import time
from typing import Optional, Dict, Any
from decimal import Decimal

logger = logging.getLogger("rasadbin.rpc_client")


class RPCClient:
    """Client for reading data from BNB Chain via RPC.

    Read-only: no transaction signing, no wallet connection.
    """

    def __init__(self, rpc_url: str = "", timeout: int = 30, retry_count: int = 3):
        self.rpc_url = rpc_url
        self.timeout = timeout
        self.retry_count = retry_count
        self._connected = False

    def connect(self) -> bool:
        """Attempt to connect to the RPC endpoint."""
        try:
            import requests
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_blockNumber",
                "params": [],
                "id": 1
            }
            resp = requests.post(self.rpc_url, json=payload, timeout=self.timeout)
            if resp.status_code == 200:
                self._connected = True
                return True
            self._connected = False
            return False
        except Exception as e:
            logger.warning(f"RPC connection failed: {e}")
            self._connected = False
            return False

    def is_connected(self) -> bool:
        return self._connected

    def get_block_number(self) -> Optional[int]:
        """Get latest block number."""
        try:
            import requests
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_blockNumber",
                "params": [],
                "id": 1
            }
            resp = requests.post(self.rpc_url, json=payload, timeout=self.timeout)
            data = resp.json()
            if "result" in data:
                return int(data["result"], 16)
            return None
        except Exception as e:
            logger.warning(f"get_block_number failed: {e}")
            return None

    def get_account_balance(self, address: str) -> Optional[Decimal]:
        """Get account balance (read-only)."""
        try:
            import requests
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_getBalance",
                "params": [address, "latest"],
                "id": 1
            }
            resp = requests.post(self.rpc_url, json=payload, timeout=self.timeout)
            data = resp.json()
            if "result" in data:
                wei = int(data["result"], 16)
                return Decimal(wei) / Decimal(10**18)
            return None
        except Exception as e:
            logger.warning(f"get_account_balance failed: {e}")
            return None

    def health_check(self) -> Dict[str, Any]:
        """Return health status of RPC connection."""
        return {
            "connected": self._connected,
            "rpc_url": self.rpc_url,
            "block_number": self.get_block_number() if self._connected else None,
        }
