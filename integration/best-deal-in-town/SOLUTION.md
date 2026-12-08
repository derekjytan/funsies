# Best Deal in Town: walkthrough and solution

> **What's confirmed:** Parts 1 and 2 are written from the **real GitHub issue text** (#1 and #5, from
> screenshots). Part titles 3–4 come from the README table (#2, #3); their contents below are guesses from
> API_REFERENCE.md. In the interview, read each issue and follow it. Where it differs from this file, the
> issue is right.
>
> **What's verified:** the offers and totals quoted below come from an earlier run with a real token
> ([python/buylist.csv](python/buylist.csv)). The code here was **not** run against the API in this pass (no
> token). It was run against a local fake of the documented responses (200, `null`, 404) to check that it
> works. Check every output against the live API.

Interview setup: clone, open the repo on its own, make a venv and `pip install requests`. Set the token the
way the README says: `export BEST_DEAL_TOKEN='<provided by your interviewer>'`. If the repo has
`check-api.sh`, run `bash check-api.sh` from the repo root: `API access is ready (HTTP 200)`.
Run from `python/` (the collection is `../collection.csv`).

### The starter is already there: `python/main.py`
This repo **does** come with a starter (unlike most integration rounds). It looks like this (reconstructed from
[python/README.md](python/README.md) and the leftover starter lines in your earlier `main.py`):
```python
import json
import os

import requests

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = os.environ.get("BEST_DEAL_TOKEN", "")


def main():
    # This local example checks that your starter runs. No API request is made.
    example = json.loads('{"message": "Best Deal in Town starter is ready."}')
    print(example["message"])

    # Begin your solution here when your interviewer provides the task.


if __name__ == "__main__":
    main()
```
**First thing: run it as-is** (`python3 main.py` from `python/`). You should see
`Best Deal in Town starter is ready.` That proves the venv and Python work before you touch anything.

What it gives you, and what you change:
- **`BASE_URL`, `TOKEN`, `import requests`**: already done. Check them against the README out loud (same
  URL, trailing `/`, `BEST_DEAL_TOKEN`), then keep them.
- **`TOKEN = os.environ.get(..., "")` → `os.environ["BEST_DEAL_TOKEN"]`** (optional, one edit): with `.get` and a
  missing token, you get a confusing `401` later. With `[...]`, you get `KeyError: 'BEST_DEAL_TOKEN'` straight away.
- **`def main()`**: your code goes **inside** it, replacing the `example` lines. That's why every code block below
  is indented under `def main():`.
- **`json`**: not needed (`response.json()` parses for you). Remove it with the `example` lines.
- **Add `import csv`** at the top when Part 1 needs it.

**Say:** "There's a starter with the base URL, the token and a main function. I'll run it once to check the
setup, then build inside main."

---

## Before coding: look at the data and one response

1. Open `collection.csv`: `card_id,name,condition,qty_owned`, e.g. `TRG1_01_NF,Hamlet Prince of Denmark,NM,2`.
   The **card_id holds set code, number and finish**: `TRG1` / `01` / `NF`.
2. Read API_REFERENCE.md for Vendor A buylist: `name` + `finish` are required. **Pass `set_code`**, or
   a name with several printings returns the *first* one. (`Prospero the Enchanter` is in the
   CSV twice, CMF1 and HSR1, which is a trap for exactly this.)
3. Make one request inside `main()` and print it. The starter already has `BASE_URL` and `TOKEN`. The header
   comes from the README and API_REFERENCE.md: `Authorization: Bearer <token>` on every request.
```python
def main():
    r = requests.get(BASE_URL + "vendor-a/buylist",
                     params={"name": "Hamlet Prince of Denmark", "finish": "NF", "set_code": "TRG1"},
                     headers={"Authorization": f"Bearer {TOKEN}"})   # README: on every request
    print(r.status_code, r.json())                                    # 200 = token works; shows the real shape
```
   A previous real response (from your notes) looked like:
   `{"name":"Prospero the Enchanter","set_code":"HSR1","finish":"NF","listings":[{"condition":"NM","offer":2.75,"want":4}, ...]}`.
   There's **one listing per condition**, each with `offer` (per card) and `want` (how many they'll buy).
   **The issue says to ignore `want`**: assume vendors buy any quantity.

**Say:** "The starter has the base URL and token, and I send the auth header on every request. The ID gives me set and finish. I pass set_code so I price the exact printing, and I'll
pick the listing that matches my card's condition."

---

## Part 1: Estimate your collection's value with Vendor A (issue #1)

### Read the issue: what it actually asks for
Before writing, list what the issue wants, because that's what you'll be checked on:
1. For each card, call Vendor A's buylist with **name, finish and set code**.
2. Pick the listing that matches the row's **condition**.
3. **Note which cards Vendor A has no offer for.**
4. Total = `sum(offer_a × qty_owned)`. **Display the cash total and the cards without an offer.**

The "Things to watch out for" list changes the code:
- **"A buylist 404 means the requested printing is unknown. `"listings": null` means no buylist offer."**
  So there are **three** ways to get no offer: a 404, `null`, or no listing for my condition. All three
  go on the no-offer list.
- **"Ignore `want`"**: multiply by `qty_owned`, not `min(qty, want)`.
- **"Pass `set_code`"** and **"same token throughout"**: pass the same `headers=` on every request.

**Say:** "Three outputs: the total, and a list of cards Vendor A won't buy. No offer can be a 404, null,
or no listing for my condition, so I'll treat all three the same."

### Try first: see a 404 and a `null` before handling them
Print the status for one good card and one made-up printing:
```python
r = requests.get(BASE_URL + "vendor-a/buylist", params={"name": "Hamlet Prince of Denmark", "finish": "NF", "set_code": "TRG1"},
                 headers={"Authorization": f"Bearer {TOKEN}"})
print(r.status_code)
r = requests.get(BASE_URL + "vendor-a/buylist", params={"name": "Hamlet Prince of Denmark", "finish": "NF", "set_code": "ZZZ9"},
                 headers={"Authorization": f"Bearer {TOKEN}"})
print(r.status_code, r.text)
```
The issue says to expect `200`, then `404` for the unknown printing. **Check what the 404 body is**: if it has no
`"listings"` key, `response.json()["listings"]` would crash with a `KeyError`. That's why the code checks the
status before reading `listings`.

### Pause first: how do I read this CSV? (look it up, don't assume)
The input is a file, `collection.csv`. Before you write the loop, ask yourself what you're reading and
what the simplest way to read it is.

**1. Look at the raw file in Python** (`python3` from the project root):
```
>>> open('collection.csv').readlines()[:2]
['card_id,name,condition,qty_owned\n', 'TRG1_01_NF,Hamlet Prince of Denmark,NM,2\n']
```
- Line 1 is a **header**, and every line after it is a row of comma-separated values ending in `\n`.
- So the plan is: skip the header, split each line on `,`, and look values up by column name.

**Say:** "It's a CSV with a header row. I could split each line on commas myself, but Python has a csv
module, so let me check what it gives me."

**2. Look it up.** Search "python read csv with header", or check the Python docs for the `csv` module.
The docs for `csv.DictReader` say it *"maps the information in each row to a dict whose keys are given by
the optional fieldnames parameter. If fieldnames is omitted, the values in the first row of file f will
be used as the fieldnames."* So the header becomes the keys, and you don't have to skip it yourself.
(`help(csv.DictReader)` in the REPL only shows the signature, `DictReader(f, fieldnames=None, ...)`. The
docs page is what explains it.)

**3. Try it on one row before using it:**
```
>>> import csv
>>> rows = list(csv.DictReader(open('collection.csv')))
>>> rows[0]
{'card_id': 'TRG1_01_NF', 'name': 'Hamlet Prince of Denmark', 'condition': 'NM', 'qty_owned': '2'}
>>> len(rows)
15
>>> type(rows[0]['qty_owned'])
<class 'str'>
```
What this shows:
- Each row is a dict keyed by the header, so you write `card["name"]` instead of `row[1]`.
- There are **15 rows**. The file has 16 lines, so the header isn't counted as a card.
- `qty_owned` is the **string** `'2'`, so you'll need `int()` before multiplying.

**Why not `line.split(",")`?** It works on this file (no quotes, and every line has exactly 4 fields), but
you'd have to skip the header and strip the `\n` yourself, and it breaks if a name ever contains a comma
inside quotes. `DictReader` handles all three.

**Say:** "DictReader gives me each row as a dict keyed by the header, and it skips the header. Quantities
come back as strings, so I'll convert them with int."

### Write
Everything goes inside the starter's `main()`:
```python
import csv                                     # added for Part 1: read collection.csv
import os                                      # read the token from an environment variable

import requests                                # HTTP calls; handles URL encoding and JSON for us

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # starter (matches the README)
TOKEN = os.environ["BEST_DEAL_TOKEN"]          # starter used .get(..., ""); [...] fails fast if missing


def main():
    total = 0                                  # Vendor A total
    no_offer = []                              # issue task 3: cards Vendor A has no offer for
    with open("../collection.csv", newline="") as f:   # the collection lives one folder up
        for card in csv.DictReader(f):         # each row as a dict keyed by the header (tested above)
            set_code, number, finish = card["card_id"].split("_")   # TRG1_01_NF -> the parts the API needs

            response = requests.get(BASE_URL + "vendor-a/buylist",  # no leading /, or the exercise path is lost
                                    params={"name": card["name"], "finish": finish,   # params= URL-encodes spaces
                                            "set_code": set_code},     # issue: set_code = exact printing
                                    headers={"Authorization": f"Bearer {TOKEN}"})   # issue: same token on every request

            offer_a = None                     # start as "no offer"; set only if we find one
            if response.status_code == 200:    # issue: 404 = printing unknown, so no offer
                for listing in response.json()["listings"] or []:     # one listing per condition; null = not buying
                    if listing["condition"] == card["condition"]:     # issue task 2: the row's condition
                        offer_a = listing["offer"]                    # price per copy

            qty = int(card["qty_owned"])       # CSV gives strings; we need a number to multiply
            if offer_a is None:                # no offer (404, null, or no matching condition)
                no_offer.append(card["card_id"])   # issue task 3: note it
            else:
                total += offer_a * qty         # issue: sum(offer_a × qty_owned), ignore want

            print(card["card_id"], card["condition"], qty, offer_a)   # one line per card to check by eye

    print(f"Total (Vendor A): {total:.2f}")    # :.2f hides float noise like 30.000000000004
    print("No offer from Vendor A:", no_offer) # issue: display these with the total


if __name__ == "__main__":                     # starter: runs main() when you run the file
    main()
```

### Why
- **`offer_a = None`, not `value = 0`**: the issue wants the no-offer cards *listed*, so you need to tell
  "no offer" apart from a price. `None` does that, and Part 2 needs the same distinction ("an unavailable
  offer is different from a real zero offer").
- **`status_code == 200` before `.json()["listings"]`**: the issue says a 404 means the printing is
  unknown. Treat it as no offer instead of crashing on a body that has no `listings`.
- **`or []`**: `"listings": null` means not buying. Looping over `None` crashes, and with `[]` the offer stays `None`.
- **Loop straight over `csv.DictReader(f)` inside the `with`**: one pass, no extra list. The file stays open while you loop.
- **`qty_owned`, not `min(qty, want)`**: the issue says to ignore `want`.
- **`params=`**: `requests` URL-encodes names with spaces. Building `"name=" + name` by hand breaks on `&` or `#`.
- **`newline=""`**: the csv docs say to open CSV files with it (it matters for quoted fields that contain newlines).

### You see (earlier real run, values are per token)
Every card had a Vendor A offer for its condition, so the no-offer list was empty:
```
...
Total (Vendor A): 164.44
No offer from Vendor A: []
```
`CMF1_02_F` (Puck Mischief Maker, 5 × 19.00 = 95.00) is most of the total. With a different token, cards may
appear on the no-offer list. That's why the code handles it even though this run didn't need to.

### Ask the interviewer
- Should I also check that the returned `set_code` matches mine? (The reference says to. Passing
  `set_code` should already select it.)

**Say:** "For each card I ask Vendor A what it pays for that exact printing and take the offer for my
condition. A 404, a null, or no matching condition all mean no offer, and those cards go on a list I print
with the total."

---

## Part 2a: Compare with Vendor B (issue #5)

### Read the issue
1. Fetch Vendor B's buylist offer for every row. **"Vendor B uses the same API shape as Vendor A."**
2. **Keep both vendors' offers** and choose the highest available one.
3. **Recompute the total** using best offer × `qty_owned`.

Watch out for:
- Match the same printing and condition at both vendors.
- **"An unavailable offer is different from a real zero offer."** Keep rows where one or both vendors have no quote.
- **Ties:** either vendor is fine, but use a consistent policy.
- Keep ignoring `want`, and use the same token.

**Say:** "B has the same shape as A, so I'll turn the request into a loop over both vendors and keep each
vendor's offer. Then I pick the higher one, and ties go to A."

### Write
The whole file. `# NEW` = added in this part, `# CHANGED` = edited from Part 1:
```python
import csv                                     # read collection.csv
import os                                      # read the token from an environment variable

import requests                                # HTTP calls; handles URL encoding and JSON for us

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # starter (matches the README)
TOKEN = os.environ["BEST_DEAL_TOKEN"]          # starter used .get(..., ""); [...] fails fast if missing


def main():
    total = 0                                  # Vendor A total
    total_best = 0                             # NEW: issue task 3, the best-offer total
    no_offer = []                              # issue task 3: cards Vendor A has no offer for
    with open("../collection.csv", newline="") as f:   # the collection lives one folder up
        for card in csv.DictReader(f):         # each row as a dict keyed by the header
            set_code, number, finish = card["card_id"].split("_")   # TRG1_01_NF -> the parts the API needs

            offers = {}                        # NEW: vendor -> offer for this card (or None)
            for vendor in ["vendor-a", "vendor-b"]:   # NEW: B has the same API shape, so loop instead of copy-paste
                response = requests.get(BASE_URL + vendor + "/buylist",   # CHANGED: was "vendor-a/buylist"
                                        params={"name": card["name"], "finish": finish,   # params= URL-encodes spaces
                                                "set_code": set_code},     # same printing at both vendors
                                        headers={"Authorization": f"Bearer {TOKEN}"})   # same token on every request

                offers[vendor] = None          # CHANGED: was offer_a = None; now one per vendor
                if response.status_code == 200:    # 404 = printing unknown, so no offer
                    for listing in response.json()["listings"] or []:     # one listing per condition; null = not buying
                        if listing["condition"] == card["condition"]:     # same condition at both vendors
                            offers[vendor] = listing["offer"]             # CHANGED: was offer_a = ...

            offer_a = offers["vendor-a"]       # NEW: same name as Part 1, so the code below doesn't change
            offer_b = offers["vendor-b"]       # NEW: keep B's offer too (issue task 2)
            qty = int(card["qty_owned"])       # CSV gives strings; we need a number to multiply
            if offer_a is None:                # no offer (404, null, or no matching condition)
                no_offer.append(card["card_id"])   # note it
            else:
                total += offer_a * qty         # sum(offer_a × qty_owned), ignore want

            # NEW: pick the higher offer (B only if strictly higher, so a tie goes to Vendor A)
            if offer_b is not None and (offer_a is None or offer_b > offer_a):   # NEW: B has an offer and beats A (or A has none)
                best_vendor, best_offer = "Vendor B", offer_b
            elif offer_a is not None:          # NEW: A has an offer and B doesn't beat it (ties land here)
                best_vendor, best_offer = "Vendor A", offer_a
            else:
                best_vendor, best_offer = None, None   # NEW: neither is buying; keep the row anyway

            if best_offer is not None:         # NEW: skip cards nobody is buying ("unavailable" is not 0)
                total_best += best_offer * qty         # NEW: issue task 3, best offer × qty_owned

            print(card["card_id"], card["condition"], qty, offer_a, offer_b, best_vendor, best_offer)   # CHANGED: added B and best

    print(f"Total (Vendor A): {total:.2f}")    # :.2f hides float noise like 30.000000000004
    print("No offer from Vendor A:", no_offer) # display these with the total
    print(f"Total (best offer): {total_best:.2f}")   # NEW: Part 2a result


if __name__ == "__main__":                     # starter: runs main() when you run the file
    main()
```

### Why
- **A loop over `["vendor-a", "vendor-b"]`**: the issue says B has the same API shape, so the only difference is
  the vendor in the URL. A loop avoids copy-pasting the request, and `offer_a` keeps its name, so Part 1's code
  below it doesn't change.
- **Look up both, then compare**: your earlier `main.py` only set `offer_b` when B *beat* A, so a blank
  `offer_b` could mean "B offered less". The issue says to keep both offers, so separate looking up from choosing.
- **`is not None`, not `if offer_b:`**: a real offer of `0` is falsy, and the issue says a zero offer is
  different from unavailable.
- **`offer_b > offer_a` (strict)**: a tie goes to A every time. That's the consistent policy the issue asks for.
  Say it out loud.

### You see (earlier real run, values are per token)
Totals: **Vendor A 164.44**, **best offer 177.82**. B pays more on most cards, e.g. `HSR1_02_F`
(Juliet of Capulet): A 8.50, B 17.50. (The best-offer total is reliable from the old file, because its
`best_offer` column was right even though `offer_b` was sometimes wrongly blank.)

---

## Part 2b: Write `buylist.csv` (issue #5)

### Read the issue
- **All 15 rows**, columns exactly: `card_id,condition,qty_owned,offer_a,offer_b,best_vendor,best_offer`.
- `offer_a`, `offer_b` and `best_offer` are **cash offers per copy**. Calculate the cash total using `qty_owned`.
- **"Mark unavailable quotes explicitly"**, and keep a row even when neither vendor has an offer.

"Explicitly" means not a blank cell: a blank looks like missing data. Pick a marker such as `N/A`, and say it out loud.

### Write
The whole file, which is exactly [python/main.py](python/main.py). `# NEW` = added in this part:
```python
import csv                                     # read collection.csv and (NEW) write buylist.csv
import os                                      # read the token from an environment variable

import requests                                # HTTP calls; handles URL encoding and JSON for us

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # README; keep the trailing /
TOKEN = os.environ["BEST_DEAL_TOKEN"]          # README: export BEST_DEAL_TOKEN=...; fails fast if missing


def main():
    total = 0                                  # Part 1: Vendor A total
    total_best = 0                             # Part 2a: best-offer total
    no_offer = []                              # Part 1: cards Vendor A has no offer for
    rows = []                                  # NEW: one row per card for buylist.csv
    with open("../collection.csv", newline="") as f:   # the collection lives one folder up; newline="" per csv docs
        for card in csv.DictReader(f):         # each row as a dict keyed by the header
            set_code, number, finish = card["card_id"].split("_")   # TRG1_01_NF -> the parts the API needs

            # Part 2a: same API shape for both vendors. None = no offer (not the same as 0)
            offers = {}                        # vendor -> offer for this card (or None)
            for vendor in ["vendor-a", "vendor-b"]:   # same request for both, so loop instead of copy-paste
                response = requests.get(BASE_URL + vendor + "/buylist",   # no leading /, or the exercise path is lost
                                        params={"name": card["name"], "finish": finish,   # params= URL-encodes spaces
                                                "set_code": set_code},     # set_code = exact printing (duplicate names)
                                        headers={"Authorization": f"Bearer {TOKEN}"})   # required on every request

                offers[vendor] = None          # start as "no offer"; set only if we find one
                if response.status_code == 200:                  # issue: 404 = printing unknown, so no offer
                    for listing in response.json()["listings"] or []:     # one listing per condition; null = not buying
                        if listing["condition"] == card["condition"]:     # only the condition we own
                            offers[vendor] = listing["offer"]             # price per copy

            offer_a = offers["vendor-a"]       # Vendor A's offer, or None
            offer_b = offers["vendor-b"]       # Vendor B's offer, or None
            qty = int(card["qty_owned"])       # CSV gives strings; we need a number to multiply

            # Part 1: Vendor A total, and note cards with no offer (ignore want)
            if offer_a is None:                # no offer from A (404, null, or no matching condition)
                no_offer.append(card["card_id"])   # issue task 3: note it
            else:
                total += offer_a * qty         # issue: sum(offer_a × qty_owned)

            # Part 2a: pick the higher offer (B only if strictly higher, so a tie goes to Vendor A)
            if offer_b is not None and (offer_a is None or offer_b > offer_a):   # B has an offer and beats A (or A has none)
                best_vendor, best_offer = "Vendor B", offer_b
            elif offer_a is not None:          # A has an offer and B doesn't beat it (ties land here)
                best_vendor, best_offer = "Vendor A", offer_a
            else:
                best_vendor, best_offer = None, None   # neither is buying; keep the row anyway

            if best_offer is not None:         # skip cards nobody is buying
                total_best += best_offer * qty         # issue: recompute with best offer × qty_owned

            print(card["card_id"], card["condition"], qty, offer_a, offer_b, best_vendor, best_offer)   # one line per card to check by eye

            # NEW: mark unavailable quotes explicitly; written to the CSV after the loop
            rows.append({"card_id": card["card_id"], "condition": card["condition"],   # NEW: identify the row
                         "qty_owned": card["qty_owned"],                              # how many we own
                         "offer_a": "N/A" if offer_a is None else offer_a,            # issue: mark unavailable explicitly
                         "offer_b": "N/A" if offer_b is None else offer_b,            # same for B
                         "best_vendor": "N/A" if best_vendor is None else best_vendor,   # neither buying -> N/A
                         "best_offer": "N/A" if best_offer is None else best_offer})     # convert only here; comparisons need None

    print(f"Total (Vendor A): {total:.2f}")    # Part 1 result; :.2f hides float noise
    print("No offer from Vendor A:", no_offer) # issue: display these with the total
    print(f"Total (best offer): {total_best:.2f}")   # Part 2a result

    # NEW: write the buylist CSV once, after every row is ready
    with open("buylist.csv", "w", newline="") as f:  # NEW: "w" = overwrite; newline="" avoids blank lines on Windows
        writer = csv.DictWriter(f, fieldnames=["card_id", "condition", "qty_owned",   # NEW
                                               "offer_a", "offer_b", "best_vendor", "best_offer"])   # the issue's exact columns and order
        writer.writeheader()                   # NEW: header row first
        writer.writerows(rows)                 # NEW: then all the card rows
    print(len(rows), "rows written")           # NEW: issue says all 15


if __name__ == "__main__":                     # run main() only when this file is run directly
    main()
```

### Why
- **`"N/A"` only when writing**: the comparison in 2a needs `None`, so convert only at the end.
- **`DictWriter` with `fieldnames`**: the columns come out in the issue's order and can't shift.
- **`len(rows)`**: a quick check against the issue's "all 15 rows".

### You see
Rows where both vendors are buying look like your earlier run's, e.g. `TRG1_02_F,LP,1,4.4,4.95,Vendor B,4.95`.
A vendor that isn't buying now shows `N/A` instead of a blank, e.g. `...,2,N/A,Vendor A,2`. (Your earlier file
has blank `offer_b` cells, but because of the old bug a blank there can mean either "not buying" or "B
offered less". Rerun to see which.)

**Say:** "I keep both offers per card, pick the higher one with ties going to A, and write all 15 rows. A vendor
with no quote shows N/A, not a blank, and not 0."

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
    response = requests.get(BASE_URL + f"cards/{card_id}", headers={"Authorization": f"Bearer {TOKEN}"})
    if response.status_code == 429:                       # rate limited
        time.sleep(int(response.headers["Retry-After"]))  # wait as long as the server says
    elif response.status_code in (502, 503):              # temporary server error
        time.sleep(1)                                     # short wait, then try again
    else:
        break                                             # 200 or 404: a real answer, stop retrying
```
IDs need two-digit numbers (`TRG1_1_NF` → 404), so a "repair the collection" part may involve that.

**Buying (`search` endpoints):** `price` + `stock` instead of `offer` + `want`, and **404 when not carried**
(unlike buylist's `null`). Cheapest = lowest price with stock > 0 across vendors.
