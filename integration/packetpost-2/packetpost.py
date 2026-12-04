import json
import os
import time
import urllib.error
import urllib.request

import requests

BASE_URL = os.environ.get(
    "PACKETPOST_BASE_URL", "http://localhost:8000/api/v1/exercises/packetpost"
)
TOKEN = os.environ.get("PACKETPOST_TOKEN", "")
s = requests.Session()
s.headers["Authorization"] = f"Bearer {TOKEN}"


def main():
    # This local example checks that your starter runs. No API request is made.
    example = json.loads('{"message": "PacketPost starter is ready."}')
    print(example["message"])

    # Begin your solution here when your interviewer provides the task.
    # Part 1: page through every package
    packages = []
    cursor = None

    while True:
        response = s.get(f"{BASE_URL}/packages", params={"cursor": cursor})
        data = response.json()
        for p in data["packages"]:
            print(p["id"], p["description"], p["weight_kg"])
            packages.append(p)
        cursor = data["next_cursor"]
        if cursor is None:
            break
    # can add fetched, API says {data['total_count;]}
    print(f"{len(packages)} packages fetched, api says {data['total_count']}")

    # part 2: for every package, create a shipping label
    labels = {}
    # costs added for part 4
    costs = {}
    for package in packages:
        response = s.post(f"{BASE_URL}/packages/{package['id']}/label", json={})
        data = response.json()
        print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
        labels[package['id']] = data['shipping_label_id']
        costs[package['id']] = data['shipping_cost_cents']
    # not needed for this part 2 
    print(f"{len(labels)} labels created")

    # part 3: ship every package with the shipping label 
    # for this step, we should built it out as we go like just 
    # doing status 200 and then else response.status_code to see 
    # what fails 
    # then add code to handle the failures as we go
    for package in packages:
        pid = package['id']
        body = {'shipping_label_id': labels[package['id']]}
        while True:
            response = s.post(f"{BASE_URL}/packages/{pid}/ship", json=body)
            data = response.json()
            if response.status_code == 200:
                print(f"{pid} {data['tracking_number']}")
                break
            if response.status_code == 409:
                quote = s.get(f"{BASE_URL}/packages/{pid}/carrier_quote").json()
                # resend the request with quote_id from that response
                body['quote_id'] = quote['quote_id']
            elif response.status_code == 410:
                label = s.post(f"{BASE_URL}/packages/{pid}/label", json={}).json()
                labels[pid] = label['shipping_label_id']
                costs[pid] = label['shipping_cost_cents']
                body['shipping_label_id'] = labels[pid]
            elif response.status_code == 429:
                time.sleep(int(response.headers['Retry-After']))
            else:
                # print(response.status_code, response.json())
                break

    # part 4: submit the manifest with the cost of the labels actually shipped
    manifest = {"package_ids": list(labels), "total_shipping_cost_cents": sum(costs.values())}
    response = s.post(f"{BASE_URL}/manifests", json=manifest)
    data = response.json()
    if response.status_code == 200:
        print(data['manifest_id'])
    else:
        print(response.status_code, data['error']['message'])
    

if __name__ == "__main__":
    main()
