import requests

'''
{'packages': [{'id': 'pkg_001', 'description': 'Books', 'weight_kg': 1.2}, {'id': 'pkg_002', 'description': 'Coffee beans', 'weight_kg': 0.8}, {'id': 'pkg_003', 'description': 'Monitor', 'weight_kg':5.4}], 'next_cursor': 'page_b', 'total_count': 7}
'''

BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"
HEADERS = {"Authorization": "Bearer practice-token"}

# response = requests.get(f"{BASE}/packages", headers=HEADERS)
# print(response.status_code)
# print(response.json())

# part 1 
packages = []
cursor = None
print("Package Description Weight")
while True:
    response = requests.get(f"{BASE}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()

    for package in data["packages"]:
        print(f"{package['id']} {package['description']} {package['weight_kg']} kg")
        packages.append(package)
    
    cursor = data["next_cursor"]
    if cursor is None:
        break
print(f"{len(packages)} packages fetched")

# part 2
labels = {}
for package in packages:
    response = requests.post(f"{BASE}/packages/{package['id']}/label", headers=HEADERS, json={})
    label = response.json()
    print(f"{label['shipping_label_id']} {label['carrier']} {label['shipping_cost_cents']}")
    labels[package["id"]] = label["shipping_label_id"]
print(f"{len(labels)} labels created")


# part 3
batch = []
for package_id, label_id in labels.items():
    batch.append({"id": package_id, "shipping_label_id": label_id})

response = requests.post(f"{BASE}/batch/ship", headers=HEADERS, json={"packages": batch})
print(response.status_code)
if response.status_code != 200:
    print(f"Error: {response.json()['message']}")

# bonus
for package in packages:
    # step 1: get shipping info
    response = requests.get(f"{BASE}/packages/{package['id']}/shipping", headers=HEADERS)
    shipping = response.json()
    print(f"{shipping['shipping_id']} {shipping['carrier']} {shipping['shipping_cost_cents']}")

    # step 2: create the shipment
    body = {"package_id": package["id"], "shipping_id": shipping["shipping_id"]}
    response = requests.post(f"{BASE}/shipments", headers=HEADERS, json=body)

    # step 3: on 409, follow the instructions in the error and retry
    if response.status_code == 409:
        error = response.json()
        print(f"Error: {error['message']}")
        token_response = requests.get(f"{BASE}{error['recovery_path']}", headers=HEADERS)
        field = error["required_field"]
        body[field] = token_response.json()[field]
        response = requests.post(f"{BASE}/shipments", headers=HEADERS, json=body)

    if response.status_code == 201:
        print(f"Shipment created: {response.json()['shipment_id']}")
    else:
        print(f"Error: {response.json()['message']}")