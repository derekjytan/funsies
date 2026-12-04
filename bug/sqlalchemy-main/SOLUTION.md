# SQLAlchemy bug squash: walkthrough and solution

SQLAlchemy `2.1.0b1` with **two planted bugs** across the whole `test/` folder:
1. The declarative class registry never cleans up its root module marker (2 tests).
2. The MySQL type compiler drops `UNSIGNED` (21 tests).

All outputs are real runs of this folder before it was fixed. Both fixes are now applied. Each fix site has a
`# BUG N` comment with the original code, how it was found, and why the fix works.
The flow follows [../README.md](../README.md).

> `INTERVIEWDB_STRIPE_BUG_SQUASH_ROUND_QUESTIONS.txt` only says more questions exist on InterviewDB. There are no instructions in it.
> Full run: `test/base` + `test/sql` + `test/orm` gave 2 failed / 17,246 passed (~75s). Everything else gave 21 failed / 5,575 passed (~6.5 min).

## Setup (interview: a fresh clone opened on its own)
The suite is big, so follow `README.unittests.rst`. For a plain run against in-memory SQLite:
```bash
python3 -m venv venv && source venv/bin/activate
pip install pytest typing_extensions greenlet
python -m pytest test/base test/sql test/orm -q -p no:cacheprovider    # ~75s
```
The test bootstrap loads `lib/` from the repo, and the traceback paths confirm it (`.../sqlalchemy-main/lib/sqlalchemy/...`).
Debug with **Python: Debug Current Test File** on the failing test file.

---

## Step 0: Run the suite
```
FAILED test/orm/declarative/test_clsregistry.py::ClsRegistryTest::test_class_cleanout
FAILED test/orm/declarative/test_clsregistry.py::ClsRegistryTest::test_dupe_classes_cleanout
2 failed, 17246 passed, 586 skipped in 73.79s
```
**Say:** "Two failures out of 17,000, both `cleanout` tests in the class registry, so probably one bug. I'll start with the simpler one, `test_class_cleanout`."

## Step 1: Read the failure
```
test/orm/declarative/test_clsregistry.py:250, in test_class_cleanout
AssertionError: Class registry is expected to be empty once the class is removed.
assert 1 == 0
```
**Say:** "Wrong state, not a crash. After the class is deleted and garbage collected, one entry is still registered."

## Step 2: Read the test
```python
clsregistry._registries.clear()
base = registry()
f1 = MockClass(base, "foo.bar.Foo")
clsregistry._add_class("Foo", f1, base._class_registry)
eq_(len(clsregistry._registries), 6)        # passes: 6 markers created
del f1
gc_collect()
eq_(len(clsregistry._registries), 0, "...")  # fails: 1 left
```
**Say:** "Adding one class creates 6 tracking objects. When the class is garbage collected they should all go away, and one doesn't."

---

## Pause 1: What's left over?
**Do:** Cmd+click `test/orm/declarative/test_clsregistry.py:250` in the terminal traceback. It's the failing
`eq_(len(clsregistry._registries), 0, ...)`. Click left of it (a red dot appears), then **Debug Current Test File**.

**You see (DEBUG CONSOLE).** The first line is copied from the line you're paused on. The second shows what's in it rather than just the count:
```
>>> len(clsregistry._registries)
1
>>> list(clsregistry._registries)
[<sqlalchemy.orm.clsregistry._ModuleMarker object ...>]
```
Expand it in VARIABLES (or Watch `list(clsregistry._registries)[0].name`):
`name = '_sa_module_registry'`, `parent = None`, `contents = {}`.

**What it tells you:** the leftover is the **root** module marker. It's empty (`contents = {}`), so everything under it was removed, but the root itself is still registered. It's also the only marker with `parent = None`.

**Say:** "Its children were cleaned up, and it's empty itself, but it was never discarded. It's also the only one without a parent. That's suspicious."

## Pause 2: Who removes markers from `_registries`?
**Do:** Cmd+click `_registries` on the test line you're paused on. It jumps to `_registries: Set[...] = set()` in
`clsregistry.py`. Right-click `_registries` → **Find All References** (Shift+F12). The list shows every place
it's used: `_registries.add(self)` in the markers' `__init__`s, and `_registries.discard(self)` in **two** `_remove_item`
methods. **Say:** "Something has to take markers back out. Let me see every place that touches this set." The two discards:
```python
# _MultipleClassMarker._remove_item
self.contents.discard(ref)
if not self.contents:
    _registries.discard(self)          # always, once empty

# _ModuleMarker._remove_item
self.contents.pop(name, None)
if not self.contents and self.parent is not None:
    self.parent._remove_item(self.name)
    _registries.discard(self)          # only if it HAS a parent
```
Set a breakpoint on `self.contents.pop(name, None)` in `_ModuleMarker._remove_item` with condition `self.parent is None`,
and restart. When it stops (`self.name = '_sa_module_registry'`), press F10 twice. `self.contents` becomes `{}`, the `if` is
**False** (because `self.parent is None`), and `_registries.discard(self)` is **skipped**.

**What it tells you:** the empty check and the "tell my parent" step were merged into one condition, so a marker
with no parent (the root) never discards itself. The sibling class `_MultipleClassMarker` shows the intended
pattern: discard whenever it's empty.

**Say:** "This is the decision line. The `parent is not None` check should only guard the call to the parent, not the discard."

## Fix (split the condition)
```python
def _remove_item(self, name: str) -> None:
    self.contents.pop(name, None)
    if not self.contents:
        if self.parent is not None:
            self.parent._remove_item(self.name)
        _registries.discard(self)
```
**Why it works:** every empty marker now discards itself, and only markers with a parent tell the parent. The root (`parent = None`)
is removed when it becomes empty, so the count reaches 0. `test_dupe_classes_cleanout` fails the same way (the root is left
after each loop), so it's fixed too. Verified: `test_clsregistry.py` → **21 passed**.

**Prove it:** same conditional breakpoint, F10, and `_registries.discard(self)` now runs. Then `len(clsregistry._registries)` at line 250 is `0`.

---

## Summary
| Symptom | Leftover | Decision line | Fix |
|---|---|---|---|
| `assert 1 == 0` after gc | root `_ModuleMarker '_sa_module_registry'` (parent None) | `_ModuleMarker._remove_item`: `if not self.contents and self.parent is not None:` | split it: always discard when empty, and only call the parent if there is one |

---

## Bug 2: MySQL drops `UNSIGNED` (`test/dialect/mysql/test_types.py`, 21 tests)

### Step 0/1: The failures and the message
```
FAILED test/dialect/mysql/test_types.py::TypeCompileTest::test_numeric[BIGINT-args35-kw35-BIGINT(4) UNSIGNED]
FAILED ...test_numeric[BIGINT-args37-kw37-BIGINT(4) UNSIGNED ZEROFILL]
FAILED ...test_boolean_compile[type_3-TINYINT(1) UNSIGNED]
... 21 in total, all with UNSIGNED in the name
AssertionError: 'BIGINT(4)' != 'BIGINT(4) UNSIGNED' on dialect <...MySQLDialect_mysqldb ...>
```
**Say:** "Every failure has UNSIGNED in its name, and the output is just missing that word. The ZEROFILL cases still get
ZEROFILL, so whatever appends those modifiers runs. Only the UNSIGNED part is missing."

### Step 2: The test
```python
def test_numeric(self, type_, args, kw, res):
    type_inst = type_(*args, **kw)
    self.assert_compile(type_inst, res)
```
Compile a type such as `mysql.BIGINT(4, unsigned=True)` and compare it to the expected DDL string.

### Pause 1: Find the code that appends these words
**Say:** "`ZEROFILL` does get added and `UNSIGNED` doesn't, and they're the same kind of modifier. If I find the code
that appends ZEROFILL, the UNSIGNED code should be right next to it."

**Do:** Cmd+Shift+F, search `" ZEROFILL"` (the word from the test names, with the leading space it has in the output),
limited to `lib/`. There's one hit that appends it, in `lib/sqlalchemy/dialects/mysql/base.py`:
```python
def _extend_numeric(self, type_, spec):
    "Extend a numeric-type declaration with MySQL specific extensions."
    if not self._mysql_type(type_):
        return spec
    if type_.zerofill:
        spec += " ZEROFILL"
    return spec
```
Reading it, **nothing looks at `unsigned`**. Check it with the debugger before calling it the bug: breakpoint on
`if type_.zerofill:` → condition `type_.unsigned` (the flag the test passes as `unsigned=True`). Open
`test/dialect/mysql/test_types.py` → **Debug Current Test File**.

**You see:**
- CALL STACK: `_extend_numeric` ← `visit_BIGINT` (or another `visit_<TYPE>`) ← … ← `assert_compile` ← `test_numeric`. So this really is
  on the path of the failing test.
- VARIABLES: `type_.unsigned = True`, `type_.zerofill = False`, `spec = 'BIGINT(4)'`.

F10 twice: `zerofill` is False, so it returns `'BIGINT(4)'` unchanged.

**Say:** "The flag is set on the type, and this function is where the modifiers get appended. It never looks at
unsigned. That's the bug."

### Fix
```python
if type_.unsigned:
    spec += " UNSIGNED"
if type_.zerofill:
    spec += " ZEROFILL"
```
**Why it works:** UNSIGNED is appended the same way ZEROFILL is, and before it, because the expected strings are
`... UNSIGNED ZEROFILL`. Verified: `test_clsregistry.py` + `mysql/test_types.py` gives **143 passed**.

## Summary (both bugs)
| Bug | Tests | Decision line | Fix |
|---|---|---|---|
| 1 | 2 `cleanout` tests | `clsregistry._ModuleMarker._remove_item` | always discard when empty, and only call the parent if there is one |
| 2 | 21 MySQL `UNSIGNED` tests | `mysql/base.py` `_extend_numeric` | add the `type_.unsigned` check before zerofill |
