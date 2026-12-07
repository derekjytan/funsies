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
| sqlalchemy | 2, as GitHub issues: #2 MySQL `UNSIGNED` dropped, #3 root registry marker never discarded | 21 + 2 | [sqlalchemy-main/SOLUTION.md](sqlalchemy-main/SOLUTION.md) |

**mako and requests are unfixed** (their bugs are live: 11 and 2 failing tests), ready to practise. Their fixes are
only in their SOLUTION.md files. colander and sqlalchemy still have their fixes applied: at each fix site, a `# BUG`
comment keeps the original buggy code (commented out) and explains how it was found and why the fix works.

> **sqlalchemy is different:** it comes as GitHub issues (#1 setup, #2 and #3 one bug each). Each issue gives the
> exact setup, the test command and the expected counts. Follow those instead of Step 0's "run the whole suite"
> (see [sqlalchemy-main/SOLUTION.md](sqlalchemy-main/SOLUTION.md)). Every other project uses Step 0 as written.

> Reminder (see [root README](../README.md)): in the interview you open only the unzipped
> project and follow its setup. There are no custom launch configs. Run **Python: Configure Tests** once,
> then **right-click the ▶ next to the failing test → Debug Test**, so only that one test runs.
> Fallbacks: **Python: Debug Current Test File** (whole file) or `python -m pytest <node id> --pdb`.

---

## The rules (for a Claude agent guiding the user: follow these exactly)

The interviewer is watching **how** the bug is found. Every step must come from something
**already on screen**. If the interviewer could ask "where did that come from?" and the only answer
is "I already knew", the step is wrong.

### How to get to a file and line, the only allowed ways
1. **Cmd+click a `file.py:NNN` in the terminal traceback.** It opens the file at that line.
2. **Click a frame in the CALL STACK** while paused.
3. **Cmd+click a name in code you're already reading** (a function, class or variable) to jump to its definition,
   or right-click it → **Find All References** (Shift+F12) to see every place it's used.
4. **Step**: F10 (over), F11 (into, fn+F11 on a Mac keyboard), Shift+F11 (out).
5. **Cmd+F / Cmd+Shift+F for text you've just seen on screen**, such as a value in VARIABLES, a word in the error, or a name in the code.

**Never:** Ctrl+G / "go to line N", a line number the user hasn't seen, "open file X" with no
path that leads there, Cmd+F for a word nobody has seen yet (like a class name you happen to
know), or a named launch config ("Debug a mako test"). None of those exist in the interview.

### What you may type in the Debug Console or Watch
- **Look in VARIABLES first.** Expand objects and follow their labels. Most answers are there.
- An expression **copied from code already read** (e.g. `''.join(self.result)` because `value()` does exactly that).
- An expression that **tests a suspicious condition** from the line you're paused on (e.g. `os.path.isdir(srcfile)` when the `if` uses `exists`).
- Say where each expression came from, out loud.

### When you meet something you don't understand
Read upwards from the failing line to see what produced the value. Cmd+click the function that
produced it and read its **docstring** and the **docstring at the top of its file**. They usually say in plain
words what the thing is (e.g. that's how you learn "AST = a tree of the Python code"). Then check the
real object in VARIABLES. Say: "I don't know this yet, so I'll look at what produces it."

### When Cmd+click doesn't jump
Sometimes Cmd+click on a method does nothing, while it works on other names in the same file. That usually means
the editor can't tell what type the object is. For example, colander's `exc.messages()`: `exc` comes from an untyped
generator. That's not your setup, and it's not a dead end. In order of preference:
1. **Step into it**: red dot on the line that calls it, restart, **F11**. The debugger opens the function for you.
   Say: "Cmd+click can't work out the type, so I'll step in instead."
2. **Check the type in VARIABLES** (e.g. `exc` is an `Invalid`), then Cmd+F `def messages`, a word that's on screen.
3. **Ask the debugger**: in the DEBUG CONSOLE, `exc.messages` shows `<bound method Invalid.messages ...>`, and `help(exc.messages)` prints the docstring.
   Use this when F11 can't get there because the call **never runs**. Example: mako's `node.is_ternary(...)` sits after
   an `and` whose first part is already False, so it's skipped. You can still call it yourself with test values
   (`node.is_ternary('else')` → `True`) to learn what it does.

If Cmd+click fails **everywhere**, that's different: pick the interpreter (Cmd+Shift+P → Python: Select Interpreter →
`./venv`), and check that the Python extension (Pylance, or Cursor's Python extension) is installed and enabled.

---

## The flow

### Step 0: Run the whole suite
`python -m pytest` from the project root (add `--no-cov` if the project's README says so).
Read **every** `FAILED` line and group them by test name and error. Several failures often share one bug.
Every test you debug later must come from this list.

### Step 1: Read the traceback
- The **bottom line** is the exception or the failed assert: what went wrong.
- The frames above it are the path: test → library code → crash site.
- pytest's `self =` / repr values show which object was in a bad state.
- Decide what kind of failure it is:
  - **Crash** (an exception): start at the crash site, then go **up** to the line that decided wrongly.
  - **Wrong output** (an assert): start at the **test line** that compares, read **upwards** to see what produced the
    value, then find **who wrote the wrong part**.

### Step 2: Read the test
The test is the spec: what it sets up, what it expects, and its docstring. Cmd+click the helpers it calls.

### Step 3: Pauses, until you reach the line that creates or decides the bad value
Start every debug run with **right-click the ▶ next to the failing test → Debug Test**. Only that test runs,
so a red dot in shared code (like `asdict` or `send`) stops only for the failing test. You don't need a
condition just to filter out other tests.

Use a **conditional breakpoint** (right-click the red dot → Edit Breakpoint) only when the line runs **many
times inside this one test**, e.g. a loop or an output function like `write`. Say why: "this runs for every
piece of output, so I only want the moment it writes `lambda `".

**Every pause is a question.** Never set a breakpoint without saying what you want to find out and why.
Each pause in every SOLUTION.md, and every pause an agent guides the user through, uses this exact shape:

```
### Pause N: <the question, in plain words>
**Where we are:** what we know so far (one or two lines, from the previous pause).
**Question:** what this pause finds out, and **why** that matters for finding the bug.
**Get there:** numbered physical steps. Each one names how you got there (traceback Cmd+click,
  Call Stack frame, Cmd+click a name, stepping, Cmd+F for text on screen). Say why *this* line gets the red dot,
  and where the condition text came from.
**Understand the code (show how you know):** before reading any values, work out what the code around the
  red dot does, one piece of evidence at a time, and say each one out loud:
  | I read / click / see | So I know |
  Every row starts from something on screen: a line you read, a name you Cmd+click into, a docstring or
  comment, a value in VARIABLES. Then it says what that tells you. Never state a fact with no row behind it.
**Look:** a table, one row per thing you check:
  | I want to know | Look at / type | Why I know to type that | You see |
**Answer:** the answer to the question.
**Next question:** what that answer makes you ask next (this is the "why" for the next pause).
**Say:** the sentence for the interviewer.
```

**Why "show how you know" matters most:** the strongest signal in this round is understanding an unfamiliar
codebase *while* you debug. A claim like "this is the cache" with nothing behind it sounds like you already knew
the answer. Earn each word:
- Bad: "It tries the cache first."
- Good: "It does `self._collection[uri]` inside a `try`. Cmd+click `_collection`: in `__init__` it's
  `util.LRUCache(...)`. And `_load`, which is in the traceback, stores into `self._collection[uri]` after building
  the template. So `_collection` is a cache of loaded templates, and a `KeyError` means a miss."

When you don't know a word yet (cache, AST, visitor), say so, then click into the code until you do.

The "Why I know to type that" column is required. Allowed reasons: "it's in VARIABLES", "copied from the
line I'm paused on", "copied from `<function>` I read in step X", "tests the suspicion from the error message".

Techniques:
- **Follow the bad value down the Call Stack** (click frames). Stop at the frame that **creates or decides**
  it, not one that only passes it along. The decision is usually an `if`.
- **Creator no longer on the stack?** Click the test frame and read backwards to where the variable was
  made, then Cmd+click into it.
- **Wrong output: find the choke point.** Find the function every piece of output goes through (e.g. `write`,
  `writeline`, `append`) by Cmd+clicking from the code that produces the output. Put a **conditional breakpoint**
  in it for the text you care about. When it stops, the CALL STACK shows exactly who wrote it.
- **Watch** an expression copied from the code (e.g. `''.join(self.result)`), then step and watch it
  change or **not** change.
- Step Out (Shift+F11) and look for `(return)` values in VARIABLES.

### Step 3b: Explain how the code works (what the investigation taught you)
When the last pause reaches the decision line, **stop and tell the story of the code first**: how it normally works
and what it's supposed to do for this test. The interviewer is grading your understanding as much as the fix. Every
SOLUTION.md has this section for every bug, right before "The bug, explained":

```
### How the code works (what the investigation taught us)
**The path:** numbered, from the test's call down to the decision line. One line per function:
  what its job is, in plain words, and **where you learned it** (which pause, which line, docstring or click).
  Nothing in this story may be new: every fact must already have come up in a pause.
**What should happen for this test:** the same path, with this test's input, if the code were right.
**Where it goes off:** one line naming the exact step where reality differs. This leads into "The bug, explained".
**Say:** 2-4 sentences: "Here's how this part of the code works…".
```

### Step 4a: State the bug out loud, before touching code
After explaining how the code works, **explain the bug** before writing the fix. Every SOLUTION.md has
this section for every bug, and an agent must walk the user through it:

```
### The bug, explained
**In one sentence:** what's wrong, in plain words.
**Connecting the pieces:** a numbered chain from the symptom to this line. Each step is one thing
  a pause showed (with the real value), and why that led to the next step.
**Why this line is wrong:** what the line does now vs what it should do. Use the real values,
  e.g. "`.msg` is `None` for validator2, and the list keeps it as-is".
**Say:** the 2-3 sentence version for the interviewer.
```

### Step 4b: Explain the fix, not just show it
```
### The fix, explained
the code (with the old line next to it)
**What each part does:** go through the new line piece by piece.
**Before vs after:** a table with the real values for every failing test.
**Why this fixes every failing test** (not just the one you debugged).
**What it doesn't change / side effects:** say this out loud.
```

### Step 4c: Fix
1. Try the fix in the Debug Console first.
2. Make the smallest edit, ideally one line at the creating line, reusing something you already stepped through. No refactors.
3. **Prove it with the same breakpoint**: run again and see the new path taken. Then rerun the test, then the whole suite.
4. Explain **why it works**: what the bad value becomes now. Mention side effects out loud, not as extra code.

### Step 5: Summary
A spoken summary plus a table:

| Pause | Question | How you got there | Answer (what Call Stack / Variables showed) | Next question |
|---|---|---|---|---|

Then go back to the FAILED list for the next bug.
