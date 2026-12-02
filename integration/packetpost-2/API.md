# PacketPost API

Base URL: `http://localhost:8000/api/v1/exercises/packetpost`

All endpoints under the base URL need this header:

```
Authorization: Bearer <your API token>
```

Request and response bodies are JSON. Amounts are integers in cents.

## Errors

Every error response has this shape:

```json
{
  "error": {
    "type": "invalid_request_error",
    "message": "A human readable explanation of what went wrong."
  }
}
```

Read the `message`. It often tells you what to do next.

| Status | Meaning |
|---|---|
| 400 | The request was malformed or referenced something invalid |
| 401 | Missing or invalid API token |
| 404 | The resource or URL does not exist |
| 409 | The request conflicts with the current state of the resource |
| 410 | The resource you referenced is no longer valid |
| 422 | The request was well formed but failed validation |
| 207 | Multi-status: some entries in a batch failed. Check each result |
| 429 | Too many requests. Check the `Retry-After` response header |

---

## Packages

### `GET /packages`

Lists packages waiting to ship, one page at a time, oldest first.

Query parameters (both optional):

| Name | Description |
|---|---|
| `cursor` | Where the page starts. Leave it out to get the first page. |
| `limit` | Page size, 1 to 10. Defaults to 7. |

Response:

```json
{
  "packages": [
    {
      "id": "pkg_001",
      "description": "Ceramic coffee mugs (set of 4)",
      "weight_kg": 3.2,
      "destination_country": "US",
      "status": "pending"
    }
  ],
  "total_count": 23,
  "next_cursor": "b2Zmc2V0Ojc"
}
```

`next_cursor` is the cursor for the next page, or `null` on the last page.

### `GET /packages/{package_id}`

Returns one package object.

---

## Shipping

### `POST /packages/{package_id}/label`

Creates a shipping label for a package. Send an empty JSON object as the body.
Each call creates a new label.

Response:

```json
{
  "shipping_label_id": "lbl_0001a1b2",
  "package_id": "pkg_001",
  "carrier": "UPS",
  "shipping_cost_cents": 1172
}
```

### `GET /packages/{package_id}/carrier_quote`

Gets a carrier quote for a package.

Response:

```json
{
  "quote_id": "qt_0002c3d4",
  "package_id": "pkg_004",
  "carrier": "UPS",
  "destination_country": "CA",
  "valid_for_seconds": 300
}
```

### `POST /packages/{package_id}/ship`

Ships one package with a label.

Body:

| Field | Required | Description |
|---|---|---|
| `shipping_label_id` | yes | A label created for this package |
| `quote_id` | no | A carrier quote for this package |

Response:

```json
{
  "package_id": "pkg_001",
  "status": "shipped",
  "shipping_label_id": "lbl_0001a1b2",
  "tracking_number": "PP0013F9A2C"
}
```

### `POST /batch/ship`

Ships several packages in one request, each with its label.

Body:

```json
{
  "packages": [
    {"id": "pkg_001", "shipping_label_id": "lbl_0001a1b2"},
    {"id": "pkg_004", "shipping_label_id": "lbl_0004c3d4", "quote_id": "qt_0030e5f6"}
  ]
}
```

| Field (per entry) | Required | Description |
|---|---|---|
| `id` | yes | The package to ship |
| `shipping_label_id` | yes | A label created for this package |
| `quote_id` | no | A carrier quote for this package |

Each package in the batch succeeds or fails on its own. The response lists a result
for every entry, in the order you sent them:

```json
{
  "results": [
    {"id": "pkg_001", "status": "shipped", "shipping_label_id": "lbl_0001a1b2",
     "tracking_number": "PP0013F9A2C"},
    {"id": "pkg_004", "status": "failed",
     "error": {"type": "carrier_quote_required", "message": "..."}}
  ],
  "shipped_count": 1,
  "failed_count": 1
}
```

The status code is `200` when every package shipped and `207` when at least one failed.
A batch can hold at most 50 packages.

### `GET /packages/{package_id}/tracking`

Returns tracking info for a shipped package.

---

## Manifests

### `POST /manifests`

Submits the end of day manifest.

Body:

| Field | Description |
|---|---|
| `package_ids` | List of package IDs included in the manifest |
| `total_shipping_cost_cents` | Integer total for the manifest |

Response:

```json
{
  "manifest_id": "mf_0040e5f6",
  "package_count": 23,
  "total_shipping_cost_cents": 41234,
  "status": "accepted"
}
```

---

## Other endpoints

These exist but you may not need them.

- `GET /carriers`
- `GET /warehouses`
