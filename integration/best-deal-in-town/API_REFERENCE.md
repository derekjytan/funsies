# API Reference

Use `https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/` as `BEST_DEAL_BASE_URL`. The endpoint paths below are suffixes of this exercise URL. Send `Authorization: Bearer <token from your interviewer>` on every request.

Keep the trailing `/` when resolving relative URLs. For example, in JavaScript:

```js
const url = new URL("vendor-a/buylist", BASE_URL);
url.searchParams.set("name", "Hamlet Prince of Denmark");
url.searchParams.set("finish", "NF");
url.searchParams.set("set_code", "TRG1");
```

Use a relative path without a leading `/`. `new URL("/vendor-a/buylist", BASE_URL)` starts at the host root and drops the exercise path. When concatenating strings, append `vendor-a/buylist` directly to the base URL without adding another `/`.

Prices and quantities in response examples are illustrative. Use the values returned for your exercise token; they stay stable for that token and may differ between tokens.

All eight endpoints require the exercise bearer token and return JSON. Card IDs use two-digit collector numbers, such as `TRG1_01_NF`; `TRG1_1_NF` returns 404.

### Vendor A

**Base URL:** `${BEST_DEAL_BASE_URL}vendor-a/`

Vendors A and B require name and finish. Pass the optional `set_code` from your card ID to select a specific printing. Without it, a name and finish shared by multiple printings returns the first printing in the database for compatibility; check the returned `set_code` before using a quote.

#### `GET /vendor-a/buylist` — prices Vendor A will pay you

**Query parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| `name`    | yes      | Card name (exact, case-insensitive) |
| `finish`  | yes      | Finish code — `F` or `NF` |
| `set_code` | no     | Set code from the card ID; selects that exact printing (case-insensitive) |

**Response — buying card:**

```json
{
  "name": "Hamlet Prince of Denmark",
  "set_name": "Tragedies Vol 1",
  "set_code": "TRG1",
  "finish": "NF",
  "listings": [
    { "condition": "NM", "offer": 2.00, "want": 3 },
    { "condition": "LP", "offer": 1.76, "want": 2 },
    { "condition": "MP", "offer": 1.50, "want": 1 },
    { "condition": "HP", "offer": 1.10, "want": 4 }
  ]
}
```

Each listing contains:

| Field       | Description |
|-------------|-------------|
| `condition` | Card condition — `NM`, `LP`, `MP`, or `HP` |
| `offer`     | Price per card the vendor will pay you |
| `want`      | How many copies the vendor wants to buy |

**Response — not buying this card:**

```json
{ "name": "...", "finish": "NF", "listings": null }
```

**Example:**

```http
GET /vendor-a/buylist?name=Hamlet Prince of Denmark&finish=NF&set_code=TRG1
```

#### `GET /vendor-a/search` — selling prices

**Query parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| `name`    | yes      | Card name (exact, case-insensitive) |
| `finish`  | yes      | Finish code — `F` or `NF` |
| `set_code` | no     | Set code from the card ID; selects that exact printing (case-insensitive) |

**Response — card carried:**

```json
{
  "name": "Hamlet Prince of Denmark",
  "set_name": "Tragedies Vol 1",
  "set_code": "TRG1",
  "finish": "NF",
  "listings": [
    { "condition": "NM", "price": 5.50, "stock": 3 },
    { "condition": "LP", "price": 4.84, "stock": 2 },
    { "condition": "MP", "price": 4.12, "stock": 1 },
    { "condition": "HP", "price": 3.03, "stock": 4 }
  ]
}
```

Condition pricing is applied server-side — each vendor applies its own discounts for LP, MP, and HP.

**Response — not carried:** HTTP 404

**Example:**

```http
GET /vendor-a/search?name=Hamlet Prince of Denmark&finish=NF&set_code=TRG1
```

---

### Vendor B

**Base URL:** `${BEST_DEAL_BASE_URL}vendor-b/`

Same endpoints as Vendor A:

```http
GET /vendor-b/search?name=<name>&finish=<finish_code>&set_code=<set_code>
GET /vendor-b/buylist?name=<name>&finish=<finish_code>&set_code=<set_code>
```

---

### Vendor C

**Base URL:** `${BEST_DEAL_BASE_URL}vendor-c/`

Vendor C uses a **free-text search interface**. Queries return its entire priced catalog ranked from most to least relevant, including zero-score results. Identify the right card by name, set code, and finish. If none matches, that card is unavailable.

#### `GET /vendor-c/search` — selling prices

**Query parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| `q`       | yes      | Free-text search string |

**Response:**

```json
{
  "results": [
    {
      "name": "Hamlet Prince of Denmark",
      "set_name": "Tragedies Vol 1",
      "set_code": "TRG1",
      "finish": "NF",
      "listings": [
        { "condition": "NM", "price": 5.00, "stock": 2 },
        { "condition": "LP", "price": 4.60, "stock": 1 },
        { "condition": "MP", "price": 4.00, "stock": 3 },
        { "condition": "HP", "price": 3.00, "stock": 1 }
      ],
      "relevance_score": 0.85
    }
  ]
}
```

Results are ordered by relevance descending; the displayed `relevance_score` is rounded to three decimal places. A nonempty result list does not guarantee that Vendor C carries the requested card.

**Example:**

```http
GET /vendor-c/search?q=Hamlet Prince of Denmark TRG1 NF
```

#### `GET /vendor-c/buylist` — prices Vendor C will pay you

Same `q` parameter. Response has the same structure with `offer` instead of `price` and `want` instead of `stock` in each listing.

Each listing contains:

| Field       | Description |
|-------------|-------------|
| `condition` | Card condition — `NM`, `LP`, `MP`, or `HP` |
| `offer`     | Price per card the vendor will pay you |
| `want`      | How many copies the vendor wants to buy |

---

### Card Database

**Base URL:** `${BEST_DEAL_BASE_URL}`

The Card Database allows approximately five attempts per second across both card endpoints for your token. Further attempts return `429 Too Many Requests` with `Retry-After: 1`; rejected attempts also count toward the window. Pace requests and honor `Retry-After`. A temporary service failure can return `502` or `503`. Retry either status; only a `404` means a card is missing.

#### `GET /cards` — search cards by name

**Query parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| `name`    | yes      | Card name (exact, case-insensitive) |
| `set`     | no       | Set name to filter results |

**Response:**

```json
{
  "results": [
    {
      "id": "TRG1_01_NF",
      "name": "Hamlet Prince of Denmark",
      "collector_number": "01",
      "finish": "NF",
      "set_name": "Tragedies Vol 1",
      "set_code": "TRG1"
    }
  ]
}
```

**Example:**

```http
GET /cards?name=Hamlet Prince of Denmark
```

#### `GET /cards/<card_id>` — look up a card by ID

**Response — found:**

```json
{
  "id": "TRG1_01_NF",
  "name": "Hamlet Prince of Denmark",
  "collector_number": "01",
  "finish": "NF",
  "set_name": "Tragedies Vol 1",
  "set_code": "TRG1"
}
```

**Response — not found:** HTTP 404

**Example:**

```http
GET /cards/TRG1_01_NF
```
