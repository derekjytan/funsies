# Reconciliation: walkthrough and solution

The parts are the GitHub issues saved as [part1.pdf](part1.pdf)–[part4.pdf](part4.pdf). The API
is [clearing_api_description.md](clearing_api_description.md). The final code is
[scaffolding/python/demo.py](scaffolding/python/demo.py). All outputs below are from real runs against
`https://reconciliation-uw5gplbdim.stripesandbox.com` (Part 3 and Part 4 both validate:
`200 848 rows are correct`).

> Interview: clone, open the repo on its own, `cd scaffolding/python`, create a venv and
> `pip install requests`. **Your code file starts empty**: create it in that folder and write every
> line yourself, imports included. Run from that folder (data paths are `../../part1/...`; if you put
> the file somewhere else, fix the paths, and print `os.getcwd()` if a file isn't found).
> Debug with **Python Debugger: Debug Python File**.

**Read every issue in full before coding.** Part 2 says so in bold, and the hints at the bottom
(ARN, timestamp, "new API key each run") answer most questions.

---

## Part 1: Sum the amounts

### Look first
`part1/payment_intent_fixture_01.json` is a list of `{"merchant", "amt", "currency"}`. The amount
field is **`amt`**, not `amount`. You only learn that by opening the file.

```python
import json

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)
```

---

## Part 2(a): Print the clearing file

### Understand the format (from the API doc)
Fixed width, comma separated: `ARN` 22 digits, `timestamp` 20 digits (ms since epoch), `amount`
10 digits (cents), `currency` 3 lowercase letters. `part2/clearing_file_01.txt` is a real example:
```
0000088544000000000000,00000001699314317603,0000091088,usd
```
So numbers are **zero-padded**. The hints say ARN is any unique number you choose, and timestamp can be "now".

### Look it up before you use it (two things I'm not sure of)
Don't guess these. Check them in a Python terminal (`python3`), out loud, before writing the loop.

**1. How do I zero-pad a number to a fixed width?**
The doc says ARN is "22 bytes; each byte is in the ASCII range '0'-'9'", and the example `0000088544000000000000`
has leading zeros. So I need "number → string of exactly N digits, zeros on the left". Two ways, checked:
```
>>> f"{42:022d}"            # format spec: 0 = pad with zeros, 22 = width, d = integer
'0000000000000000000042'
>>> str(42).zfill(22)       # same result
'0000000000000000000042'
>>> f"{91088:010d}", len(f"{91088:010d}")
('0000091088', 10)         # matches the example's amount column exactly
>>> f"{12345678901:010d}"
'12345678901'              # 11 digits: padding never cuts a number that's too long
```
`help(str.zfill)` says it too: *"Pad a numeric string with zeros on the left, to fill a field of the given width.
The string is never truncated."* So the width is a **minimum**: a value too big for its column would break the
fixed width. Our amounts (≤ 10 digits) and timestamps (13 digits) fit. Say that out loud.

I use `f"{x:0Nd}"` because it pads and formats the number in one step (no `str()` first).

**2. What does `time.time()` return: seconds or milliseconds? Integer or not?**
The doc wants the timestamp "in **milliseconds** since … Unix epoch". So check what Python gives:
```
>>> import time
>>> help(time.time)
time() -> floating-point number
Return the current time in seconds since the Epoch.
Fractions of a second may be present if the system clock provides them.
>>> time.time()
1796619661.570836          # a float, in SECONDS
>>> int(time.time() * 1000)
1796619661570              # milliseconds, as an int (13 digits)
>>> f"{int(time.time() * 1000):020d}"
'00000001796619661570'     # 20 wide, like the example's 00000001699314317603
```
So: **seconds, as a float.** `* 1000` makes milliseconds, and `int()` drops the fraction. The `d` format **needs** an
int: `f"{time.time():020d}"` raises `ValueError: Unknown format code 'd' for object of type 'float'`.
Check against the example file: its timestamp `1699314317603` is also 13 digits, so the unit matches.

**Say:** "The doc wants milliseconds. `help(time.time)` says it returns seconds as a float, so I multiply by 1000 and
take the int. Then `:020d` pads it with zeros to 20 digits, and my output matches the example line's shape."

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import json
# NEW: The timestamp column needs "now".
import time

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)


# NEW: Part 2(a): print the clearing file.
# The doc wants the timestamp in MILLISECONDS. help(time.time) says it returns SECONDS as
# a float, so multiply by 1000 and take the int (the "d" format below needs an int).
timestamp = int(time.time() * 1000)

# NEW: One fixed-width line per payment: ARN 22 digits, timestamp 20, amount 10, currency.
# f"{x:022d}" zero-pads to the width (checked in the REPL). enumerate gives 0, 1, 2...
# as unique ARNs (the hint: any unique number). merchant has no column, so it's dropped.
rows = []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")

# NEW: One row per line. Paste the output into the web UI (GET /) to check it says success.
clearing_file = "\n".join(rows)
print(clearing_file)
```
**Why:**
- `time.time()` is **seconds** (a float), so `* 1000` and `int()` give milliseconds as the doc asks.
- `:022d` = zero-pad to width 22. That's the whole fixed-width format in one f-string.
- `enumerate` gives 0, 1, 2… as unique ARNs.
- `merchant` is dropped because the format has no column for it.

**Check:** paste the output into the web UI (`GET /`). It should say `success`.

---

## Part 2(b): Submit programmatically

### Where the URL and the auth come from
Nothing is given in code, so take both from the Part 2 issue:
- *"It can be accessed at https://reconciliation-uw5gplbdim.stripesandbox.com/."* That's the base URL. Drop
  the trailing `/`, because every path below starts with one.
- *"`/create_api_key`: POST to this endpoint to create an API key … provided to all the following APIs as a bearer
  token, i.e. a header `Authorization: Bearer <token>`."* (Also in clearing_api_description.md.)

### Try first
```python
import requests   # add to the imports at the top

BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"   # Part 2 issue: "It can be accessed at ..."
api_key = requests.post(f"{BASE}/create_api_key")
print(api_key, api_key.text)      # <Response [200]> 2FAE69CF
```
The doc says the key comes back as **plain text**, so use `.text`, not `.json()`.

**Say:** "There's no setup code, so I took the URL from the issue. The issue says to create an API key first and
send it as a bearer token, so let me create one and look at it."

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import json
import time
# NEW: Submit to the API instead of the web UI.
import requests

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)


# Part 2(a): print the clearing file.
# The doc wants the timestamp in MILLISECONDS. help(time.time) says it returns SECONDS as
# a float, so multiply by 1000 and take the int (the "d" format below needs an int).
timestamp = int(time.time() * 1000)

# One fixed-width line per payment: ARN 22 digits, timestamp 20, amount 10, currency.
# f"{x:022d}" zero-pads to the width (checked in the REPL). enumerate gives 0, 1, 2...
# as unique ARNs (the hint: any unique number). merchant has no column, so it's dropped.
rows = []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")

# One row per line. Paste the output into the web UI (GET /) to check it says success.
clearing_file = "\n".join(rows)
print(clearing_file)


# NEW: Part 2(b): submit all 10 files from code.
# The base URL is from the Part 2 issue ("It can be accessed at ..."). The doc says to
# create an API key first; it comes back as plain text, so .text (not .json()), and it's
# sent as a bearer token on every call.
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# NEW: The issue: files under the same API key are one session, so ARNs must be unique across
# ALL files. That's why arn lives outside the file loop instead of restarting at 0.
arn = 0
for i in range(1, 11):
    # NEW: {i:02d} builds the 01..10 file names.
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        data = json.load(f)

    # NEW: Same rows as 2(a), but arn keeps counting up.
    timestamp = int(time.time() * 1000)
    rows = []
    for payment in data:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        arn += 1

    # NEW: The doc says the body is form-encoded, so data= (json= would be wrong). Print each
    # result: we expect "200 success" for every file.
    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(rows)})
    print(f"file {i:02d}: {response.status_code} {response.text}")
```
Output: `file 01: 200 success` … `file 10: 200 success`.

**Why:**
- `data={...}`: the doc says `application/x-www-form-urlencoded`, and `data=` sends a dict as a form.
  (`json=` would be wrong here.)
- **`arn` lives outside the file loop**: "files under the same API key are one session", so restarting at 0
  for each file would reuse ARNs.
- `{i:02d}` builds the `01`…`10` file names.

---

## Part 3: Reconcile to bank transactions

### Understand (the hints carry the whole algorithm)
- After ~3–4 files, the service settles by adding a **bank transaction**.
- A transaction covers **one or more consecutive files**, never splits a file, and its
  **amount = the sum of those files' totals**.
- Report every ARN as `SETTLED,<txn id>` or `PENDING,00000000`.

### Try first: print transactions after each file
Change Part 2(b) to remember each file's ARNs and total, and print the transaction count after each submit:
```
file 01 submitted, bank transactions so far: 0
file 02 submitted, bank transactions so far: 0
file 03 submitted, bank transactions so far: 1
file 04 submitted, bank transactions so far: 1
file 05 submitted, bank transactions so far: 2
...
file 10 submitted, bank transactions so far: 5
```
Print a transaction line too: `E5F940E2,00000001796201202462,0002071078,usd` (id, timestamp, amount, currency).
Check by hand: the first transaction's amount equals the totals of files 1 + 2 + 3. That
confirms the "consecutive files" hint, so the matching is a **walk**: subtract file totals in order
until the transaction amount is used up.

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part. The 2(b)
loop is extended, not copied, and the bank transactions are fetched **once, after** all files (not inside the loop):
```python
import json
import time
import requests

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)


# Part 2(a): print the clearing file.
# The doc wants the timestamp in MILLISECONDS. help(time.time) says it returns SECONDS as
# a float, so multiply by 1000 and take the int (the "d" format below needs an int).
timestamp = int(time.time() * 1000)

# One fixed-width line per payment: ARN 22 digits, timestamp 20, amount 10, currency.
# f"{x:022d}" zero-pads to the width (checked in the REPL). enumerate gives 0, 1, 2...
# as unique ARNs (the hint: any unique number). merchant has no column, so it's dropped.
rows = []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")

# One row per line. Paste the output into the web UI (GET /) to check it says success.
clearing_file = "\n".join(rows)
print(clearing_file)


# Part 2(b) + 3: submit all 10 files.
# The base URL is from the Part 2 issue. A NEW API key each run = a fresh session (the
# hint), so earlier runs' submissions don't get mixed into this reconciliation.
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# NEW: the bank settles WHOLE files (the hint), so remember each file's ARNs and total,
# in submission order. Part 3's matching walks this list.
submitted = []
# ARNs must be unique across all files, so arn lives outside the file loop.
arn = 0
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        data = json.load(f)

    timestamp = int(time.time() * 1000)
    rows = []
    # NEW: this file's ARNs and total. file_total (not total) so Part 1's total isn't overwritten.
    arns = []
    file_total = 0
    for payment in data:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        # NEW: record each payment's ARN and add its amount to the file total.
        arns.append(arn)
        file_total += payment["amt"]
        arn += 1

    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(rows)})
    # NEW: remember this file, in order.
    submitted.append({"arns": arns, "amount": file_total})
    print(f"file {i:02d}: {response.status_code} {response.text}")

# NEW: Part 3, match bank transactions to files.
# Fetch the transactions ONCE, after every file is submitted (not inside the loop). They're
# plain-text lines (id,timestamp,amount,currency), so .text.split() gives one string per line.
transactions = requests.get(f"{BASE}/get_bank_account_transactions", headers=headers).text.split()

# NEW: the hint says one transaction = one or more CONSECUTIVE whole files, and its amount
# = the sum of those files' totals (checked by hand: transaction 1 = files 1 + 2 + 3). So
# walk the files in order: each transaction takes files until its amount is used up.
# file_index only moves forward, because files settle in order.
settled = {}
file_index = 0
for transaction in transactions:
    transaction_id, _, amount, _ = transaction.split(",")
    # int() turns "0002071078" into 2071078 (leading zeros are fine).
    remaining = int(amount)
    while remaining > 0:
        file = submitted[file_index]
        for file_arn in file["arns"]:
            settled[file_arn] = transaction_id
        remaining -= file["amount"]
        file_index += 1

# NEW: one report row per ARN. Settled -> its transaction id. Not settled yet -> PENDING
# with all zeroes (the doc, Reconciliation Report Format, column 3: "all zeroes", 8 bytes).
report = []
for file in submitted:
    for file_arn in file["arns"]:
        if file_arn in settled:
            report.append(f"{file_arn:022d},SETTLED,{settled[file_arn]}")
        else:
            report.append(f"{file_arn:022d},PENDING,00000000")

# NEW: the server checks every row and says which ones are wrong.
response = requests.post(f"{BASE}/validate_reconciliation_report", headers=headers,
                         data={"reconciliation_report_contents": "\n".join(report)})
print(response.status_code, response.text)
```

### Why
- **Track files, not just payments**: the bank settles whole files, so `submitted` keeps each file's ARNs and total.
- **`.text.split()`**: the transactions are plain-text lines. `split()` on whitespace gives one string per line.
- **The walk**: `file_index` only moves forward, because files settle in order. Each transaction
  takes files until its amount reaches 0. Files left over are PENDING.
- `int(amount)` turns `"0002071078"` into 2071078 (leading zeros are fine).
- Use a **new API key** for this part, so Part 2's submissions aren't mixed in.

**If validation fails:** the response lists the wrong rows. Set a breakpoint inside the `while`
loop and watch `remaining`. It should hit **exactly 0** at the end of each transaction.

**Say:** "Each bank transaction is the sum of consecutive whole files, so I walk the files in order,
subtracting totals until the transaction is used up."

---

## Part 4: Disputes

### Try first: run the Part 3 matching unchanged, with `allow_disputes=true`
Add the form field, and print `remaining` after each transaction's walk. Real output:
```
E5F940E2 leftover -184575
26AF2839 leftover -529224
...
200 702 rows are correct
0000000000000000000004,DISPUTE,E5F940E2 is missing
0000000000000000000000,DISPUTE,E5F940E2 is missing
...
```
**What it tells you:**
1. `remaining` is no longer 0. It's **negative**, so transactions are now *smaller* than their files.
2. The validator expects some rows to be `DISPUTE`.

Now `GET /get_disputes` and print it: lines like `E5F940E2,0000000000000000000004,0000037580,usd`
(transaction it was **deducted from**, ARN, amount, currency).
Check the numbers: the disputes on E5F940E2 are 37580 + 60531 + 86464 = **184575**. That's exactly the leftover.
So **transaction amount + disputes deducted from it = the file totals again.**

One more thing from the output: ARN 0 is disputed under `CF333BC5`, but the validator expects
`0000000000000000000000,DISPUTE,E5F940E2`. The report needs the transaction that **originally
settled** the payment (the issue says late disputes are taken from the *next* settlement).

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part, `# CHANGED` = edited from the last part:
```python
import json
import time
import requests

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)


# Part 2(a): print the clearing file.
# The doc wants the timestamp in MILLISECONDS. help(time.time) says it returns SECONDS as
# a float, so multiply by 1000 and take the int (the "d" format below needs an int).
timestamp = int(time.time() * 1000)

# One fixed-width line per payment: ARN 22 digits, timestamp 20, amount 10, currency.
# f"{x:022d}" zero-pads to the width (checked in the REPL). enumerate gives 0, 1, 2...
# as unique ARNs (the hint: any unique number). merchant has no column, so it's dropped.
rows = []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")

# One row per line. Paste the output into the web UI (GET /) to check it says success.
clearing_file = "\n".join(rows)
print(clearing_file)


# Parts 2(b)-4: submit all 10 files.
# The base URL is from the Part 2 issue. A NEW API key each run = a fresh session (the
# hint), so earlier runs' submissions don't get mixed into this reconciliation.
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# the bank settles WHOLE files (the hint), so remember each file's ARNs and total,
# in submission order. Part 3's matching walks this list.
submitted = []
# ARNs must be unique across all files, so arn lives outside the file loop.
arn = 0
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        data = json.load(f)

    timestamp = int(time.time() * 1000)
    rows = []
    # this file's ARNs and total. file_total (not total) so Part 1's total isn't overwritten.
    arns = []
    file_total = 0
    for payment in data:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        # record each payment's ARN and add its amount to the file total.
        arns.append(arn)
        file_total += payment["amt"]
        arn += 1

    # CHANGED: added "allow_disputes": "true". The Part 4 issue says to turn disputes on
    # with this form field.
    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(rows), "allow_disputes": "true"})
    # remember this file, in order.
    submitted.append({"arns": arns, "amount": file_total})
    print(f"file {i:02d}: {response.status_code} {response.text}")

# Part 3, match bank transactions to files.
# Fetch the transactions ONCE, after every file is submitted (not inside the loop). They're
# plain-text lines (id,timestamp,amount,currency), so .text.split() gives one string per line.
transactions = requests.get(f"{BASE}/get_bank_account_transactions", headers=headers).text.split()

# NEW: Part 4, disputes. Running Part 3 unchanged printed a NEGATIVE leftover per
# transaction: the bank now pays LESS, because disputes are deducted. GET /get_disputes
# lines are: transaction it was deducted from, ARN, amount, currency. The disputes on
# E5F940E2 summed to exactly its leftover, so: transaction amount + its disputes = file totals.
disputes = requests.get(f"{BASE}/get_disputes", headers=headers).text.split()

# NEW: total the disputed amount per transaction (to add back), and remember which ARNs
# were disputed (for the report). int(dispute_arn): it's zero-padded text, our ARNs are ints.
deducted = {}
disputed = set()
for dispute in disputes:
    transaction_id, dispute_arn, amount, _ = dispute.split(",")
    deducted[transaction_id] = deducted.get(transaction_id, 0) + int(amount)
    disputed.add(int(dispute_arn))

# the hint says one transaction = one or more CONSECUTIVE whole files, and its amount
# = the sum of those files' totals (checked by hand: transaction 1 = files 1 + 2 + 3). So
# walk the files in order: each transaction takes files until its amount is used up.
# file_index only moves forward, because files settle in order.
settled = {}
file_index = 0
for transaction in transactions:
    transaction_id, _, amount, _ = transaction.split(",")
    # CHANGED: add this transaction's disputes back. That restores "amount = sum of whole
    # files", so the same walk works unchanged. This was remaining = int(amount).
    remaining = int(amount) + deducted.get(transaction_id, 0)
    while remaining > 0:
        file = submitted[file_index]
        for file_arn in file["arns"]:
            settled[file_arn] = transaction_id
        remaining -= file["amount"]
        file_index += 1

# one report row per ARN. Settled -> its transaction id. Not settled yet -> PENDING
# with all zeroes (the doc, Reconciliation Report Format, column 3: "all zeroes", 8 bytes).
report = []
for file in submitted:
    for file_arn in file["arns"]:
        # NEW: disputed ARNs come first, reported with the transaction that ORIGINALLY settled
        # them. The validator expected E5F940E2 for ARN 0, not CF333BC5, the transaction the
        # dispute was deducted from. settled[] already holds the original, because the walk
        # assigns by file. .get: a payment disputed before it settled has no transaction yet.
        if file_arn in disputed:
            report.append(f"{file_arn:022d},DISPUTE,{settled.get(file_arn, '00000000')}")
        # CHANGED: "if" -> "elif", so a disputed ARN isn't also reported as SETTLED.
        elif file_arn in settled:
            report.append(f"{file_arn:022d},SETTLED,{settled[file_arn]}")
        else:
            report.append(f"{file_arn:022d},PENDING,00000000")

# the server checks every row and says which ones are wrong.
response = requests.post(f"{BASE}/validate_reconciliation_report", headers=headers,
                         data={"reconciliation_report_contents": "\n".join(report)})
# CHANGED: label the output.
print("part 4:", response.status_code, response.text)
```
Output: `part 4: 200 848 rows are correct`.

### Why
- **Add disputes back to the transaction they were deducted from**: that restores "amount = sum of files",
  so the Part 3 walk works unchanged. It's the smallest change that fixes the negative leftover.
- **`settled[arn]` already holds the original transaction**: the walk assigns ARNs by file, so
  the DISPUTE row reuses it rather than the deducting transaction from the dispute line.
- `int(dispute_arn)`: the dispute ARN is zero-padded text, and our ARNs are ints.
- `settled.get(arn, '00000000')`: a payment disputed before it settled has no settling transaction yet.

**Say:** "Settlements are net of disputes, so I add each transaction's disputes back. Then the same
consecutive-files walk works, and disputed payments report the transaction that originally settled them."
