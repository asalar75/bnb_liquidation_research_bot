"""The Graph client for Aave subgraph data.

Read-only: queries subgraph for account and position data.
Uses a configurable endpoint and API key, distinguishes HTTP/GraphQL/timeout errors,
and never returns fabricated data.
"""
import logging
from typing import Optional, Dict, Any, List

import requests

logger = logging.getLogger("rasadbin.graph_client")


class GraphClientError(Exception):
    """Raised for Graph client errors with a specific cause."""
    def __init__(self, message: str, cause: str = "unknown"):
        super().__init__(message)
        self.cause = cause  # "http" | "graphql" | "timeout" | "config"


class GraphClient:
    """Client for The Graph Aave subgraph.

    Read-only: queries subgraph for account and position data.
    """

    DEFAULT_ENDPOINT = "https://api.thegraph.com/subgraphs/name/aave/aave-v3-bsc"

    def __init__(self, api_key: str = "", endpoint: Optional[str] = None,
                 timeout: int = 30, retry_count: int = 3):
        self.api_key = api_key
        self.endpoint = endpoint or self.DEFAULT_ENDPOINT
        self.timeout = timeout
        self.retry_count = retry_count
        self._connected = False

    def connect(self) -> bool:
        """Attempt a lightweight connection; returns True/False without raising."""
        try:
            headers = self._headers()
            payload = {"query": "{ __typename }"}
            resp = requests.post(self.endpoint, json=payload, headers=headers,
                                 timeout=self.timeout)
            if resp.status_code == 200:
                # Even a 200 with GraphQL errors is not fully connected
                try:
                    body = resp.json()
                    if body.get("errors"):
                        self._connected = False
                        return False
                except ValueError:
                    self._connected = False
                    return False
                self._connected = True
                return True
            self._connected = False
            return False
        except requests.Timeout:
            logger.warning("Graph connection timed out")
            self._connected = False
            return False
        except requests.RequestException as e:
            logger.warning(f"Graph connection failed: {e}")
            self._connected = False
            return False
        except Exception as e:
            logger.warning(f"Graph connection unexpected error: {e}")
            self._connected = False
            return False

    def _headers(self) -> Dict[str, str]:
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def is_connected(self) -> bool:
        return self._connected

    def health_check(self) -> Dict[str, Any]:
        """Return health status of Graph connection."""
        return {
            "connected": self._connected,
            "api_key_configured": bool(self.api_key),
            "endpoint": self.endpoint,
        }

    def _graphql(self, query: str, variables: Optional[dict] = None) -> Any:
        """Execute a GraphQL query; raise GraphClientError on failure."""
        try:
            headers = self._headers()
            payload = {"query": query}
            if variables is not None:
                payload["variables"] = variables
            resp = requests.post(self.endpoint, json=payload, headers=headers,
                                 timeout=self.timeout)
        except requests.Timeout as e:
            raise GraphClientError("Graph request timed out", "timeout") from e
        except requests.RequestException as e:
            raise GraphClientError(f"Graph HTTP request failed: {e}", "http") from e

        if resp.status_code != 200:
            raise GraphClientError(
                f"Graph HTTP error {resp.status_code}", "http")

        try:
            body = resp.json()
        except ValueError as e:
            raise GraphClientError("Graph response is not valid JSON", "http") from e

        if body.get("errors"):
            # GraphQL errors: surface first error message but keep it concise
            msgs = [str(err.get("message", "")) for err in body["errors"]
                    if isinstance(err, dict)]
            raise GraphClientError("GraphQL error: " + ("; ".join(msgs) or "unknown"),
                                  "graphql")

        return body.get("data")

    def get_account_positions(self, address: str) -> List[Dict[str, Any]]:
        """Get positions for an account (read-only).

        Executes a real GraphQL query. Returns empty list only when the query
        legitimately returns zero data; raises GraphClientError on HTTP/GraphQL/timeout.
        """
        if not self.api_key:
            raise GraphClientError("Graph API key not configured", "config")

        query = """
        query GetPositions($address: String!) {
          userByAddress(address: $address) {
            id
            borrows(first: 10) {
              id
              currency { symbol }
              debt { totalAmount { formatted } }
            }
          }
        }
        """
        data = self._graphql(query, variables={"address": address})
        if data is None:
            return []
        user = data.get("userByAddress")
        if user is None:
            return []
        borrows = user.get("borrows") or []
        return borrows if isinstance(borrows, list) else []
