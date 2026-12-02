"""
PacketPost mock API server (practice copy of the Stripe "data lake" integration round).

Run it in its own terminal:
    python server/server.py

It prints the API token on startup. Treat that like the token your interviewer
pastes into the Zoom chat: export it before running your code.

Standard library only. Do not read this file during practice; read API.md instead.
"""

import base64
import json
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PREFIX = "/api/v1/exercises/packetpost"
PAGE_SIZE = 7
MAX_PAGE_SIZE = 10
RETRY_AFTER_SECONDS = 1
QUOTE_VALID_SECONDS = 300
MAX_BATCH_SIZE = 50

DOMESTIC = "US"

# id, description, weight_kg, destination country
RAW_PACKAGES = [
    ("pkg_001", "Ceramic coffee mugs (set of 4)", 3.2, "US"),
    ("pkg_002", "Wireless keyboard", 0.9, "US"),
    ("pkg_003", "Hiking backpack", 1.6, "US"),
    ("pkg_004", "Espresso machine", 9.4, "CA"),
    ("pkg_005", "Paperback books (box)", 12.5, "US"),
    ("pkg_006", "Yoga mat", 1.1, "US"),
    ("pkg_007", "Standing desk frame", 24.0, "US"),
    ("pkg_008", "Phone case", 0.2, "US"),
    ("pkg_009", "Cast iron skillet", 3.8, "US"),
    ("pkg_010", "Office chair", 18.7, "US"),
    ("pkg_011", "Mechanical watch", 0.4, "GB"),
    ("pkg_012", "Bluetooth speaker", 1.3, "US"),
    ("pkg_013", "Winter jacket", 2.1, "US"),
    ("pkg_014", "Monitor 27 inch", 7.9, "US"),
    ("pkg_015", "Dumbbell pair 10kg", 20.4, "US"),
    ("pkg_016", "Tea sampler", 0.6, "US"),
    ("pkg_017", "Camping tent", 4.4, "US"),
    ("pkg_018", "Board game", 1.9, "US"),
    ("pkg_019", "Road bike wheelset", 6.3, "JP"),
    ("pkg_020", "Desk lamp", 1.5, "US"),
    ("pkg_021", "Running shoes", 1.0, "US"),
    ("pkg_022", "Air purifier", 8.8, "US"),
    ("pkg_023", "Sticker pack", 0.05, "US"),
]

# Packages whose FIRST single-ship attempt is rate limited.
RATE_LIMITED_FIRST_ATTEMPT = {"pkg_007", "pkg_015"}
# Packages whose FIRST label is already expired when used.
FIRST_LABEL_EXPIRES = {"pkg_009", "pkg_019"}


def carrierFor(weight):
    if weight <= 2:
        return "USPS"
    if weight <= 10:
        return "UPS"
    return "FedEx"


def costFor(weight, country):
    base = {"USPS": 450, "UPS": 900, "FedEx": 1800}[carrierFor(weight)]
    cost = base + int(round(weight * 85))
    if country != DOMESTIC:
        cost += 2500
    return cost


class State:
    def __init__(self, token):
        self.token = token
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.packages = {}
        self.order = []
        for pid, desc, w, country in RAW_PACKAGES:
            self.packages[pid] = {
                "id": pid,
                "description": desc,
                "weight_kg": w,
                "destination_country": country,
                "status": "pending",
            }
            self.order.append(pid)
        self.labels = {}           # label id -> label dict (+ internal fields)
        self.labelsPerPackage = {}  # pid -> count
        self.quotes = {}           # quote id -> quote dict (+ created_at)
        self.shipAttempts = {}     # pid -> times this package appeared in a batch
        self.batchCalls = 0        # batch ship requests that passed validation
        self.rateLimitedAt = None  # time the first batch request was rate limited
        self.singleRateLimitedAt = {}  # pid -> time its first single ship was rate limited
        self.shipped = {}          # pid -> {label id, quote id, tracking}
        self.manifests = []
        self.requestLog = []       # (method, path, status)
        self.counter = 0

    def nextId(self, prefix):
        self.counter += 1
        return f"{prefix}_{self.counter:04d}{secrets.token_hex(2)}"


def encodeCursor(offset):
    return base64.urlsafe_b64encode(f"offset:{offset}".encode()).decode().rstrip("=")


def decodeCursor(cursor):
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        if not raw.startswith("offset:"):
            return None
        return int(raw.split(":", 1)[1])
    except Exception:
        return None


def err(status, etype, message, headers=None):
    return status, {"error": {"type": etype, "message": message}}, headers or {}


class Handler(BaseHTTPRequestHandler):
    state = None  # set in main

    def log_message(self, fmt, *args):
        pass

    # ---- plumbing -------------------------------------------------------
    def send(self, status, body, headers=None):
        data = json.dumps(body, indent=2).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(data)
        print(f"  {self.command:<4} {self.path:<70} -> {status}", flush=True)

    def readJson(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return body if isinstance(body, dict) else None

    def authorized(self):
        header = self.headers.get("Authorization", "")
        return header == f"Bearer {self.state.token}"

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method):
        url = urlparse(self.path)
        path = url.path.rstrip("/")
        query = parse_qs(url.query)

        if path.startswith("/_debug"):
            return self.debug(method, path)

        if not path.startswith(PREFIX):
            return self.send(*err(404, "not_found", "Not found."))

        body = None
        if method == "POST":
            body = self.readJson()
            if body is None:
                return self.send(*err(400, "invalid_request_error",
                                      "Request body must be a JSON object."))

        if not self.authorized():
            return self.send(*err(401, "authentication_error",
                                  "Request was not authorized."))

        parts = path[len(PREFIX):].strip("/").split("/")
        with self.state.lock:
            result = self.route(method, parts, query, body)
        self.send(*result)

    # ---- API ------------------------------------------------------------
    def route(self, method, parts, query, body):
        s = self.state
        if parts == ["packages"] and method == "GET":
            return self.listPackages(query)
        if parts == ["carriers"] and method == "GET":
            return 200, {"carriers": [
                {"name": "USPS", "max_weight_kg": 2},
                {"name": "UPS", "max_weight_kg": 10},
                {"name": "FedEx", "max_weight_kg": 70},
            ]}, {}
        if parts == ["warehouses"] and method == "GET":
            return 200, {"warehouses": [
                {"id": "wh_sea", "city": "Seattle", "country": "US"},
                {"id": "wh_nyc", "city": "New York", "country": "US"},
            ]}, {}
        if parts == ["manifests"] and method == "POST":
            return self.createManifest(body)
        if parts == ["batch", "ship"] and method == "POST":
            return self.batchShip(body)

        if len(parts) >= 2 and parts[0] == "packages":
            pid = parts[1]
            if pid not in s.packages:
                return err(404, "not_found", f"No such package: {pid}.")
            if len(parts) == 2 and method == "GET":
                return 200, s.packages[pid], {}
            if len(parts) == 3:
                action = parts[2]
                if action == "label" and method == "POST":
                    return self.createLabel(pid)
                if action == "carrier_quote" and method == "GET":
                    return self.carrierQuote(pid)
                if action == "ship" and method == "POST":
                    return self.shipSingle(pid, body)
                if action == "tracking" and method == "GET":
                    if pid not in s.shipped:
                        return err(404, "not_found", f"Package {pid} has not been shipped.")
                    return 200, {"package_id": pid,
                                 "tracking_number": s.shipped[pid]["tracking_number"],
                                 "status": "in_transit"}, {}
        return err(404, "not_found", "Unrecognized request URL.")

    def listPackages(self, query):
        s = self.state
        limit = PAGE_SIZE
        if "limit" in query:
            try:
                limit = int(query["limit"][0])
            except ValueError:
                return err(400, "invalid_request_error", "limit must be an integer.")
            if limit < 1 or limit > MAX_PAGE_SIZE:
                return err(400, "invalid_request_error",
                           f"limit must be between 1 and {MAX_PAGE_SIZE}.")
        offset = 0
        if "cursor" in query:
            offset = decodeCursor(query["cursor"][0])
            if offset is None or offset < 0 or offset > len(s.order):
                return err(400, "invalid_request_error", "Invalid cursor.")
        ids = s.order[offset:offset + limit]
        end = offset + len(ids)
        nextCursor = encodeCursor(end) if end < len(s.order) else None
        return 200, {
            "packages": [dict(s.packages[i]) for i in ids],
            "total_count": len(s.order),
            "next_cursor": nextCursor,
        }, {}

    def createLabel(self, pid):
        s = self.state
        pkg = s.packages[pid]
        if pkg["status"] == "shipped":
            return err(409, "package_already_shipped",
                       f"Package {pid} has already been shipped. A new label is not needed.")
        lid = s.nextId("lbl")
        n = s.labelsPerPackage.get(pid, 0) + 1
        s.labelsPerPackage[pid] = n
        label = {
            "shipping_label_id": lid,
            "package_id": pid,
            "carrier": carrierFor(pkg["weight_kg"]),
            "shipping_cost_cents": costFor(pkg["weight_kg"], pkg["destination_country"]),
        }
        s.labels[lid] = dict(label, _expired=(pid in FIRST_LABEL_EXPIRES and n == 1))
        return 200, label, {}

    def carrierQuote(self, pid):
        s = self.state
        pkg = s.packages[pid]
        qid = s.nextId("qt")
        quote = {
            "quote_id": qid,
            "package_id": pid,
            "carrier": carrierFor(pkg["weight_kg"]),
            "destination_country": pkg["destination_country"],
            "valid_for_seconds": QUOTE_VALID_SECONDS,
        }
        s.quotes[qid] = dict(quote, _created=time.time())
        return 200, quote, {}

    def shipOne(self, entry):
        """Ship one batch entry. Returns a result dict for the batch response."""
        s = self.state
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            return {"id": None, "status": "failed",
                    "error": {"type": "invalid_request_error",
                              "message": "Each entry in packages must be an object with an id."}}
        pid = entry["id"]

        def fail(etype, message):
            return {"id": pid, "status": "failed", "error": {"type": etype, "message": message}}

        if pid not in s.packages:
            return fail("not_found", f"No such package: {pid}.")
        pkg = s.packages[pid]
        s.shipAttempts[pid] = s.shipAttempts.get(pid, 0) + 1

        if pkg["status"] == "shipped":
            return fail("package_already_shipped",
                        f"Package {pid} has already been shipped. No action is needed.")

        lid = entry.get("shipping_label_id")
        if not lid:
            return fail("invalid_request_error", "Missing required field: shipping_label_id.")
        label = s.labels.get(lid)
        if label is None:
            return fail("invalid_request_error", f"No such shipping label: {lid}.")
        if label["package_id"] != pid:
            return fail("invalid_request_error",
                        f"Shipping label {lid} belongs to package {label['package_id']}, not {pid}.")
        if label["_expired"]:
            return fail("label_expired",
                        f"Shipping label {lid} expired before it was used. Create a new label "
                        f"with POST /packages/{pid}/label and resend this package with the "
                        f"new shipping_label_id.")

        if pkg["destination_country"] != DOMESTIC:
            qid = entry.get("quote_id")
            quote = s.quotes.get(qid) if qid else None
            if quote is None or quote["package_id"] != pid:
                return fail("carrier_quote_required",
                            f"A carrier quote is required for international shipments. Call "
                            f"GET /packages/{pid}/carrier_quote and resend this package with "
                            f"the quote_id from that response added to its entry.")
            if time.time() - quote["_created"] > QUOTE_VALID_SECONDS:
                return fail("carrier_quote_required",
                            f"Carrier quote {qid} has expired. Call GET /packages/{pid}/carrier_quote "
                            f"for a new quote and resend this package with the new quote_id.")

        tracking = f"PP{pid[-3:]}{secrets.token_hex(3).upper()}"
        pkg["status"] = "shipped"
        s.shipped[pid] = {"shipping_label_id": lid, "quote_id": entry.get("quote_id"),
                          "tracking_number": tracking,
                          "shipping_cost_cents": label["shipping_cost_cents"]}
        return {"id": pid, "status": "shipped", "shipping_label_id": lid,
                "tracking_number": tracking}

    def shipSingle(self, pid, body):
        s = self.state
        if pid in RATE_LIMITED_FIRST_ATTEMPT and s.packages[pid]["status"] != "shipped":
            first = s.singleRateLimitedAt.get(pid)
            now = time.time()
            if first is None or now - first < RETRY_AFTER_SECONDS:
                if first is None:
                    s.singleRateLimitedAt[pid] = now
                return err(429, "rate_limit_error",
                           "Too many shipping requests for this carrier. Wait the number of "
                           "seconds given in the Retry-After response header, then resend "
                           "the same request.", {"Retry-After": RETRY_AFTER_SECONDS})
        result = self.shipOne(dict(body, id=pid))
        if result["status"] == "shipped":
            return 200, {"package_id": pid, "status": "shipped",
                         "shipping_label_id": result["shipping_label_id"],
                         "tracking_number": result["tracking_number"]}, {}
        e = result["error"]
        code = {"carrier_quote_required": 409, "package_already_shipped": 409,
                "label_expired": 410, "not_found": 404}.get(e["type"], 400)
        message = e["message"].replace("resend this package with", "resend this request with") \
                              .replace("added to its entry", "added to the request body")
        return err(code, e["type"], message)

    def batchShip(self, body):
        s = self.state
        entries = body.get("packages")
        if not isinstance(entries, list) or not entries:
            return err(400, "invalid_request_error",
                       "Body must include packages: a non-empty list of "
                       "{\"id\": ..., \"shipping_label_id\": ...} objects.")
        if len(entries) > MAX_BATCH_SIZE:
            return err(422, "batch_too_large",
                       f"A batch can contain at most {MAX_BATCH_SIZE} packages. You sent "
                       f"{len(entries)}. Split them into smaller batches.")

        # The first batch request is rate limited, to practice Retry-After.
        now = time.time()
        if s.rateLimitedAt is None or now - s.rateLimitedAt < RETRY_AFTER_SECONDS:
            if s.rateLimitedAt is None:
                s.rateLimitedAt = now
            return err(429, "rate_limit_error",
                       "Too many shipping requests. Wait the number of seconds given in the "
                       "Retry-After response header, then resend the same request.",
                       {"Retry-After": RETRY_AFTER_SECONDS})

        s.batchCalls += 1
        results = [self.shipOne(e) for e in entries]
        failed = sum(1 for r in results if r["status"] != "shipped")
        status = 200 if failed == 0 else 207
        return status, {"results": results,
                        "shipped_count": len(results) - failed,
                        "failed_count": failed}, {}

    def createManifest(self, body):
        s = self.state
        ids = body.get("package_ids")
        total = body.get("total_shipping_cost_cents")
        if not isinstance(ids, list) or not isinstance(total, int):
            return err(400, "invalid_request_error",
                       "Body must include package_ids (list) and total_shipping_cost_cents (integer).")
        notShipped = [i for i in ids if i not in s.shipped]
        if notShipped:
            return err(422, "invalid_manifest",
                       f"These packages have not been shipped: {', '.join(notShipped[:5])}.")
        if len(set(ids)) != len(ids):
            return err(422, "invalid_manifest", "package_ids contains duplicates.")
        missing = [i for i in s.shipped if i not in ids]
        if missing:
            return err(422, "invalid_manifest",
                       f"The manifest must include every shipped package. Missing: {', '.join(missing[:5])}.")
        expected = sum(v["shipping_cost_cents"] for v in s.shipped.values())
        if total != expected:
            return err(422, "invalid_manifest",
                       "total_shipping_cost_cents does not match the cost of the labels the "
                       "packages were shipped with.")
        mid = s.nextId("mf")
        s.manifests.append(mid)
        return 200, {"manifest_id": mid, "package_count": len(ids),
                     "total_shipping_cost_cents": total, "status": "accepted"}, {}

    # ---- debug (used by check.py, not part of the exercise) -------------
    def debug(self, method, path):
        s = self.state
        with s.lock:
            if path == "/_debug/reset" and method == "POST":
                s.reset()
                return self.send(200, {"ok": True})
            if path == "/_debug/state" and method == "GET":
                return self.send(200, {
                    "total_packages": len(s.order),
                    "shipped": s.shipped,
                    "labels_per_package": s.labelsPerPackage,
                    "ship_attempts": s.shipAttempts,
                    "batch_calls": s.batchCalls,
                    "manifests": s.manifests,
                })
        self.send(404, {"error": {"type": "not_found", "message": "Not found."}})


def main():
    port = 8000
    token = "pp_test_" + secrets.token_hex(12)
    args = sys.argv[1:]
    if "--port" in args:
        port = int(args[args.index("--port") + 1])
    if "--token" in args:
        token = args[args.index("--token") + 1]
    Handler.state = State(token)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"PacketPost mock API on http://localhost:{port}{PREFIX}")
    print()
    print("Your interviewer pastes this token in the Zoom chat:")
    print(f"    {token}")
    print()
    print("In the terminal where you run your code:")
    print(f"    export PACKETPOST_TOKEN={token}")
    print()
    print("Restarting the server resets all data and makes a new token.")
    print("Request log:")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
