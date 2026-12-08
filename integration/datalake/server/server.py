"""
Mock data lake server (practice copy of the Stripe "Datalake Client Tasks" integration round).

Run it in its own terminal, from the datalake folder:
    python server/server.py

Then open http://localhost:9000/docs to read the API, the same way the interview expects.

The real interview server's paths and field names may differ. Reading /docs is the skill being practised.
Do not read this file during practice; read /docs instead.
"""

import secrets
import sqlite3

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

CLIENT_ID = "hubble-cli"
CLIENT_SECRET = "super-secret-token-123"
PAGE_SIZE = 5
RETRY_AFTER_SECONDS = 2
RATE_LIMIT_EVERY = 3  # every 3rd status poll gets a 429

app = FastAPI(
    title="Mock Hubble Data Lake",
    description=(
        "Submit SQL queries against the data lake, poll until they finish, and download the results as CSV.\n\n"
        "**Auth:** get a bearer token from `POST /auth/token`, then send `Authorization: Bearer <token>` "
        "on every endpoint except `/health` and `/auth/token`."
    ),
    version="1.0",
)

# ---------------------------------------------------------------- data

MERCHANTS = {
    "m_001": {"name": "Acme Hardware", "email": "owner@acme.example", "region": "us", "is_sensitive": False},
    "m_002": {"name": "Berlin Books", "email": "kontakt@berlinbooks.example", "region": "eu", "is_sensitive": False},
    "m_003": {"name": "Harbor Health Clinic", "email": "admin@harborhealth.example", "region": "us", "is_sensitive": True},
    "m_004": {"name": "Paris Pharmacie", "email": "gerant@parispharma.example", "region": "eu", "is_sensitive": True},
    "m_005": {"name": "Tokyo Tea House", "email": "info@tokyotea.example", "region": "apac", "is_sensitive": False},
    "m_006": {"name": "Maple Coffee", "email": "hello@maplecoffee.example", "region": "us", "is_sensitive": False},
}

# (merchant_id, total_amount in cents, currency, created_at)
PAYMENTS = [
    ("m_001", 1250, "usd", "2025-09-01T09:15:00Z"),
    ("m_002", 4300, "eur", "2025-09-01T11:40:00Z"),
    ("m_003", 9900, "usd", "2025-09-02T08:05:00Z"),
    ("m_001", 780, "usd", "2025-09-02T14:22:00Z"),
    ("m_004", 2150, "eur", "2025-09-03T10:10:00Z"),
    ("m_005", 3200, "jpy", "2025-09-03T23:30:00Z"),
    ("m_006", 450, "usd", "2025-09-04T07:45:00Z"),
    ("m_002", 1999, "eur", "2025-09-04T16:00:00Z"),
    ("m_003", 15000, "usd", "2025-09-05T12:00:00Z"),
    ("m_004", 3600, "usd", "2025-09-05T15:35:00Z"),
    ("m_001", 2200, "usd", "2025-09-06T09:00:00Z"),
    ("m_006", 525, "usd", "2025-09-06T10:30:00Z"),
    ("m_005", 1800, "jpy", "2025-09-07T01:15:00Z"),
    ("m_002", 3150, "usd", "2025-09-07T13:20:00Z"),
    ("m_004", 980, "eur", "2025-09-08T09:50:00Z"),
    ("m_003", 4400, "usd", "2025-09-08T17:05:00Z"),
    ("m_001", 600, "usd", "2025-09-09T08:30:00Z"),
    ("m_006", 375, "usd", "2025-09-09T11:10:00Z"),
    ("m_004", 1720, "eur", "2025-09-10T14:45:00Z"),
    ("m_002", 2600, "eur", "2025-09-10T18:25:00Z"),
    ("m_005", 4100, "jpy", "2025-09-11T02:40:00Z"),
    ("m_001", 1500, "usd", "2025-09-11T15:15:00Z"),
    ("m_003", 7300, "usd", "2025-09-12T09:35:00Z"),
    ("m_006", 610, "usd", "2025-09-12T12:50:00Z"),
]

DB = sqlite3.connect(":memory:", check_same_thread=False)
DB.execute(
    "CREATE TABLE payments (merchant_id TEXT, merchant_name TEXT, owner_email TEXT, "
    "total_amount INTEGER, currency TEXT, created_at TEXT)"
)
for mid, amount, currency, created in PAYMENTS:
    m = MERCHANTS[mid]
    DB.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)", (mid, m["name"], m["email"], amount, currency, created))

# ---------------------------------------------------------------- state

TOKENS = set()
QUERIES = {}          # query_id -> {"sql", "polls", "columns", "rows", "error"}
IDEMPOTENCY = {}      # idempotency key -> query_id
STATUS_CALLS = {"n": 0}


def require_token(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing bearer token. Send 'Authorization: Bearer <token>'.")
    if authorization[len("Bearer "):] not in TOKENS:
        raise HTTPException(401, "Invalid or expired token.")


def status_of(q):
    # queued on the 1st poll, running on the 2nd and 3rd, then finished
    if q["polls"] <= 1:
        return "queued"
    if q["polls"] <= 3:
        return "running"
    return "failed" if q["error"] else "completed"


# ---------------------------------------------------------------- models

class TokenRequest(BaseModel):
    client_id: str
    client_secret: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class QueryRequest(BaseModel):
    sql: str


class QuerySubmitted(BaseModel):
    query_id: str
    status: str


class QueryStatus(BaseModel):
    query_id: str
    status: str
    error: str | None = None


class Classification(BaseModel):
    merchant_id: str
    region: str
    is_sensitive: bool


# ---------------------------------------------------------------- endpoints

@app.get("/health", tags=["health"])
def health():
    """Check that the service is up. No auth needed. Returns `{"status": "ok"}`."""
    return {"status": "ok"}


@app.post("/auth/token", response_model=TokenResponse, tags=["auth"])
def get_token(body: TokenRequest):
    """
    Exchange client credentials for a bearer token.

    Send JSON: `{"client_id": "...", "client_secret": "..."}`.
    Use the returned `access_token` as `Authorization: Bearer <access_token>` on every other endpoint.

    Errors: **401** if the credentials are wrong.
    """
    if body.client_id != CLIENT_ID or body.client_secret != CLIENT_SECRET:
        raise HTTPException(401, "Invalid client credentials.")
    token = "tok_" + secrets.token_hex(12)
    TOKENS.add(token)
    return {"access_token": token, "token_type": "bearer", "expires_in": 3600}


@app.post("/queries", response_model=QuerySubmitted, status_code=202, tags=["queries"])
def submit_query(
    body: QueryRequest,
    authorization: str | None = Header(None),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
):
    """
    Submit a SQL query. It runs asynchronously: poll `GET /queries/{query_id}` for its status.

    **Headers:** `Authorization: Bearer <token>` and `Idempotency-Key: <unique string>` (required).
    Resubmitting with the same `Idempotency-Key` returns the **same** `query_id` instead of starting a new query.

    Send JSON: `{"sql": "SELECT ..."}`. Returns **202** with `{"query_id": "...", "status": "queued"}`.

    Errors: **400** if `Idempotency-Key` is missing, **401** if the token is missing or invalid.
    """
    require_token(authorization)
    if not idempotency_key:
        raise HTTPException(400, "Missing Idempotency-Key header.")
    if idempotency_key in IDEMPOTENCY:
        qid = IDEMPOTENCY[idempotency_key]
        return JSONResponse({"query_id": qid, "status": status_of(QUERIES[qid])}, status_code=200)

    qid = "q_" + secrets.token_hex(6)
    q = {"sql": body.sql, "polls": 0, "columns": [], "rows": [], "error": None}
    try:
        cur = DB.execute(body.sql)
        q["columns"] = [d[0] for d in cur.description]
        q["rows"] = cur.fetchall()
    except sqlite3.Error as e:
        q["error"] = str(e)
    QUERIES[qid] = q
    IDEMPOTENCY[idempotency_key] = qid
    return {"query_id": qid, "status": "queued"}


@app.get("/queries/{query_id}", response_model=QueryStatus, tags=["queries"])
def query_status(query_id: str, authorization: str | None = Header(None)):
    """
    Get the status of a submitted query.

    `status` is one of `queued`, `running`, `completed`, `failed`. When `failed`, `error` explains why.
    Keep polling until the status is `completed` or `failed`.

    **Rate limited:** this endpoint can return **429 Too Many Requests**. The `Retry-After` response header
    says how many seconds to wait before trying again.

    Errors: **401** bad token, **404** unknown `query_id`, **429** rate limited.
    """
    require_token(authorization)
    if query_id not in QUERIES:
        raise HTTPException(404, "Unknown query_id.")
    STATUS_CALLS["n"] += 1
    if STATUS_CALLS["n"] % RATE_LIMIT_EVERY == 0:
        return JSONResponse(
            {"detail": "Too many requests. Retry after the number of seconds in the Retry-After header."},
            status_code=429,
            headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
        )
    q = QUERIES[query_id]
    q["polls"] += 1
    status = status_of(q)
    return {"query_id": query_id, "status": status, "error": q["error"] if status == "failed" else None}


@app.get("/queries/{query_id}/results", response_class=PlainTextResponse, tags=["queries"])
def query_results(
    query_id: str,
    cursor: str | None = Query(None, description="Value of the previous page's X-Next-Cursor header."),
    authorization: str | None = Header(None),
):
    """
    Download one page of a **completed** query's results as CSV (`text/csv`).

    Every page starts with the CSV header row. Results are paginated, at most 5 rows per page.
    If there are more rows, the response has an **`X-Next-Cursor`** header: pass its value as `?cursor=` to get
    the next page. When there is no `X-Next-Cursor` header, that was the last page.

    Errors: **401** bad token, **404** unknown `query_id`, **409** query not completed yet, **400** bad cursor.
    """
    require_token(authorization)
    if query_id not in QUERIES:
        raise HTTPException(404, "Unknown query_id.")
    q = QUERIES[query_id]
    if status_of(q) != "completed":
        raise HTTPException(409, f"Query is {status_of(q)}, not completed.")
    start = 0
    if cursor:
        try:
            start = int(cursor.removeprefix("c_"))
        except ValueError:
            raise HTTPException(400, "Bad cursor.")
    page = q["rows"][start:start + PAGE_SIZE]
    lines = [",".join(q["columns"])] + [",".join(str(v) for v in row) for row in page]
    headers = {}
    if start + PAGE_SIZE < len(q["rows"]):
        headers["X-Next-Cursor"] = f"c_{start + PAGE_SIZE}"
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/csv", headers=headers)


@app.get("/merchants/{merchant_id}/classification", response_model=Classification, tags=["merchants"])
def classification(merchant_id: str, authorization: str | None = Header(None)):
    """
    Get classification data for one merchant: its `region` (`us`, `eu`, `apac`) and whether it `is_sensitive`.

    Errors: **401** bad token, **404** unknown merchant.
    """
    require_token(authorization)
    if merchant_id not in MERCHANTS:
        raise HTTPException(404, "Unknown merchant.")
    m = MERCHANTS[merchant_id]
    print(f"classification lookup: {merchant_id}")
    return {"merchant_id": merchant_id, "region": m["region"], "is_sensitive": m["is_sensitive"]}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9000)
