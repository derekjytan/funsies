# PacketPost (practice copy)

A local rebuild of the Stripe integration question whose repo was called
"data lake". You work against the PacketPost API: page through packages,
create shipping labels, ship them, and handle the errors the API sends back.

The real round runs against a hosted API. This copy runs a mock of it on
your machine so you can practice the whole flow, including setup.

## Setup (do this the way you would on the day, and time it)

Terminal 1, start the API:

```bash
python3 server/server.py
```

It prints a token. In the real interview the interviewer pastes it in the
Zoom chat.

Terminal 2, set up your environment and run the starter:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export PACKETPOST_TOKEN=<token from terminal 1>   # Windows: set PACKETPOST_TOKEN=...
python packetpost.py
```

You should see `PacketPost starter is ready.`

Before you start Part 1, make one real request and print its status code to
confirm the token works. A bad token only gives you a generic 401.

## The exercise

- `packetpost.py` is the starter. Write your solution there.
- `API.md` is the API documentation.
- `parts/` holds the task, one part per file. Open `parts/part1.md` first and
  only open the next part when the current one works.
- `python check.py` reports what the server recorded (shipped packages,
  labels created, manifest). `python check.py --reset` wipes the server data
  so you can do a clean run without changing your token.

Time budget: 60 minutes including setup. Parts 1 to 3 are the core.

Do not read `server/server.py` while practicing. It gives the answers away.

## How close is this to the real question?

- Confirmed by two real candidates' code: the starter (imports, `BASE_URL`,
  `PACKETPOST_TOKEN`, a `requests.Session` with the Bearer header),
  `GET /packages` with cursor pagination (`packages`, `next_cursor`,
  `total_count`), and `POST /packages/{id}/label` with an empty `{}` body.
- Confirmed by one candidate: shipping one package at a time with
  `POST /packages/{id}/ship` and `{"shipping_label_id": ...}`, and a 409 whose
  message says to call `GET /packages/{id}/carrier_quote` and resend.
- Confirmed by the other candidate: shipping in bulk with `POST /batch/ship`
  and `{"packages": [{"id", "shipping_label_id"}]}`. That's the Part 3 variant.
- Guessed: the 429 and expired-label failures, the batch result format, and
  Part 4's manifest. Practice them for the habits (read the error, do what it
  says, retry only what failed), not the exact details.
- The real `BASE_URL` is a fixed hosted URL. The `PACKETPOST_BASE_URL` override
  in the starter only exists so this copy can point at localhost.
