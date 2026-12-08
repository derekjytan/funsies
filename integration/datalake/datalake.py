# Parse the CSV result pages (Part 6). csv needs a file-like object, and io.StringIO wraps text as one.
import csv
import io
# Sleep between status polls, and for Retry-After on a 429 (Part 4).
import time
# A new random idempotency key for each query (Part 3).
import uuid

import requests

# The prompt: "Mock server: http://localhost:9000".
BASE_URL = "http://localhost:9000"


# Part 1: check connectivity.
# /docs says /health needs no auth. A 200 with "ok" proves the URL and the server are right,
# so any later failure is in our code, not the setup.
response = requests.get(f"{BASE_URL}/health")
print("Part 1:", response.status_code, response.json()["status"])


# Part 2: authenticate.
# /docs: POST /auth/token with a JSON body. The client_id and client_secret are from the
# prompt's table.
response = requests.post(
    f"{BASE_URL}/auth/token",
    json={"client_id": "hubble-cli", "client_secret": "super-secret-token-123"},
)
# The field name access_token comes from printing the body once. /docs says every other
# endpoint needs it as a bearer token, so build the header once and reuse it.
token = response.json()["access_token"]
HEADERS = {"Authorization": f"Bearer {token}"}
print("Part 2:", response.status_code, token)


# Part 3: submit a query.
# A function, because Part 6 and the error query submit again. The prompt asks for an
# idempotency key: a unique ID per logical request, so a retried submit isn't run twice.
# One new uuid4 per query. **HEADERS copies the auth header and adds the key.
def submit_query(sql):
    headers = {**HEADERS, "Idempotency-Key": str(uuid.uuid4())}
    # /docs: JSON body {"sql": ...}. Print the reply to see the status and the query_id.
    response = requests.post(f"{BASE_URL}/queries", json={"sql": sql}, headers=headers)
    print("submit:", response.status_code, response.json())
    # Parts 4 and 5 need the query_id to poll and fetch results.
    return response.json()["query_id"]


# Exactly the prompt's query.
SQL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
WHERE currency = 'usd'
LIMIT 5"""
query_id = submit_query(SQL)


# Part 4: poll for completion (handle 429 with Retry-After).
# A function, because Part 6 and the error query wait too. Loop until the query is done.
def wait_for(query_id):
    while True:
        response = requests.get(f"{BASE_URL}/queries/{query_id}", headers=HEADERS)
        # The prompt: on a 429, wait the number of seconds in Retry-After, then ask again.
        # Check this FIRST: a 429 body has no "status" field, so reading it would crash.
        # Header values are strings, so int().
        if response.status_code == 429:
            wait = int(response.headers["Retry-After"])
            print("poll: 429, waiting", wait, "s")
            time.sleep(wait)
            continue
        # Print the status to watch it move: queued -> running -> completed.
        body = response.json()
        print("poll:", body["status"])
        # Stop on BOTH completed and failed. Checking only "completed" loops forever on the
        # error query. Return the body so the caller can see which one it was.
        if body["status"] in ("completed", "failed"):
            return body
        # Not done yet: wait a second so we don't hammer the server.
        time.sleep(1)


# Wait for the Part 3 query to finish.
result = wait_for(query_id)


# Part 5: fetch one page of CSV results.
# The body is CSV text, not JSON, so print response.text (.json() would raise). Also print
# X-Next-Cursor: Part 6 will follow it. .get because the last page doesn't have it.
response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS)
print("Part 5:", response.status_code, "X-Next-Cursor:", response.headers.get("X-Next-Cursor"))
print(response.text)


# Part 6: fetch all result pages (follow X-Next-Cursor).
# Keep requesting pages until there's no next cursor, collecting every row as a dict.
def fetch_all(query_id):
    rows = []
    # No cursor for the first page.
    cursor = None
    while True:
        # /docs: later pages are ?cursor=...
        params = {"cursor": cursor} if cursor else {}
        response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS, params=params)
        # Each page has its own header row, so parse each page separately with DictReader.
        page = list(csv.DictReader(io.StringIO(response.text)))
        print("page:", len(page), "rows, next cursor:", response.headers.get("X-Next-Cursor"))
        rows.extend(page)
        # The prompt: follow X-Next-Cursor. No header = this was the last page.
        cursor = response.headers.get("X-Next-Cursor")
        if not cursor:
            return rows


# Exactly the prompt's larger query. Reuse Parts 3 and 4, then fetch every page.
SQL_ALL = """SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
ORDER BY created_at DESC
LIMIT 18"""
query_id = submit_query(SQL_ALL)
wait_for(query_id)
rows = fetch_all(query_id)
# Should be 18: proves no page was missed or repeated.
print("Part 6:", len(rows), "rows")


# Part 7: fetch classification data, cached by merchant_id.
# The prompt: fetch once per unique merchant and cache by merchant_id. A dict is the cache:
# only call the API for merchants we haven't seen yet.
classifications = {}
for row in rows:
    merchant_id = row["merchant_id"]
    if merchant_id not in classifications:
        response = requests.get(f"{BASE_URL}/merchants/{merchant_id}/classification", headers=HEADERS)
        classifications[merchant_id] = response.json()
# Fewer lookups than rows proves the cache works. Print region and is_sensitive: Part 9 depends on them.
print("Part 7:", len(classifications), "lookups for", len(rows), "rows")
for merchant_id, c in classifications.items():
    print(" ", merchant_id, c["region"], c["is_sensitive"])


# Part 8: aggregate by (merchant_id, currency).
# The prompt groups by BOTH fields, so the dict key is the tuple of the two.
groups = {}
for row in rows:
    key = (row["merchant_id"], row["currency"])
    # First payment in this group: create its summary. Name and email are display values,
    # the same for the whole group. region comes from the Part 7 cache.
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
    # Count the payment and add its amount. CSV values are strings, so int().
    groups[key]["payment_count"] += 1
    groups[key]["total_amount"] += int(row["total_amount"])


# Part 9: apply redaction rules.
for g in groups.values():
    c = classifications[g["merchant_id"]]
    # Lists, because a field can have more than one reason: the prompt says that if both
    # rules apply to owner_email, include both codes.
    name_reasons = []
    email_reasons = []
    # Rules 1 and 2: a sensitive merchant hides both the name and the email.
    if c["is_sensitive"]:
        name_reasons.append("sensitive_merchant")
        email_reasons.append("sensitive_merchant")
    # Rule 3: an EU merchant hides the email.
    if c["region"] == "eu":
        email_reasons.append("eu_data_policy")
    # Redact a field only if at least one rule applied to it.
    if name_reasons:
        g["merchant_name"] = "[REDACTED]"
    if email_reasons:
        g["owner_email"] = "[REDACTED]"
    # Join the reasons into one column value ("" when not redacted).
    g["merchant_name_redaction_reason"] = ",".join(name_reasons)
    g["owner_email_redaction_reason"] = ",".join(email_reasons)


# Part 10: print the final report.
# The prompt's columns, in its order.
COLUMNS = ["merchant_id", "merchant_name", "merchant_name_redaction_reason", "owner_email",
           "owner_email_redaction_reason", "region", "payment_count", "total_amount", "currency"]
# "Readable" = lined up: each column is as wide as its longest value (or its header).
widths = {col: max(len(col), *(len(str(g[col])) for g in groups.values())) for col in COLUMNS}
# Header row, a separator line, then one padded row per group.
print(" | ".join(col.ljust(widths[col]) for col in COLUMNS))
print("-+-".join("-" * widths[col] for col in COLUMNS))
for g in groups.values():
    print(" | ".join(str(g[col]).ljust(widths[col]) for col in COLUMNS))


# Error query: should end in "failed".
# The prompt's bad query. It proves Part 4's loop stops on "failed" and doesn't loop forever,
# and we print the server's reason instead of crashing.
query_id = submit_query("SELECT * FROM nonexistent_table")
result = wait_for(query_id)
print("Error query:", result["status"], "-", result["error"])
