# Integration round

You get a problem statement (README / parts), some data files and/or an HTTP API, and
you write code that solves it **part by part**. Each new part is revealed after the last
one works.

Practice projects here: [request-replay/](request-replay/), [bikemap/](bikemap/),
[packetpost/](packetpost/), [packetpost-2/](packetpost-2/),
[reconciliation/](reconciliation/), [datalake/](datalake/), [best-deal-in-town/](best-deal-in-town/).

> Reminder (see [root README](../README.md)): in the interview you open only the cloned
> project and follow its setup. There are no custom launch configs. To debug a script:
> open it → Run and Debug → **Python Debugger: Debug Python File**. Use paths relative to the
> project root.

Each project folder has a `SOLUTION.md`: a walkthrough of how a person would solve it
live (what to read, what to try first, what the real output was, the code, and why).

| Project | Guide | Notes |
|---|---|---|
| request-replay | [SOLUTION.md](request-replay/SOLUTION.md) | **Includes the debugging part** (customer-charges log) |
| datalake | [SOLUTION.md](datalake/SOLUTION.md) | Rebuilt from prompt screenshots; **our own mock server** (FastAPI, `/docs`), real repo not available. Pass = Part 5 |
| packetpost-2 | [SOLUTION.md](packetpost-2/SOLUTION.md) | Print errors first, then handle 409/410/429; batch variant |
| packetpost | [SOLUTION.md](packetpost/SOLUTION.md) | Smaller version; 409 recovery bonus |
| reconciliation | [SOLUTION.md](reconciliation/SOLUTION.md) | Fixed-width files; disputes found by printing the leftover |
| bikemap | [SOLUTION.md](bikemap/SOLUTION.md) | Includes Part 5 (speed colors) from issue5.pdf |
| best-deal-in-town | [SOLUTION.md](best-deal-in-town/SOLUTION.md) | Parts 1–2 from the **real issue text** (#1, #5); 3–4 titles only. Not run live (no token); checked against a local fake |

## ⚠️ The code file starts blank

In the interview you get the prompt, the docs and the data. **No starter code**: no `BASE_URL`,
no token variable, no session, no imports. Even if a practice copy here has a starter, the guides
assume it doesn't. **Exception: [best-deal-in-town](best-deal-in-town/SOLUTION.md)** ships a `python/main.py` starter
(`BASE_URL`, `TOKEN`, `def main()`): run it once, then build inside `main()`. Write the top of the file yourself, and say where each value came from:

```python
import os
import requests

BASE_URL = "..."                     # copied from the README / API doc / issue: say which
TOKEN = os.environ["..._TOKEN"]      # the env var the README tells you to export (or the token the interviewer pastes)
HEADERS = {"Authorization": f"Bearer {TOKEN}"}   # the API doc says every request needs this header

response = requests.get(BASE_URL + "/...", headers=HEADERS)   # pass headers=HEADERS on every call
```
Then make **one** request and print the status code (and the body) before Part 1. That proves
the URL and the token work, and shows you the real response shape.

**Say:** "The file's empty, so I'll set up the base URL and auth from the API doc, then make one
request to check the token before I build anything."

Add other imports (`json`, `csv`, `time`, …) when a part first needs them.

## The flow for every part

0. **Before Part 1: write the top of the file** (see above) and check it with one request.
1. **Understand.** Read the prompt and open the data file or API docs. Say back what the
   input is, what the output should be, and what's ambiguous. Ask the interviewer about anything ambiguous.
2. **Plan out loud.** A few steps: load → loop → do the thing → print/check.
   - **Check what you're unsure of before you use it.** Units, types and formats: what a function returns (e.g.
     `time.time()` is *seconds* as a *float*, but the doc may want milliseconds), how to zero-pad (`f"{n:022d}"`),
     what a header or field holds. **Google it** (each SOLUTION.md has a "Google it" table with the exact
     search to type), then try one tiny example in a `python3` terminal and compare it with the prompt or an
     example file. Say what you found. Never assume a unit.
     Example: [reconciliation Part 2(a)](reconciliation/SOLUTION.md).
3. **Code it simply.** Write what you'd type live: one loop, plain names, no helpers or error
   handling unless the part asks for it. Write **only what this part needs**, not later parts.
4. **Run it and check the output** against the expected result in the prompt.
5. **Next part.** Extend the same code. Don't rewrite it.
   Every guide shows the **whole file** for each part: `# NEW` marks lines added in that part, `# CHANGED` marks
   lines edited from the last part. Ask the agent for the full file in the same format, so you never have to work out
   where a snippet goes.

## ⚠️ Debugging is part of the integration round: request-replay

Integration isn't only writing code. In **request-replay** the interviewer makes it break
on purpose, and you must debug it the same way as in the bug round (see [bug/README.md](../bug/README.md)):
breakpoints, Call Stack, Variables, Watch, no guessing, no prints.

### request-replay flow
Code: [request-replay/python/](request-replay/python/)
([part1.py](request-replay/python/part1.py), [part2.py](request-replay/python/part2.py)).

1. **Part 1: write the replayer against `requestlog-charges.json`.** For each entry, send the
   logged request to `https://{Host}{url}` with its method, headers and body. Compare **only the
   status code** with the logged `response.code`, because IDs and timestamps vary. Every request is Expected.
2. **Interviewer: "now run the same code on `requestlog-customer-charges.json`."**
   Change only the filename. Some requests now print **Unexpected** (4xx instead of 200).
3. **Debug it, don't guess.**
   - Set a conditional breakpoint inside the loop on the first failing index (e.g. `i == 2`).
   - Look at the logged request body in Variables: `customer=cus_7aOW...`. The real response says *no such customer*.
   - Look at where that ID came from: request 0's logged response body has `id: cus_7aOW...`.
   - Change the breakpoint to `i == 0`. Put both IDs in Watch: `response.json()['id']` (ours) and
     `json.loads(d['response']['body'])['id']` (the file's). They're **different**.
   - Conclusion: request 0 created a **new** customer with a new ID. Request 2 still sends the
     **old** ID from the file, which doesn't exist on our account. The `ch_...` / `re_...` IDs in
     the URLs of the later requests fail the same way.
   - Keep a running NOTES comment block, filled in at each pause. Copy IDs from Watch rather than
     retyping them, so the fix visibly comes from the evidence. Spoken lines state only what you
     saw in this session.
4. **Part 2: fix it in code.** Keep an `id_map` of the file's ID → our ID.
   - After each response, map `get_id(logged body)` → `get_id(real body)`.
   - Before each request, swap any mapped IDs in the URL and body.
   - This works because the log is in order: an ID is always created before it's used.
   - Rerun on both files. Every request should now be Expected.
