# Datalake Client Tasks (practice copy)

Rebuilt from screenshots of the real interview prompt ("[DRAFT] Data Lake Query Library"). The repo wasn't
available, so the **mock server here is ours**. Its paths and field names are guesses. The real server
(`mock-hubble-server`) will name things differently, and that's fine: reading `/docs` is part of the task.

## Run the mock server (practice only)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python server/server.py          # leave it running in its own terminal
```
Then open **http://localhost:9000/docs** in a browser. Don't read `server/server.py`, read `/docs`, like in the interview.
Write your code in a new file (e.g. `client.py`). The reference solution is [datalake.py](datalake.py), and the
walkthrough is [SOLUTION.md](SOLUTION.md).

---

## The prompt (as given)

> Your task is to implement the following functionality to query a data lake. You don't need to build a full
> application, just demonstrate that each feature works. This can be done via a script in your chosen language
> invoked via the command line, by writing tests, or a combination of both.
>
> **Mock server:** `http://localhost:9000` (real endpoint to come)
> **Server docs:** `/docs`
>
> Work through these **in order**. It is okay if you do not finish everything.

The candidate is expected to complete **at least Part 5** to be considered passing. They are expected to figure
out how the endpoints work by reading through the docs at `/docs`.

### Part 1: Check Connectivity (~5 min)
Write code to call the health endpoint and print the returned status.

### Part 2: Authenticate (~5–10 min)
Request a bearer token using the following credentials:

| Key | Value |
|---|---|
| `client_id` | `hubble-cli` |
| `client_secret` | `super-secret-token-123` |

### Part 3: Submit a Query (~5–10 min)
Submit a SQL query with an idempotency key. Use **exactly** this query:
```sql
SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
WHERE currency = 'usd'
LIMIT 5
```

### Part 4: Poll for Completion (~10–15 min)
Poll the status endpoint until the query is **completed** or **failed**.

> ⚠️ Handle `429` responses by waiting for the duration specified in the `Retry-After` header before retrying.

### Part 5: Fetch One Page of CSV Results (~5–10 min)
Fetch the results and print the CSV body.

### Part 6: Fetch All Result Pages
Run the larger query below and follow the `X-Next-Cursor` header until there are no more pages.
```sql
SELECT merchant_id, merchant_name, owner_email, total_amount, currency, created_at
FROM payments
ORDER BY created_at DESC
LIMIT 18
```

### Part 7: Fetch Classification Data
Fetch classification data for each unique merchant and **cache it by `merchant_id`**.

### Part 8: Aggregate Results
Group transactions by `merchant_id` and `currency`. For each group, compute:

| Field | Description |
|---|---|
| `payment_count` | Number of payments in the group |
| `total_amount` | Sum of all payment amounts |
| `merchant_name` | Display value for the merchant |
| `owner_email` | Display value for the owner |
| `region` | Merchant's region |

### Part 9: Apply Redaction Rules

| Condition | Action | Reason Code |
|---|---|---|
| `is_sensitive = true` | Redact `merchant_name` | `sensitive_merchant` |
| `is_sensitive = true` | Redact `owner_email` | `sensitive_merchant` |
| `region = eu` | Redact `owner_email` | `eu_data_policy` |

> ⚠️ If a field is redacted, include the matching reason code in the output. If **both** rules apply to
> `owner_email`, include **both** reason codes.

### Part 10: Print the Final Report
Print a readable table with the columns: `merchant_id`, `merchant_name`, `merchant_name_redaction_reason`,
`owner_email`, `owner_email_redaction_reason`, `region`, `payment_count`, `total_amount`, `currency`.

### Error Query
> The query below should **eventually fail** during polling. Use it to validate your error-handling logic.
```sql
SELECT * FROM nonexistent_table
```
