# Colander bug squash: walkthrough and solution

Two planted bugs, **4 failing tests**. The tracebacks below are real. They come from the original commit
(`796f420`), with the bugs still in. This folder now has both fixes in `src/colander/__init__.py`, so
the suite shows `506 passed`. Each fix site has a `# BUG N` comment with the original line, how it was found,
and why the fix works. The flow follows [../README.md](../README.md):
- **every pause starts with a question** and says why we're asking it
- every expression says where it came from
- no Ctrl+G
- every pause has **Understand the code (show how you know)**: each fact comes with what you read, clicked or saw
  that tells you it. Each bug has **How the code works** (built only from those facts) before **The bug, explained**
  and **The fix, explained**

## Setup (interview: a fresh clone opened on its own)
```bash
python3 -m venv venv && source venv/bin/activate
which python                       # must point into ./venv
pip install -e ".[testing]"        # or follow the repo's README / contributing.md
python -m pytest tests --no-cov    # the README says bare `pytest`; use python -m so it's the venv's pytest
```
The README says to expect "502 passing tests and 4 failures".

Cmd+Shift+P → **Python: Select Interpreter** → `./venv`.

**Debug one test at a time (do this once):**
1. Cmd+Shift+P → **Python: Configure Tests** → **pytest** → `.` (root folder).
   It writes `.vscode/settings.json` with `"python.testing.pytestArgs": ["tests"]`.
2. Open a test file. A green ▶ appears next to every `def test_...`.
3. To debug a failing test: **right-click the ▶ next to it → Debug Test**. Only that test runs, so red dots in shared code
   stop only for it.
4. ⚠️ **Colander only:** `setup.cfg` has `addopts = ... --cov ...`, and coverage can make the debugger skip red dots.
   Open `.vscode/settings.json` and add `"--no-cov"`: `"python.testing.pytestArgs": ["tests", "--no-cov"]`.
   (It's the same reason the README says `pytest tests --no-cov`.)

Fallback: `python -m pytest <node id> --no-cov --pdb`.

---

## Step 0: Run the suite and group the failures
**Why:** I need the full list of what's broken before debugging anything. Several failures often share one bug,
and every test I debug later must come from this list.
```
FAILED tests/test_colander.py::TestInvalid::test_nested_all_validator_deeply_nested
FAILED tests/test_colander.py::TestInvalid::test_nested_all_validator_one_layer
FAILED tests/test_colander.py::TestInvalid::test_validator_returns_none - TypeError
FAILED tests/test_colander.py::TestSequenceSchema::test_sequence_schema_default
4 failed, 502 passed
```
**Say:** "Three `TestInvalid` failures about `All` validators, so probably one bug. And one `SequenceSchema`
default failure, probably a second bug. I'll start with `test_validator_returns_none`, because it has the
simplest name."

---

## Bug 1: `All` builds a bad message list (3 tests)

### Step 1: Read the traceback (bottom up)
**Why:** the bottom line says *what* went wrong. The frames above it are the path the code took to get there.
```
tests/test_colander.py:199   result = exc.asdict()
self = Invalid(<SchemaNode ... (named node1)>, ['validator1', None, 'validator3', None])
src/colander/__init__.py:221     msgs = separator.join(msgs)
E   TypeError: sequence item 1: expected str instance, NoneType found
```
- **Bottom line:** `join` got a `None` where it needs a string.
- **Path:** the test calls `exc.asdict()`, which crashes inside, on `separator.join(msgs)`.
- **pytest's `self =` line:** the exception we called `asdict()` on **already holds** `['validator1', None, 'validator3', None]`.

(The deeply nested test shows the same crash with `list found` instead, and
`self = Invalid(..., [[[['msg1', None], 'msg2'], None], 'msg3'])`.)

**Say:** "`join` needs a flat list of strings, and it got a None. pytest's `self=` shows the exception's message
**already** has the None in it. So the bad value may have been built before `asdict` ran. I'll check."

### Step 2: Read the test (it's the spec)
**Why:** I need to know what *should* happen before I can say what's wrong.

Cmd+click `tests/test_colander.py:199` in the terminal, and read upwards from `result = exc.asdict()`:
```python
validator1 = DummyValidator("validator1")
validator2 = DummyValidatorWithMsgNone()        # raises colander.Invalid(node, None)
validator3 = DummyValidator("validator3")
validator4 = DummyValidatorWithMsgNone()
validator = colander.All(validator1, validator2, validator3, validator4)
with self.assertRaises(colander.Invalid) as cm:
    validator(node, None)
exc = cm.exception
result = exc.asdict()
self.assertEqual(result, {"node1": "validator1; validator3"})
```
**Say:** "`All` runs four validators. Two of them raise with a `None` message, meaning 'no message'. The test wants
the Nones **dropped**: `validator1; validator3`."

### Pause 1: Is `asdict` the one that makes the bad list, or is it handed one?
**Where we are:** `join` crashed on a None, and pytest's `self=` hints that the None was already in the exception.

**Question:** where does the list `join` gets come from? Does `asdict` build it wrong, or just pass along what the
exception already had? That tells me whether to fix `asdict` or look further back.

**Get there:**
1. Cmd+click `src/colander/__init__.py:221` in the same traceback. It opens on `msgs = separator.join(msgs)`.
2. Look two lines up: `msgs = interpolate(msgs)`. Cmd+click `interpolate`. It uses `yield`, so it returns a
   **generator**, and on the `join` line VARIABLES would only show `<generator object>`.
3. So click left of **`msgs = interpolate(msgs)`** instead (red dot). There `msgs` is still a plain list.
4. In `tests/test_colander.py`, **right-click the ▶ next to `def test_validator_returns_none` → Debug Test**.
   No condition is needed: other tests use `asdict` too, but only this one runs.

**Understand the code (show how you know):** I read `asdict` top to bottom while paused, and click into what I don't know:
| I read / click / see | So I know |
|---|---|
| Its docstring: *"Return a dictionary containing a basic … error report for this exception"*, and *"error messages are joined with"* `separator` | Its job: turn this error into a dict of `{field: "message; message"}` |
| `for path in paths:`, where `paths = self.paths()`. Cmd+click `paths`: *"A generator which returns each path through the exception graph … leftmost item will represent the root … rightmost … the leaf"* | An error can have child errors (a tree), and this walks each chain from the top error down to a leaf |
| VARIABLES → `self` → `children` | Empty, so there's one path: just this error |
| `for exc in path:` → `exc.msg and msgs.extend(exc.messages())` | For each error on the chain, it adds its messages to `msgs` |
| `keyname = exc._keyname()` … `errors['.'.join(keyparts)] = msgs` | The dict key is built from the node names: `node1` here |
| `msgs = interpolate(msgs)`, Cmd+click `interpolate`: `for s in msgs:` → `yield s.interpolate()` if it has that method, otherwise `yield s` | It fills in placeholders on special message objects, and passes plain strings through unchanged |
| The `separator` default in the signature, `separator='; '`, then `separator.join(msgs)` | It glues the messages together with `'; '`. **`join` only accepts strings**, which is why a `None` crashes it |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Which test are we in? | CALL STACK | always look here first | `asdict __init__.py` ← `test_validator_returns_none test_colander.py` |
| What's the list? | VARIABLES → `msgs` | in VARIABLES | `['validator1', None, 'validator3', None]` |
| Where was `msgs` filled? | read up a few lines in this function | it's on screen | `exc.msg and msgs.extend(exc.messages())` |
| What does `messages()` do? | step into it with F11 (see the box below), read the docstring | I don't know it yet | *"If the `msg` attribute is iterable, it is returned. … If the value is `None`, an empty list is returned."* |
| What's the exception's own msg? | VARIABLES → expand `exc` → `msg` | in VARIABLES | `['validator1', None, 'validator3', None]` |

> ⚠️ **Cmd+click on `messages` does nothing here, and that's expected.** (Cmd+click on `interpolate` works.)
> `exc` comes from `for exc in path:`, and `path` comes from `self.paths()`, a recursive generator with no type hints.
> So the editor can't tell that `exc` is an `Invalid`, and it doesn't know which `messages` to open.
> **Let the debugger take you there instead:**
> 1. Click left of `exc.msg and msgs.extend(exc.messages())` (red dot), and restart (Cmd+Shift+F5).
> 2. When it stops on that line, press **F11**. The debugger opens `Invalid.messages` and highlights its first line.
>    Read the docstring right above it. Then Shift+F11 to go back.
> 3. Remove that red dot, so the next restart doesn't stop there again.
>
> **Say:** "Cmd+click can't work out the type of `exc` here, so I'll step into the call instead."
>
> Other options if you'd rather not restart:
> - VARIABLES shows `exc` is an `Invalid`. Now you know the class, so Cmd+F `def messages`, a word that's on screen.
> - In the DEBUG CONSOLE, `exc.messages` prints `<bound method Invalid.messages ...>`, and `help(exc.messages)` prints the docstring.

**Answer:** the exception's `msg` is **already** the bad list. `messages()` hands a list back unchanged, so
`asdict` is only **passing along** a bad message. It didn't create it.

**Next question:** who created this exception with that message? It was made earlier, so it's not on the stack anymore.

**Say:** "The Nones are already inside the exception's message, so `asdict` isn't the cause. I need to find who
created this exception."

### Pause 2: Who created the exception with the bad list?
**Where we are:** the exception arrived at `asdict` with `['validator1', None, 'validator3', None]` as its msg.

**Question:** where was that exception built, and why did it keep the Nones? The creator isn't on the Call Stack
anymore (it already returned), so I go back to the test and follow where `exc` came from.

**Get there:**
1. In CALL STACK, click the `test_validator_returns_none` frame. Read up from line 199: `exc = cm.exception`, which
   came from `validator(node, None)`, and `validator = colander.All(...)`.
2. Cmd+click `All` to open the class. Its docstring says *"Composite validator which succeeds if none of its
   subvalidators raises"*. Scroll down to its `__call__` (it's what runs when you call `validator(...)`):
   ```python
   excs = []
   for validator in self.validators:
       try:
           validator(node, value)
       except Invalid as e:
           excs.append(e)
   if excs:
       exc = Invalid(node, [exc.msg for exc in excs])
   ```
   **That line builds the exception**, so it gets the red dot.

   **Say:** "`exc` came from `validator(...)`, and `validator` is an `All`, so I'll Cmd+click `All`. Its `__call__`
   is what runs, and this line is where the exception and its messages are built."
3. Click left of `exc = Invalid(node, [exc.msg for exc in excs])` (red dot). Restart (Cmd+Shift+F5), which reruns
   the same single test.
   It stops here before `asdict` ever runs.

**Understand the code (show how you know):** I read `All` from the class line down, in the file I just Cmd+clicked into:
| I read / click / see | So I know |
|---|---|
| Docstring: *"Composite validator which succeeds if none of its subvalidators raises an `Invalid` exception"*, and `__init__`: `self.validators = validators` | `All` is one validator built from several others |
| `__call__`: `for validator in self.validators:` → `try: validator(node, value)` → `except Invalid as e: excs.append(e)` | It runs **every** child validator, and doesn't stop at the first failure. Each failure is caught into `excs` |
| VARIABLES → `excs` | Four `Invalid`s, one per child validator in the test |
| `if excs:` → `exc = Invalid(node, [exc.msg for exc in excs])` | If any failed, it builds **one** combined `Invalid`. Its message is a list made from each child's `.msg` |
| The next lines: `exc.children.extend(e.children)` then `raise exc` | It copies the children's child errors over, and raises the combined one. **That's the exception `asdict` got** in Pause 1 |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What did the validators raise? | VARIABLES → expand `excs` | in VARIABLES | four `Invalid`s: `msg = 'validator1'`, `None`, `'validator3'`, `None` |
| What list does this line build? | `[exc.msg for exc in excs]` | copied from the line I'm paused on | `['validator1', None, 'validator3', None]` |
| Would `messages()` do better? | `[m for e in excs for m in e.messages()]` | uses `messages()`, whose docstring I read in Pause 1 | `['validator1', 'validator3']` |

**Answer:** this line uses the raw `.msg`, which keeps the None. In the nested tests, it also keeps an inner `All`'s
**list** as one element. `messages()` already turns None into `[]` and returns a list as-is, so looping over it drops
the Nones and flattens the lists.

**Next question (the fix):** swap `.msg` for `messages()` on this line.

**Say:** "This is where the list is created. It takes raw `.msg`. Using `messages()` drops the None and unpacks the lists."

### How the code works (what the investigation taught us)
**The path:**
1. **A validator** is any callable `validator(node, value)`. It returns nothing if the value is OK, and raises
   `colander.Invalid(node, msg)` if not. (Seen in `All.__call__` in Pause 2: `validator(node, value)` inside
   `try` / `except Invalid`.) The test's `DummyValidatorWithMsgNone` raises with `msg=None`, meaning "failed, but no
   message" (Step 2).
2. **`Invalid`** is the error object. `.msg` is exactly what was passed in: a string, `None`, or a **list** (when it came
   from `All`). `messages()` turns that raw `.msg` into a list of messages: list → as-is, `None` → `[]`, string →
   `[string]`. Read its docstring in Pause 1.
3. **`All.__call__`** (Pause 2) runs every child validator, collects their `Invalid`s, and raises one combined
   `Invalid` whose `.msg` is a list built from the children. When `All`s are nested, the inner `All`'s combined error
   becomes one of the outer `All`'s children.
4. **`asdict()`** (Pause 1) walks the error tree, collects messages with `messages()`, and joins them with `'; '` into
   one string per field.

**What should happen for this test:** `All` combines `'validator1'`, no message, `'validator3'`, no message into
`['validator1', 'validator3']`, and `asdict` joins that into `'validator1; validator3'`.

**Where it goes off:** step 3. `All` builds its list from raw `.msg` instead of `messages()`, so `None` (and, when
nested, a whole inner list) goes into the list. `asdict` in step 4 is just the first code that needs plain strings.

**Say:** "Validators raise `Invalid` with a raw `msg`, which can be a string, `None`, or a list. `All` runs all its
validators and combines their errors into one `Invalid`, and `asdict` later joins the combined messages into a string.
There's a helper, `messages()`, that turns a raw msg into a clean list. `asdict` uses it, but `All` doesn't."

### The bug, explained
**In one sentence:** `All` builds its combined error message from each child's **raw** `.msg`, so a `None`
("no message") and an inner `All`'s **list** both end up inside the message. Later, `asdict()` tries to join that
message into one string and crashes.

**Connecting the pieces:**
1. **Symptom:** `separator.join(msgs)` crashed with *"expected str instance, NoneType found"*. `join` only accepts strings.
2. **Pause 1:** `msgs` was `['validator1', None, 'validator3', None]`, and the exception's own `.msg` was the same list.
   `asdict` gets it via `messages()`, which returns a list as-is. So `asdict` **didn't create** the None, it was handed it.
3. **Pause 2:** that exception is built in `All.__call__` by `Invalid(node, [exc.msg for exc in excs])`. The four child
   exceptions had `msg` = `'validator1'`, `None`, `'validator3'`, `None`. The line copies those four values straight
   into a list, **None included**.
4. So the None goes `validator2 raises Invalid(node, None)` → `All` copies `.msg` → `asdict` → `join` → crash.

**Why this line is wrong:** `.msg` is the raw value someone passed in, and it can be three different things:
| child's `.msg` | what `[exc.msg ...]` puts in the list | what it should contribute |
|---|---|---|
| `'validator1'` (a string) | `'validator1'` | `'validator1'` |
| `None` (no message) | `None` ❌ | nothing |
| `['msg1', None]` (an inner `All`'s list) | `['msg1', None]` as **one item** ❌ | its strings, `'msg1'` |

The class already has a method that handles all three: `messages()`. Its docstring (read in Pause 1) says a list is
returned as-is, `None` becomes `[]`, and anything else becomes a one-item list. This line just doesn't use it.

**Say:** "The crash is in `asdict`, but the bad value comes from `All`. It builds its message from raw `.msg`, which
can be `None` or an inner `All`'s list. So the Nones and nested lists get copied into the message, and `join` can't
handle them. `messages()` already normalises `.msg` into a list of strings, so `All` should use that."

### The fix, explained
```python
# before:
exc = Invalid(node, [exc.msg for exc in excs])
# after:
exc = Invalid(node, [m for e in excs for m in e.messages()])
```
**What each part does:** read it left to right as two nested loops.
- `for e in excs`: go through each child exception (same as before).
- `for m in e.messages()`: instead of taking `e.msg` as one item, ask for the child's **list of messages**:
  - `'validator1'` → `['validator1']`
  - `None` → `[]`
  - `['msg1']` → `['msg1']`
- `m`: put each individual message into the result, so the lists get **flattened** into one list.
- I renamed the loop variable from `exc` to `e`, so it doesn't clash with the `exc =` being assigned on the same line.

**Before vs after** (real values for all 3 failing tests):
| test | `.msg` built by `All`, before | after | `asdict()` after |
|---|---|---|---|
| `test_validator_returns_none` | `['validator1', None, 'validator3', None]` | `['validator1', 'validator3']` | `{'node1': 'validator1; validator3'}` ✅ |
| `test_nested_all_validator_one_layer` | `[['validator1', None]]` | `['validator1']` | `{'node1': 'validator1'}` ✅ |
| `test_nested_all_validator_deeply_nested` | `[[[['msg1', None], 'msg2'], None], 'msg3']` | `['msg1', 'msg2', 'msg3']` | `{'node1': 'msg1; msg2; msg3'}` ✅ |

**Why this fixes every failing test, at any depth:** the innermost `All` runs first, and with the fix its msg is
already a flat list of strings (`['msg1']`). The next `All` up calls `messages()` on it, which returns that clean list,
and flattens it again. Each level hands up a clean list, so the outer one is clean no matter how deep the nesting is.

**What it doesn't change:** a child with a normal string message still contributes exactly that string. `All` still
raises when any child fails. Only Nones are dropped and lists are flattened.

**Prove it (same breakpoint):** restart, and at the same red dot, F10. Now VARIABLES shows `exc.msg` as
`['validator1', 'validator3']`. F5: the `asdict` line no longer crashes. Then all 3 `TestInvalid` tests pass.

### Bug 1 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | Does `asdict` make the bad list, or get handed it? | traceback `__init__.py:221` → one line up (generator), Debug Test | `exc.msg` already has the Nones | who built the exception? |
| 2 | Who built it? | Call Stack test frame → Cmd+click `All` → `__call__` | `[exc.msg for exc in excs]` keeps None and lists | use `messages()` |

---

## Bug 2: An empty list skips the item default (`test_sequence_schema_default`): wrong output

### Step 1: Read the failure
```
E   AssertionError: Lists differ: [] != ['abc'] : Empty lists should apply defaults just like lists with null values
tests/test_colander.py:4195
```
**Say:** "No crash, just a wrong value: `[]` where it wanted `['abc']`. The message tells me the rule: empty lists
should get defaults just like lists with null values."

**Why this changes the approach:** there's no crash site, so the traceback only points at the comparison. I start
from the test and follow the value that came out wrong.

### Step 2: Read the test
Cmd+click `tests/test_colander.py:4195` in the terminal (the `assertEqual`), and read up:
```python
class MySchema(colander.SequenceSchema):
    item = colander.SchemaNode(colander.String(), default="abc")
schema = MySchema()
result1 = schema.serialize([])              # gives []
result2 = schema.serialize([colander.null]) # gives ['abc']
self.assertEqual(result1, result2, "Empty lists should apply defaults just like lists with null values")
```
**Say:** "A list with a null item gets the item's default, `'abc'`. An empty list gets nothing. The test says they
should match. So I'll follow both calls and see where their paths split."

### Pause 1: What happens to `[]` inside `serialize`?
**Where we are:** `serialize([])` returns `[]`.

**Question:** where does the empty list go, and does anything ever ask for the item's default? I follow the
**failing** call first.

**Get there:**
1. From the test you just Cmd+clicked into, click left of `result1 = schema.serialize([])` (red dot).
   **Why:** it's the call that gives the wrong value.
2. **Right-click the ▶ next to `def test_sequence_schema_default` → Debug Test**. It stops on that line.

   **Why F11 from here, every time:** I follow our value, `[]`, into each call it's passed to, until I reach the code
   that looks at the items. Each layer hands `appstruct` to the next one.

   **Say:** "I'll follow the `[]` down. At each layer I step into the call it's passed to."
3. F11 (step into) → `SchemaNode.serialize`. Its docstring says *"If `appstruct` is `colander.null`, return the
   serialized value of this node's `default`"*. Our `appstruct` is `[]`, not `null`, so that doesn't apply here.
   F10 down to `cstruct = self.typ.serialize(self, appstruct)` and F11.
4. You're in `Sequence.serialize`. The first lines are `if appstruct is null: return null`. F10 down to
   `return self._impl(node, appstruct, callback, accept_scalar)` and F11.
5. In `_impl`, F10 down to `for num, subval in enumerate(value):`.

**Understand the code (show how you know):** say each layer as you step through it:
| I read / click / see | So I know |
|---|---|
| `SchemaNode.serialize`: docstring *"If `appstruct` is `colander.null`, return the serialized value of this node's `default`"*, and the lines `if appstruct is null: appstruct = self.default` → `cstruct = self.typ.serialize(self, appstruct)` | The **node** level swaps a `null` value for the node's default, then hands the value to its **type** (`self.typ`) |
| F11 lands in `Sequence.serialize`. Cmd+click `Sequence` on the class line: *"A type which represents a variable-length sequence of nodes, all of which must be of the same type"* | This is the **type** level, for a list |
| Its first lines: `if appstruct is null: return null`, then `def callback(subnode, subappstruct): return subnode.serialize(subappstruct)`, then `return self._impl(...)` | It special-cases `null`, defines a `callback` that serializes one item, and passes the list to `_impl` |
| In `_impl`: `subnode = node.children[0]` | A sequence has **one** child node that describes every item (in the test, `item`, with `default="abc"`) |
| `for num, subval in enumerate(value):` → `sub_result = callback(subnode, subval)` → `result.append(sub_result)` | It serializes each item with `callback`, and collects the results in `result` |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What's being looped over? | VARIABLES → `value` | in VARIABLES | `[]` |
| Does the loop body run? | F10 | stepping | it jumps straight past the loop, and **`callback` is never called** |
| What's returned? | F10 to `return result`, VARIABLES → `result` | in VARIABLES | `[]` |

**Answer:** with an empty list, the loop body never runs, so `callback` (which serializes each item) is never called.

**Next question:** in the passing call, where exactly does `'abc'` come from? That's what the empty list is missing.

**Say:** "With an empty list the loop never runs, so nothing asks for the default. Let me see where the default comes from in the call that works."

### Pause 2: Where does `'abc'` come from in the passing call?
**Where we are:** the empty list never reaches the item code.

**Question:** in `serialize([colander.null])`, which line turns `null` into `'abc'`? Then I know what the empty list is skipping.

**Get there:**
1. In the test, click left of `result2 = schema.serialize([colander.null])` (red dot), and F5 to run to it.
2. Follow the same path with F11 as in Pause 1, down into `_impl`.
3. F10 into the loop and F11 into `callback(subnode, subval)`. `callback` is `subnode.serialize(subappstruct)`, defined
   in `Sequence.serialize`. F11 again into `SchemaNode.serialize`.

**Understand the code (show how you know):**
| I read / click / see | So I know |
|---|---|
| `callback` (read in Pause 1): `return subnode.serialize(subappstruct)`, and F11 lands in `SchemaNode.serialize` again | Each item goes back through the **node**-level `serialize` |
| VARIABLES → `self` in this frame | This time `self` is the **item** node (`String`, `default='abc'`), not the schema |
| The same lines from Pause 1: `if appstruct is null: appstruct = self.default` | So the "null → default" rule runs again, once per item, using the **item's** default |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What's being looped over? | VARIABLES → `value` | in VARIABLES | `[<colander.null>]` |
| What item is it on? | VARIABLES → `subval` | in VARIABLES | `<colander.null>` |
| Where does the default get applied? | stepping in `SchemaNode.serialize`: `if appstruct is null: appstruct = self.default` | the docstring I read in Pause 1 | F10 → `appstruct = 'abc'` |

**Answer:** the default is only applied **per item**, when an item is `null`. With no items, nothing asks for it.

**Next question (the fix):** where should "empty list" turn into "one null item"? In `Sequence.serialize`, which I
stepped through in both calls. It already special-cases `null` in its first lines.

**Say:** "The default only gets applied per item, when the item is null. An empty list has no items, so it never
gets one. The fix belongs in `Sequence.serialize`, next to the existing null check."

### How the code works (what the investigation taught us)
**The path:**
1. **`MySchema`** is a `SequenceSchema`: a list where every item is described by one child node, `item`, which is a
   `String` with `default="abc"` (Step 2).
2. **`SchemaNode.serialize(appstruct)`** is the entry point for any node. If the value is `null`, it uses the node's
   `default`. Then it passes the value to the node's type (Pause 1).
3. **`Sequence.serialize`** is the list type. It returns `null` for `null`, and otherwise passes the list to `_impl`.
4. **`_impl`** loops over the items. For each one it calls `callback`, which calls the **item** node's
   `SchemaNode.serialize`, so step 2 runs again for each item. There a `null` item becomes `'abc'` (Pause 2).

**What should happen for this test:** the test's rule is *"Empty lists should apply defaults just like lists with null
values"*. So `serialize([])` should come out the same as `serialize([null])`, which is `['abc']`.

**Where it goes off:** step 4. Defaults are only applied **per item**, inside the loop. `[]` has no items, so the loop
body never runs and the default is never looked at.

**Say:** "Serializing goes node → type → each item. The node level swaps `null` for the default, and a sequence calls
that again for each item, so each null item gets the item's default. Defaults only ever happen per item, so an empty
list never gets one."

### The bug, explained
**In one sentence:** the item's default is only applied **to each item** in the list, so an empty list (no items)
never asks for the default. It comes back as `[]` instead of `['abc']`.

**Connecting the pieces:**
1. **Symptom:** `serialize([])` gave `[]`, and `serialize([colander.null])` gave `['abc']`. The test says these should match.
2. **Pause 1, the failing call:** `[]` goes `SchemaNode.serialize` → `Sequence.serialize` → `_impl`. In `_impl`,
   `for num, subval in enumerate(value)` runs **zero times** because `value = []`. So `callback` is never called, and `result` stays `[]`.
3. **Pause 2, the passing call:** `[null]` takes the same path, but the loop runs once. `callback` calls
   `subnode.serialize(null)`, and `SchemaNode.serialize` does `if appstruct is null: appstruct = self.default` → `'abc'`.
4. So the default lives in the **per-item** code, and `[]` has no items to reach it.

**Why this is the problem:** no single line is "wrong". A **case is missing**. `Sequence.serialize` already has a
special case for `null` (`if appstruct is null: return null`), but nothing for an empty list. The test's message
states the rule it wants: *"Empty lists should apply defaults just like lists with null values"*, i.e. treat `[]` as `[null]`.

**Say:** "Defaults are applied per item, when an item is null. An empty list has no items, so the default is never
applied. The test wants an empty list to behave like a list with one null item, so I'll turn `[]` into `[null]` at
the start of `Sequence.serialize`, next to the existing null check."

### The fix, explained
```python
if appstruct is null:        # already there
    return null
if appstruct == []:          # new
    appstruct = [null]       # new
```
**What each part does:**
- `if appstruct == []:` catches exactly the empty list. It doesn't touch `null` (handled just above) or non-empty lists.
- `appstruct = [null]` replaces it with a list holding one `null` item. That's the **same input as the passing call**,
  so from here on it follows the path that already works: `_impl` loops once, `callback` → `SchemaNode.serialize(null)`
  → `'abc'`.
- **Why here and not in `_impl` or `SchemaNode.serialize`:** `Sequence.serialize` is the first place that knows this is
  a sequence, and it already handles the other special input (`null`). Putting it here changes only serialize, and
  reuses the existing default logic instead of copying it.

**Before vs after** (real values):
| call | before | after |
|---|---|---|
| `serialize([])` (item default `'abc'`) | `[]` ❌ | `['abc']` ✅ |
| `serialize([colander.null])` | `['abc']` | `['abc']` (unchanged) |
| `serialize(['x'])` | `['x']` | `['x']` (unchanged) |

**Side effect, say it out loud:** for a sequence whose item has **no** default, `serialize([])` now returns
`[<colander.null>]` instead of `[]` (checked). The full suite still passes (506), and it's what this test's rule
asks for, but I'd mention it: "This changes the output for empty lists everywhere, not just when there's a default.
If that's not wanted, the check could be limited to items that have a default."

**Prove it (same breakpoint):** restart at the `result1` red dot, then F11 down into `_impl`. Now VARIABLES shows
`value = [<colander.null>]`, the loop runs once, and the test passes.

### Bug 2 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | What happens to `[]`? | traceback `test_colander.py:4195` → `result1` line, F11 ×3 | `value = []`, the loop never runs | where does `'abc'` come from? |
| 2 | Where does `'abc'` come from? | `result2` line, same F11 path | `SchemaNode.serialize` swaps null for `default`, per item | turn `[]` into `[null]` |

---

## Summary
| Bug | Symptom | Decision line | Fix |
|---|---|---|---|
| 1 | TypeError in `join` | `All.__call__`: `[exc.msg for exc in excs]` | use `e.messages()` and flatten |
| 2 | `[]` instead of `['abc']` | `Sequence.serialize`: an empty list never reaches the per-item default | `[]` → `[null]` |
