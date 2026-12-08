# Best Deal in Town (main): walkthrough and solution

How a person solves this live, against an API they've never seen. For each part: **what
to read, what to try first, what you see, what you write, and why.** The code is in
[python/main.py](python/main.py).

> **What's confirmed:** the part titles, from the table in [README.md](README.md#L70-L75):
>
> | Part | Question |
> |---|---|
> | 1 | Estimate your collection's value with Vendor A |
> | 2a / 2b | Compare Vendor B, then write the buylist CSV |
> | 3 | Find the best price to buy cards |
> | 4a / 4b | Identify arbitrage opportunities |
>
> The full text of each part is a **private GitHub issue** that the interviewer opens.
> Read it and follow it. Where it differs from this file, the issue is right.
>
> **What's verified:** the offers quoted below come from an earlier run with a real token
> (saved in [../best-deal-in-town/python/buylist.csv](../best-deal-in-town/python/buylist.csv)).
> The code in this file was **not** run against the API in this pass (no token). Check its
> output against the live API.
>
> See also [../best-deal-in-town](../best-deal-in-town/SOLUTION.md), a newer copy of the same
> repo (it adds `check-api.sh`).

---

## Setup: prove the token works before Part 1

**Why:** a wrong token gives a generic 401. Finding that out in Part 1 wastes time and
looks like a bug in your code.

```bash
cd python
pip install requests          # README allows "your own setup and libraries"
export BEST_DEAL_TOKEN=<token from the interviewer>
```

If the cloned repo has `check-api.sh`, run `bash check-api.sh` from the repo root. It should
print `API access is ready (HTTP 200).`

**Your code file starts empty**, so write the top of it yourself. Where each value comes from:
- **Base URL:** [README.md](README.md), "The API base URL is: …". Keep the trailing `/`.
- **Token:** the README says to set `BEST_DEAL_TOKEN`.
- **Header:** the README: `Authorization: Bearer <exercise-token>` on every API request.

```python
import os
import requests

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # README
TOKEN = os.environ["BEST_DEAL_TOKEN"]                                                 # README: export BEST_DEAL_TOKEN=...
HEADERS = {"Authorization": f"Bearer {TOKEN}"}                                        # README: on every request

response = requests.get(BASE_URL + "cards/TRG1_01_NF", headers=HEADERS)
print(response.status_code, response.json())   # 200 -> token works
```

**Why `requests`?** [README.md:9](README.md#L9) says "You may use your own setup and libraries". With
`requests`, one `requests.get(url, params=..., headers=...)` does URL encoding and
`.json()` parsing. With the standard library's urllib it's `urlencode` + `Request` + `urlopen` + `json.load`.

**Why `os.environ[...]` and not `.get(..., "")`:** if you forgot to export the token, it fails straight away
with `KeyError: 'BEST_DEAL_TOKEN'`, instead of a confusing 401 later.

**Say:** "The file's empty, so I'll copy the base URL and token variable from the README, then make one
request to confirm the token works before I build on it. I'm using requests because it handles the URL
encoding and JSON for me."

---

## Before coding: look at the data and one response

### Read
- [collection.csv](collection.csv): `card_id,name,condition,qty_owned`, e.g.
  `TRG1_01_NF,Hamlet Prince of Denmark,NM,2`. The **card_id holds the set code, collector
  number and finish**: `TRG1` / `01` / `NF`.
- [API_REFERENCE.md](API_REFERENCE.md), Vendor A buylist: `name` and `finish` are required.
  `set_code` is optional, **but without it a name with several printings returns the first
  one**. `Prospero the Enchanter` is in the CSV twice (CMF1 and HSR1), which is a trap for exactly this.
- Path rule: `BASE_URL + "vendor-a/buylist"`, with **no leading `/`**, or you drop the exercise path.

### Try first
Make one request and print it:
```python
response = requests.get(BASE_URL + "vendor-a/buylist",
                        params={"name": "Hamlet Prince of Denmark", "finish": "NF", "set_code": "TRG1"},
                        headers={"Authorization": f"Bearer {TOKEN}"})
print(response.status_code, response.json())
```

### You see
The shape from the reference (values are per token):
```json
{"name": "Hamlet Prince of Denmark", "set_code": "TRG1", "finish": "NF",
 "listings": [{"condition": "NM", "offer": 2.00, "want": 3},
              {"condition": "LP", "offer": 1.76, "want": 2}, ...]}
```
There's **one listing per condition**. `offer` is the price per card, and `want` is how many
they'll buy. If they aren't buying, `"listings": null`.

**Say:** "The ID gives me set and finish. I pass set_code so I price the exact printing,
then I pick the listing that matches my card's condition."

---

## Part 1: Estimate your collection's value with Vendor A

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
```python
import csv
import os

import requests

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = os.environ["BEST_DEAL_TOKEN"]


def main():
    total = 0
    with open("../collection.csv") as f:
        for card in csv.DictReader(f):                    # rows as dicts keyed by the header (tested above)
            set_code, number, finish = card["card_id"].split("_")   # TRG1_01_NF -> the parts the API needs

            response = requests.get(BASE_URL + "vendor-a/buylist",  # no leading / or the exercise path is lost
                                    params={"name": card["name"], "finish": finish,
                                            "set_code": set_code},  # set_code = exact printing; params= encodes spaces
                                    headers={"Authorization": f"Bearer {TOKEN}"})   # required on every request
            data = response.json()

            value = 0                                     # stays 0 if there's no offer for this condition
            for listing in data["listings"] or []:        # one listing per condition; null = not buying
                if listing["condition"] == card["condition"]:          # only the condition we own
                    value = listing["offer"] * int(card["qty_owned"])  # offer is per card; CSV gives strings

            print(card["card_id"], card["condition"], card["qty_owned"], value)   # one line per card to check by eye
            total += value

    print(f"Total: {total:.2f}")                          # :.2f hides float noise like 30.000000000004
```

### Why each piece
- **`csv.DictReader`**: found and tested above. Each row is a dict keyed by the header, so you write
  `card["name"]` instead of `row[1]`, and it skips the header row.
- **`split("_")` into three names**: unpacking needs one name per piece. `number` isn't
  used here. (Use `_` to mark it unused, or keep `number` because it explains the ID format.)
- **`params=`**: `requests` URL-encodes names with spaces. Building `"name=" + name` by hand
  breaks on spaces, `&` or `#`.
- **`set_code`**: prices the exact printing (the Prospero trap).
- **`listing`**: not a keyword, just the loop variable, one entry of the `"listings"` list.
- **`data["listings"] or []`**: a vendor that isn't buying returns `null`. Looping over
  `None` crashes, so fall back to an empty list and the value stays 0.
- **`int(card["qty_owned"])`**: CSV values are strings.
- **`:.2f`**: float sums show things like `30.000000000004`.

### You see (earlier real run)
Every card had a Vendor A offer for its condition. With those offers, the total is
**`164.44`**. `CMF1_02_F` (Puck Mischief Maker, 5 × 19.00 = 95.00) is most of it.

### Ask the interviewer (don't assume)
- **`want`**: if I own 5 and they want 3, is the value 3 × offer? If yes, change
  `int(card["qty_owned"])` to `min(int(card["qty_owned"]), listing["want"])`.
- Should cards they aren't buying count as 0 or be listed separately?

**Say:** "For each card I ask Vendor A what it would pay for that exact printing, pick the
offer for my card's condition, and multiply by how many I own."

---

## Part 2a: Compare Vendor B

### Read
Vendor B has the same endpoints as A ([API_REFERENCE.md](API_REFERENCE.md), "Vendor B").
So the request is identical except the path.

### Try first
Print Vendor B's status and body for a couple of cards **before** comparing. Check whether
"not buying" comes back as `listings: null` (as the reference says) or as a 404. Handle what
you see.

### Write
Change the single request into a loop over both vendors, keeping each vendor's offer:
```python
offers = {}
for vendor in ["vendor-a", "vendor-b"]:              # same API shape, so loop instead of copy-paste
    response = requests.get(BASE_URL + vendor + "/buylist",
                            params={"name": card["name"], "finish": finish, "set_code": set_code},
                            headers={"Authorization": f"Bearer {TOKEN}"})
    offers[vendor] = None                            # None = no offer, which is not the same as 0
    for listing in response.json()["listings"] or []:
        if listing["condition"] == card["condition"]:
            offers[vendor] = listing["offer"]        # keep every vendor's offer, then compare

offer_a = offers["vendor-a"]
offer_b = offers["vendor-b"]
if offer_b is not None and (offer_a is None or offer_b > offer_a):   # B only if it strictly beats A
    best_vendor, best_offer = "Vendor B", offer_b
elif offer_a is not None:                            # ties land here, so A wins ties (a consistent policy)
    best_vendor, best_offer = "Vendor A", offer_a
else:
    best_vendor, best_offer = None, None             # neither vendor is buying; keep the row anyway
```

### Why
- **One loop, two vendors**: the request is identical, so there's no copy-pasted second block.
- **`None` means "no offer"**, not 0. Then a blank in the CSV means "isn't buying".
- **Record each vendor's offer separately, then compare.** The earlier attempt only set
  `offer_b` when B *beat* A, so a blank `offer_b` could mean "B offered less". Don't mix
  looking up an offer with picking the best one.
- **Ties go to Vendor A** here. Ask the interviewer if that matters.

### You see (earlier real run)
B pays more on most cards, e.g. `HSR1_02_F` (Juliet of Capulet): A 8.50, B 17.50.

---

## Part 2b: Write the buylist CSV

### Write
Collect one dict per card inside the loop, then write them all after the loop:
```python
rows.append({"card_id": card["card_id"], "condition": card["condition"],   # one row per card, all 15
             "qty_owned": card["qty_owned"], "offer_a": offer_a, "offer_b": offer_b,
             "best_vendor": best_vendor, "best_offer": best_offer})

# after the loop: write once, when every row is ready
with open("buylist.csv", "w", newline="") as f:      # newline="": the csv docs say so (no blank lines)
    writer = csv.DictWriter(f, fieldnames=["card_id", "condition", "qty_owned",
                                           "offer_a", "offer_b", "best_vendor", "best_offer"])   # the issue's exact columns and order
    writer.writeheader()                             # the header row first
    writer.writerows(rows)
```
(Start with `rows = []` before the loop. **Use the column names and order the issue asks
for.** The ones above are from the earlier run.)

### Why
- **`DictWriter`**: rows are dicts, so the columns come from `fieldnames` and can't shift.
- **`newline=""`** (added here, not in Part 1): the Python csv docs say to open with it; without it, writing adds blank lines between rows on Windows. Found by searching "python csv write dictwriter".
- **`None` becomes an empty cell**: that's how "no offer" shows up in the file.

### You see (earlier real run, first rows)
```
card_id,condition,qty_owned,offer_a,offer_b,best_vendor,best_offer
TRG1_01_NF,NM,2,2,,Vendor A,2
TRG1_02_F,LP,1,4.4,4.95,Vendor B,4.95
HSR1_02_F,NM,1,8.5,17.5,Vendor B,17.5
```

**Say:** "I look up each vendor's offer on its own, pick the higher one, and write one row
per card. A blank cell means that vendor isn't buying."

---

## Part 3: Find the best price to buy cards (approach; read the issue)

### Read
Buying uses the **`search`** endpoints: `price` + `stock` instead of `offer` + `want`.
- **A and B**: `vendor-a/search`, `vendor-b/search`, same params. **Not carried = HTTP 404**
  (unlike the buylist's `null`), so check `response.status_code` before `.json()["listings"]`.
- **C**: `vendor-c/search?q=...` is **free text** and returns the **whole catalog ranked by
  relevance**. The first result can be the wrong card.

### Try first
Print the first 3 Vendor C results for `q="Hamlet Prince of Denmark TRG1 NF"`. You'll see
other cards in the list too. That's why you match instead of taking `results[0]`.

### Write (shape)
```python
best_price, best_vendor = None, None                 # None until we find any price

for vendor in ["vendor-a", "vendor-b"]:
    response = requests.get(BASE_URL + vendor + "/search", params=..., headers=...)
    if response.status_code == 404:
        continue                                   # not carried (search uses 404, not null)
    for listing in response.json()["listings"]:
        if listing["condition"] == condition and listing["stock"] > 0:      # right condition, and in stock
            if best_price is None or listing["price"] < best_price:        # buying, so lowest price wins
                best_price, best_vendor = listing["price"], vendor

response = requests.get(BASE_URL + "vendor-c/search",
                        params={"q": f"{name} {set_code} {finish}"}, headers=...)   # C is free text
for result in response.json()["results"]:          # ranked by relevance, so results[0] can be the wrong card
    if result["name"].lower() == name.lower() and result["set_code"] == set_code and result["finish"] == finish:   # match all three
        for listing in result["listings"]:
            ...same check as above, vendor = "vendor-c"
```

### Ask
Which cards and condition are we buying (the issue will say, e.g. a want list or the
collection), and does "best" mean lowest price only, or also enough stock?

**Say:** "A and B tell me they don't carry a card with a 404. C gives me everything ranked,
so I match on name, set and finish instead of trusting the top result."

---

## Part 4a / 4b: Identify arbitrage opportunities (approach; read the issue)

**Arbitrage** = buy a card from one vendor (`search` price) and sell it to another
(`buylist` offer) for more. For each card and condition:
- the lowest `price` with stock > 0 across vendors (Part 3), and
- the highest `offer` across vendors (Part 2, plus Vendor C's buylist, same `q` matching),
- if `offer > price`, it's an opportunity: profit per card = `offer - price`, and the
  quantity is limited by `min(stock, want)`.

Reuse the Part 2 and Part 3 lookups; don't write new ones. The likely 4b twist is
quantities (`stock` / `want`) or including Vendor C. Wait for the issue.

---

## Card Database (if a part uses `/cards`)

Rate-limited (~5 per second): **429** with `Retry-After: 1`. **502/503** are temporary.
**Only 404 means missing.** Same habit as PacketPost: print the status of every response
first, then add a retry loop for what you actually see:
```python
while True:
    response = requests.get(BASE_URL + f"cards/{card_id}", headers=...)
    if response.status_code == 429:
        time.sleep(int(response.headers["Retry-After"]))
    elif response.status_code in (502, 503):
        time.sleep(1)
    else:
        break
```
Card IDs need two-digit numbers (`TRG1_1_NF` returns 404), which could be the point of a
"fix the collection" part.
