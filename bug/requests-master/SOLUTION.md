# requests bug squash: walkthrough and solution

One planted bug, **2 failing tests**. A file-like request body isn't rewound before a 307 redirect
resends it. Everything below is real output from the original code (commit `796f420`, bug in). Line
numbers refer to that original code. This folder now has the fix, so the suite shows `391 passed`. The four
fix sites are commented as `BUG FIX part 1–4 of 4`. Part 1 in `sessions.py` has the full story.
The flow follows [../README.md](../README.md) and is the one you practised and approved.

## Setup (interview: a fresh clone opened on its own)
⚠️ **Use Python 3.10, not 3.12.** `requirements.txt` pins old packages (Flask 0.10.1, Werkzeug 0.11, pytest-httpbin 0.2).
On 3.12 they install, but pytest crashes on startup with `AttributeError: __spec__` (checked 2026-12-03).
```bash
python3.10 -m venv venv && source venv/bin/activate      # or ~/miniforge3/bin/python3 (3.10.14)
pip install -r requirements.txt && pip install -e .
python -m pytest tests/test_requests.py -p no:cacheprovider
```
Debug with **Python: Debug Current Test File** (it runs the whole file, so the first breakpoint goes
inside the failing test). Fallback: `python -m pytest <node id> --pdb`.

---

## Step 0: Run the suite
```
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE
FAILED tests/test_requests.py::TestRequests::test_HTTP_307_ALLOW_REDIRECT_POST_WITH_PARTIAL_SEEKABLE
```
**Say:** "Two failures with the same prefix, so probably one bug. I'll start with the simpler one, SEEKABLE."

## Step 1: Read the traceback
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
- **Bottom line:** a timeout, not a crash. The server never answered.
- **`send` appears twice**: `send` (618) → `resolve_redirects` (170) → `send` (597). The request that hung is the
  **second** one, which follows the redirect.

**Say:** "The first POST got a 307, and requests followed it with a second POST, which hung. `sessions.py:597` is the
last requests line before the adapter, so I'll inspect the request there."

## Step 2: Read the test
```python
168  def test_HTTP_307_ALLOW_REDIRECT_POST_DATA(self, httpbin):        # passes
169      r = requests.post(httpbin('redirect-to'), data='test', ...)
175  def test_HTTP_307_ALLOW_REDIRECT_POST_WITH_SEEKABLE(self, httpbin):
177      r = requests.post(httpbin('redirect-to'), data=io.BytesIO(b'test'), ...)
181      assert r.json()['data'] == byte_str.decode('utf-8')
```
**Say:** "The only difference from the passing test above it is a string vs a **file object**. So the bug is about resending a file body."

---

## Pause 1: Stop inside the failing test
**Do:** Cmd+click `tests/test_requests.py:177` in the terminal traceback, then click left of that line (a red dot
appears). Cmd+Shift+D → **Python: Debug Current Test File** → ▶.
Once paused there, go back to the terminal and Cmd+click **`requests/sessions.py:597`** in the same traceback. It's the
second `send`, the last requests line before the adapter. It opens on `r = adapter.send(request, **kwargs)`, so add a
red dot there. Then F5.

**Say:** "I break in the test first, so the shared `send` breakpoint doesn't stop for other tests."

## Pause 2a: The first send
**You see:**
```
CALL STACK   send sessions.py 597 / request 476 / ... / test_..._SEEKABLE 177   (no resolve_redirects)
VARIABLES    request.body = <_io.BytesIO ...>, headers 'Content-Length': '4', url '.../redirect-to?...'
```
**Say:** "This is the first send. The body is the file, and Content-Length is 4. How does it get a length from a file?"

**Do:** Cmd+Shift+F `Content-Length` → `models.py:454`. Just above it: `443 length = super_len(data)` and
`448 body = data`. Cmd+click `super_len` to open `utils.py`:
```python
 79  if hasattr(o, 'tell'):
 81      current_position = o.tell()
 ...       o.seek(0, 2); total_length = o.tell()
 97      # seek back to current position to support
 98      # partially read file-like objects
 99      o.seek(current_position or 0)
104  return max(0, total_length - current_position)
```
**Say:** "`tell` is the position and `seek` moves it. This code knows to **put the position back** for partially read files. Line 448 shows the body is the caller's file object itself."

**Do:** WATCH → **+** → `request.body.tell()` gives `0`. F10 (step over the send) and it gives **`4`**.
**Say:** "Sending read the file to the end." (`tell()` is safe in Watch. `read()` would move the position, so don't put it there.)

## Pause 2b: The second send (the one that hangs)
**Do:** F5.
```
CALL STACK   send 597 / resolve_redirects 170 ← new / send 618 / ...
VARIABLES    request.body = <_io.BytesIO ...> (same address), Content-Length '4', url '.../post'
WATCH        request.body.tell(): 4
```
**DEBUG CONSOLE** (on a throwaway object, so the real body doesn't move):
```
>>> f = io.BytesIO(b'test'); f.read(); f.read()
b''
```
**Say:** "Same file, still at the end. We promise 4 bytes and send `b''`, so the server waits until the timeout. That matches the ReadTimeout."

## Pause 3: Who handed over the used-up file? (read backwards)
**Do:** click the `resolve_redirects 170` frame. `170 resp = self.send(req, ...)`, and reading up:
`168 req = prepared_request`, then `97 prepared_request = req.copy()`. Line 148, `prepared_request.body = None`,
only runs for non-307/308 redirects, so a 307 keeps the body on purpose.
Cmd+click `copy` to open `models.py:315`. `321 p.body = self.body` is the **same file object**, never rewound.

**Say:** "`super_len` carefully seeks back, but nothing rewinds the body before the redirect resends it. That's the bug."

## Pause 4: Try the fix in the console
**Do:** click the top `send 597` frame (the variable is `request` there, and `req` in `resolve_redirects`):
```
>>> request.body.seek(0)
```
Remove the breakpoints, then F5. **SEEKABLE passes, PARTIAL still fails.** Check the test name on the FAILED line.

## Pause 5: Is `seek(0)` right? The second test says no
```python
184  data = io.BytesIO(b'hello world')
185  data.read(len("hello"))
190  assert r.json()['data'] == ' world'
```
Break at 186, then 597 again. First send: `tell()` is **5** and Content-Length is `'6'`. Second send: `tell()` is **11**.
`request.body.seek(5)`, then F5, and it passes.

**Say:** "The right position is wherever the file was **when the request was prepared**: 0 in one test, 5 in the other.
`super_len` computes it and throws it away. So I need to record it when the body is set and seek back to it before resending."

---

## The fix: build it outward, and let each error point to the next line
| Order | Where | Code | How you knew |
|---|---|---|---|
| 1 | `sessions.py` `resolve_redirects`, after `168 req = prepared_request` | `if req.body is not None and req._body_position is not None: req.body.seek(req._body_position)` | Pause 2b: the position is wrong right before the resend |
| 2 | `models.py` `prepare_body`, inside `if is_stream:` after `448 body = data` | `if hasattr(body, 'tell'): self._body_position = body.tell()` | Error: `'PreparedRequest' object has no attribute '_body_position'`. Record it where the body is set |
| 3 | `models.py` `copy()`, before `return p` | `p._body_position = self._body_position` | Same error again. `req` is a **copy**, and Pause 3 showed `copy` copies fields one by one |
| 4 | `models.py` **`PreparedRequest.__init__`** (Cmd+Shift+F `class PreparedRequest`, the name from the error, then its `__init__`, after `self.hooks = default_hooks()`) | `self._body_position = None` | New error in `copy()` for non-file bodies (36 failures). Every request needs a default |

⚠️ `models.py` has two `__init__` methods: one in `Request` and one in `PreparedRequest`. The error says
**`'PreparedRequest' object`**, so the default goes in that one.

**Why it works:** the position is saved when the body is prepared (0 or 5), carried through `copy()`, and restored right
before the resend. So the redirect sends `test` / ` world` again. `seek(0)` alone would resend `hello world` in the partial test.

## Prove it
Breakpoint on the new `req.body.seek(...)` line: `req.body.tell()` is 4, F10, now 0. Remove the breakpoints and run the file:
both 307 tests pass and nothing else fails.

## Spoken summary
"Both tests time out on the second POST after a 307. At the first send the body was a BytesIO with Content-Length 4.
Following Content-Length to `super_len` taught me `tell`/`seek` and that partially read files must be put back. A Watch on
`tell()` showed the send left the file at the end, and the redirect resent the same object from there, so nothing was sent.
I record the position when the body is prepared, copy it in `copy()`, and seek back before the redirect resends."
