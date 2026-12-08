# PacketPost (v1): walkthrough and solution

How a person solves this live: read, make one request and look at it, then build each part.
All outputs are from real runs against the mock server. Final code: [packetpost.py](packetpost.py).
See also [packetpost-2](../packetpost-2/SOLUTION.md), the fuller version with more error cases.

> Interview: clone, open the folder on its own, and follow its README setup. Debug with
> **Python Debugger: Debug Python File**. There are no custom launch configs.

---

## Setup: one request first

Start the server (`python server/packetpost_server.py`). **`packetpost.py` starts empty**, so the first
thing you type is the setup. Both values are in the README's Setup section:
- `Local API base URL: http://127.0.0.1:12113/api/v1/exercises/packetpost`
- `Use header Authorization: Bearer practice-token`

Before Part 1, make one request and **print the whole response** to learn the shape:

```python
import requests

BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"   # README: "Local API base URL"
HEADERS = {"Authorization": "Bearer practice-token"}          # README: "Use header ..."

response = requests.get(f"{BASE}/packages", headers=HEADERS)
print(response.status_code)
print(response.json())
```
```
200 {'packages': [{'id': 'pkg_001', 'description': 'Books', 'weight_kg': 1.2}, ...3 items...], 'next_cursor': 'page_b', 'total_count': 7}
```

**What it tells you:** 3 per page, `next_cursor` for the next page, 7 in total. (A wrong token
gives `401 {"message": "Use Authorization: Bearer practice-token"}`, which is why we check first.)

**Say:** "The file's empty, so I'll copy the base URL and auth header from the README. Then let me look at
one real response before writing the loop, so I'm coding against the actual shape."

---

## Part 1: Fetch all packages (pagination)

The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import requests

# Both values are in the README's Setup section: "Local API base URL" and
# "Use header Authorization: Bearer practice-token".
BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"
HEADERS = {"Authorization": "Bearer practice-token"}


# NEW: Part 1: fetch all packages (pagination).
# Keep every package: Parts 2 and 3 need them. Start with no cursor: requests leaves out
# None params, so the first call has no cursor, as the prompt says.
packages = []
cursor = None
print("Package Description Weight")
while True:
    response = requests.get(f"{BASE}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()
    for package in data["packages"]:
        print(f"{package['id']} {package['description']} {package['weight_kg']} kg")
        packages.append(package)
    # NEW: Check for the end AFTER processing the page: the last page has data AND next_cursor: null.
    cursor = data["next_cursor"]
    if cursor is None:
        break
# NEW: Should match total_count (7), the setup request's answer to "did I get them all?".
print(f"{len(packages)} packages fetched")
```

**Why:**
- `cursor = None` at first: `requests` leaves out `None` params, so the first call has no cursor, as the prompt says.
- The `None` check goes **after** the page is processed: the last page has data **and** `next_cursor: null`.
- Keep `packages`: Parts 2 and 3 need them.

**Output:** pkg_001 … pkg_007, `7 packages fetched`. That matches `total_count: 7`.

---

## Part 2: Create labels

The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import requests

# Both values are in the README's Setup section: "Local API base URL" and
# "Use header Authorization: Bearer practice-token".
BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"
HEADERS = {"Authorization": "Bearer practice-token"}


# Part 1: fetch all packages (pagination).
# Keep every package: Parts 2 and 3 need them. Start with no cursor: requests leaves out
# None params, so the first call has no cursor, as the prompt says.
packages = []
cursor = None
print("Package Description Weight")
while True:
    response = requests.get(f"{BASE}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()
    for package in data["packages"]:
        print(f"{package['id']} {package['description']} {package['weight_kg']} kg")
        packages.append(package)
    # Check for the end AFTER processing the page: the last page has data AND next_cursor: null.
    cursor = data["next_cursor"]
    if cursor is None:
        break
# Should match total_count (7), the setup request's answer to "did I get them all?".
print(f"{len(packages)} packages fetched")


# NEW: Part 2: create labels.
# The prompt says to "preserve the relationship": package id -> label id. Part 3 needs these pairs.
labels = {}
for package in packages:
    # NEW: The prompt asks for an empty JSON object; json={} also sets Content-Type: application/json.
    response = requests.post(f"{BASE}/packages/{package['id']}/label", headers=HEADERS, json={})
    label = response.json()
    print(f"{label['shipping_label_id']} {label['carrier']} {label['shipping_cost_cents']}")
    labels[package["id"]] = label["shipping_label_id"]
print(f"{len(labels)} labels created")
```

**Why:**
- `json={}`: the prompt asks for an empty JSON object, and `json=` also sets `Content-Type: application/json`.
- `labels[package_id] = label_id`: the prompt says to "preserve the relationship". Part 3 needs these pairs.

**Output:** `label_001 UPS 550` … `label_007 UPS 1450`, `7 labels created`.

---

## Part 3: Batch ship, and handle errors

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import requests

# Both values are in the README's Setup section: "Local API base URL" and
# "Use header Authorization: Bearer practice-token".
BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"
HEADERS = {"Authorization": "Bearer practice-token"}


# Part 1: fetch all packages (pagination).
# Keep every package: Parts 2 and 3 need them. Start with no cursor: requests leaves out
# None params, so the first call has no cursor, as the prompt says.
packages = []
cursor = None
print("Package Description Weight")
while True:
    response = requests.get(f"{BASE}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()
    for package in data["packages"]:
        print(f"{package['id']} {package['description']} {package['weight_kg']} kg")
        packages.append(package)
    # Check for the end AFTER processing the page: the last page has data AND next_cursor: null.
    cursor = data["next_cursor"]
    if cursor is None:
        break
# Should match total_count (7), the setup request's answer to "did I get them all?".
print(f"{len(packages)} packages fetched")


# Part 2: create labels.
# The prompt says to "preserve the relationship": package id -> label id. Part 3 needs these pairs.
labels = {}
for package in packages:
    # The prompt asks for an empty JSON object; json={} also sets Content-Type: application/json.
    response = requests.post(f"{BASE}/packages/{package['id']}/label", headers=HEADERS, json={})
    label = response.json()
    print(f"{label['shipping_label_id']} {label['carrier']} {label['shipping_cost_cents']}")
    labels[package["id"]] = label["shipping_label_id"]
print(f"{len(labels)} labels created")


# NEW: Part 3: batch ship, and handle errors.
# Build the body to match the API.md example exactly: {"packages": [{"id", "shipping_label_id"}]}.
batch = []
for package_id, label_id in labels.items():
    batch.append({"id": package_id, "shipping_label_id": label_id})

response = requests.post(f"{BASE}/batch/ship", headers=HEADERS, json={"packages": batch})
print(response.status_code)
# NEW: The prompt: "handle errors rather than silently treating failure as success". Sending bad
# input once showed errors are {"message": ...} at the top level, so print that.
if response.status_code != 200:
    print(f"Error: {response.json()['message']}")
```

**Why:**
- Build the body to match the API.md example exactly: `{"packages": [{"id", "shipping_label_id"}]}`.
- "Handle errors rather than silently treating failure as success": check the status and print the API's message.

### How do I know what errors look like? Try them.
Don't guess the error shape. Send bad input once and print it (real output):
```
unknown id      -> 404 {"message": "Unknown package ID"}
duplicate id    -> 400 {"message": "Duplicate package ID"}
```
Errors are `{"message": ...}` at the top level, so `response.json()['message']` is right for this API.

**Output (happy path):** `200`. The body is `{"shipped_count": 7, "packages": [...]}`.

**Say:** "One request with every package and its label. If it's not a 200 I print the API's message
instead of assuming it worked. I checked what an error looks like first."

---

## Bonus: shipping info + 409 retry

Start from a fresh server.

### Step 1: Happy path, and print failures
```python
for package in packages:
    response = requests.get(f"{BASE}/packages/{package['id']}/shipping", headers=HEADERS)
    shipping = response.json()
    print(f"{shipping['shipping_id']} {shipping['carrier']} {shipping['shipping_cost_cents']}")

    body = {"package_id": package["id"], "shipping_id": shipping["shipping_id"]}
    response = requests.post(f"{BASE}/shipments", headers=HEADERS, json=body)
    if response.status_code == 201:
        print(f"Shipment created: {response.json()['shipment_id']}")
    else:
        print(response.status_code, response.json())
```

### What you see (real)
pkg_002 and pkg_006 fail. Print the **whole** error JSON, not just `message`:
```
409 {"message": "GET /packages/pkg_002/confirmation (relative to API base), then add
     confirmation_token from its response to your original JSON and retry POST /shipments.",
     "recovery_path": "/packages/pkg_002/confirmation",
     "required_field": "confirmation_token"}
```
Try the recovery GET by hand: `200 {"confirmation_token": "confirm_002"}`.

**What it tells you:** the error itself gives the path to call and the field name to add. So
**don't hardcode** pkg_002/pkg_006 or the field name. Read them from the error.

### Step 2: Add the 409 branch
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import requests

# Both values are in the README's Setup section: "Local API base URL" and
# "Use header Authorization: Bearer practice-token".
BASE = "http://127.0.0.1:12113/api/v1/exercises/packetpost"
HEADERS = {"Authorization": "Bearer practice-token"}


# Part 1: fetch all packages (pagination).
# Keep every package: Parts 2 and 3 need them. Start with no cursor: requests leaves out
# None params, so the first call has no cursor, as the prompt says.
packages = []
cursor = None
print("Package Description Weight")
while True:
    response = requests.get(f"{BASE}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()
    for package in data["packages"]:
        print(f"{package['id']} {package['description']} {package['weight_kg']} kg")
        packages.append(package)
    # Check for the end AFTER processing the page: the last page has data AND next_cursor: null.
    cursor = data["next_cursor"]
    if cursor is None:
        break
# Should match total_count (7), the setup request's answer to "did I get them all?".
print(f"{len(packages)} packages fetched")


# Part 2: create labels.
# The prompt says to "preserve the relationship": package id -> label id. Part 3 needs these pairs.
labels = {}
for package in packages:
    # The prompt asks for an empty JSON object; json={} also sets Content-Type: application/json.
    response = requests.post(f"{BASE}/packages/{package['id']}/label", headers=HEADERS, json={})
    label = response.json()
    print(f"{label['shipping_label_id']} {label['carrier']} {label['shipping_cost_cents']}")
    labels[package["id"]] = label["shipping_label_id"]
print(f"{len(labels)} labels created")


# Part 3: batch ship, and handle errors.
# Build the body to match the API.md example exactly: {"packages": [{"id", "shipping_label_id"}]}.
batch = []
for package_id, label_id in labels.items():
    batch.append({"id": package_id, "shipping_label_id": label_id})

response = requests.post(f"{BASE}/batch/ship", headers=HEADERS, json={"packages": batch})
print(response.status_code)
# The prompt: "handle errors rather than silently treating failure as success". Sending bad
# input once showed errors are {"message": ...} at the top level, so print that.
if response.status_code != 200:
    print(f"Error: {response.json()['message']}")


# NEW: Bonus: shipping info + 409 retry (start from a fresh server).
for package in packages:
    # NEW: Get this package's shipping option.
    response = requests.get(f"{BASE}/packages/{package['id']}/shipping", headers=HEADERS)
    shipping = response.json()
    print(f"{shipping['shipping_id']} {shipping['carrier']} {shipping['shipping_cost_cents']}")

    # NEW: Create the shipment.
    body = {"package_id": package["id"], "shipping_id": shipping["shipping_id"]}
    response = requests.post(f"{BASE}/shipments", headers=HEADERS, json=body)
    # NEW: Printing the full 409 body showed it hands us the recovery: the path to call and the
    # field to add. So read both from the error instead of hardcoding pkg_002/pkg_006.
    # The path is "relative to API base". "Add it to your ORIGINAL JSON", so add one key to
    # the same body and resend. One retry is enough: other errors "are not automatically retryable".
    if response.status_code == 409:
        error = response.json()
        print(f"Error: {error['message']}")
        token_response = requests.get(f"{BASE}{error['recovery_path']}", headers=HEADERS)
        field = error["required_field"]
        body[field] = token_response.json()[field]
        response = requests.post(f"{BASE}/shipments", headers=HEADERS, json=body)

    # NEW: This check comes AFTER the 409 branch, so the retried response falls through to the
    # same success/error print.
    if response.status_code == 201:
        print(f"Shipment created: {response.json()['shipment_id']}")
    else:
        print(f"Error: {response.json()['message']}")
```

**Why:**
- `f"{BASE}{error['recovery_path']}"`: the message says the path is "relative to API base".
- `body[field] = ...`: "add it to your **original** JSON", so add one key to the same body and resend.
- The 409 check goes **before** the 201 check, so the retried response falls through to the same success/error print.
- One retry is enough here: the API says other errors "are not automatically retryable".

**Output:** all 7 `Shipment created: shipment_00N`. pkg_002 and pkg_006 print their 409 message first.

**Say:** "I printed the full 409 body. It hands me the recovery path and the field name, so I follow it
generically instead of hardcoding which packages need it."
