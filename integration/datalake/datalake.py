import csv
import io
import time
import uuid

import requests

BASE_URL = "http://localhost:9000"   # the prompt: "Mock server: http://localhost:9000"


# Part 1: Check connectivity
response = requests.get(f"{BASE_URL}/health")
print("Part 1:", response.status_code, response.json()["status"])


# Part 2: Authenticate
response = requests.post(
    f"{BASE_URL}/auth/token",
    json={"client_id": "hubble-cli", "client_secret": "super-secret-token-123"},   # from the prompt's table
)
token = response.json()["access_token"]
HEADERS = {"Authorization": f"Bearer {token}"}   # /docs: every other endpoint needs it
print("Part 2:", response.status_code, token)


# Part 3: Submit a query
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


# Part 4: Poll for completion (handle 429 with Retry-After)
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


# Part 5: Fetch one page of CSV results
response = requests.get(f"{BASE_URL}/queries/{query_id}/results", headers=HEADERS)
print("Part 5:", response.status_code, "X-Next-Cursor:", response.headers.get("X-Next-Cursor"))
print(response.text)


# Part 6: Fetch all result pages (follow X-Next-Cursor)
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


# Part 7: Fetch classification data, cached by merchant_id
classifications = {}
for row in rows:
    merchant_id = row["merchant_id"]
    if merchant_id not in classifications:
        response = requests.get(f"{BASE_URL}/merchants/{merchant_id}/classification", headers=HEADERS)
        classifications[merchant_id] = response.json()
print("Part 7:", len(classifications), "lookups for", len(rows), "rows")
for merchant_id, c in classifications.items():
    print(" ", merchant_id, c["region"], c["is_sensitive"])


# Part 8: Aggregate by (merchant_id, currency)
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


# Part 9: Apply redaction rules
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


# Part 10: Print the final report
COLUMNS = ["merchant_id", "merchant_name", "merchant_name_redaction_reason", "owner_email",
           "owner_email_redaction_reason", "region", "payment_count", "total_amount", "currency"]
widths = {col: max(len(col), *(len(str(g[col])) for g in groups.values())) for col in COLUMNS}
print(" | ".join(col.ljust(widths[col]) for col in COLUMNS))
print("-+-".join("-" * widths[col] for col in COLUMNS))
for g in groups.values():
    print(" | ".join(str(g[col]).ljust(widths[col]) for col in COLUMNS))


# Error query: should end in "failed"
query_id = submit_query("SELECT * FROM nonexistent_table")
result = wait_for(query_id)
print("Error query:", result["status"], "-", result["error"])
