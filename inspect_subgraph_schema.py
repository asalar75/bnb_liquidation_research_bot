
import os
import sys
import requests

api_key = os.getenv("GRAPH_API_KEY")

if not api_key:
    sys.exit("GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"

url = f"https://gateway.thegraph.com/api/{api_key}/subgraphs/id/{subgraph_id}"

query = """
query {
    __schema {
        queryType {
            fields {
                name
            }
        }
    }
}
"""

response = requests.post(url, json={"query": query}, timeout=30)
print("HTTP:", response.status_code)
response.raise_for_status()

result = response.json()

if "errors" in result:
    print("GraphQL errors:", result["errors"])
    sys.exit(1)

fields = result["data"]["__schema"]["queryType"]["fields"]

print("\nAVAILABLE QUERY ENTITIES:")
for field in fields:
    print("-", field["name"])

print("\nSCHEMA INSPECTION: PASSED")
