
import os
import sys
import requests

api_key = os.getenv("GRAPH_API_KEY")

if not api_key:
    raise SystemExit("ERROR: GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"

url = (
    f"https://gateway.thegraph.com/api/{api_key}"
    f"/subgraphs/id/{subgraph_id}"
)

query = """
query {
    _meta {
        block {
            number
        }
    }
}
"""

try:
    response = requests.post(
        url,
        json={"query": query},
        timeout=30
    )

    print("HTTP Status:", response.status_code)
    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        print("GraphQL Errors:", result["errors"])
        sys.exit(1)

    block = result["data"]["_meta"]["block"]["number"]

    print("Subgraph Block:", block)
    print("SUBGRAPH CONNECTION: PASSED")

except Exception as error:
    print("SUBGRAPH CONNECTION: FAILED")
    print(type(error).__name__, str(error))
    sys.exit(1)
