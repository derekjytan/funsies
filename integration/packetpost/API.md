# PacketPost practice API

All paths below are relative to `http://127.0.0.1:12113/api/v1/exercises/packetpost`. Use `Authorization: Bearer practice-token`. All responses are JSON. This mock uses invented package records, cursor strings, status codes where not specified, and error messages. Main endpoint names and request/response fields follow the Java source.

## GET /packages

Optional query parameter: `cursor`, an opaque string from the previous response. Omit for the first page.

Example response (shortened):

```json
{
  "packages": [{"id":"pkg_001","description":"Books","weight_kg":1.2}],
  "next_cursor":"page_b",
  "total_count":7
}
```

The actual mock returns pages of up to 3 packages. On the final page, `next_cursor` is null.

## POST /packages/{id}/label

Request body: `{}`. Returns HTTP 200 and a label:

```json
{"shipping_label_id":"label_001","carrier":"UPS","shipping_cost_cents":550}
```

## POST /batch/ship

Request body:

```json
{"packages":[{"id":"pkg_001","shipping_label_id":"label_001"}]}
```

Send all packages and their matching labels in one request. Returns HTTP 200 with `shipped_count` and a list of shipped package IDs. A wrong ID, missing label or duplicate package is an error.

## Bonus variant (simulated from chat description)

### GET /packages/{id}/shipping

Returns `{ "shipping_id": "shipping_001", "carrier": "UPS", "shipping_cost_cents": 550 }`.

### POST /shipments

Send `{ "package_id": "pkg_001", "shipping_id": "shipping_001" }`.

Success: HTTP 201 with `shipment_id` and `package_id`.

Some packages return HTTP 409 and a JSON error message containing a relative recovery path and a field to add to the retry body. Follow the instructions in the response; the recovery GET returns the required value. Other errors include a JSON `message` and are not automatically retryable. Successful requests are idempotent in the mock.

The bonus endpoint names and recovery payload are illustrative and not verified against the original interview.
