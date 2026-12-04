# Colander bug squash: walkthrough and solution

Two planted bugs, **4 failing tests**. All outputs below are real. They come from the original commit
(`796f420`), with the bugs still in. This folder now has both fixes in `src/colander/__init__.py`, so
the suite shows `506 passed`. Each fix site has a `# BUG N` comment with the original line, how it was found, and why the fix works. The flow follows [../README.md](../README.md).

## Setup (interview: a fresh clone opened on its own)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -e ".[testing]"        # or follow the repo's README / contributing.md
python -m pytest tests --no-cov    # the README says bare `pytest`; use python -m so it's the venv's pytest. expects "502 passing tests and 4 failures"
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
**Do:** Cmd+click `tests/test_colander.py:199` in the traceback. Read upwards from `result = exc.asdict()`:
```python
validator = colander.All(validator1, validator2, validator3, validator4)   # 2 and 4 raise Invalid(node, None)
with self.assertRaises(colander.Invalid) as cm:
    validator(node, None)
exc = cm.exception
result = exc.asdict()
self.assertEqual(result, {"node1": "validator1; validator3"})
```
**Say:** "`All` runs four validators. Two of them raise with a `None` message. The test wants the None ones
**dropped**: `validator1; validator3`."

### Pause 1: The crash site
**Do:** Cmd+click `src/colander/__init__.py:221` in the same traceback. It opens on `msgs = separator.join(msgs)`.
Two lines above it is `msgs = interpolate(msgs)`. Cmd+click `interpolate`: it uses `yield`, so it returns a
generator, and on line 221 VARIABLES would only show `<generator object>`. So put the red dot on
**`msgs = interpolate(msgs)`** instead, where `msgs` is still a list.
Other tests go through `asdict` too, so right-click the dot → Edit Breakpoint → condition
`not all(isinstance(m, str) for m in msgs)`. That's the error message turned into a check: "not every item is a str".
Open `tests/test_colander.py` → **Debug Current Test File**.

**You see:**
```
CALL STACK   asdict __init__.py / test_validator_returns_none test_colander.py 199
VARIABLES    msgs = ['validator1', None, 'validator3', None]
             exc  = Invalid(... ['validator1', None, 'validator3', None])
```
(If the CALL STACK shows a different failing test, such as a nested one, that's fine. F5 until it's this one, or just
follow that one, since it's the same bug.)

**Read backwards** to where `msgs` was filled, a few lines up: `exc.msg and msgs.extend(exc.messages())`.
Cmd+click `messages` and read its docstring: *"If the `msg` attribute is iterable, it is returned. … If the value is
`None`, an empty list is returned."*

**What it tells you:** `exc.msg` is already the list `['validator1', None, 'validator3', None]`. `messages()` hands a
list back unchanged, so `asdict` is only **passing along** a bad msg. Who built that list?

**Say:** "The Nones are already inside the exception's message, so asdict isn't the cause. I need to find who created
this exception."

### Pause 2: The creator (not on the stack anymore, so click the test frame)
**Do:** in CALL STACK, click the `test_validator_returns_none` frame. Reading up from line 199, `exc` came from
`validator(node, None)`, and `validator = colander.All(...)`. Cmd+click `All` to open the class, and scroll down
to its `__call__` (the method that runs when you call `validator(...)`):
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
Put a red dot on the `exc = Invalid(...)` line and restart (Cmd+Shift+F5).

**You see (VARIABLES):** expand `excs`. There are four `Invalid`s, with `msg = 'validator1'`, `None`, `'validator3'`, `None`.

**DEBUG CONSOLE.** The first line is copied from the line you're paused on. The second uses `messages()`, the method
whose docstring you just read in Pause 1:
```
>>> [exc.msg for exc in excs]
['validator1', None, 'validator3', None]
>>> [m for e in excs for m in e.messages()]
['validator1', 'validator3']
```
**What it tells you:** this line uses the raw `.msg`, which keeps the None (and, in the nested tests, keeps an inner
`All`'s list as one element). `messages()` already turns None into `[]` and returns a list as-is, so looping
over it drops the Nones and flattens the lists.

**Say:** "This is where the list is created. It takes raw `.msg`. Using `messages()` drops the None and unpacks the lists."

### Fix (one line)
```python
exc = Invalid(node, [m for e in excs for m in e.messages()])
```
**Why it works:** `messages()` returns `[]` for None and the list itself for a list. The nested loop puts all
of those into one flat list. With nested `All`s, each inner `All` has already flattened its own msg, so it works at
any depth.

**Prove it:** same breakpoint, F10. Now `exc.msg` in VARIABLES is `['validator1', 'validator3']`. The conditional
breakpoint in `asdict` no longer stops, and all 3 `TestInvalid` tests pass.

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
**Do:** Cmd+click `tests/test_colander.py:4195` in the traceback (the `assertEqual`). Read up two lines and
put the red dot on `result1 = schema.serialize([])`, then **Debug Current Test File**. Step Into (F11) to get
`SchemaNode.serialize`: `if appstruct is null: appstruct = self.default`, then `self.typ.serialize(...)`.
Step Into that to get `Sequence.serialize`, then step to its `_impl` call and Step Into.

**You see in `_impl`:** `for num, subval in enumerate(value):` with VARIABLES `value = []`.
Step Over, and the loop body **never runs**. `result = []` is returned.

### Pause 2: Compare with the passing call
Put a red dot on `result2 = schema.serialize([colander.null])` in the test, F5, and follow the same path with F11. Now the loop runs once
with `subval = <colander.null>`. `callback` → `subnode.serialize(null)` → `SchemaNode.serialize` replaces null with
`self.default` → `'abc'`.

**What it tells you:** the default is only applied **per item**. With no items, nothing asks for the default.
The decision belongs in `Sequence.serialize`, which you just stepped through. Its first lines already special-case `null`.

### Fix (two lines, in `Sequence.serialize`, next to the existing null check)
```python
if appstruct is null:
    return null
if appstruct == []:
    appstruct = [null]
```
**Why it works:** an empty list becomes `[null]`, so it takes exactly the same path as `result2`, and the item's
default is applied.

**Prove it:** same breakpoint on `result1`, F11 down into `_impl`. Now VARIABLES shows `value = [<colander.null>]`,
the loop runs once, and the test passes. **Say out loud:** this changes behavior for every empty sequence serialize, which is what this
test asks for. Mention it to the interviewer as a side effect.

---

## Summary
| Bug | Symptom | Decision line | Fix |
|---|---|---|---|
| 1 | TypeError in `join` | `All.__call__`: `[exc.msg for exc in excs]` | use `e.messages()` and flatten |
| 2 | `[]` instead of `['abc']` | `Sequence.serialize`: an empty list never reaches the per-item default | `[]` → `[null]` |
