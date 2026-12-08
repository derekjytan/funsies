# PacketPost: walkthrough and solution

How a person would solve this live, in a codebase and API they've never seen.
For each part: **what to read, what to try first, what you see, what you write,
and why.** The final code is in [packetpost.py](packetpost.py).

> In the interview the repo is cloned fresh and opened on its own. Follow its README
> setup. There are no custom debug configs. All outputs below come from real runs
> against the mock server.

---

## Setup: write the top of the file, then prove the token works

**The file starts blank.** Nothing is defined for you, so the first thing you type is the setup.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export PACKETPOST_TOKEN=<token from the interviewer>
```

### Read

- **API.md, first lines:** `Base URL: http://localhost:8000/api/v1/exercises/packetpost`, and every endpoint
  needs the header `Authorization: Bearer <your API token>`.
- **README:** the token goes in the `PACKETPOST_TOKEN` environment variable (the `export` above).

### Write

```python
import os
import time
import requests

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)
print(response.status_code, response.json())   # 200 -> token works
```

### Why

- **`HEADERS` dict**: build the auth header once, then pass `headers=HEADERS` on every
  `requests.get` / `requests.post`. If a call ever returns 401, check that it has `headers=HEADERS`.
- **`os.environ["PACKETPOST_TOKEN"]`** (not `.get`): if you forgot to export it, this fails straight away
  with `KeyError: 'PACKETPOST_TOKEN'`, instead of a confusing 401 later.
- **One request first:** a wrong token only gives a generic 401. Finding that out in Part 1 wastes
  time and looks like a bug in your code. Printing the JSON also shows the real response shape.
- **`import time`** is for Part 3's `Retry-After` wait. Add it when you get there if you prefer.
  (If the interviewer pastes a token instead of using an env var, `TOKEN = "<pasted>"` is fine too.)

**Say:** "The file's empty, so I'll take the base URL and the auth header from API.md, put the header in a dict
I pass to every call, and make one request to confirm the token works before I build on it."

---

## Part 1: List every package (pagination)

### Read

In API.md, `GET /packages` returns `packages`, `total_count` and `next_cursor`.
`next_cursor` is **`null` on the last page**. That's the stop condition.

### Try first

Fetch one page and print `data` to see the real shape: 7 packages, a `next_cursor` string,
and `total_count: 23`.

### Write

The whole file. `# NEW` = added in this part:

```python
import os                                      # read the token from an environment variable
import time                                    # Part 3: wait Retry-After seconds on a 429
import requests                                # HTTP calls

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)   # setup check: one request first
print(response.status_code)                    # 200 -> token works


# NEW: Part 1: list every package (pagination)
packages = []                                  # NEW: Parts 2 and 3 loop over these again
cursor = None                                  # NEW: None on the first call: requests drops None params -> page 1

while True:                                    # NEW: we only know there's another page after reading the response
    response = requests.get(f"{BASE_URL}/packages", headers=HEADERS, params={"cursor": cursor})   # NEW
    data = response.json()                     # NEW: {"packages", "total_count", "next_cursor"}
    for p in data["packages"]:   # NEW
        print(p["id"], p["description"], p["weight_kg"])   # NEW
        packages.append(p)   # NEW
    cursor = data["next_cursor"]               # NEW: API.md: null on the last page
    if cursor is None:                         # NEW: the stop condition
        break   # NEW
print(f"{len(packages)} packages fetched, api says {data['total_count']}")   # NEW: "how do you know you got them all?"
```

### Why

- `cursor = None` on the first call: `requests` drops params whose value is `None`, so
  the first request has no cursor and returns page 1.
- `while True` + `break`: you only know there's another page **after** you read the
  response, so the check goes at the bottom.
- Save `packages` in a list: Parts 2 and 3 loop over them again.
- The last line answers the part's question, "how do you know you got them all?":
  `23 packages fetched, api says 23`. The count matches `total_count`, the loop ended on
  `next_cursor: null`, and the IDs run pkg_001 to pkg_023 with no repeats.

**Say:** "I follow next_cursor until it's null, then check my count against total_count."

---

## Part 2: Create one label per package

### Read

`POST /packages/{id}/label` with an **empty JSON body** `{}`. **Each call creates a new
label**, so calling it twice means two labels. Part 3 says not to create more than you need.

### Write

The whole file. `# NEW` = added in this part:

```python
import os                                      # read the token from an environment variable
import time                                    # Part 3: wait Retry-After seconds on a 429
import requests                                # HTTP calls

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)   # setup check: one request first
print(response.status_code)                    # 200 -> token works


# Part 1: list every package (pagination)
packages = []                                  # Parts 2 and 3 loop over these again
cursor = None                                  # None on the first call: requests drops None params -> page 1

while True:                                    # we only know there's another page after reading the response
    response = requests.get(f"{BASE_URL}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()                     # {"packages", "total_count", "next_cursor"}
    for p in data["packages"]:
        print(p["id"], p["description"], p["weight_kg"])
        packages.append(p)
    cursor = data["next_cursor"]               # API.md: null on the last page
    if cursor is None:                         # the stop condition
        break
print(f"{len(packages)} packages fetched, api says {data['total_count']}")   # "how do you know you got them all?"


# NEW: Part 2: create one label per package
labels = {}                                    # NEW: package id -> label id (Part 3 needs it)
costs = {}                                     # NEW: package id -> cost (Part 4 sums it)
for package in packages:   # NEW
    response = requests.post(f"{BASE_URL}/packages/{package['id']}/label", headers=HEADERS, json={})   # NEW: API.md: empty JSON body; each call = a NEW label
    data = response.json()   # NEW
    print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")   # NEW
    labels[package['id']] = data['shipping_label_id']   # NEW
    costs[package['id']] = data['shipping_cost_cents']   # NEW
```

### Why

- `json={}` sends `{}` with a JSON content type, exactly what the docs ask for.
- `labels` dict: package id → label id. Part 3 needs the label for each package.
- `costs` dict: package id → cost. Part 4 sums it. Storing it now is cheap, but in the
  interview you'd only add `costs` once Part 4 asks for it.

**Say:** "Each call makes a new label, so I create exactly one per package and keep it in
a dict keyed by package id."

---

## Part 3: Ship, and handle errors ← the important part

The part says some requests fail and tells you to _print the status code and message, then
do what the message says_. **Don't guess the errors up front.** Write the happy path, print
everything else, run it once, and then handle the errors you actually saw.

### Step 1: Discovery pass (print everything)

```python
for package in packages:
    pid = package['id']
    body = {'shipping_label_id': labels[pid]}
    response = requests.post(f"{BASE_URL}/packages/{pid}/ship", headers=HEADERS, json=body)
    if response.status_code == 200:
        print(f"{pid} {response.json()['tracking_number']}")
    else:
        print(pid, response.status_code, response.json()['error']['message'])
```

Run on a clean server (`python check.py --reset`). Real output, failures only:

```
pkg_004 409 A carrier quote is required for international shipments. Call GET /packages/pkg_004/carrier_quote and resend this request with the quote_id from that response added to the request body.
pkg_007 429 Too many shipping requests for this carrier. Wait the number of seconds given in the Retry-After response header, then resend the same request.
pkg_009 410 Shipping label lbl_000983fb expired before it was used. Create a new label with POST /packages/pkg_009/label and resend this request with the new shipping_label_id.
pkg_011 409 ...carrier quote...
pkg_015 429 ...Retry-After...
pkg_019 410 ...expired...
```

The 429 message mentions a header, so add `response.headers['Retry-After']` to the print
and run again. It's `1`.

### Step 2: Turn each message into a rule

Read each message literally. It's the instruction.

| Status | Message says                                                         | Do                                                 |
| ------ | -------------------------------------------------------------------- | -------------------------------------------------- |
| 409    | quote required, call `GET .../carrier_quote`, resend with `quote_id` | get a quote, add `quote_id` to the body, resend    |
| 410    | label expired, create a new label, resend with the new id            | new label, **update `labels` and `costs`**, resend |
| 429    | wait `Retry-After` seconds, resend the same request                  | `time.sleep(...)`, resend unchanged                |

Only 410 creates a label. That's why `check.py` expects 25 labels (23, plus 2 for the
expired ones). Making a new label on 409 or 429 would be "more labels than needed".

**Say:** "I printed everything first so I'm reacting to the real errors. Each message
tells me exactly what to do, so each one becomes a branch."

### Step 3: Final code

The whole file. `# NEW` = added in this part:

```python
import os                                      # read the token from an environment variable
import time                                    # Part 3: wait Retry-After seconds on a 429
import requests                                # HTTP calls

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)   # setup check: one request first
print(response.status_code)                    # 200 -> token works


# Part 1: list every package (pagination)
packages = []                                  # Parts 2 and 3 loop over these again
cursor = None                                  # None on the first call: requests drops None params -> page 1

while True:                                    # we only know there's another page after reading the response
    response = requests.get(f"{BASE_URL}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()                     # {"packages", "total_count", "next_cursor"}
    for p in data["packages"]:
        print(p["id"], p["description"], p["weight_kg"])
        packages.append(p)
    cursor = data["next_cursor"]               # API.md: null on the last page
    if cursor is None:                         # the stop condition
        break
print(f"{len(packages)} packages fetched, api says {data['total_count']}")   # "how do you know you got them all?"


# Part 2: create one label per package
labels = {}                                    # package id -> label id (Part 3 needs it)
costs = {}                                     # package id -> cost (Part 4 sums it)
for package in packages:
    response = requests.post(f"{BASE_URL}/packages/{package['id']}/label", headers=HEADERS, json={})   # API.md: empty JSON body; each call = a NEW label
    data = response.json()
    print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
    labels[package['id']] = data['shipping_label_id']
    costs[package['id']] = data['shipping_cost_cents']


# NEW: Part 3: ship, and do what each error message says
for package in packages:   # NEW
    pid = package['id']   # NEW
    body = {'shipping_label_id': labels[pid]}  # NEW: built once; each fix changes it, then we resend
    while True:                                # NEW: until this package ships (a resend can hit a different error)
        response = requests.post(f"{BASE_URL}/packages/{pid}/ship", headers=HEADERS, json=body)   # NEW
        data = response.json()   # NEW
        if response.status_code == 200:   # NEW
            print(f"{pid} {data['tracking_number']}")   # NEW
            break   # NEW
        if response.status_code == 409:        # NEW: message: get a carrier quote, resend with quote_id
            quote = requests.get(f"{BASE_URL}/packages/{pid}/carrier_quote", headers=HEADERS).json()   # NEW
            body['quote_id'] = quote['quote_id']   # NEW
        elif response.status_code == 410:      # NEW: message: label expired, make a new one, resend with it
            label = requests.post(f"{BASE_URL}/packages/{pid}/label", headers=HEADERS, json={}).json()   # NEW
            labels[pid] = label['shipping_label_id']   # NEW
            costs[pid] = label['shipping_cost_cents']   # NEW: Part 4 needs the cost of the label actually used
            body['shipping_label_id'] = labels[pid]   # NEW
        elif response.status_code == 429:      # NEW: message: wait Retry-After seconds, resend unchanged
            time.sleep(int(response.headers['Retry-After']))   # NEW: headers are strings
        else:                                  # NEW: no rule for this error: show it, don't loop forever
            print(response.status_code, data['error']['message'])   # NEW
            break   # NEW
```

### Why each piece

- **`while True` per package**: "keep going until the package ships". After a fix you
  resend, and the resend might hit a _different_ error (e.g. a 429 after adding a quote).
  The loop handles any order of errors.
- **`body` built once, then changed**: each fix just changes the body (add `quote_id`,
  swap the label), and the top of the loop resends it. That matches "resend this request with...".
- **410 updates `labels` and `costs`**: Part 4 needs the cost of the label the package
  _actually shipped with_, which is the new one.
- **`int(...)` on Retry-After**: headers are strings.
- **`else: print + break`**: if an error has no rule, show it and move on instead of looping forever.

### Check

```
python check.py
Shipped: 23/23
Labels created: 25 (minimum possible: 25)
Parts 1 to 3 look complete.
```

### Variant: `POST /batch/ship`

Same habit: send once, **print every result**, then handle what failed.

What you see:

1. First the **whole batch** comes back `429` (`rate_limit_error`, `Retry-After: 1`), so nothing was processed. Sleep and resend.
2. Then `207` with `shipped_count 19, failed_count 4`. Each failed result has an
   `error.type` (`carrier_quote_required` for pkg_004/011, `label_expired` for pkg_009/019).
   The messages say "resend **this package**", so resend only the failed ones.

```python
to_send = []
for package in packages:
    to_send.append({'id': package['id'], 'shipping_label_id': labels[package['id']]})

while to_send:
    response = requests.post(f"{BASE_URL}/batch/ship", headers=HEADERS, json={'packages': to_send})
    if response.status_code == 429:
        time.sleep(int(response.headers['Retry-After']))
        continue
    retry = []
    for entry, result in zip(to_send, response.json()['results']):
        pid = entry['id']
        if result['status'] == 'shipped':
            print(f"{pid} {result['tracking_number']}")
        elif result['error']['type'] == 'carrier_quote_required':
            entry['quote_id'] = requests.get(f"{BASE_URL}/packages/{pid}/carrier_quote", headers=HEADERS).json()['quote_id']
            retry.append(entry)
        elif result['error']['type'] == 'label_expired':
            label = requests.post(f"{BASE_URL}/packages/{pid}/label", headers=HEADERS, json={}).json()
            labels[pid] = label['shipping_label_id']
            costs[pid] = label['shipping_cost_cents']
            entry['shipping_label_id'] = labels[pid]
            retry.append(entry)
        else:
            print(pid, result['error']['message'])
    to_send = retry
```

Why:

- **`zip(to_send, results)`**: the docs say results come back "in the order you sent them", so each result pairs with its entry.
- **Branch on `error.type`, not on a status code**: inside a batch there's no per-package
  HTTP status, just the type string.
- **`to_send = retry`**: the next round sends only the packages that failed, already fixed.
  The loop ends when nothing is left. Verified: 23/23 shipped, 25 labels.

---

## Part 4: Manifest

### Read

`total_shipping_cost_cents` = the sum of costs **of the label each package actually shipped with**.
That's why 410 overwrote `costs[pid]`.

### Write

The whole file. `# NEW` = added in this part:

```python
import os                                      # read the token from an environment variable
import time                                    # Part 3: wait Retry-After seconds on a 429
import requests                                # HTTP calls

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)   # setup check: one request first
print(response.status_code)                    # 200 -> token works


# Part 1: list every package (pagination)
packages = []                                  # Parts 2 and 3 loop over these again
cursor = None                                  # None on the first call: requests drops None params -> page 1

while True:                                    # we only know there's another page after reading the response
    response = requests.get(f"{BASE_URL}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()                     # {"packages", "total_count", "next_cursor"}
    for p in data["packages"]:
        print(p["id"], p["description"], p["weight_kg"])
        packages.append(p)
    cursor = data["next_cursor"]               # API.md: null on the last page
    if cursor is None:                         # the stop condition
        break
print(f"{len(packages)} packages fetched, api says {data['total_count']}")   # "how do you know you got them all?"


# Part 2: create one label per package
labels = {}                                    # package id -> label id (Part 3 needs it)
costs = {}                                     # package id -> cost (Part 4 sums it)
for package in packages:
    response = requests.post(f"{BASE_URL}/packages/{package['id']}/label", headers=HEADERS, json={})   # API.md: empty JSON body; each call = a NEW label
    data = response.json()
    print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
    labels[package['id']] = data['shipping_label_id']
    costs[package['id']] = data['shipping_cost_cents']


# Part 3: ship, and do what each error message says
for package in packages:
    pid = package['id']
    body = {'shipping_label_id': labels[pid]}  # built once; each fix changes it, then we resend
    while True:                                # until this package ships (a resend can hit a different error)
        response = requests.post(f"{BASE_URL}/packages/{pid}/ship", headers=HEADERS, json=body)
        data = response.json()
        if response.status_code == 200:
            print(f"{pid} {data['tracking_number']}")
            break
        if response.status_code == 409:        # message: get a carrier quote, resend with quote_id
            quote = requests.get(f"{BASE_URL}/packages/{pid}/carrier_quote", headers=HEADERS).json()
            body['quote_id'] = quote['quote_id']
        elif response.status_code == 410:      # message: label expired, make a new one, resend with it
            label = requests.post(f"{BASE_URL}/packages/{pid}/label", headers=HEADERS, json={}).json()
            labels[pid] = label['shipping_label_id']
            costs[pid] = label['shipping_cost_cents']   # Part 4 needs the cost of the label actually used
            body['shipping_label_id'] = labels[pid]
        elif response.status_code == 429:      # message: wait Retry-After seconds, resend unchanged
            time.sleep(int(response.headers['Retry-After']))   # headers are strings
        else:                                  # no rule for this error: show it, don't loop forever
            print(response.status_code, data['error']['message'])
            break


# NEW: Part 4: manifest
manifest = {"package_ids": list(labels), "total_shipping_cost_cents": sum(costs.values())}   # NEW: list(dict) = its keys
response = requests.post(f"{BASE_URL}/manifests", headers=HEADERS, json=manifest)   # NEW
data = response.json()   # NEW
if response.status_code == 200:   # NEW
    print(data['manifest_id'])   # NEW
else:                                          # NEW: 422 says why (e.g. a missing package): print it, don't crash
    print(response.status_code, data['error']['message'])   # NEW
```

- `list(labels)` gives the package ids (a dict's keys).
- Print the error instead of indexing `manifest_id` blindly. If the total is wrong the
  API sends `422` and says why, e.g. `The manifest must include every shipped package. Missing: ...`.

### Extra: safe to run twice

**Try it first, don't guess.** Run the script again on the same server. It crashes in Part 2:

```
KeyError: 'shipping_label_id'
```

Print that response: `409 package_already_shipped: Package pkg_001 has already been shipped.
A new label is not needed.` (Shipping it again gives the same type: _"No action is needed."_)
Part 1's output also shows each package now has `"status": "shipped"`.

Also, our Part 3 treats **every** 409 as "needs a quote", so a shipped package would loop
forever asking for quotes. The same status code can mean two things. That's why `error.type` matters.

Smallest fix: skip shipped packages at the top of the Part 2 and Part 3 loops. The whole file, `# NEW` = the two skips:

```python
import os                                      # read the token from an environment variable
import time                                    # Part 3: wait Retry-After seconds on a 429
import requests                                # HTTP calls

BASE_URL = "http://localhost:8000/api/v1/exercises/packetpost"   # API.md, "Base URL"
TOKEN = os.environ["PACKETPOST_TOKEN"]                            # README: export PACKETPOST_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                    # API.md: every endpoint needs it

response = requests.get(f"{BASE_URL}/packages", headers=HEADERS)   # setup check: one request first
print(response.status_code)                    # 200 -> token works


# Part 1: list every package (pagination)
packages = []                                  # Parts 2 and 3 loop over these again
cursor = None                                  # None on the first call: requests drops None params -> page 1

while True:                                    # we only know there's another page after reading the response
    response = requests.get(f"{BASE_URL}/packages", headers=HEADERS, params={"cursor": cursor})
    data = response.json()                     # {"packages", "total_count", "next_cursor"}
    for p in data["packages"]:
        print(p["id"], p["description"], p["weight_kg"])
        packages.append(p)
    cursor = data["next_cursor"]               # API.md: null on the last page
    if cursor is None:                         # the stop condition
        break
print(f"{len(packages)} packages fetched, api says {data['total_count']}")   # "how do you know you got them all?"


# Part 2: create one label per package
labels = {}                                    # package id -> label id (Part 3 needs it)
costs = {}                                     # package id -> cost (Part 4 sums it)
for package in packages:
    if package['status'] == 'shipped':         # NEW: already shipped on an earlier run -> no new label
        continue                               # NEW
    response = requests.post(f"{BASE_URL}/packages/{package['id']}/label", headers=HEADERS, json={})   # API.md: empty JSON body; each call = a NEW label
    data = response.json()
    print(f"{package['id']} {data['shipping_label_id']} {data['carrier']} {data['shipping_cost_cents']}")
    labels[package['id']] = data['shipping_label_id']
    costs[package['id']] = data['shipping_cost_cents']


# Part 3: ship, and do what each error message says
for package in packages:
    if package['status'] == 'shipped':         # NEW: 409 here would mean "already shipped", not "needs a quote"
        continue                               # NEW
    pid = package['id']
    body = {'shipping_label_id': labels[pid]}  # built once; each fix changes it, then we resend
    while True:                                # until this package ships (a resend can hit a different error)
        response = requests.post(f"{BASE_URL}/packages/{pid}/ship", headers=HEADERS, json=body)
        data = response.json()
        if response.status_code == 200:
            print(f"{pid} {data['tracking_number']}")
            break
        if response.status_code == 409:        # message: get a carrier quote, resend with quote_id
            quote = requests.get(f"{BASE_URL}/packages/{pid}/carrier_quote", headers=HEADERS).json()
            body['quote_id'] = quote['quote_id']
        elif response.status_code == 410:      # message: label expired, make a new one, resend with it
            label = requests.post(f"{BASE_URL}/packages/{pid}/label", headers=HEADERS, json={}).json()
            labels[pid] = label['shipping_label_id']
            costs[pid] = label['shipping_cost_cents']   # Part 4 needs the cost of the label actually used
            body['shipping_label_id'] = labels[pid]
        elif response.status_code == 429:      # message: wait Retry-After seconds, resend unchanged
            time.sleep(int(response.headers['Retry-After']))   # headers are strings
        else:                                  # no rule for this error: show it, don't loop forever
            print(response.status_code, data['error']['message'])
            break


# Part 4: manifest
manifest = {"package_ids": list(labels), "total_shipping_cost_cents": sum(costs.values())}   # list(dict) = its keys
response = requests.post(f"{BASE_URL}/manifests", headers=HEADERS, json=manifest)
data = response.json()
if response.status_code == 200:
    print(data['manifest_id'])
else:                                          # 422 says why (e.g. a missing package): print it, don't crash
    print(response.status_code, data['error']['message'])
```

Second run, verified: `0 labels created`, no crash, and the manifest prints the API's 422
message instead of crashing (the manifest was already accepted on the first run).

**Say:** "I reran it to see what the API does on a repeat. Shipped packages come back as
409 package_already_shipped, and the list tells me each package's status, so I skip
those instead of trying again."
