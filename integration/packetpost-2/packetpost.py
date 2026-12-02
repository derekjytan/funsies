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
    for package in packages:
        response = s.post(f"{BASE_URL}/packages/{package['id']}/label", json={})
        data = response.json()
        print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
        labels[package['id']] = data['shipping_label_id']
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
                body['shipping_label_id'] = labels[pid]
            elif response.status_code == 429:
                time.sleep(int(response.headers['Retry-After']))
            else:
                print(response.status_code, response.json())
                break


    # for package in packages:
    #     pid = package['id']
    #     body = {"shipping_label_id": labels[pid]}
    #     while True:
    #         response = s.post(f"{BASE_URL}/packages/{pid}/ship", json=body)
    #         if response.status_code == 200:
    #             print(f"{pid} {response.json()['tracking_number']}")
    #             break
    #         error = response.json()['error']
    #         print(f"{response.status_code} {error['message']}")
    #         if response.status_code == 429:
    #             time.sleep(int(response.headers['Retry-After']))
    #         elif error['type'] == 'label_expired':
    #             label = s.post(f"{BASE_URL}/packages/{pid}/label", json={}).json()
    #             labels[pid] = label['shipping_label_id']
    #             body['shipping_label_id'] = labels[pid]
    #         elif error['type'] == 'carrier_quote_required':
    #             quote = s.get(f"{BASE_URL}/packages/{pid}/carrier_quote").json()
    #             body['quote_id'] = quote['quote_id']
    #         else:
    #             break


if __name__ == "__main__":
    main()
