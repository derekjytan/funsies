# PacketPost, Parts 1-4.
#
#   Part 1: page through GET /packages, following next_cursor until it's null.
#   Part 2: create one label per package (POST /packages/{id}/label with {}) and print it.
#   Part 3: ship each package with its label. When a ship request fails, print the error
#           and do what its message says (409 get a quote, 410 new label, 429 wait), then
#           resend until it ships.
#   Part 4: submit the manifest: every package id plus the total cost of the labels the
#           packages actually shipped with.
#
# Run: start the server (python3 server/server.py), export PACKETPOST_TOKEN=<printed token>,
# then python3 packetpost.py. Check with python check.py (expect 23/23 shipped, 25 labels).

# Starter imports (json is used by the starter's check below; urllib is unused).
import json
import os
import time
import urllib.error
import urllib.request

import requests

# From the starter. The base URL can be overridden for local practice, and the token comes
# from the PACKETPOST_TOKEN env var (README: export it before running).
BASE_URL = os.environ.get(
    "PACKETPOST_BASE_URL", "http://localhost:8000/api/v1/exercises/packetpost"
)
TOKEN = os.environ.get("PACKETPOST_TOKEN", "")
# A Session sends the same headers on every call, so the Bearer token (API.md: every
# endpoint needs it) is set once here and every s.get / s.post includes it.
s = requests.Session()
s.headers["Authorization"] = f"Bearer {TOKEN}"


def main():
    # This local example checks that your starter runs. No API request is made.
    example = json.loads('{"message": "PacketPost starter is ready."}')
    print(example["message"])

    # Part 1: page through every package.
    # Keep every package: Parts 2 and 3 loop over them again. Start with no cursor:
    # requests drops params whose value is None, so the first call gets page 1.
    packages = []
    cursor = None

    # We only know whether there's another page AFTER reading the response, so the check
    # is at the bottom of a while True loop.
    while True:
        response = s.get(f"{BASE_URL}/packages", params={"cursor": cursor})
        data = response.json()
        for p in data["packages"]:
            print(p["id"], p["description"], p["weight_kg"])
            packages.append(p)
        # API.md: next_cursor is null on the last page. That's the stop condition.
        cursor = data["next_cursor"]
        if cursor is None:
            break
    # Answers "how do you know you got them all?": our count should equal total_count.
    print(f"{len(packages)} packages fetched, api says {data['total_count']}")

    # Part 2: for every package, create a shipping label and print it.
    # Part 2 alone stores nothing. labels is added in Part 3 and costs in Part 4.
    # Part 3 ships each package with ITS label: keep package id -> label id.
    labels = {}
    # Part 4 totals the label costs: keep package id -> cost.
    costs = {}
    for package in packages:
        # API.md: POST with an empty JSON body. EACH call creates a new label, so call it
        # once per package (Part 3 says not to make more labels than needed).
        response = s.post(f"{BASE_URL}/packages/{package['id']}/label", json={})
        data = response.json()
        print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
        # Part 3: save the id now, since asking again would create another label.
        labels[package['id']] = data['shipping_label_id']
        # Part 4: and its cost, for the manifest total.
        costs[package['id']] = data['shipping_cost_cents']

    # Part 3: ship every package with its label, and do what each error message says.
    # Build it up: first only handle 200 and print every other status and message, run it
    # once, then turn each message you actually saw into a branch.
    for package in packages:
        pid = package['id']
        # Build the body once. Each fix changes it (adds quote_id, swaps the label), and the
        # top of the loop resends it, which matches "resend this request with ...".
        body = {'shipping_label_id': labels[pid]}
        # Keep going until this package ships: a resend can hit a DIFFERENT error (e.g. a
        # 429 after adding a quote), so loop rather than retry once.
        while True:
            response = s.post(f"{BASE_URL}/packages/{pid}/ship", json=body)
            data = response.json()
            if response.status_code == 200:
                print(f"{pid} {data['tracking_number']}")
                break
            # 409: "A carrier quote is required... call GET .../carrier_quote and resend
            # with the quote_id." .json() turns the quote response into a dict to read from.
            if response.status_code == 409:
                quote = s.get(f"{BASE_URL}/packages/{pid}/carrier_quote").json()
                body['quote_id'] = quote['quote_id']
            # 410: "label expired... create a new label and resend with the new
            # shipping_label_id." Update labels and costs too: Part 4 must total the label
            # each package actually shipped with (in this mock the new label costs the same,
            # but nothing in API.md promises that).
            elif response.status_code == 410:
                label = s.post(f"{BASE_URL}/packages/{pid}/label", json={}).json()
                labels[pid] = label['shipping_label_id']
                costs[pid] = label['shipping_cost_cents']
                body['shipping_label_id'] = labels[pid]
            # 429: "Wait the number of seconds given in Retry-After, then resend the same
            # request." Header values are strings, so int().
            elif response.status_code == 429:
                time.sleep(int(response.headers['Retry-After']))
            # An error with no rule: print it (the part says to print the status and
            # message) and move on, instead of looping forever.
            else:
                print(response.status_code, data['error']['message'])
                break

    # Part 4: submit the manifest.
    # total_shipping_cost_cents = the cost of the label each package ACTUALLY shipped with,
    # which is why the 410 branch overwrites costs[pid]. list(labels) = the package ids.
    manifest = {"package_ids": list(labels), "total_shipping_cost_cents": sum(costs.values())}
    response = s.post(f"{BASE_URL}/manifests", json=manifest)
    data = response.json()
    # Print the error instead of indexing manifest_id blindly: a 422 says what's wrong
    # (e.g. "Missing: pkg_..."), which is how you'd find a bad total.
    if response.status_code == 200:
        print(data['manifest_id'])
    else:
        print(response.status_code, data['error']['message'])


if __name__ == "__main__":
    main()
