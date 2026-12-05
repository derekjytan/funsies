# Best Deal in Town: walkthrough and solution

> **What's confirmed:** only Part 1's title, "Estimate your collection's value with Vendor A"
> (README). The parts are private GitHub issues that the interviewer reveals one at a time.
> Later parts below are **guesses from API_REFERENCE.md**. In the interview, read each issue and
> follow it, not this file.
>
> **What's verified:** the real offers in [python/buylist.csv](python/buylist.csv) come from an earlier
> run with a real token. The code here was **not** run in this pass (no token available). Treat it as
> the approach, and check every output against the live API.

Interview setup: clone, open the repo on its own, make a venv and `pip install requests`. Set the token the
way the README says: `export BEST_DEAL_TOKEN='<provided by your interviewer>'`. If the repo has
`check-api.sh`, run `bash check-api.sh` from the repo root: `API access is ready (HTTP 200)`.
**Your code file starts empty**: no base URL, no token variable, no session. You write those first (below).
Run from `python/` (the collection is `../collection.csv`).

---

## Before coding: look at the data and one response

1. Open `collection.csv`: `card_id,name,condition,qty_owned`, e.g. `TRG1_01_NF,Hamlet Prince of Denmark,NM,2`.
   The **card_id holds set code, number and finish**: `TRG1` / `01` / `NF`.
2. Read API_REFERENCE.md for Vendor A buylist: `name` + `finish` are required. **Pass `set_code`**, or
   a name with several printings returns the *first* one. (`Prospero the Enchanter` is in the
   CSV twice, CMF1 and HSR1, which is a trap for exactly this.)
3. Write the top of the file, then make one request and print it. Where each value comes from:
   - **Base URL:** README ("The API base URL is: …") and the first line of API_REFERENCE.md. Keep the trailing `/`.
   - **Token:** README says to set `BEST_DEAL_TOKEN`.
   - **Header:** README and API_REFERENCE.md: `Authorization: Bearer <token>` on every request.
```python
import os
import requests

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # README
TOKEN = os.environ["BEST_DEAL_TOKEN"]                                                 # README: export BEST_DEAL_TOKEN=...
s = requests.Session()
s.headers["Authorization"] = f"Bearer {TOKEN}"                                        # sent on every request

r = s.get(BASE_URL + "vendor-a/buylist",
          params={"name": "Hamlet Prince of Denmark", "finish": "NF", "set_code": "TRG1"})
print(r.status_code, r.json())
```
   A previous real response (from your notes) looked like:
   `{"name":"Prospero the Enchanter","set_code":"HSR1","finish":"NF","listings":[{"condition":"NM","offer":2.75,"want":4}, ...]}`.
   There's **one listing per condition**, each with `offer` (per card) and `want` (how many they'll buy).

**Say:** "The file's empty, so I took the base URL and token variable from the README and put the auth header on a
session. The ID gives me set and finish. I pass set_code so I price the exact printing, and I'll
pick the listing that matches my card's condition."

---

## Part 1: Value the collection with Vendor A

```python
import csv
import os
import requests

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = os.environ["BEST_DEAL_TOKEN"]
s = requests.Session()
s.headers["Authorization"] = f"Bearer {TOKEN}"

with open("../collection.csv", newline="") as f:
    collection = list(csv.DictReader(f))

total = 0
for card in collection:
    set_code, number, finish = card["card_id"].split("_")
    response = s.get(BASE_URL + "vendor-a/buylist",
                     params={"name": card["name"], "finish": finish, "set_code": set_code})
    data = response.json()

    value = 0
    for listing in data["listings"] or []:
        if listing["condition"] == card["condition"]:
            value = listing["offer"] * int(card["qty_owned"])
    print(card["card_id"], card["condition"], card["qty_owned"], value)
    total += value
print(f"Total: {total:.2f}")
```

### Why
- **`csv.DictReader`**: rows become dicts keyed by the header, so `card["name"]` reads better than `row[1]` and skips the header for you.
- **`params=`**: `requests` URL-encodes names with spaces. Building `"name=" + name` by hand breaks on `&` or `#`.
- **`BASE_URL + "vendor-a/buylist"`**: no leading `/`. The reference warns a leading slash drops the exercise path.
- **`data["listings"] or []`**: a vendor that isn't buying returns `"listings": null`, and looping over `None` crashes.
- **`qty_owned` is a string** from the CSV, so use `int()`.
- **Money**: print with `:.2f`, because float sums show things like `30.000000000004`.

### Ask the interviewer (don't assume)
- **`want`**: if I own 4 and they want 3, is the value 3 × offer? (`min(qty, want)` is a one-word change.)
- Should cards they're not buying count as 0 or be listed separately?
- Should I check the returned `set_code` matches mine? (The reference says to check it.)

---

## Likely Part 2: Compare Vendor A and B, write `buylist.csv` (your earlier run)

Your earlier code wrote [python/buylist.csv](python/buylist.csv) with
`card_id,condition,qty_owned,offer_a,offer_b,best_vendor,best_offer`. Real rows:
```
TRG1_01_NF,NM,2,2,,Vendor A,2
TRG1_02_F,LP,1,4.4,4.95,Vendor B,4.95
HSR1_02_F,NM,1,8.5,17.5,Vendor B,17.5
```

**⚠️ Bug in that run:** [python/main.py](python/main.py) only sets `offer_b` when B *beats* A, so a
blank `offer_b` can mean "B offered less", not "B isn't buying". Look up each vendor's offer separately,
then compare:
```python
def offer_for(vendor, card, set_code, finish):
    response = s.get(BASE_URL + f"{vendor}/buylist",
                     params={"name": card["name"], "finish": finish, "set_code": set_code})
    for listing in response.json()["listings"] or []:
        if listing["condition"] == card["condition"]:
            return listing["offer"]
    return None

offer_a = offer_for("vendor-a", card, set_code, finish)
offer_b = offer_for("vendor-b", card, set_code, finish)
```
Then `best` = whichever isn't `None` and is higher. Write rows with `csv.DictWriter`.
`main.py` also returns `vendor` before it's assigned in its 404 branch, which crashes if both vendors 404.

---

## Likely later parts (from the API reference)

**Vendor C (free-text search):** `GET vendor-c/buylist?q=...` returns the **whole catalog ranked by
relevance**, so the top result may be the wrong card. Print the first few results for one query first. Then
loop the results and take the one where `name` (case-insensitive), `set_code` and `finish` **all match**.
If none match, Vendor C doesn't carry it.

**Card Database (`/cards`, `/cards/<id>`):** rate-limited (~5/sec): `429` with `Retry-After: 1`.
`502`/`503` are temporary, and **only `404` means missing**. Same habit as PacketPost: run once and print the
status of every response, then add a retry loop:
```python
while True:
    response = s.get(BASE_URL + f"cards/{card_id}")
    if response.status_code == 429:
        time.sleep(int(response.headers["Retry-After"]))
    elif response.status_code in (502, 503):
        time.sleep(1)
    else:
        break
```
IDs need two-digit numbers (`TRG1_1_NF` → 404), so a "repair the collection" part may involve that.

**Buying (`search` endpoints):** `price` + `stock` instead of `offer` + `want`, and **404 when not carried**
(unlike buylist's `null`). Cheapest = lowest price with stock > 0 across vendors.
