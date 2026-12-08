# Request Replay: walkthrough and solution

How a person solves this live: **Part 1** writes the replayer. The interviewer then
asks you to run it on a second file, it breaks, and you **debug it with the debugger**.
**Part 2** fixes it in code. All outputs below are from real runs against api.stripe.com.

Code: [python/part1.py](python/part1.py), [python/part2.py](python/part2.py).

> In the interview the repo is cloned and opened on its own. Set up the venv
> (`python3 -m venv .venv && source .venv/bin/activate && pip install requests`),
> select it as the interpreter, and debug with **Python Debugger: Debug Python File**.
> There are no custom launch configs.

---

## Part 1: Replay `requestlog-charges.json`

### Read

- The README: replay each request to `api.stripe.com` and compare **only the status code**
  (IDs and timestamps vary).
- **Open the JSON file before writing code.** It's a list. Each entry has:
  - `request`: `method`, `url` (a path like `/v1/charges`), `headers` (includes `Host` and
    `Authorization: Bearer sk_test_...`), and `body` (a form-encoded string).
  - `response`: `code` (the status) and `body` (a JSON **string**, not an object).

**Say:** "Each entry is a request plus the response we got back then. The request already
has its host, auth header and form body, so I can send it as-is."

### Google it (only what you're unsure of)
| I need | Google | What the top answer gives |
|---|---|---|
| Load the JSON file into a list | `python load json file into list` | `with open(path) as f: data = json.load(f)` |
| Send a request whose method is in a variable (POST or GET) | `python requests method from variable` | `requests.request(method, url, headers=..., data=...)` |
| Send a body that's already `a=1&b=2` text | `python requests send raw form encoded string body` | `data="a=1&b=2"` sends it as-is. `json=` would turn it into JSON |

**Say:** "The method changes per entry, so I looked up how to pass it in as a string. That's `requests.request`."

### Write

```python
import json
import requests

# The log is a JSON list of {request, response} entries. The path is relative to the
# project root, because that's where the debugger runs from.
with open('requestlog-charges.json') as f:
    data = json.load(f)

# i = the entry number, so a failure says which request it was.
for i, d in enumerate(data):
    request = d['request']
    response_code = d['response']['code']

    # The log stores only the path (/v1/charges). The host is in the logged headers.
    url = f"https://{request['headers']['Host']}{request['url']}"

    # Replay it exactly. requests.request works for any method, so no if/elif on POST/GET.
    # The logged headers include the Authorization test key. The body is already
    # form-encoded text, so send it raw with data= (json= would re-encode it).
    response = requests.request(request['method'], url, headers=request['headers'],
                                data=request.get('body'))

    # Compare only the status code: IDs and timestamps differ on every run.
    if response.status_code == response_code:
        print(f"Request {i}: Expected {response.status_code}")
    else:
        print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")
```

### Why

- **URL = `https://` + `Host` header + `url`**: the log stores only the path, and the host is in the headers.
- **`requests.request(method, ...)`**: one call for any method, instead of an if/elif on POST/GET.
- **`headers=request['headers']`**: reuses the logged `Authorization` (the test key) and
  `Content-Type: application/x-www-form-urlencoded`.
- **`data=` not `json=`**: the body is already a form-encoded string, so send it raw.
- **Print the index and both codes**: when something fails you know which entry and how.
- **Path `'requestlog-charges.json'`, not `'../requestlog-charges.json'`**: see the next section.

### ⚠️ The path: write it relative to the project root, because that's where the debugger runs

A relative path in `open()` is resolved from the folder Python is **run from** (the working directory),
**not** from the folder the `.py` file is in.

- **Debug Python File** runs from the folder open in VS Code, which is the project root. You can see
  it in the terminal, just before python: `cd .../request-replay ; ... python/test.py`.
- So `'../requestlog-customer-charges.json'` works from a terminal _inside_ `python/`, but in the
  debugger it points one folder above the project and fails:
  ```
  FileNotFoundError: [Errno 2] No such file or directory: '../requestlog-customer-charges.json'
  ```

| Run from                                               | `'../requestlog-...json'` points to | Works? |
| ------------------------------------------------------ | ----------------------------------- | ------ |
| `request-replay/python/` (`cd python; python test.py`) | `request-replay/requestlog-...json` | ✅     |
| `request-replay/` (**the debugger**)                   | `integration/requestlog-...json`    | ❌     |

**Fix:** remove the `../`, so the path is `open('requestlog-customer-charges.json')`. Then it works in the
debugger and with `python python/part1.py` from the root. Don't hard-code `/Users/...` either: the
interview machine has a different path.

**Don't guess, check:** pause on the `open(` line and type `import os; os.getcwd()` in the Debug Console.
Real output in the debugger: `'/Users/.../integration/request-replay'`, the root and not `python/`. The
file is in that folder, so the path needs no `../`.

**Say:** "The debugger runs from the project root, so I'll write the path relative to the root."

### Output (real)

```
Request 0: Expected 200
Request 1: Expected 200
Request 2: Expected 402
```

Request 2 is a declined card. The **logged** code is 402 too, so it matches. That's correct.

**Say:** "All three match, including the 402, because we compare against the logged code, not against 200."

---

## Interviewer: "Run the same code on `requestlog-customer-charges.json`"

Change only the filename and run:

```
Request 0: Expected 200
Request 1: Expected 200
Request 2: Unexpected 400, expected 200
Request 3: Unexpected 404, expected 200
Request 4: Unexpected 404, expected 200
Request 5: Unexpected 404, expected 200
```

Don't guess. Debug it. Start at the **first** failure, request 2.

### Pause 1: Why does request 2 fail?

**Do:** click left of the line number on `if response.status_code == response_code:` (a red dot
appears). Right-click the dot → **Edit Breakpoint → Expression** → `i == 2`. Then run
**Debug Python File**.
(Check first that the path in `open(` has **no `../`**. The debugger runs from the project root, see
["The path"](#️-the-path-write-it-relative-to-the-project-root-because-thats-where-the-debugger-runs).)

**Why there:** that line runs right after the request is sent, so both the request and the real response are in scope.

**You see (VARIABLES):**

- `i = 2`
- `request['body'] = 'amount=123&currency=usd&customer=cus_7aOWdO54yUSmHn0'`
- `response = <Response [400]>`

**DEBUG CONSOLE: look at the whole body first, then drill in.** You don't know the error's shape yet,
so don't type `['error']['message']` from memory. Print the raw body and read it:

```
>>> response.status_code
400
>>> print(response.text)
{
  "error": {
    "code": "resource_missing",
    "doc_url": "https://stripe.com/docs/error-codes/resource-missing",
    "message": "No such customer: 'cus_7aOWdO54yUSmHn0'",
    "param": "customer",
    "request_log_url": "https://dashboard.stripe.com/acct_.../test/workbench/logs?object=req_...",
    "type": "invalid_request_error"
  }
}
```

(Or expand `response` in VARIABLES. `print(response.text)` is quicker and shows all of it.)

**Read the shape:** the top level has one key, `"error"`. Inside it, `"message"` is the human-readable
reason and `"param": "customer"` says which field was wrong. So the path to the reason is
`['error']['message']`. Check it, one level at a time:

```
>>> response.json().keys()
dict_keys(['error'])
>>> response.json()['error']['message']
"No such customer: 'cus_7aOWdO54yUSmHn0'"
```

- **`.json()`, not `.text`**: `.text` is one string, so you can't index it by key. `.json()` parses it into a dict.
- From now on you know Stripe's error shape (`{"error": {"message": ..., "param": ...}}`), so for later
  failures (Pause 4) you can go straight to `['error']['message']`.

**Say:** "I don't know what the error body looks like, so I'll print it first. It's
`{"error": {...}}`, the message says _No such customer_, and `param` says it's the `customer` field."

**What it tells you:** the request sends a customer ID that doesn't exist on this account.

**Say:** "Request 2 charges customer cus_7aOW..., and Stripe says that customer doesn't exist. So where did that ID come from?"

### Pause 2: Where does `cus_7aOW...` come from?

**Do:** Cmd+F for `cus_7aOWdO54yUSmHn0` in `requestlog-customer-charges.json`. It first appears in
**request 0's response body** (`"id": "cus_7aOWdO54yUSmHn0"`). Request 0 is `POST /v1/customers`.

**What it tells you:** request 2 depends on the customer that request 0 **created**.

### Pause 3: What did OUR request 0 create?

**Do:** change the breakpoint condition to `i == 0` and restart. Add two **WATCH** expressions:

- `json.loads(d['response']['body'])['id']` → `'cus_7aOWdO54yUSmHn0'` (the file's ID)
- `response.json()['id']` → `'cus_...'` (a **different**, new ID)

**What it tells you:** replaying request 0 made a **new** customer with a **new** ID. Request 2
still sends the **old** ID from the file.

Write it down as you go, in a NOTES comment in the code. Copy IDs from WATCH, don't retype them:

```python
# NOTES
# req 2 sends customer=cus_7aOWdO54yUSmHn0 -> "No such customer"
# that id = req 0's LOGGED response id
# our req 0 returned a different id (cus_...)
```

### Pause 4: Confirm 3–5 are the same problem

**Do:** condition `i == 3`. VARIABLES shows `request['url'] = '/v1/charges/ch_27U5scLw6ytdrHzio6iksSLE/refunds'`,
and the console gives `"No such charge: 'ch_27U5sc...'"`. Cmd+F shows that ID is **request 1's** logged
response id (the card charge). Requests 4 and 5 use the same `ch_` (and request 4 uses `re_27U5y...` from
request 3's response).

**Conclusion (say it):** "Later requests reuse IDs that earlier requests created. When we replay, Stripe gives
us new IDs, so the old ones in the file don't exist. IDs show up in both the body and the URL."

| Pause | Breakpoint    | Saw                                           | Next move                           |
| ----- | ------------- | --------------------------------------------- | ----------------------------------- |
| 1     | `i == 2`      | sends `cus_7aOW...` → No such customer        | find where that ID came from        |
| 2     | Cmd+F in file | it's request 0's logged response id           | check what our request 0 returned   |
| 3     | `i == 0`      | file id ≠ our id                              | check whether 3–5 fail the same way |
| 4     | `i == 3`      | `ch_27U5sc...` in URL = request 1's logged id | fix: map old → new IDs              |

---

## Part 2: Fix it with an ID map

### Plan (from the notes)

We already have both IDs at the moment we need them: the file's (`d['response']['body']`) and
ours (`response.text`). So:

1. **After** each response: remember `file_id → our_id`.
2. **Before** each request: swap any file IDs in the URL and body for ours.

This works because the log is in order: an ID is always created before it's used.

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| Turn the logged response body (a JSON **string**) into a dict to read `id` | `python parse json string to dict` | `json.loads(text)` (`loads` = from a string, `load` = from a file) |
| Swap every old ID for the new one in the URL and body | `python replace substring in string` | `text.replace(old, new)` (returns a new string, so assign it back) |

### Write

The whole file. The comment above each step says what it does and why. `# NEW` = added in this part, `# CHANGED` = edited from the last part:

```python
import json
import requests


# NEW: pull the "id" out of a JSON response body. The debugger showed that later requests
# reuse IDs from earlier responses. .get returns None instead of crashing when a body has
# no id (error bodies don't).
def get_id(body):
    return json.loads(body).get('id')


# NEW: replace every file ID we've mapped with the ID we actually got. The IDs appear as
# plain substrings (customer=cus_..., /charges/ch_.../refunds), so a string replace covers
# both the URL and the body.
def swap_ids(text, id_map):
    for file_id, our_id in id_map.items():
        text = text.replace(file_id, our_id)
    return text


# CHANGED: the file the interviewer asked us to run. The same code still works on
# requestlog-charges.json, because it has nothing to swap.
with open('requestlog-customer-charges.json') as f:
    data = json.load(f)

# NEW: file ID -> our ID, filled in as we go. This works because the log is in order: an
# ID is always created before a later request uses it.
id_map = {}

# i = the entry number, so a failure says which request it was.
for i, d in enumerate(data):
    request = d['request']
    response_code = d['response']['code']

    # CHANGED: swap IDs in the URL path before sending (requests 3-5 had the old ch_ ID in the URL).
    url = f"https://{request['headers']['Host']}{swap_ids(request['url'], id_map)}"
    # NEW: swap IDs in the body too (request 2 had the old cus_ ID in the body).
    body = swap_ids(request.get('body'), id_map)

    # CHANGED: send the SWAPPED body. This was data=request.get('body'). Leaving it like that
    # is the easy slip: body is computed but never used, and request 2 still fails.
    response = requests.request(request['method'], url, headers=request['headers'],
                                data=body)

    # NEW: remember which ID the log got back and which ID we got for the same request, so
    # later requests can be rewritten. Only map when both exist: a failed request returns
    # an error body with no id.
    file_id = get_id(d['response']['body'])
    our_id = get_id(response.text)
    if file_id and our_id:
        id_map[file_id] = our_id

    # Compare only the status code: IDs and timestamps differ on every run.
    if response.status_code == response_code:
        print(f"Request {i}: Expected {response.status_code}")
    else:
        print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")
```

### Why

- **`text.replace`** on URL and body: the IDs appear as plain substrings
  (`customer=cus_...`, `/charges/ch_.../refunds`), so a string replace covers both places.
- **`.get('id')`**: some bodies might not have an `id`. Use `None` then instead of crashing.
- **`if file_id and our_id`**: only map when both exist. A failed real request returns an error body with no id.
- **Map after every request**, not only creates: a GET (requests 4 and 5) returns an object we already
  mapped, so it just stores the same pair again. Simpler than working out which requests create things.

### ⚠️ Likely slip: still sending `data=request.get('body')`

It's easy to add the `body = swap_ids(...)` line and leave the request line as it was in Part 1:
```python
body = swap_ids(request.get('body'), id_map)
response = requests.request(request['method'], url, headers=request['headers'], data=request.get('body'))   # <- old line
```
If you do, here's how to find it with the debugger, without guessing.

**Run it. Output (real):**
```
Request 0: Expected 200
Request 1: Expected 200
Request 2: Unexpected 400, expected 200
Request 3: Expected 200
Request 4: Expected 200
Request 5: Expected 200
```
**Read the pattern before touching anything:** 3–5 are fixed, but 2 still fails. In Pause 4 the IDs for
3–5 were in the **URL**. Request 2's ID is in the **body**. So the URL swap works and the body swap doesn't.

**Pause A: what did request 2 actually send?**
**Do:** red dot on the `if response.status_code == response_code:` line, condition `i == 2`, Debug Python File.

**DEBUG CONSOLE: start from the error, same as Pause 1:**
```
>>> response.json()['error']['message']
"No such customer: 'cus_7aOWdO54yUSmHn0'"
```
That's the **old** ID from the file, so the swap didn't reach Stripe. Next question: did the swap work at all?

**Put these three in WATCH** (real values):

| Watch | Value | Meaning |
|---|---|---|
| `body` | `amount=123&currency=usd&customer=cus_Vlp6eA81GJLaBn` | the swap **worked**: our new ID |
| `request.get('body')` | `...&customer=cus_7aOWdO54yUSmHn0` | the original from the file: old ID |
| `response.request.body` | `...&customer=cus_7aOWdO54yUSmHn0` | what was **actually sent**: old ID |

- `response.request` is the request object that `requests` really sent, and `.body` is its body. It's the
  ground truth: no guessing about what went over the wire.
- `body` is right, but what was sent matches `request.get('body')`. So the swapped `body` never reached
  the call.

**Do:** look at the `requests.request(...)` line. It says `data=request.get('body')`, not `data=body`.

**Say:** "The swap works, because `body` has our ID. But `response.request.body`, which is what was actually
sent, still has the old one, and it equals `request.get('body')`. So the call still passes the original body.
I computed `body` and never used it."

**Fix (one change):** `data=request.get('body')` → `data=body`. Rerun → all 6 Expected (below).

**Why it only broke request 2:** the URL was swapped inline inside the f-string (`swap_ids(request['url'], ...)`),
so it was used automatically. The body was swapped into a **new variable**, and a new variable does
nothing until you pass it in.

### Prove it

Use breakpoint `i == 2`: VARIABLES `body` now shows `customer=cus_<ours>`. Output (real):

```
Request 0: Expected 200
...
Request 5: Expected 200
```

Rerun on `requestlog-charges.json` too: still 3 Expected (nothing to swap, so behaviour is unchanged).

**Say:** "Requests depend on IDs from earlier responses. I map each logged ID to the one I actually got
and substitute it before sending. Both files now match."
