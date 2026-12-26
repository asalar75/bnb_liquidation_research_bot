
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
  account: __type(name: "Account") {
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
  position: __type(name: "Position") {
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
  activeAccount: __type(name: "ActiveAccount") {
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

result = response.json()

if "errors" in result:
    print("GraphQL errors:", result["errors"])
    sys.exit(1)

for entity, data in result["data"].items():
    print(f"\n===== {entity.upper()} =====")

    if data is None:
        print("Type not found")
        continue

    for field in data["fields"]:
        field_type = field["type"]
        type_name = field_type["name"]

        if type_name is None and field_type["ofType"]:
            type_name = field_type["ofType"]["name"]

        print(f'{field["name"]}: {type_name or field_type["kind"]}')

print("\nUSER ENTITY INSPECTION: PASSED")
