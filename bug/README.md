# Bug squash round

A real open-source Python codebase with planted bugs. Some tests fail. The job:
find each bug **using the debugger**, explain it, and make the **smallest fix**.

Practice projects here, each with a `SOLUTION.md` that walks through every bug in the flow below
(real tracebacks, pauses, fix, and why):

| Project | Bugs | Failing tests | Guide |
|---|---|---|---|
| mako | 3 (lookup on a directory, `pass` before a comment, missing `visit_arg`) | 11 | [mako/SOLUTION.md](mako/SOLUTION.md) |
| colander | 2 (`All` message list, empty-sequence default) | 4 | [colander-bugsquash-main/SOLUTION.md](colander-bugsquash-main/SOLUTION.md) |
| requests | 1 (file body not rewound on 307 redirect) | 2 | [requests-master/SOLUTION.md](requests-master/SOLUTION.md) |
| sqlalchemy | 2 (root registry marker never discarded, MySQL `UNSIGNED` dropped) | 23 | [sqlalchemy-main/SOLUTION.md](sqlalchemy-main/SOLUTION.md) |

All fixes are applied in the source. At each fix site, a `# BUG` comment keeps the original buggy code
(commented out) and explains how it was found and why the fix works.

> Reminder (see [root README](../README.md)): in the interview you open only the cloned
> project and follow its setup. There are no custom launch configs. Use **Python: Debug
> Current Test File**, or `python -m pytest <node id> --pdb` as a fallback.

## The flow (what the interviewer should see)

The signal is visible debugger skill and reasoning out loud. No guessing, no prints.

### Step 0: Run the whole suite
`python -m pytest` from the project root (add `--no-cov` if the project enables coverage).
Read **every** `FAILED` line and write the list down. Each test you debug later must come
from this list. Several failures often share one bug.

### Step 1: Read the traceback
- The **bottom line** is the exception: what went wrong.
- The frames above it show the path: test → library code → crash site.
- pytest's `self=` / `repr` values hint at which object was in a bad state.
- Then decide what kind of failure it is:
  - **Crash** (exception): start at the crash site.
  - **Wrong output** (assert failed): start at the test's assert, then go to where that output was produced.

### Step 2: Read the test
The test is the spec. Read what it sets up and what it expects. Cmd+click into the helpers
it calls. Docstrings reached this way explain unfamiliar ideas, such as what an AST is.

### Step 3: Pauses, repeated until you find the line that creates the bad value
For each pause, write and say:

- **Do**: where the breakpoint goes and why. Take the line from the traceback or from the
  frame you're paused in, never from a line number you happen to know.
  Say it physically: "click left of the line number, a red dot appears."
- **You see**: the CALL STACK rows, the VARIABLES values, and any `>>>` DEBUG CONSOLE lines.
- **What it tells you**: the conclusion from that evidence.
- **Say**: one sentence out loud for the interviewer.

Techniques:
- Follow the bad value **down the Call Stack** (click frames). Stop at the frame that
  **creates or decides** the value, not one that only passes it along. The decision is
  usually an `if`.
- Step Into (F11, or fn+F11) a producer function. Step Out (Shift+F11) and look for `(return)` values.
- If the creator isn't on the stack anymore, click the test frame and read backwards to
  where the variable was assigned, then set a breakpoint there.
- Use Watch and Debug Console expressions **copied from code you already read**, or ones that test a suspicious condition.
- Use a conditional breakpoint (right-click the red dot) when a line runs many times.

### Step 4: Fix
1. Try the fix as an expression in the Debug Console first.
2. Make the edit. Keep it as small as possible, ideally one line at the creating line, reusing a function you already stepped through. No refactors.
3. Prove it: breakpoint on the new line, check the value, then rerun the failing test, then the whole suite.
4. Explain **why it works**: what the bad value becomes now. Mention side effects (other code that reads this value) out loud, not as extra code.

### Step 5: Summary
A spoken summary plus a table:

| Pause | Call Stack told you | Variables told you | Next move |
|---|---|---|---|

Then go back to the FAILED list for the next bug.
