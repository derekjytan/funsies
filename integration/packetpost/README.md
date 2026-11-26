# PacketPost (PacketPoster) — Python integration practice

The main three parts are reconstructed from the supplied `PacketPost.java` implementation. They are not verbatim original prompts. A separate bonus variant follows the screenshot describing shipping information and a 409 recovery workflow; its exact endpoints and fields were not supplied and are simulated. No solution code is included.

## Setup

```sh
python -m pip install -r requirements.txt
python server/packetpost_server.py
```

In a second terminal, write your code in the empty `packetpost.py` and run `python packetpost.py`.

Local API base URL: `http://127.0.0.1:12113/api/v1/exercises/packetpost`

Use header `Authorization: Bearer practice-token`. Send JSON bodies using `Content-Type: application/json`.

The Java source referenced `https://not-a-startup-interview.com/api/v1/exercises/packetpost` with a bearer token. The supplied token is not included, and the remote service was not called. The local service has synthetic packages and simulates the contract. Read [API.md](API.md) for the exact practice API. Restart the server to reset state.

## Part 1: Fetch all packages

Use the packages endpoint. The API returns a page of packages, the total number of packages, and a cursor for the next page. The first request has no cursor; subsequent requests use the previous response's `next_cursor`.

Print the ID, description, and weight (kg) for every package, then print the total number fetched. Handle pagination until all packages have been fetched. A null cursor signals the final page.

Example format:

```text
Package Description Weight
pkg_001 Books 1.2 kg
...
7 packages fetched
```

## Part 2: Create shipping labels

Extend Part 1. For every fetched package, create a shipping label by sending a POST request to the package's label endpoint with an empty JSON object.

Print each returned `shipping_label_id`, `carrier`, and `shipping_cost_cents`. Print the number of labels created. Preserve the relationship between each package ID and its shipping label ID; you will need it in Part 3.

## Part 3: Batch ship packages

Extend Part 2. Send one POST request to the batch shipping endpoint with all package IDs and their corresponding shipping label IDs. Print the returned HTTP status code. Handle errors rather than silently treating a failed request as success.

## Bonus variant: shipping info and a 409 retry

This is a separate practice exercise based on the chat screenshot, not a requirement inferred from the Java source. Start with the Part 1 pagination code.

1. For each package, fetch shipping information using its package ID (`GET /packages/{id}/shipping`). Print the shipping ID, carrier, and cost.
2. POST to `/shipments` with the package ID and shipping ID from the preceding requests.
3. If the response is an error, print its message and follow the recovery instructions. The mock deliberately returns a 409 for selected packages, instructing you to fetch a confirmation token and retry with the token. Do not hardcode which packages need it. Print each successful shipment ID.

See the bonus section of `API.md` for the synthetic API. Use a fresh server for this variant if you previously batch shipped the packages.
