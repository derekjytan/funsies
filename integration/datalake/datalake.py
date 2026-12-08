import csv                                     # parse the CSV result pages
import io                                      # csv needs a file-like object; StringIO wraps the text
import time                                    # sleep between polls / on 429
import uuid                                    # one new idempotency key per query

import requests                                # HTTP calls

BASE_URL = "http://localhost:9000"   # the prompt: "Mock server: http://localhost:9000"


# Part 1: Check connectivity
response = requests.get(f"{BASE_URL}/health")  # /docs: no auth needed
print("Part 1:", response.status_code, response.json()["status"])   # 200 + "ok" = URL and server are right


# Part 2: Authenticate
response = requests.post(                      # /docs: POST /auth/token
    f"{BASE_URL}/auth/token",
    json={"client_id": "hubble-cli", "client_secret": "super-secret-token-123"},   # from the prompt's table; /docs says JSON body
)
token = response.json()["access_token"]        # field name from /docs (print the body first to see it)
HEADERS = {"Authorization": f"Bearer {token}"}   # /docs: every other endpoint needs it
print("Part 2:", response.status_code, token)  # 200 + a token = auth works


# Part 3: Submit a query
def submit_query(sql):                         # a function: Parts 6 and the error query submit again
    headers = {**HEADERS, "Idempotency-Key": str(uuid.uuid4())}   # auth + one new key per query (the prompt asks for it)
    response = requests.post(f"{BASE_URL}/queries", json={"sql": sql}, headers=headers)   # /docs: JSON body {"sql": ...}
    print("submit:", response.status_code, response.json())       # see the status and the query id
    return response.json()["query_id"]         # needed to poll and fetch results


SQL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
WHERE currency = 'usd'
LIMIT 5"""                                     # exactly the prompt's query
query_id = submit_query(SQL)                   # remember it for Parts 4-5


# Part 4: Poll for completion (handle 429 with Retry-After)
def wait_for(query_id):                        # a function: Part 6 and the error query wait too
    while True:                                # until completed or failed
        response = requests.get(f"{BASE_URL}/queries/{query_id}", headers=HEADERS)   # /docs: status endpoint
        if response.status_code == 429:        # the prompt: handle rate limiting
            wait = int(response.headers["Retry-After"])   # seconds to wait, as a string -> int
            print("poll: 429, waiting", wait, "s")         # show it happened
            time.sleep(wait)                   # wait exactly as long as the server says
            continue                           # then ask again (don't read a 429 body as a status)
        body = response.json()                 # {"status": ..., maybe "error": ...}
        print("poll:", body["status"])         # watch it move: queued -> running -> completed
        if body["status"] in ("completed", "failed"):   # the prompt: stop on either
            return body                        # the caller checks which one
        time.sleep(1)                          # don't hammer the server between polls


result = wait_for(query_id)                    # blocks until the query is done


# Part 5: Fetch one page of CSV results
response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS)   # /docs: results endpoint
print("Part 5:", response.status_code, "X-Next-Cursor:", response.headers.get("X-Next-Cursor"))   # .get: header may be missing
print(response.text)                           # the body is CSV text, not JSON


# Part 6: Fetch all result pages (follow X-Next-Cursor)
def fetch_all(query_id):                       # every page of results, as dicts
    rows = []                                  # all rows from all pages
    cursor = None                              # no cursor for the first page
    while True:                                # until there's no next cursor
        params = {"cursor": cursor} if cursor else {}   # /docs: ?cursor=... for later pages
        response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS, params=params)
        page = list(csv.DictReader(io.StringIO(response.text)))   # each page has its own header row
        print("page:", len(page), "rows, next cursor:", response.headers.get("X-Next-Cursor"))   # see the paging
        rows.extend(page)                      # add this page's rows
        cursor = response.headers.get("X-Next-Cursor")   # the prompt: follow this header
        if not cursor:                         # no header = last page
            return rows


SQL_ALL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
ORDER BY created_at DESC
LIMIT 18"""                                    # exactly the prompt's larger query
query_id = submit_query(SQL_ALL)               # reuse Part 3
wait_for(query_id)                             # reuse Part 4
rows = fetch_all(query_id)                     # all pages
print("Part 6:", len(rows), "rows")            # should be 18


# Part 7: Fetch classification data, cached by merchant_id
classifications = {}                           # the cache: merchant_id -> classification
for row in rows:                               # every payment row
    merchant_id = row["merchant_id"]
    if merchant_id not in classifications:     # only fetch each merchant once (the prompt: cache it)
        response = requests.get(f"{BASE_URL}/merchants/{merchant_id}/classification", headers=HEADERS)
        classifications[merchant_id] = response.json()   # {"region": ..., "is_sensitive": ...}
print("Part 7:", len(classifications), "lookups for", len(rows), "rows")   # proves the cache works
for merchant_id, c in classifications.items():
    print(" ", merchant_id, c["region"], c["is_sensitive"])   # see the values Part 9 depends on


# Part 8: Aggregate by (merchant_id, currency)
groups = {}                                    # (merchant_id, currency) -> one summary dict
for row in rows:
    key = (row["merchant_id"], row["currency"])   # the prompt: group by both
    if key not in groups:                      # first payment in this group: create it
        groups[key] = {
            "merchant_id": row["merchant_id"],
            "currency": row["currency"],
            "merchant_name": row["merchant_name"],   # display value (same for the whole group)
            "owner_email": row["owner_email"],       # display value
            "region": classifications[row["merchant_id"]]["region"],   # from the Part 7 cache
            "payment_count": 0,
            "total_amount": 0,
        }
    groups[key]["payment_count"] += 1          # one more payment
    groups[key]["total_amount"] += int(row["total_amount"])   # CSV values are strings


# Part 9: Apply redaction rules
for g in groups.values():
    c = classifications[g["merchant_id"]]      # this merchant's flags
    name_reasons = []                          # a list: a field can have more than one reason
    email_reasons = []
    if c["is_sensitive"]:                      # rule 1 and 2: sensitive merchant
        name_reasons.append("sensitive_merchant")
        email_reasons.append("sensitive_merchant")
    if c["region"] == "eu":                    # rule 3: EU data policy
        email_reasons.append("eu_data_policy") # both rules -> both codes (the prompt asks for that)
    if name_reasons:
        g["merchant_name"] = "[REDACTED]"      # redact only if a rule applied
    if email_reasons:
        g["owner_email"] = "[REDACTED]"
    g["merchant_name_redaction_reason"] = ",".join(name_reasons)   # "" when not redacted
    g["owner_email_redaction_reason"] = ",".join(email_reasons)


# Part 10: Print the final report
COLUMNS = ["merchant_id", "merchant_name", "merchant_name_redaction_reason", "owner_email",
           "owner_email_redaction_reason", "region", "payment_count", "total_amount", "currency"]   # the prompt's columns, in order
widths = {col: max(len(col), *(len(str(g[col])) for g in groups.values())) for col in COLUMNS}   # widest value per column
print(" | ".join(col.ljust(widths[col]) for col in COLUMNS))      # header row, padded
print("-+-".join("-" * widths[col] for col in COLUMNS))            # separator line
for g in groups.values():
    print(" | ".join(str(g[col]).ljust(widths[col]) for col in COLUMNS))   # one padded row per group


# Error query: should end in "failed"
query_id = submit_query("SELECT * FROM nonexistent_table")   # the prompt's bad query
result = wait_for(query_id)                    # Part 4's loop must stop on "failed" too
print("Error query:", result["status"], "-", result["error"])   # show the server's reason
