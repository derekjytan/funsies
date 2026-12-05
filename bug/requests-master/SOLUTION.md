# requests bug squash: walkthrough and solution

One planted bug, **2 failing tests**: a file-like request body isn't rewound before a 307 redirect resends it.
Everything below is real output from the original code (commit `796f420`, bug in), and line numbers refer to that
code. This folder now has the fix, so the suite shows `391 passed`. The four fix sites are commented as
`BUG FIX part 1–4 of 4`, and part 1 in `sessions.py` has the full story.

The flow follows [../README.md](../README.md):
- **every pause starts with a question** and says why we're asking it
- every expression says where it came from
- no Ctrl+G
- every pause says **what the code there does**, and each bug has **How the code works** (the story of the code path)
  before **The bug, explained** and **The fix, explained**

## Setup (interview: a fresh clone opened on its own)
⚠️ **Use Python 3.10, not 3.12.** `requirements.txt` pins old packages (Flask 0.10.1, Werkzeug 0.11, pytest-httpbin 0.2).
On 3.12 they install, but pytest crashes on startup with `AttributeError: __spec__` (checked 2026-12-03).
```bash
python3.10 -m venv venv && source venv/bin/activate      # or ~/miniforge3/bin/python3 (3.10.14)
which python                                             # must point into ./venv
pip install -r requirements.txt && pip install -e .
python -m pytest tests/test_requests.py -p no:cacheprovider
```
**Debug one test at a time (do this once):**
1. Cmd+Shift+P → **Python: Configure Tests** → **pytest** → `.` (root folder).
   It writes `.vscode/settings.json` with `"python.testing.pytestArgs": ["tests"]`.
2. Open a test file. A green ▶ appears next to every `def test_...`.
3. To debug a failing test: **right-click the ▶ next to it → Debug Test**. Only that test runs, so red dots in shared code
   stop only for it.
Fallback: `python -m pytest <node id> --pdb`.


---

## Step 0: Run the suite
**Why:** I need the full list of failures first. Every test I debug must come from it.
```
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE
```
**Say:** "Two failures with the same prefix, so probably one bug. I'll start with the simpler one, SEEKABLE."

## Step 1: Read the traceback (bottom up)
```
tests/test_requests.py:177: in test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE
requests/api.py:110: in post
requests/sessions.py:476: in request
requests/sessions.py:618: in send
requests/sessions.py:170: in resolve_redirects
requests/sessions.py:597: in send
requests/adapters.py:507: in send
E   requests.exceptions.ReadTimeout: ... Read timed out. (read timeout=5)
```
- **Bottom line:** a timeout, not a crash in requests' code. The server never answered.
- **`send` appears twice**: `send` (618) → `resolve_redirects` (170) → `send` (597). The request that hung is the
  **second** one, sent while following the redirect.

**Say:** "The first POST got a 307, and requests followed it with a second POST, which hung. `sessions.py:597` is the
last requests line before the adapter actually sends, so that's where I can inspect what's being sent."

## Step 2: Read the test (it's the spec)
Cmd+click `tests/test_requests.py:177` in the terminal. The test right above it passes:
```python
168  def test_HTTP_307_ALLOW_REDIRECT_POST_DATA(self, httpbin):        # passes
169      r = requests.post(httpbin('redirect-to'), data='test', ...)
175  def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE(self, httpbin):
177      r = requests.post(httpbin('redirect-to'), data=io.BytesIO(b'test'), ...)
181      assert r.json()['data'] == byte_str.decode('utf-8')
```
**Say:** "The only difference from the passing test above it is a string vs a **file object**. So the bug is about
resending a file body."

---

## Pause 1: Get the debugger to the send that matters
**Where we are:** the second `send` hangs, and the body is a file object.

**Question:** none yet. This pause is just setup: put a red dot where the request is handed to the network.

**Get there:**
1. In the terminal, Cmd+click **`requests/sessions.py:597`** in the traceback. It opens on
   `r = adapter.send(request, **kwargs)`. Click left of it (red dot). **Why:** it's the last requests line before
   the network.
2. In `tests/test_requests.py`, **right-click the ▶ next to `def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE` →
   Debug Test**. `send` is used by every test, but only this one runs, so the red dot stops only for it.

**What this code does:** `Session.send(request)` takes a **prepared** request (method, URL, headers and body, all ready
to go) and `adapter.send` writes it to the network and reads the response. Below the red dot, `send` checks whether
the response is a redirect and, if so, calls `self.resolve_redirects(...)`. That's the `send` → `resolve_redirects` →
`send` loop we saw in the traceback.

**Say:** "I'm debugging just this test, so the breakpoint in the shared `send` only stops for the failing case."

## Pause 2: What's in the request on the first send?
**Where we are:** stopped at `sessions.py:597`, inside the failing test.

**Question:** what does the request look like when it's first sent? This is the **first** of the two sends (I'll
check the Call Stack). I'll compare it with the second send, the one that hangs.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| First or second send? | CALL STACK | `send` appears twice in the traceback | `send 597` / `request 476` / … / `test_..._SEEKABLE 177`, **no `resolve_redirects`**, so the first |
| What's the body? | VARIABLES → `request` → `body` | in VARIABLES | `<_io.BytesIO ...>` (the test's file) |
| What length is promised? | VARIABLES → `request` → `headers` | in VARIABLES | `'Content-Length': '4'` |

**Answer:** the body is the file itself, and the server is told to expect 4 bytes.

**Next question:** how does requests get a length from a file object? Whatever measured it might show me how it
treats files.

**Say:** "This is the first send. The body is the file, and Content-Length is 4. How does it get a length from a file?"

## Pause 3: How does requests handle a file body? (learn `tell`/`seek` from the code)
**Where we are:** the first send has Content-Length 4 for a file body.

**Question:** what code measured the file, and what does it assume about the file's **position**?

**Get there:**
1. Cmd+Shift+F `Content-Length`, the header name I just saw in VARIABLES. There's one hit that sets it, in `models.py` (line 454).
2. Read the lines just above it: `443 length = super_len(data)` and `448 body = data`. Line 448 means the body **is**
   the caller's file object, not a copy.
3. Cmd+click `super_len` to open `utils.py`:
```python
 79  if hasattr(o, 'tell'):
 81      current_position = o.tell()
 ...       o.seek(0, 2); total_length = o.tell()
 97      # seek back to current position to support
 98      # partially read file-like objects
 99      o.seek(current_position or 0)
104  return max(0, total_length - current_position)
```

**What this code does:** `prepare_body` is where a `PreparedRequest` gets its body. For a file-like `data` it goes
into the `is_stream` branch: the body **is** the file object (it'll be read when sent), and `Content-Length` is set from
`super_len(data)`. `super_len` works out "how many bytes are left to read". It notes the current position with
`tell()`, jumps to the end with `seek(0, 2)` to get the total, puts the position back, and returns total − current.

**Answer:** `tell()` is the file's current position, and `seek()` moves it. This code is careful to **put the position
back** after measuring, because a file may be partly read already.

**Next question:** sending reads the file. Where is the position after the first send?

**Say:** "`tell` is the position and `seek` moves it. This code knows to put the position back for partially read files."

## Pause 4: Where is the file's position after sending?
**Where we are:** still paused at `send 597` (click that frame in CALL STACK if you wandered off).

**Question:** does sending leave the file at the end? If it does, a resend from the same object would read nothing.

**Get there:**
1. WATCH → **+** → `request.body.tell()`. **Why:** `tell()` is what `super_len` uses to read the position, and it
   only reports, so it's safe. (`read()` would move the position, so never put it in Watch.)
2. F10 to step over `adapter.send`.

**What this code does:** to send a file body, the adapter **reads** the file, and reading moves the file's position
forward, just like reading a book moves your bookmark. Nothing in `send` puts it back afterwards.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Position before sending | WATCH `request.body.tell()` | from `super_len` | `0` |
| Position after sending | F10, then WATCH | stepping | **`4`**, the end of the file |

**Answer:** sending read the file to the end.

**Next question:** when the redirect resends, is it the same file, and is it still at the end?

**Say:** "Sending read the file to the end."

## Pause 5: What does the second send (the one that hangs) send?
**Question:** is the second send using the same file object, still at position 4?

**Get there:** F5. It stops at the same red dot, `send 597`, for the redirect.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Is this the redirect send? | CALL STACK | compare with Pause 2 | `send 597` / **`resolve_redirects 170`** ← new / `send 618` / … |
| Same file? | VARIABLES → `request` → `body` | in VARIABLES | `<_io.BytesIO ...>` at the **same address** |
| Promised length | VARIABLES → `headers` | in VARIABLES | `Content-Length '4'` |
| Position | WATCH `request.body.tell()` | set in Pause 4 | `4` |
| What does reading from the end give? | `f = io.BytesIO(b'test'); f.read(); f.read()` | a throwaway copy, so the real body doesn't move | `b''` |

**Answer:** it's the same file, still at the end. We promise 4 bytes and send `b''`, so the server waits for bytes that
never come, until the timeout. That matches the ReadTimeout.

**Next question:** who handed the redirect this used-up file without rewinding it?

**Say:** "Same file, still at the end. We promise 4 bytes and send nothing, so the server waits until the timeout."

## Pause 6: Who passed the used-up file to the redirect? (read backwards)
**Where we are:** the redirect request has the same file object at position 4.

**Question:** where does the redirect's request come from, and does anything rewind its body?

**Get there:**
1. Click the `resolve_redirects 170` frame in CALL STACK. It's on `resp = self.send(req, ...)`.
2. Read upwards to see where `req` came from:
   - `168 req = prepared_request`
   - `97 prepared_request = req.copy()`
   - line 148, `prepared_request.body = None`, only runs for **non**-307/308 redirects, so a 307 keeps the body on purpose.
3. Cmd+click `copy` to open `models.py:315`. Line `321 p.body = self.body` copies the **same file object** across,
   and nothing rewinds it.

**What this code does:** `resolve_redirects` is a loop: `while resp.is_redirect:`. Each time round it:
- makes a new request by copying the previous one (`req.copy()`)
- points it at the redirect's URL, and picks the method (`rebuild_method`). A 307 keeps `POST`.
- clears the body for normal redirects, but **keeps** it for 307/308, which by definition mean "send the same request
  again, here"
- fixes up cookies, auth and proxies, then sends it with `self.send(...)`

`copy()` builds a new `PreparedRequest` field by field. Headers and cookies get their own copies
(`self.headers.copy()`), but the body is just `p.body = self.body`, so both requests share **one** body object.

**Answer:** the redirect reuses the body object as it is. `super_len` carefully seeks back, but nothing does that
before a resend.

**Next question:** does rewinding the body before the resend fix it? I'll try it in the console before editing.

**Say:** "`super_len` carefully seeks back, but nothing rewinds the body before the redirect resends it. That's the bug."

## Pause 7: Try the fix in the console
**Question:** if I rewind the body right before the resend, does the test pass?

**Get there:** click the top `send 597` frame. The variable is called `request` there (it's `req` in `resolve_redirects`).
```
>>> request.body.seek(0)
```
Remove the breakpoints, then F5.

**Answer:** **SEEKABLE passes, PARTIAL still fails.** Check the test name on the FAILED line.

**Next question:** why doesn't `seek(0)` fix the second test?

## Pause 8: Is `seek(0)` right? The second test says no
**Question:** what position does the PARTIAL test need?

**Get there:** Cmd+click the PARTIAL test's line in its traceback, and read it:
```python
184  data = io.BytesIO(b'hello world')
185  data.read(len("hello"))
190  assert r.json()['data'] == ' world'
```
Keep the red dot at `sessions.py:597`, and **right-click the ▶ next to `def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE` → Debug Test**.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Position at the first send | WATCH `request.body.tell()` | same Watch | **5** (the test read `hello` first) |
| Promised length | VARIABLES → `headers` | in VARIABLES | `'6'`, i.e. ` world` |
| Position at the second send | F5, WATCH | stepping | **11** |
| The right rewind | `request.body.seek(5)`, then F5 | the position at the first send | the test passes |

**Answer:** the right position is wherever the file was **when the request was prepared**: 0 in one test, 5 in the
other. `super_len` reads that position and then throws it away.

**Say:** "The right position is wherever the file was when the request was prepared. So I need to record it when the
body is set, and seek back to it before resending."

---

## How the code works (what the investigation taught us)
**The path:**
1. **`requests.post(url, data=...)`** → `Session.request` builds a `PreparedRequest`, a request with everything
   ready to send (from the traceback: `api.py:110` → `sessions.py:476`).
2. **`PreparedRequest.prepare_body`** (Pause 3) sets the body. For a string, the body is the bytes. For a **file**, the
   body is the file object itself, read later when sending. `Content-Length` comes from `super_len`, which uses
   `tell()`/`seek()` to count the bytes left from the current position, and then puts the position back.
3. **`Session.send`** → **`adapter.send`** (Pause 1, 4) sends it. Sending a file body **reads** it, which moves its
   position to the end.
4. **`resolve_redirects`** (Pause 6) runs if the response is a redirect. It copies the request (`copy()`, which shares
   the same body object), keeps the body and `POST` for a 307, and calls `send` again.

**What should happen for this test:** the 307 means "POST the same thing to this other URL". So the second `send`
should send the same 4 bytes, `test`, and the server echoes them back in `r.json()['data']`.

**Where it goes off:** between steps 3 and 4. The file was read to the end by the first send, and nothing moves it
back before step 4 sends it again. A **string** body has no position, so the string test passes.

**Say:** "requests prepares a request once. For a file body it keeps the file object and measures its length from the
current position. Sending reads the file. On a 307, `resolve_redirects` copies the request, keeping the same file
object as the body, and sends it again. So everything depends on the file being at the right position when it's resent."

## The bug, explained
**In one sentence:** when a 307 redirect resends a POST whose body is a file, requests reuses the **same file
object**, but sending already read it to the end. So the second request promises 4 bytes and sends 0, and the
server waits until it times out.

**Connecting the pieces:**
1. **Symptom:** `ReadTimeout`. The traceback shows `send → resolve_redirects → send`, so it's the **second** POST,
   after the 307, that hangs.
2. **Step 2:** the only difference from the passing test is `data='test'` vs `data=io.BytesIO(b'test')`. So it's about
   **file** bodies. A string can be sent any number of times, but a file has a read position.
3. **Pause 2–3:** the body *is* the caller's file (`body = data`), and `Content-Length: 4` came from `super_len`, which
   uses `tell()`/`seek()` and carefully **puts the position back** after measuring.
4. **Pause 4:** a Watch on `request.body.tell()` went `0 → 4` over the first send. Sending reads the file to the end.
5. **Pause 5:** the redirect send has the **same** BytesIO (same address), still at `4`. Reading from there gives `b''`.
   The header still says 4, so the server waits for 4 bytes that never come → timeout.
6. **Pause 6:** `resolve_redirects` builds the new request with `req.copy()`, and `copy()` does `p.body = self.body`,
   the same object, never rewound. For 307/308 the body is kept on purpose (line 148 only clears it for other codes).
7. **Pause 7–8:** `seek(0)` fixes SEEKABLE but not PARTIAL. There the file was at position **5** when the request was
   made, so rewinding to 0 would resend `hello world` instead of ` world`.

**Why this is the problem:** nothing *wrong* runs. A step is **missing**. requests already knows a file's
position matters (`super_len` saves and restores it), but nothing remembers where the body started, and nothing
rewinds it before a redirect resends it.
| | position at first send | after first send | at the resend (bug) | should be |
|---|---|---|---|---|
| SEEKABLE | 0 | 4 | 4 → sends `b''` | 0 → sends `test` |
| PARTIAL | 5 | 11 | 11 → sends `b''` | 5 → sends ` world` |

**Say:** "The redirect resends the same file object, but the first send already read it to the end, so the second
request has an empty body while still promising 4 bytes, and the server waits. I can't just rewind to 0, because the
partial test starts mid-file. I need to remember where the body started when the request was prepared, and seek
back there before resending."

## The fix: build it outward, and let each error point to the next line
| Order | Where | Code | How you knew |
|---|---|---|---|
| 1 | `sessions.py` `resolve_redirects`, after `168 req = prepared_request` | `if req.body is not None and req._body_position is not None: req.body.seek(req._body_position)` | Pause 5: the position is wrong right before the resend |
| 2 | `models.py` `prepare_body`, inside `if is_stream:` after `448 body = data` | `if hasattr(body, 'tell'): self._body_position = body.tell()` | Error: `'PreparedRequest' object has no attribute '_body_position'`. Record it where the body is set (Pause 3) |
| 3 | `models.py` `copy()`, before `return p` | `p._body_position = self._body_position` | Same error again. `req` is a **copy**, and Pause 6 showed `copy` copies fields one by one |
| 4 | `models.py` **`PreparedRequest.__init__`** (Cmd+Shift+F `class PreparedRequest`, the name from the error, then its `__init__`, after `self.hooks = default_hooks()`) | `self._body_position = None` | New error in `copy()` for non-file bodies (36 failures). Every request needs a default |

⚠️ `models.py` has two `__init__` methods: one in `Request` and one in `PreparedRequest`. The error says
**`'PreparedRequest' object`**, so the default goes in that one.

### The fix, explained
It's 4 small pieces, and each one exists for one reason. Together they **remember** the start position, **carry** it to
the redirect's copy of the request, and **restore** it before resending.

**What each part does:**
1. **Restore (`sessions.py`, `resolve_redirects`):**
   `if req.body is not None and req._body_position is not None: req.body.seek(req._body_position)`.
   Right before the redirect resends, move the file back to where it started.
   - `req.body is not None`: some redirects clear the body (line 148), so there's nothing to rewind.
   - `req._body_position is not None`: only file bodies have a position. A string body has nothing to seek.
2. **Remember (`models.py`, `prepare_body`):** `if hasattr(body, 'tell'): self._body_position = body.tell()`.
   Record the position at the moment the body is set, before anything reads it (0 in SEEKABLE, 5 in PARTIAL).
   `hasattr(body, 'tell')` is the same check `super_len` uses to decide "is this a file?".
3. **Carry (`models.py`, `copy`):** `p._body_position = self._body_position`. The redirect works on a **copy** of
   the request (Pause 6), and `copy()` copies fields one by one, so a new field has to be copied explicitly or the copy
   won't have it.
4. **Default (`PreparedRequest.__init__`):** `self._body_position = None`. Requests with a string or no body never run
   step 2, so `copy()` would crash reading a field that doesn't exist. `None` means "no position to restore", and step 1
   checks for it.

**Why the order in the table above:** write the restore line first, because that's where Pause 5 showed the problem.
Then run the tests and let each `AttributeError` tell you which piece is still missing.

**Before vs after** (the body the redirect actually sends):
| test | before | after |
|---|---|---|
| SEEKABLE (`BytesIO(b'test')`) | `b''` → timeout ❌ | `test` ✅ |
| PARTIAL (`'hello world'`, read 5 first) | `b''` → timeout ❌ | ` world` ✅ (`seek(0)` would give `hello world` ❌) |

**What it doesn't change:** string and bytes bodies never get a position (`None`), so step 1 skips them. Non-307/308
redirects still drop the body as before. A first send behaves exactly as it did.

## Prove it
Put a red dot on the new `req.body.seek(...)` line. `req.body.tell()` is 4, F10, and now it's 0. Remove the breakpoints and
run the file: both 307 tests pass and nothing else fails.

## Summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | (setup) | traceback `sessions.py:597`, then Debug Test on SEEKABLE | — | — |
| 2 | What's in the first send? | stopped at 597 | body = BytesIO, Content-Length 4 | how is a file measured? |
| 3 | How are file bodies handled? | Cmd+Shift+F `Content-Length` → Cmd+click `super_len` | `tell`/`seek`, and it puts the position back | where is the position after sending? |
| 4 | Position after sending? | WATCH `tell()`, F10 | 0 → 4 | what does the resend send? |
| 5 | What does the second send send? | F5 | same file at position 4, reads `b''` | who passed it on? |
| 6 | Who passed it on? | Call Stack `resolve_redirects` → read up → Cmd+click `copy` | `copy` reuses the file, never rewinds | does a rewind fix it? |
| 7 | Does `seek(0)` fix it? | console | SEEKABLE passes, PARTIAL fails | why not PARTIAL? |
| 8 | What position does PARTIAL need? | Debug Test on PARTIAL, same 597 dot | 5, the position when prepared | record it, seek back |

## Spoken summary
"Both tests time out on the second POST after a 307. At the first send, the body was a BytesIO with Content-Length 4.
Following Content-Length to `super_len` taught me `tell`/`seek`, and that partially read files must be put back. A Watch on
`tell()` showed the send left the file at the end, and the redirect resent the same object from there, so nothing was sent.
I record the position when the body is prepared, copy it in `copy()`, and seek back before the redirect resends."
