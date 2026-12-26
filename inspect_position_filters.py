
import os
import sys
import requests

key = os.getenv("GRAPH_API_KEY")
if not key:
    sys.exit("GRAPH_API_KEY is not set")

subgraph_id = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"
url = f"https://gateway.thegraph.com/api/{key}/subgraphs/id/{subgraph_id}"

query = """
query {
  positionFilter: __type(name: "Position_filter") {
    inputFields {
      name
      type {
        kind
        name
        ofType {
          kind
          name
        }
      }
    }
  }
  market: __type(name: "Market") {
    fields {
      name
      type {
        kind
        name
        ofType {
          kind
          name
        }
      }
    }
  }
}
"""

response = requests.post(url, json={"query": query}, timeout=30)
print("HTTP:", response.status_code)
response.raise_for_status()

data = response.json()

if "errors" in data:
    print("ERRORS:", data["errors"])
    sys.exit(1)

print("\nPOSITION FILTERS:")
for item in data["data"]["positionFilter"]["inputFields"]:
    print("-", item["name"])

print("\nMARKET FIELDS:")
for item in data["data"]["market"]["fields"]:
    print("-", item["name"])

print("\nFILTER INSPECTION: PASSED")
