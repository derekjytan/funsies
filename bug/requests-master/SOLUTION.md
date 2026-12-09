# requests bug squash: walkthrough and solution

One planted bug, **2 failing tests**: a file-like request body isn't rewound before a 307 redirect resends it.
Everything below is real output from the original code, and line numbers match this folder.

> **State of this folder:** the bug is in place (`2 failed, 211 passed` in `tests/test_requests.py`), ready to practise.
> The fixed version, with `BUG FIX part 1–4 of 4` notes at each fix site, is in git commit `dfef2ef`.

The flow follows [../README.md](../README.md):
- **every pause starts with a question** and says why we're asking it
- every expression says where it came from
- no Ctrl+G
- every pause has **Understand the code (show how you know)**: each fact comes with what you read, clicked or saw
  that tells you it. Each bug has **How the code works** (built only from those facts) before **The bug, explained**
  and **The fix, explained**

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

**Understand the code (show how you know):** I read `send` around the red dot:
| I read / click / see | So I know |
|---|---|
| Its docstring: *"Send a given PreparedRequest."* VARIABLES → `request` shows `<PreparedRequest [POST]>`. Cmd+Shift+F `class PreparedRequest` (the name on screen; a docstring isn't clickable): *"containing the exact bytes that will be sent to the server"* | `send` takes a request that's fully built, body included |
| A few lines up: `adapter = self.get_adapter(url=request.url)`. Cmd+click `get_adapter`: *"Returns the appropriate connection adapter for the given URL"* | The adapter is what talks to the network |
| The red-dot line: `r = adapter.send(request, **kwargs)`. Cmd+click `send` probably does nothing (or opens the empty `BaseAdapter.send`), because the editor can't tell `adapter`'s type. So **F11** on this line (I'm paused on it): it opens `HTTPAdapter.send`, *"Sends PreparedRequest object. Returns Response object."* Shift+F11 to come back | This line actually sends the request and gets the response back in `r` |
| Below the red dot: `gen = self.resolve_redirects(r, request, **kwargs)`, then `history = [resp for resp in gen]` | After every send it hands the response to `resolve_redirects` |
| Cmd+click `resolve_redirects`: docstring *"Receives a Response. Returns a generator of Responses"*, and its loop `while resp.is_redirect:` | If the response is a redirect, it sends again from inside there. **That's the `send` → `resolve_redirects` → `send` from the traceback** |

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
3. Cmd+click `super_len` to open `utils.py`. **Why:** `Content-Length` comes from `length`, and `length` comes from
   `super_len(data)`, so that's how a file gets measured.

   **Say:** "The header comes from `length`, which comes from `super_len`. I'll Cmd+click it to see how it measures a file."
```python
 79  if hasattr(o, 'tell'):
 81      current_position = o.tell()
 ...       o.seek(0, 2); total_length = o.tell()
 97      # seek back to current position to support
 98      # partially read file-like objects
 99      o.seek(current_position or 0)
104  return max(0, total_length - current_position)
```

**Understand the code (show how you know):** I read the function the `Content-Length` hit is in, from the top:
| I read / click / see | So I know |
|---|---|
| The function name and docstring: `prepare_body`, *"Prepares the given HTTP body data."* | This is where a request gets its body |
| `is_stream = all([hasattr(data, '__iter__'), not isinstance(data, (basestring, list, tuple, Mapping))])` | A "stream" is anything you can iterate that isn't a string, list, tuple or dict. A `BytesIO` file qualifies |
| `if is_stream:` → `body = data` | For a stream, the body **is** the caller's file object, not a copy of its bytes |
| `length = super_len(data)`, and below it `Content-Length` is set from `length` | The promised length comes from `super_len` |
| Cmd+click `super_len`: `current_position = o.tell()`, then `o.seek(0, 2)` and `total_length = o.tell()` | `tell()` reports where the file is. `seek(0, 2)` jumps to the end, so `tell()` there gives the total size |
| The comment *"seek back to current position to support partially read file-like objects"* → `o.seek(current_position or 0)` | After measuring, it **puts the position back**. The authors knew a file can be part-read |
| `return max(0, total_length - current_position)` | The length is "bytes left from the current position". That's why the test's `'test'` gives 4 |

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

**Understand the code (show how you know):**
| I read / click / see | So I know |
|---|---|
| In `HTTPAdapter.send` (reached with F11 in Pause 1, since Cmd+click can't type `adapter`), scroll down: `conn.urlopen(..., body=request.body, ...)` | The file object itself is handed to the network library, which has to read it to send it |
| What `super_len` taught me in Pause 3: reading position comes from `tell()` | If sending reads the file, `tell()` should go up. The Watch below checks that |
| The lines after `adapter.send` in `Session.send`: timing, hooks, cookies, `resolve_redirects`. No `seek` anywhere | Nothing in `send` puts the position back afterwards |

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
3. Open `copy`. **Reminder: Cmd+click on `req.copy()` does nothing here**, because `req` is a parameter with no type
   the editor knows. Step in instead:
   - Click just left of the line number on `97 prepared_request = req.copy()`. A red dot appears.
   - Restart **Debug Test** (line 97 has already run, so you need a fresh run to stop on it). If an earlier red dot
     stops first, press F5 (Continue) until you're on line 97.
   - Press **F11** (fn+F11). The debugger opens `copy` in `models.py` for you.
   - Say: "Cmd+click can't tell what type `req` is, so I'll step into `copy` instead."
   - Fallback: VARIABLES shows `req` is a `PreparedRequest`, so Cmd+Shift+F `def copy` and pick the hit in `models.py`
     (`models.py:315`), the one inside `class PreparedRequest`.

   Inside `copy`, line `321 p.body = self.body` copies the **same file object** across, and nothing rewinds it.

**Understand the code (show how you know):** I read `resolve_redirects` from the top, in the frame I clicked:
| I read / click / see | So I know |
|---|---|
| `while resp.is_redirect:` → `prepared_request = req.copy()` | Each redirect starts by copying the previous request |
| `self.rebuild_method(prepared_request, resp)`. Cmd+click: *"When being redirected we may want to change the method of the request"*. It switches to `GET` only for `see_other` (303), `found` (302), and `moved` (301) with a POST | None of those is a 307, so **a 307 keeps `POST`** |
| `if resp.status_code not in (codes.temporary_redirect, codes.permanent_redirect):` → `prepared_request.body = None` | Normal redirects drop the body. A **307/308 keeps it**, on purpose: those mean "send the same request again, here" |
| Further down: `req = prepared_request`, then `resp = self.send(req, ...)` (the frame I'm in) | The copy is what gets sent |
| Open `copy`. Cmd+click does nothing (`req` has no type the editor knows), so: red dot on `97 prepared_request = req.copy()`, restart Debug Test, F11 (step 3 above). It does `p.headers = self.headers.copy()`, `p._cookies = _copy_cookie_jar(...)`, but `p.body = self.body` | Headers and cookies get their own copies. The body doesn't: **both requests share one file object** |
| VARIABLES → `req` → `body` here, compared with Pause 2 | The same `<_io.BytesIO ...>` address, so it really is the same object |

**Answer:** the redirect reuses the body object as it is. `super_len` carefully seeks back, but nothing does that
before a resend.

**Next question:** does rewinding the body before the resend fix it? I'll try it in the console before editing.

**Say:** "`super_len` carefully seeks back, but nothing rewinds the body before the redirect resends it. That's the bug."

## Pause 7: Try the fix in the console
**Question:** if I rewind the body right before the resend, does the test pass?

**Get there (SEEKABLE, the test you've been debugging):**
1. From inside `copy` (Pause 6), press **F5**. It stops at the red dot `send 597` again. Check the CALL STACK has
   **`resolve_redirects 170`** under it, so this is the redirect's send (the one that hangs). WATCH `request.body.tell()` shows `4`.
2. Click the top `send 597` frame. The variable is called `request` there (it's `req` in `resolve_redirects`).
3. In the DEBUG CONSOLE type:
   ```
   >>> request.body.seek(0)
   0
   ```
   **Why:** `seek` is what `super_len` used to put the position back (Pause 3), and `0` is where the file was at the
   first send (Pause 4's Watch). WATCH `request.body.tell()` now shows `0`.
4. **Turn the breakpoints off without deleting them**: Run and Debug (Cmd+Shift+D) → **BREAKPOINTS** section → click
   the **Toggle Activate Breakpoints** button (circle with a slash) at the top of that section. The red dots go grey.
   **Why:** with them on, F5 would keep stopping; you'll want them back for the second test, so don't delete them.
5. Press **F5** to let the test run to the end.
6. Result: the test passes (green ✓ next to the test, and **TEST RESULTS** shows it passed). No ReadTimeout.
   Say: "Rewinding before the resend fixes this test. Before I edit code, I'll check the other failing test."

**Then try the same thing on PARTIAL** (the other FAILED test from Step 0):
1. Turn the breakpoints back on: click **Toggle Activate Breakpoints** again. The dots go red.
2. Right-click the ▶ next to `def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE` → **Debug Test**.
3. Press **F5** until it stops at `send 597` with **`resolve_redirects 170`** in the CALL STACK (it stops at the first
   send and at line 97 on the way). WATCH `request.body.tell()` shows `11`.
4. Click the `send 597` frame, then in the DEBUG CONSOLE `>>> request.body.seek(0)`, the same fix as before.
5. Toggle the breakpoints off again, then **F5**.
6. Result: the test **fails**, and this time not with a timeout:
   ```
   >       assert r.json()['data'] == ' world'
   E       AssertionError: assert 'hello ' == ' world'
   tests/test_requests.py:190: AssertionError
   ```

**Answer:** **SEEKABLE passes, PARTIAL still fails.** With `seek(0)` the server got `'hello '`, but the test wants
`' world'`. Rewinding to the start is wrong for a file that was already partly read.

**Next question:** why doesn't `seek(0)` fix the second test?

## Pause 8: Is `seek(0)` right? The second test says no
**Question:** what position does the PARTIAL test need?

**Get there:** Cmd+click the PARTIAL test's line in its traceback, and read it:
```python
184  data = io.BytesIO(b'hello world')
185  data.read(len("hello"))
190  assert r.json()['data'] == ' world'
```
Turn the breakpoints back on (**Toggle Activate Breakpoints**), keep the red dot at `sessions.py:597`, and **right-click the ▶ next to `def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE` → Debug Test**.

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

## The fix: build it outward, and run the tests after every piece
**The plan, from Pause 8:** remember where the body started, and put it back there before the redirect resends.
That needs three things: a place to **store** the position, a moment to **record** it, and a moment to **restore** it.
Start where the problem showed up (the resend), then run the tests and let each error point to the next missing piece.
Run this after every step (it takes about 20 seconds):
```
python -m pytest tests/test_requests.py
```

### Why the name `_body_position`
It's a new field, so the name is my choice. I picked it from what's on screen:
- `super_len` (Pause 3) already holds this exact number in a variable called **`current_position`** (`current_position = o.tell()`).
  So "position" is the word this codebase uses for it.
- `body_` because it's the position of `self.body`, not of anything else on the request.
- `_` at the front because `PreparedRequest.__init__` already has `self._cookies`, an internal field set by requests
  itself, not by the user. This is the same kind of field.

Say: "I'll store it on the request as `_body_position`. `super_len` calls this number `current_position`, and the
underscore matches `_cookies`: it's internal."

### Step 1: Restore (`sessions.py`, `resolve_redirects`)
**Get there:** the `resolve_redirects 170` frame in the CALL STACK (Pause 5, 6).

**Why this file and function:** Pause 6 showed `resolve_redirects` is the only code that **resends**: `req = prepared_request`,
then `resp = self.send(req, ...)`. The first send must stay as it is, because the file is already at the caller's
position. So the rewind belongs here, not in `Session.send` or `adapter.send`, which run for every send.

**Why this exact line:** right after `168 req = prepared_request`, the last thing before `self.send(req, ...)`. By then
the 307/308 check (line 148, `prepared_request.body = None` for other codes) has already run, so `req.body` is final.

```python
            req = prepared_request

            if req.body is not None and req._body_position is not None:   # new
                req.body.seek(req._body_position)                         # new
```
- `req.body is not None`: line 148 clears the body for non-307/308 redirects, so there may be nothing to rewind.
- `req._body_position is not None`: only file bodies will have a position. A string can't be seeked.
- `seek`: what `super_len` uses to put the position back (Pause 3).

**Run:** `3 failed, 210 passed`
```
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_DATA
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE
E           AttributeError: 'PreparedRequest' object has no attribute '_body_position'
requests/sessions.py:170: AttributeError
```
**What it tells me:** expected. I read a field that nothing sets yet. The new failure, `..._POST_DATA` (the string
body), says every request that redirects with a body reaches this line, not just file ones.

### Step 2: Record (`models.py`, `prepare_body`)
**Get there:** the same place as Pause 3: Cmd+Shift+F `Content-Length` → `prepare_body` → `if is_stream:`.

**Why this file and function:** Pause 3 showed `prepare_body` is where the body is set (`self.body = body` at the
end). It runs when the request is prepared (traceback: `sessions.py:476` → `prepare`), before anything sends and
reads the file. Pause 8 said the right position is "where the file was when the request was prepared". This is that moment.

**Why inside `if is_stream:`, after `448 body = data`:** that branch is the only one where the body **is** the caller's
file (Pause 3). The `else` branch turns data into bytes or a string (`_encode_params`), which has no position.
**Why not in `super_len`:** it reads the number, but it's a helper that takes any object `o` and returns a length.
It has no request to store it on. The `PreparedRequest` is what gets carried to the redirect.

```python
        if is_stream:
            body = data

            if hasattr(body, 'tell'):                  # new
                self._body_position = body.tell()      # new
```
`hasattr(body, 'tell')` is the exact check `super_len` uses (`if hasattr(o, 'tell'):`) to decide that something has a position.

**Run:** still `3 failed, 210 passed`, with the **same** error at `sessions.py:170`, even for SEEKABLE, whose file
body did just get a position.
**What it tells me:** the request at line 170 isn't the one `prepare_body` set up. Pause 6 showed why: line 170
uses `req = prepared_request`, which is `req.copy()`, and `copy` copies fields one by one.

### Step 3: Carry (`models.py`, `copy`)
**Get there:** the same as Pause 6 (red dot on `97 prepared_request = req.copy()`, F11).

**Why this function and line:** `copy` builds a new `PreparedRequest` and copies each field by hand (`p.method`,
`p.url`, `p.headers`, `p._cookies`, `p.body`, `p.hooks`). A new field has to be added to that list, or the copy
won't have it. Put it with the others, before `return p`.

```python
        p.hooks = self.hooks
        p._body_position = self._body_position         # new
        return p
```

**Run:** `36 failed, 177 passed`. **Both SEEKABLE tests pass now**, but 36 others break, for example
`test_prepared_copy[None]` and `test_requests_are_updated_each_time`:
```
E       AttributeError: 'PreparedRequest' object has no attribute '_body_position'
requests/models.py:323: AttributeError
```
**What it tells me:** the error moved into `copy` itself (`models.py:323`, the line I just added). These are
requests with no file body (GETs that redirect, and `test_prepared_copy`, which copies directly). Step 2 only
sets the field for file bodies, so every other request has no such field at all.

### Step 4: Default (`models.py`, `PreparedRequest.__init__`)
**Get there:** the error says **`'PreparedRequest' object`**, so Cmd+Shift+F `class PreparedRequest` and scroll to its `__init__`.
⚠️ `models.py` has two `__init__` methods, one in `Request` and one in `PreparedRequest`. Use the one under `class PreparedRequest`.

**Why here:** `__init__` is where every field gets its starting value. It's a list of `self.method = None`,
`self.url = None`, `self._cookies = None`, `self.body = None`, `self.hooks = default_hooks()`. Every
`PreparedRequest`, including the one `copy` makes, runs it. So a default here means the field always exists.
`None` means "no position to restore", which is exactly what Step 1 checks for.

```python
        self.hooks = default_hooks()
        self._body_position = None                     # new
```

**Run:** `213 passed, 5 skipped, 1 xpassed`. No failures.

**Say:** "I added the restore line first, where the bug showed up, and let the errors guide me. Then I recorded the
position where the body is set, copied it in `copy` because redirects work on a copy, and gave it a default in
`__init__` so every request has it."

### The fix, explained
Together the 4 pieces **remember** the start position (Step 2), **carry** it to the redirect's copy (Step 3), make
sure every request has it (Step 4), and **restore** it right before resending (Step 1).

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
| 6 | Who passed it on? | Call Stack `resolve_redirects` → read up → red dot on `req.copy()`, F11 into `copy` | `copy` reuses the file, never rewinds | does a rewind fix it? |
| 7 | Does `seek(0)` fix it? | redirect `send 597` → console `request.body.seek(0)` → breakpoints off → F5, on each test | SEEKABLE passes, PARTIAL fails | why not PARTIAL? |
| 8 | What position does PARTIAL need? | Debug Test on PARTIAL, same 597 dot | 5, the position when prepared | record it, seek back |

## Spoken summary
"Both tests time out on the second POST after a 307. At the first send, the body was a BytesIO with Content-Length 4.
Following Content-Length to `super_len` taught me `tell`/`seek`, and that partially read files must be put back. A Watch on
`tell()` showed the send left the file at the end, and the redirect resent the same object from there, so nothing was sent.
I record the position when the body is prepared, copy it in `copy()`, and seek back before the redirect resends."
