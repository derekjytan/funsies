# Datalake: walkthrough and solution

How a person would solve this live against an API they've never seen. For each part: **what to read in `/docs`,
what to try first, what you see, what you write, and why.** The final code is in [datalake.py](datalake.py).

> ⚠️ **The mock server is ours, rebuilt from screenshots of the prompt.** Endpoint paths, field names, page size and
> the 429 pattern are guesses. In the interview, read the real `/docs` and use its names. The **approach** (read docs,
> one request, print, then build) is what carries over. All outputs below are real runs against our mock.

**Passing = Part 5.** Parts 1–5 are the core (~40 min by the prompt's estimates). Get them working and clean before
going further. Parts 6–10 are where you stand out.

---

## Setup: read `/docs`, write the top of the file

**The file starts blank.** Start the server (practice only: `python server/server.py`), then open
`http://localhost:9000/docs` in the browser.

### Read (`/docs`)
The page lists every endpoint, grouped. Ours shows:
```
GET  /health
POST /auth/token
POST /queries
GET  /queries/{query_id}
GET  /queries/{query_id}/results
GET  /merchants/{merchant_id}/classification
```
The description at the top says: get a token from `POST /auth/token`, then send `Authorization: Bearer <token>` on
everything except `/health` and `/auth/token`.

**Say:** "Before I code anything I'll skim the docs: there's health, auth, submit/status/results for queries, and a
merchant classification endpoint. That maps onto the parts in order."

Tip: each endpoint in `/docs` has **Try it out**. Use it to see a real response before writing code.

### Write
```python
import requests

BASE_URL = "http://localhost:9000"   # the prompt: "Mock server: http://localhost:9000"
```
Add other imports (`time`, `uuid`, `csv`, `io`) when a part first needs them.

---

## Part 1: Check connectivity

### Read
`GET /health`: "No auth needed. Returns `{"status": "ok"}`."

### Write
```python
response = requests.get(f"{BASE_URL}/health")
print("Part 1:", response.status_code, response.json()["status"])
```
### You see
```
Part 1: 200 ok
```
### Why
- The status code proves the server is reachable. `response.json()["status"]` is what the part asks to print.
- If this fails, the problem is the URL or the server, not your later code. Find that out now.

**Say:** "Health returns 200 and `ok`, so the base URL is right."

---

## Part 2: Authenticate

### Read
`POST /auth/token`: send JSON `{"client_id": "...", "client_secret": "..."}`, get back `access_token`. **401** if the
credentials are wrong.

### Try first
Use **Try it out** in `/docs`, or just print the whole response:
```
{"access_token":"tok_2228f57f6c7576fb49e355b6","token_type":"bearer","expires_in":3600}
```
### Write
```python
response = requests.post(
    f"{BASE_URL}/auth/token",
    json={"client_id": "hubble-cli", "client_secret": "super-secret-token-123"},   # the prompt's table
)
token = response.json()["access_token"]
HEADERS = {"Authorization": f"Bearer {token}"}   # /docs: every other endpoint needs it
print("Part 2:", response.status_code, token)
```
### You see
```
Part 2: 200 tok_b39e2dbbb1d11142ab454f63
```
### Why
- `json=` sends a JSON body. Check `/docs`: if the real server wants a **form** (`application/x-www-form-urlencoded`,
  common for OAuth), use `data=` instead. The docs' request body section tells you which.
- `HEADERS` is built **once** and passed on every later call. If anything later returns 401, check it has `headers=HEADERS`.
- `expires_in: 3600` is an hour, longer than the interview, so no refresh logic. Say that out loud rather than coding it.

**Say:** "I exchange the client credentials for a token, put it in a headers dict, and pass that on every call. It
expires in an hour, so I won't build refresh unless you want it."

---

## Part 3: Submit a query

### Read
`POST /queries`: JSON `{"sql": "..."}`, headers `Authorization` **and** `Idempotency-Key` (required). Returns **202**
with `query_id`. "Resubmitting with the same `Idempotency-Key` returns the **same** `query_id`."

### Try first: what happens without the key, and with the same key twice?
```
no key        -> 400 {"detail":"Missing Idempotency-Key header."}
same key, 1st -> 202 {"query_id":"q_619778179135","status":"queued"}
same key, 2nd -> 200 {"query_id":"q_619778179135","status":"queued"}
```
### Write
```python
import uuid

def submit_query(sql):
    headers = {**HEADERS, "Idempotency-Key": str(uuid.uuid4())}   # one new key per query
    response = requests.post(f"{BASE_URL}/queries", json={"sql": sql}, headers=headers)
    print("submit:", response.status_code, response.json())
    return response.json()["query_id"]

SQL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
WHERE currency = 'usd'
LIMIT 5"""
query_id = submit_query(SQL)
```
### You see
```
submit: 202 {'query_id': 'q_45ad63f4b0ee', 'status': 'queued'}
```
### Why
- **What an idempotency key is:** a unique ID for "this one logical request". If the network drops and you retry the
  POST with the **same** key, the server returns the original query instead of starting a duplicate. That's why the
  key is made once per query, not once per HTTP attempt.
- **`uuid.uuid4()`:** random and unique, so two different queries never share a key.
- **A function:** Part 6 and the error query submit again. Writing it as a function now is the one helper worth having.
- **Copy the SQL exactly.** The prompt says "use **exactly** this query".

**Say:** "The key identifies this query, so if I retried this POST after a timeout I'd reuse the same key and get the
same query back, not a duplicate."

---

## Part 4: Poll for completion (handle 429)

### Read
`GET /queries/{query_id}`: `status` is `queued`, `running`, `completed` or `failed`; `error` explains a failure.
"**Rate limited:** can return **429**. The `Retry-After` header says how many seconds to wait."

### Try first: print every response, including errors
```
429 2 {'detail': 'Too many requests. Retry after the number of seconds in the Retry-After header.'}
200 {'query_id': 'q_ea1205e8f2e8', 'status': 'queued', 'error': None}
200 {'query_id': 'q_ea1205e8f2e8', 'status': 'running', 'error': None}
429 2 {...}
200 {'query_id': 'q_ea1205e8f2e8', 'status': 'running', 'error': None}
200 {'query_id': 'q_ea1205e8f2e8', 'status': 'completed', 'error': None}
```
The 429 has **no `status` field**. Code that does `response.json()["status"]` first would crash with `KeyError`. So the
429 check comes **before** reading the body.

### Write
```python
import time

def wait_for(query_id):
    while True:
        response = requests.get(f"{BASE_URL}/queries/{query_id}", headers=HEADERS)
        if response.status_code == 429:
            wait = int(response.headers["Retry-After"])
            print("poll: 429, waiting", wait, "s")
            time.sleep(wait)
            continue
        body = response.json()
        print("poll:", body["status"])
        if body["status"] in ("completed", "failed"):
            return body
        time.sleep(1)

result = wait_for(query_id)
```
### You see
```
poll: queued
poll: running
poll: 429, waiting 2 s
poll: running
poll: completed
```
### Why
- **Stop on both `completed` and `failed`.** Only checking `completed` loops forever on the error query.
- **`int(response.headers["Retry-After"])`:** headers are strings. `requests` headers are case-insensitive, so
  `retry-after` on the wire still works.
- **`continue` after the sleep:** retries the **same** poll, as the prompt says ("before retrying").
- **`time.sleep(1)` between normal polls:** without it you hammer the server and trigger more 429s.
- **Return the body:** the caller needs `status` and `error` (the error query uses both).

Ask: "Should I cap the number of polls or add a timeout?" Mention it, don't build it unless asked.

**Say:** "I check for 429 first, because the rate-limit body has no status. I sleep for Retry-After and retry the same
request, and I stop on completed or failed so a failing query can't loop forever."

---

## Part 5: Fetch one page of CSV results ✅ passing line

### Read
`GET /queries/{query_id}/results`: returns `text/csv`, at most 5 rows a page, `X-Next-Cursor` header if there are more.
**409** if the query isn't completed yet.

### Try first: what if you fetch too early?
```
409 {"detail":"Query is queued, not completed."}
```
That's why Part 4 comes first.

### Write
```python
response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS)
print("Part 5:", response.status_code, "X-Next-Cursor:", response.headers.get("X-Next-Cursor"))
print(response.text)
```
### You see
```
Part 5: 200 X-Next-Cursor: None
merchant_id,merchant_name,owner_email,total_amount,currency,created_at
m_001,Acme Hardware,owner@acme.example,1250,usd,2025-09-01T09:15:00Z
m_003,Harbor Health Clinic,admin@harborhealth.example,9900,usd,2025-09-02T08:05:00Z
m_001,Acme Hardware,owner@acme.example,780,usd,2025-09-02T14:22:00Z
m_006,Maple Coffee,hello@maplecoffee.example,450,usd,2025-09-04T07:45:00Z
m_003,Harbor Health Clinic,admin@harborhealth.example,15000,usd,2025-09-05T12:00:00Z
```
### Why
- **`response.text`, not `.json()`:** the body is CSV. `.json()` would raise.
- **Printing `X-Next-Cursor`** now shows what Part 6 is about. Here it's `None` because LIMIT 5 fits on one page.

**Say:** "That's 5 USD rows as CSV, matching the LIMIT. There's no next cursor, so this was the only page."

---

## Part 6: Fetch all pages (follow `X-Next-Cursor`)

### Try first: fetch page 1, then page 2 with `?cursor=`, and print both
```
'c_5'
merchant_id,merchant_name,owner_email,total_amount,currency,created_at
m_006,Maple Coffee,...
...
'c_10'
merchant_id,merchant_name,owner_email,total_amount,currency,created_at     <- header again
m_004,Paris Pharmacie,...
```
**Every page repeats the header row.** Gluing the page texts together would put header lines in the middle of the
data. Parsing each page with `csv.DictReader` handles that: it uses the header as keys and gives only data rows.

### Write
```python
import csv
import io

def fetch_all(query_id):
    rows = []
    cursor = None
    while True:
        params = {"cursor": cursor} if cursor else {}
        response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS, params=params)
        page = list(csv.DictReader(io.StringIO(response.text)))   # each page has its own header row
        print("page:", len(page), "rows, next cursor:", response.headers.get("X-Next-Cursor"))
        rows.extend(page)
        cursor = response.headers.get("X-Next-Cursor")
        if not cursor:
            return rows

SQL_ALL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
ORDER BY created_at DESC
LIMIT 18"""
query_id = submit_query(SQL_ALL)
wait_for(query_id)
rows = fetch_all(query_id)
print("Part 6:", len(rows), "rows")
```
### You see
```
page: 5 rows, next cursor: c_5
page: 5 rows, next cursor: c_10
page: 5 rows, next cursor: c_15
page: 3 rows, next cursor: None
Part 6: 18 rows
```
### Why
- **Stop when the header is missing**, not when a page is short: the docs define the end that way.
- **`.get("X-Next-Cursor")`** returns `None` on the last page instead of raising.
- **`io.StringIO`** makes the text look like a file, which is what `csv.DictReader` reads.
- **Check: 5 + 5 + 5 + 3 = 18**, the LIMIT. Say the check out loud.
- **Rows are dicts of strings:** `row["total_amount"]` is `'610'`, not `610`. That matters in Part 8.

**Say:** "Each page has its own header, so I parse each one separately and keep only rows. I follow the cursor until
the header disappears. 18 rows, matching LIMIT 18."

---

## Part 7: Classification data, cached by `merchant_id`

### Read
`GET /merchants/{merchant_id}/classification` → `{"merchant_id": "m_004", "region": "eu", "is_sensitive": true}`.

### Write
```python
classifications = {}
for row in rows:
    merchant_id = row["merchant_id"]
    if merchant_id not in classifications:
        response = requests.get(f"{BASE_URL}/merchants/{merchant_id}/classification", headers=HEADERS)
        classifications[merchant_id] = response.json()
print("Part 7:", len(classifications), "lookups for", len(rows), "rows")
```
### You see
```
Part 7: 6 lookups for 18 rows
  m_006 us False
  m_003 us True
  m_001 us False
  m_005 apac False
  m_002 eu False
  m_004 eu True
```
### Why
- **The dict is the cache:** check it before calling, so each merchant is fetched once. 6 calls instead of 18.
  (Our server logs `classification lookup: m_00X` once per call, which proves it.)
- Plain dict, no `functools.lru_cache`: easier to explain and to print.

**Say:** "18 rows but only 6 merchants, so I cache by merchant_id in a dict and make 6 calls instead of 18."

---

## Part 8: Aggregate by `(merchant_id, currency)`

### Ask first
- "Is `total_amount` in cents? Should I keep it as an integer?" (The data looks like cents: `1250`.)
- "Merchant name and email: take them from the rows, region from classification?" (The table says "display value".)

### Write
```python
groups = {}
for row in rows:
    key = (row["merchant_id"], row["currency"])
    if key not in groups:
        groups[key] = {
            "merchant_id": row["merchant_id"],
            "currency": row["currency"],
            "merchant_name": row["merchant_name"],
            "owner_email": row["owner_email"],
            "region": classifications[row["merchant_id"]]["region"],
            "payment_count": 0,
            "total_amount": 0,
        }
    groups[key]["payment_count"] += 1
    groups[key]["total_amount"] += int(row["total_amount"])   # CSV values are strings
```
### Why
- **A tuple key** groups by both fields at once. `m_002` and `m_004` have both `eur` and `usd` payments, so they get
  **two** groups each. Check that in the output.
- **`int(...)`:** without it, `+=` on strings would fail (`0 + '610'` is a `TypeError`).
- `region` comes from the Part 7 cache, so no extra calls.

**Say:** "I group by a (merchant, currency) tuple. Merchants with two currencies get two rows. Amounts are strings in
the CSV, so I convert them before summing."

---

## Part 9: Redaction rules

### Ask first
"What should a redacted value look like, `[REDACTED]`? And how should I join two reason codes?" Pick a default if
there's no answer: `[REDACTED]` and comma-joined.

### Write
```python
for g in groups.values():
    c = classifications[g["merchant_id"]]
    name_reasons = []
    email_reasons = []
    if c["is_sensitive"]:
        name_reasons.append("sensitive_merchant")
        email_reasons.append("sensitive_merchant")
    if c["region"] == "eu":
        email_reasons.append("eu_data_policy")
    if name_reasons:
        g["merchant_name"] = "[REDACTED]"
    if email_reasons:
        g["owner_email"] = "[REDACTED]"
    g["merchant_name_redaction_reason"] = ",".join(name_reasons)
    g["owner_email_redaction_reason"] = ",".join(email_reasons)
```
### Why
- **Collect reasons in a list, then redact if the list isn't empty.** That's how "if **both** rules apply, include
  **both** codes" falls out naturally, with no special case. An `if/elif` would drop the second reason.
- **The test case is `m_004`:** sensitive **and** EU, so `owner_email_redaction_reason` must be
  `sensitive_merchant,eu_data_policy`. `m_002` (EU, not sensitive) gets only `eu_data_policy` and keeps its name.

**Say:** "I collect reasons per field in a list, so a field hit by both rules gets both codes. Paris Pharmacie is
sensitive and in the EU, so its email shows both."

---

## Part 10: Print the final report

### Write
```python
COLUMNS = ["merchant_id", "merchant_name", "merchant_name_redaction_reason", "owner_email",
           "owner_email_redaction_reason", "region", "payment_count", "total_amount", "currency"]
widths = {col: max(len(col), *(len(str(g[col])) for g in groups.values())) for col in COLUMNS}
print(" | ".join(col.ljust(widths[col]) for col in COLUMNS))
print("-+-".join("-" * widths[col] for col in COLUMNS))
for g in groups.values():
    print(" | ".join(str(g[col]).ljust(widths[col]) for col in COLUMNS))
```
### You see
```
merchant_id | merchant_name   | merchant_name_redaction_reason | owner_email               | owner_email_redaction_reason      | region | payment_count | total_amount | currency
------------+-----------------+--------------------------------+---------------------------+-----------------------------------+--------+---------------+--------------+---------
m_006       | Maple Coffee    |                                | hello@maplecoffee.example |                                   | us     | 4             | 1960         | usd
m_003       | [REDACTED]      | sensitive_merchant             | [REDACTED]                | sensitive_merchant                | us     | 3             | 26700        | usd
m_001       | Acme Hardware   |                                | owner@acme.example        |                                   | us     | 3             | 4300         | usd
m_005       | Tokyo Tea House |                                | info@tokyotea.example     |                                   | apac   | 2             | 5900         | jpy
m_002       | Berlin Books    |                                | [REDACTED]                | eu_data_policy                    | eu     | 2             | 4599         | eur
m_004       | [REDACTED]      | sensitive_merchant             | [REDACTED]                | sensitive_merchant,eu_data_policy | eu     | 2             | 2700         | eur
m_002       | Berlin Books    |                                | [REDACTED]                | eu_data_policy                    | eu     | 1             | 3150         | usd
m_004       | [REDACTED]      | sensitive_merchant             | [REDACTED]                | sensitive_merchant,eu_data_policy | eu     | 1             | 3600         | usd
```
### Why
- **Column order comes from the prompt's list**, copied exactly.
- **Width = the longest value in the column (or the header)**, so the columns line up. A simpler version,
  `print(" | ".join(...))` without padding, is fine if time is short; say so.
- **Check the counts:** 4 + 3 + 3 + 2 + 2 + 2 + 1 + 1 = 18, all the rows from Part 6.

**Say:** "Every row from Part 6 is accounted for: the counts add up to 18. The two EU merchants show the EU reason, and
Paris Pharmacie shows both."

---

## Error query: prove `failed` is handled

### Write
```python
query_id = submit_query("SELECT * FROM nonexistent_table")
result = wait_for(query_id)
print("Error query:", result["status"], "-", result["error"])
```
### You see
```
submit: 202 {'query_id': 'q_65d990135eeb', 'status': 'queued'}
poll: 429, waiting 2 s
poll: queued
poll: running
poll: 429, waiting 2 s
poll: running
poll: failed
Error query: failed - no such table: nonexistent_table
```
### Why
- The submit **succeeds** (202). The failure only shows up while polling, which is what "eventually fail" means.
- This is why `wait_for` stops on `failed` and returns the body: the caller can print `error` and **not** try to
  fetch results (which would give 409).

**Say:** "The bad query is accepted and only fails while running. My poll loop stops on failed and I print the
server's error instead of fetching results."

---

## Summary
| Part | Key idea | Trap |
|---|---|---|
| 1 | GET health, print status | none, it proves the URL |
| 2 | POST credentials → bearer token → `HEADERS` dict | JSON vs form body: check `/docs` |
| 3 | `Idempotency-Key: uuid4()` per query | missing key → 400 |
| 4 | Poll until `completed` **or** `failed`; 429 → sleep `Retry-After`, retry | 429 body has no `status` |
| 5 | `response.text` is the CSV | `.json()` fails; 409 if not completed |
| 6 | Follow `X-Next-Cursor` until it's missing | every page repeats the header row |
| 7 | Dict cache by `merchant_id` | 6 calls, not 18 |
| 8 | Group by `(merchant_id, currency)` tuple | amounts are strings |
| 9 | Reasons as lists | both reasons on `owner_email` |
| 10 | Pad columns to the widest value | column order from the prompt |
