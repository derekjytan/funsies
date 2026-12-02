# Colander bug squash: walkthrough and solution

Two planted bugs, **4 failing tests**. All outputs below are real. They come from the original commit
(`796f420`), with the bugs still in. This folder now has both fixes in `src/colander/__init__.py`, so
the suite shows `506 passed`. Each fix site has a `# BUG N` comment with the original line, how it was found, and why the fix works. The flow follows [../README.md](../README.md).

## Setup (interview: a fresh clone opened on its own)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -e ".[testing]"        # or follow the repo's README / contributing.md
python -m pytest tests --no-cov    # exactly as the repo README says; it expects "502 passing tests and 4 failures"
```
Debug with **Python: Debug Current Test File** on `tests/test_colander.py`, or use
`python -m pytest <node id> --no-cov --pdb`.

---

## Step 0: Run the suite
```
FAILED tests/test_colander.py::TestInvalid::test_nested_all_validator_deeply_nested
FAILED tests/test_colander.py::TestInvalid::test_nested_all_validator_one_layer
FAILED tests/test_colander.py::TestInvalid::test_validator_returns_none - TypeError
FAILED tests/test_colander.py::TestSequenceSchema::test_sequence_schema_default
4 failed, 502 passed
```
**Say:** "Three `TestInvalid` failures about `All` validators and None messages, so probably one bug.
And one `SequenceSchema` default failure, probably a second bug."

---

## Bug 1: `All` builds a bad message list (3 tests)

### Step 1: Read the traceback (`test_validator_returns_none`, the simplest)
```
tests/test_colander.py:199   result = exc.asdict()
self = Invalid(<SchemaNode ... (named node1)>, ['validator1', None, 'validator3', None])
src/colander/__init__.py:221     msgs = separator.join(msgs)
E   TypeError: sequence item 1: expected str instance, NoneType found
```
The deeply nested test shows the same crash, but with `list found`:
`self = Invalid(..., [[[['msg1', None], 'msg2'], None], 'msg3'])`.

**Say:** "`join` needs a flat list of strings. We're giving it None, or lists inside lists. pytest's `self=` shows
the exception's `msg` is already like that, so the bad value was **built before** `asdict` ran."

### Step 2: Read the test
`validator = colander.All(...)` wraps validators. Some raise `Invalid(node, None)`, which means "no message".
It expects `{"node1": "msg1; msg2; msg3"}`: **None dropped, nesting flattened.**

### Pause 1: The crash site
**Do:** breakpoint at `src/colander/__init__.py:221` (from the traceback): `msgs = separator.join(msgs)`.
Debug the test file.

**You see:** VARIABLES `msgs = [[[['msg1', None], 'msg2'], None], 'msg3']`.
**Read backwards** to where `msgs` was filled, a few lines up: `exc.msg and msgs.extend(exc.messages())`.
Cmd+click `messages`. Its docstring: *"If the msg attribute is iterable, it is returned"*, so a list
msg is passed through unchanged, and *"If the value is None, an empty list is returned."*

**What it tells you:** `asdict` just passes the msg along. The nested list is the exception's own `msg`, so look at **who created it**.

### Pause 2: The creator (not on the stack, so click the test frame)
**Do:** in CALL STACK, click the test frame. It calls `validator(node, None)` with `validator = colander.All(...)`.
Cmd+click `All` and go to `__call__`:
```python
if excs:
    exc = Invalid(node, [exc.msg for exc in excs])
```
Breakpoint on that line, then restart.

**You see (VARIABLES):** `excs` = the child exceptions. Expand them: one `msg = 'validator1'`, one `msg = None`.
In the nested test, an inner `All`'s msg is `['msg1', None]`. **DEBUG CONSOLE:**
```
>>> [e.msg for e in excs]
['validator1', None, 'validator3', None]
>>> [m for e in excs for m in e.messages()]
['validator1', 'validator3']
```
**What it tells you:** this line uses raw `.msg`, which keeps the None and keeps an inner list as one element.
`messages()`, the method we read in Pause 1, already handles both cases.

**Say:** "This is where the list is created. It takes raw `.msg`. Using `messages()` drops the None and unpacks the lists."

### Fix (one line)
```python
exc = Invalid(node, [m for e in excs for m in e.messages()])
```
**Why it works:** `messages()` returns `[]` for None and the list itself for a list. The nested loop puts all
of those into one flat list. With nested `All`s, each inner `All` has already flattened its own msg, so it works at
any depth. Prove it: the same console line at the breakpoint, then 3 tests pass.

---

## Bug 2: An empty list skips the item default (`test_sequence_schema_default`): wrong output

### Step 1: Read the failure
```
E   AssertionError: Lists differ: [] != ['abc'] : Empty lists should apply defaults just like lists with null values
tests/test_colander.py:4195
```
### Step 2: Read the test
```python
item = colander.SchemaNode(colander.String(), default="abc")
result1 = schema.serialize([])              # gives []
result2 = schema.serialize([colander.null]) # gives ['abc']
```
**Say:** "A list with a null item gets the default. An empty list gets nothing. The test says they should match."

### Pause 1: Follow `serialize([])`
**Do:** breakpoint in the test on `result1 = schema.serialize([])`. Step Into (F11) to get
`SchemaNode.serialize`: `if appstruct is null: appstruct = self.default`, then `self.typ.serialize(...)`.
Step Into that to get `Sequence.serialize`, then step to its `_impl` call and Step Into.

**You see in `_impl`:** `for num, subval in enumerate(value):` with VARIABLES `value = []`.
Step Over, and the loop body **never runs**. `result = []` is returned.

### Pause 2: Compare with the passing call
Run on to `result2 = schema.serialize([colander.null])` and follow the same path. Now the loop runs once
with `subval = <colander.null>`. `callback` → `subnode.serialize(null)` → `SchemaNode.serialize` replaces null with
`self.default` → `'abc'`.

**What it tells you:** the default is only applied **per item**. With no items, nothing asks for the default.
The decision belongs at the start of `Sequence.serialize`, where it already special-cases `null`.

### Fix (two lines, in `Sequence.serialize`, next to the existing null check)
```python
if appstruct is null:
    return null
if appstruct == []:
    appstruct = [null]
```
**Why it works:** an empty list becomes `[null]`, so it takes exactly the same path as `result2`, and the item's
default is applied. **Say out loud:** this changes behavior for every empty sequence serialize, which is what this
test asks for. Mention it to the interviewer as a side effect.

---

## Summary
| Bug | Symptom | Decision line | Fix |
|---|---|---|---|
| 1 | TypeError in `join` | `All.__call__`: `[exc.msg for exc in excs]` | use `e.messages()` and flatten |
| 2 | `[]` instead of `['abc']` | `Sequence.serialize`: an empty list never reaches the per-item default | `[]` → `[null]` |
