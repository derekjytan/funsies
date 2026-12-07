# SQLAlchemy bug squash: walkthrough and solution

SQLAlchemy `2.1.0b1` with **two planted bugs**. In the interview this project comes as **GitHub issues**, one per part,
and each issue gives you the exact command to run and the result to expect:
| Part | Issue | Command | Before the fix | After the fix |
|---|---|---|---|---|
| 1 | #1 Set up the test environment | see Setup below | — | — |
| 2 | #2 MySQL type compiler drops `UNSIGNED` | `python -m pytest test/dialect/mysql/test_types.py` | `21 failed, 101 passed, 57 skipped` | `122 passed, 57 skipped` |
| 3 | #3 Memory growth when creating mapped classes dynamically | `python -m pytest test/orm/declarative/test_clsregistry.py` | `2 failed, 19 passed` | `21 passed` |

**For this project only:** don't run the whole suite (~34,000 tests, 10+ minutes). Run the command each issue gives you, and
compare your count with its expected result. The fixes build on each other: Issue #3 says "keeping your fix for Issue #2".
Issue #3 also says to fix it "without weakening their assertions", so never edit the tests.

All outputs are real runs of this folder before it was fixed. Both fixes are now applied. Each fix site has a
`# BUG (Issue #N)` comment with the original code, how it was found, and why the fix works.

The flow follows [../README.md](../README.md):
- **every pause starts with a question** and says why we're asking it
- every expression says where it came from
- no Ctrl+G
- every pause has **Understand the code (show how you know)**: each fact comes with what you read, clicked or saw
  that tells you it. Each bug has **How the code works** (built only from those facts) before **The bug, explained**
  and **The fix, explained**

## Setup: Issue #1 (follow it exactly)
These are the issue's own steps:
```bash
git clone git@github.com:stripe-interview/sqlalchemy.git
cd sqlalchemy
git checkout <the revision in the issue>

python --version                       # must be 3.11. With pyenv: pyenv local 3.11.10 first
python -m venv venv
source ./venv/bin/activate             # Windows PowerShell: .\venv\Scripts\Activate.ps1

python -m pip install -e .             # installs sqlalchemy from this folder, plus its dependencies
python -m pip install pytest==8.3.5
python -m pip check                    # checks nothing installed conflicts

python -m pytest test/dialect/mysql/test_types.py
```
**Expected (from the issue):** `21 failed, 101 passed, 57 skipped`. The skipped tests need a real MySQL/MariaDB server.
The exercise uses SQLite, so that's fine. These 21 failures are where Issue #2 starts.

Say while it runs: "`-e .` installs the repo in editable mode, so my edits under `lib/` are what the tests run."
The traceback paths confirm it (`.../lib/sqlalchemy/...`).

**Debug one test at a time (do this once):**
1. Cmd+Shift+P → **Python: Select Interpreter** → `./venv`.
2. Cmd+Shift+P → **Python: Configure Tests** → **pytest**. If it then asks for a folder, pick `.` (root folder).
   ⚠️ Often it asks nothing and seems to do nothing. That's normal: it has saved "use pytest" and is finding tests
   in the background. Open the **Testing** panel (beaker icon) to see the progress or an error. If nothing shows up:
   - Check that the open folder is the project itself (File → Open Folder → `sqlalchemy`), not a parent folder.
   - Check the interpreter is `./venv` (step 1). A Python without pytest fails to find tests without telling you.
   - Read View → Output → **Python** for the reason.
3. Open a test file. A green ▶ appears next to every `def test_...`.
4. To debug a failing test: **right-click the ▶ next to it → Debug Test**. Only that test runs, so red dots in shared code
   stop only for it.
5. Finding the tests is quick: `pytest --collect-only` lists all ~34,000 in about 5 seconds. So if no ▶ icons show up
   after half a minute, it isn't still loading. Check the folder and interpreter in step 2. To find a test, open the
   issue's test file, or type its name in the Testing panel's filter box.
6. If the ▶ icons never appear, use the backup: `python -m pytest "<test id from the FAILED line>" --pdb`.


---

## Part 2 (Issue #2): MySQL drops `UNSIGNED` (`test/dialect/mysql/test_types.py`, 21 tests)

### Step 0/1: Run the issue's command, read the failures
`python -m pytest test/dialect/mysql/test_types.py` → `21 failed, 101 passed, 57 skipped`, matching the issue.
```
FAILED test/dialect/mysql/test_types.py::TypeCompileTest::test_numeric[BIGINT-args35-kw35-BIGINT(4) UNSIGNED]
FAILED ...test_numeric[BIGINT-args37-kw37-BIGINT(4) UNSIGNED ZEROFILL]
FAILED ...test_boolean_compile[type_3-TINYINT(1) UNSIGNED]
... 21 in total, all with UNSIGNED in the name
AssertionError: 'BIGINT(4)' != 'BIGINT(4) UNSIGNED' on dialect <...MySQLDialect_mysqldb ...>
```
**Say:** "Every failure has UNSIGNED in its name, and the output is just missing that word. The ZEROFILL cases still get
ZEROFILL, so whatever appends those modifiers does run. Only the UNSIGNED part is missing."

### Step 2: The test
Cmd+click the `test_types.py` line in the traceback:
```python
def test_numeric(self, type_, args, kw, res):
    type_inst = type_(*args, **kw)
    self.assert_compile(type_inst, res)
```
It compiles a type such as `mysql.BIGINT(4, unsigned=True)` and compares the result with the expected DDL string.

⚠️ **No ▶ next to `def test_numeric`?** It's on the decorator line instead, `@testing.combinations(` (line 39, far
above the `def`). `combinations` turns the test into one test per row of that list, and pytest reports the test's
location as the decorator line. So start it from the **Testing** panel instead (Pause 1, step 3).

### Pause 1: Which code appends the modifiers, and does it look at `unsigned`?
**Where we are:** `ZEROFILL` gets added and `UNSIGNED` doesn't, and they're the same kind of modifier.

**Question:** where's the code that appends `ZEROFILL`? The `UNSIGNED` code should be right next to it, and I want to
see why it doesn't run. This is wrong output, so I find **who writes the text**, starting from the part that works.

**Get there:**
1. Cmd+Shift+F `" ZEROFILL"`, limited to `lib/`. **Why that text:** it's the word from the test names, with the
   leading space it has in the output. There's one hit that appends it, in `lib/sqlalchemy/dialects/mysql/base.py`:
   ```python
   def _extend_numeric(self, type_, spec):
       "Extend a numeric-type declaration with MySQL specific extensions."
       if not self._mysql_type(type_):
           return spec
       if type_.zerofill:
           spec += " ZEROFILL"
       return spec
   ```
   Reading it: **nothing looks at `unsigned`**. But first I check it with the debugger, to be sure this is really on the
   failing test's path.
2. Click left of `if type_.zerofill:`. A red dot appears. No condition is needed, because the next step runs only
   the one failing case.
3. **Run just the failing case from the Testing panel.** `test_numeric` has no ▶ next to its `def` (see the ⚠️ in Step 2):
   - Click the **Testing** icon (the beaker) in the left sidebar.
   - Type `UNSIGNED` in the filter box at the top. The tests listed are the failing cases from the FAILED lines.
   - Right-click `test_numeric[BIGINT-args35-kw35-BIGINT(4) UNSIGNED]` (the first FAILED line) → **Debug Test**.
   - **Why this one case:** `test_numeric` is generated from a long list of type cases, and most of them pass. Running
     only the failing case means the red dot stops only for it.
   - Say: "This test is generated from a list of combinations, so I'll debug the exact case from the FAILED line."

**Understand the code (show how you know):** when it stops, I use the CALL STACK to see how I got here:
| I read / click / see | So I know |
|---|---|
| Scroll up from `_extend_numeric` to its class: `class MySQLTypeCompiler(compiler.GenericTypeCompiler)`, full of methods named `visit_NUMERIC`, `visit_BIGINT`, `visit_MEDIUMINT`… | A **type compiler** turns type objects into SQL text, with one `visit_<TYPE>` method per type |
| CALL STACK: click the frame below `visit_BIGINT`, `_compiler_dispatch` in `visitors.py`. Docstring: *"Look for an attribute named `visit_<visit_name>` on the visitor, and call it"* | That's how `visit_BIGINT` was picked: by the type's name |
| Click the `visit_BIGINT` frame: `"BIGINT(%(display_width)s)" % {...}`, passed to `self._extend_numeric(type_, ...)` | It builds the base text, `BIGINT(4)`, and hands it to `_extend_numeric` to finish |
| `_extend_numeric`'s docstring: *"Extend a numeric-type declaration with MySQL specific extensions"*, then `if type_.zerofill: spec += " ZEROFILL"` → `return spec` | It adds a word for each MySQL-only flag that's set, and returns the result |
| Its first lines: `if not self._mysql_type(type_): return spec`. Cmd+click `_mysql_type`: `return isinstance(type_, (_StringType, _NumericCommonType))` | That's just a guard: only MySQL's own types have these flags |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Is this on the failing test's path? | CALL STACK | always look here first | `_extend_numeric` ← `visit_BIGINT` (or another `visit_<TYPE>`) ← … ← `assert_compile` ← `test_numeric` |
| Is the flag set? | VARIABLES → `type_` → `unsigned`, `zerofill` | in VARIABLES | `unsigned = True`, `zerofill = False` |
| What's the text so far? | VARIABLES → `spec` | in VARIABLES | `'BIGINT(4)'` |
| What gets returned? | F10 twice | stepping | `zerofill` is False, so it returns `'BIGINT(4)'` unchanged |

**Answer:** the flag is set on the type, and this is the function that appends modifiers, but it never looks at `unsigned`.

**Next question (the fix):** add UNSIGNED the same way ZEROFILL is added. In which order? The expected strings say
`... UNSIGNED ZEROFILL`, so UNSIGNED goes first.

**Say:** "The flag is set on the type, and this function is where the modifiers get appended. It never looks at
unsigned. That's the bug."

### How the code works (what the investigation taught us)
**The path:**
1. **`mysql.BIGINT(4, unsigned=True)`** creates a type object that stores its options: `display_width = 4`,
   `unsigned = True`, `zerofill = False` (seen in VARIABLES, Pause 1).
2. **`assert_compile(type_inst, res)`** compiles the type with the MySQL dialect and compares the text (Step 2, Call Stack).
3. **The MySQL type compiler** calls `visit_BIGINT` (one `visit_<TYPE>` per type). It writes the base text, `BIGINT(4)`.
4. **`_extend_numeric(type_, spec)`** is the shared helper every numeric `visit_<TYPE>` calls. It appends the MySQL-only
   modifier words for the flags that are set, and returns the full text (Pause 1).

**What should happen for this test:** step 4 sees `unsigned = True` and appends ` UNSIGNED`, giving `BIGINT(4) UNSIGNED`.
With `zerofill` too, it gives `BIGINT(4) UNSIGNED ZEROFILL`.

**Where it goes off:** step 4 only has a check for `zerofill`. The `unsigned` flag is stored correctly in step 1, but
nothing ever reads it.

**Say:** "A MySQL type object stores its options as attributes. The type compiler has one `visit_` method per type that
writes the base name, like `BIGINT(4)`, and then all the numeric ones call `_extend_numeric` to append the modifier words.
So if a modifier is missing for every numeric type, `_extend_numeric` is the one place to look."

### The bug, explained
**In one sentence:** `_extend_numeric`, the function that adds MySQL's numeric modifiers to the type's DDL, only
checks `zerofill`, so `unsigned=True` is silently ignored, and `UNSIGNED` never appears.

**Connecting the pieces:**
1. **Symptom:** 21 failures, all with `UNSIGNED` in the name, e.g. `'BIGINT(4)' != 'BIGINT(4) UNSIGNED'`. The
   ZEROFILL cases still get `ZEROFILL`, so the modifier code runs. It just skips one modifier.
2. **Step 2:** the test builds a type like `mysql.BIGINT(4, unsigned=True)` and compiles it to a string.
3. **Pause 1:** searching for `" ZEROFILL"` finds `_extend_numeric`. Debugging only the failing `UNSIGNED` case from the Testing panel:
   - the Call Stack shows `visit_BIGINT` ← … ← `assert_compile` ← `test_numeric`, so it's on the failing path.
   - VARIABLES shows `type_.unsigned = True` and `spec = 'BIGINT(4)'`.
   - The function returns `spec` unchanged.

**Why this is the problem:** a **missing check**. The flag is stored on the type correctly (`type_.unsigned = True`),
and this is the function every numeric `visit_<TYPE>` calls to add modifiers, but it only has an `if` for one of them:
| type | flags | expected | got |
|---|---|---|---|
| `BIGINT(4, unsigned=True)` | unsigned | `BIGINT(4) UNSIGNED` | `BIGINT(4)` ❌ |
| `BIGINT(4, zerofill=True)` | zerofill | `BIGINT(4) ZEROFILL` | `BIGINT(4) ZEROFILL` ✅ |
| `BIGINT(4, unsigned=True, zerofill=True)` | both | `BIGINT(4) UNSIGNED ZEROFILL` | `BIGINT(4) ZEROFILL` ❌ |

**Say:** "The `unsigned` flag is set on the type, and this is the one function that appends MySQL's numeric modifiers.
It handles ZEROFILL and never checks UNSIGNED, so the word is just never written. I'll add the same kind of check
for UNSIGNED."

### The fix, explained
```python
if type_.unsigned:           # new
    spec += " UNSIGNED"      # new
if type_.zerofill:
    spec += " ZEROFILL"
```
**What each part does:**
- `if type_.unsigned:` reads the flag that VARIABLES showed is `True`.
- `spec += " UNSIGNED"` appends the word with a leading space, the same way ZEROFILL is appended.
- **Why before ZEROFILL:** the expected strings are `... UNSIGNED ZEROFILL`, and that's the order MySQL writes them in.

**Before vs after** (real compiled output):
| type | before | after |
|---|---|---|
| `BIGINT(4, unsigned=True)` | `BIGINT(4)` | `BIGINT(4) UNSIGNED` ✅ |
| `BIGINT(4, unsigned=True, zerofill=True)` | `BIGINT(4) ZEROFILL` | `BIGINT(4) UNSIGNED ZEROFILL` ✅ |
| `BIGINT(4)` / `BIGINT(4, zerofill=True)` | unchanged | unchanged |

**Why this fixes all 21 tests:** every numeric MySQL type (`BIGINT`, `TINYINT`, `DECIMAL`, …) and the boolean-as-TINYINT
case go through `_extend_numeric`, so one check covers all of them. Verified: `test_clsregistry.py` +
`mysql/test_types.py` gives **143 passed**.

**What it doesn't change:** types without `unsigned=True` produce exactly the same DDL as before.

**Prove it (same breakpoint):** F10, and `spec` becomes `'BIGINT(4) UNSIGNED'`.

### Part 2 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | Who appends modifiers, and does it check `unsigned`? | Cmd+Shift+F `" ZEROFILL"` → red dot on `if type_.zerofill:` → Testing panel, filter `UNSIGNED`, Debug Test on that case | Call Stack confirms the path; `unsigned=True` is never checked | add it before ZEROFILL |

---

## Part 3 (Issue #3): The class registry keeps one marker (`test/orm/declarative/test_clsregistry.py`, 2 tests)

### Step 0: Run the issue's command
**Why:** the issue names the two tests and gives the count to expect, so I check I can reproduce it first. I keep my
Issue #2 fix in place, as the issue says.
```
python -m pytest test/orm/declarative/test_clsregistry.py
FAILED test/orm/declarative/test_clsregistry.py::ClsRegistryTest::test_class_cleanout
FAILED test/orm/declarative/test_clsregistry.py::ClsRegistryTest::test_dupe_classes_cleanout
2 failed, 19 passed
```
**Say:** "That matches the issue: 2 failed, 19 passed, and they're the two `cleanout` tests it names. Both are about the
class registry, so probably one bug. I'll start with the simpler one, `test_class_cleanout`."

### Step 1: Read the failure
```
test/orm/declarative/test_clsregistry.py:250, in test_class_cleanout
AssertionError: Class registry is expected to be empty once the class is removed.
assert 1 == 0
```
**Say:** "Wrong state, not a crash. After the class is deleted and garbage collected, one entry is still registered.
There's no crash site, so I start at the test's check, line 250."

### Step 2: Read the test (it's the spec)
Cmd+click `test/orm/declarative/test_clsregistry.py:250` in the terminal, and read up from it:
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
**Say:** "Adding one class creates 6 tracking objects in `_registries`. When the class is garbage collected they should
all go away, and one doesn't. I want to know **which** one is left, because that tells me which cleanup didn't run."

### Pause 1: What's left over?
**Where we are:** one entry stays in `_registries` after cleanup.

**Question:** which object is it? If I can see what's special about the leftover, I'll know which cleanup code to look at.

**Get there:**
1. You're on line 250 from Step 2, the failing `eq_(len(clsregistry._registries), 0, ...)`. Click left of it (red dot).
   **Why here:** it's the moment the test checks, so cleanup has already happened.
2. **Right-click the ▶ next to `def test_class_cleanout` → Debug Test**.

**Understand the code (show how you know):** I read the test from the top while paused, and click into what I don't know:
| I read / click / see | So I know |
|---|---|
| Cmd+click `_registries` on the red-dot line (or, if that does nothing, Cmd+Shift+F `_registries` in `lib/`): `_registries: Set[_ClsRegistryToken] = set()`, at the top of `clsregistry.py` | It's one module-level set. The file's docstring says it handles *"the string class registry used by declarative"* |
| Cmd+click `MockClass` in the test: `self.__module__ = ".".join(tokens[0:-1])`, `self.__name__ = tokens[-1]` | `"foo.bar.Foo"` becomes a fake class named `Foo` in module `foo.bar` |
| Cmd+click `_add_class`: docstring *"Add a class to the _decl_class_registry"*, then the comment *"build up a tree like this: myapp->snack->nuts->(classes), snack->nuts->(classes), nuts->(classes) … this allows partial token paths to be used"* | Registering a class also builds a **tree of module names**, so it can be found by partial paths like `bar.Foo` |
| In `_add_class`: `_ModuleMarker("_sa_module_registry", None)` | The tree has a root marker, created with `None` as its second argument |
| The test's first `eq_(len(clsregistry._registries), 6)` | Registering one class puts **6** objects into `_registries` |
| `del f1`, `gc_collect()`, then `eq_(len(...), 0, "Class registry is expected to be empty once the class is removed.")` | When the class is garbage collected, every one of those objects must leave the set. The registry has to **clean up after itself** |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| How many are left? | `len(clsregistry._registries)` | copied from the line I'm paused on | `1` |
| What is it? | `list(clsregistry._registries)` | same set, but showing what's in it instead of the count | `[<sqlalchemy.orm.clsregistry._ModuleMarker object ...>]` |
| What's in it? | expand that item in the console output (or Watch `list(clsregistry._registries)[0]` and expand it) | it's the object I just printed | `name = '_sa_module_registry'`, **`parent = None`**, `contents = {}` |
| What is a `_ModuleMarker`? | Cmd+click `clsregistry` in the test line, then Cmd+F `class _ModuleMarker` (the name I just saw), and read the docstring | I don't know it yet | *"Refers to a module name within _decl_class_registry."* Its `__init__` ends with `_registries.add(self)` |

**Answer:** the leftover is a module marker named `_sa_module_registry`. It's **empty** (`contents = {}`), so everything
under it was removed, but it's still registered. It also has **`parent = None`**, so it's the top (root) marker.

**Next question:** what is supposed to take markers back **out** of `_registries`, and why doesn't it for this one?

**Say:** "The leftover is the root module marker. Its children were cleaned up and it's empty, but it was never
removed itself. It's also the only one without a parent. That's suspicious."

### Pause 2: Why isn't the empty root marker removed?
**Where we are:** `__init__` adds markers with `_registries.add(self)`, and the root one never leaves.

**Question:** which code removes markers from `_registries`, and why does it skip the root?

**Get there:**
1. Back in the test, Cmd+click `_registries` on line 250. It jumps to `_registries: Set[...] = set()` in `clsregistry.py`.
2. Right-click `_registries` → **Find All References** (Shift+F12). The list shows `_registries.add(self)` in the
   markers' `__init__`s and `_registries.discard(self)` in **two** `_remove_item` methods.
   **Why:** "something has to take markers back out", and this shows every place that touches the set.

   **If Cmd+click on `_registries` does nothing:** a red dot won't help, because `_registries` is a variable, not a
   function, so there's nothing to step into. Search for it instead, since it's text on screen: Cmd+Shift+F `_registries`,
   with **files to include** set to `lib/`. The hits are the same as Find All References:
   - `clsregistry.py:61  _registries: Set[_ClsRegistryToken] = set()`, the definition
   - two `_registries.add(self)`, in the markers' `__init__`s
   - two `_registries.discard(self)`, in the two `_remove_item` methods

   Say: "Cmd+click can't resolve it, so I'll search for the name. It's a plain variable, so every use is a text match."
   (If Cmd+click fails on everything in the test, like `eq_` and `clsregistry`, the interpreter isn't `./venv`. Fix that first.)
3. Click each `discard` hit and compare them:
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
   The leftover is a `_ModuleMarker` with `parent = None`, so the second one is suspicious.
4. Click left of `self.contents.pop(name, None)` in `_ModuleMarker._remove_item` (red dot) → Edit Breakpoint →
   `self.parent is None`.
   - **Why a condition here:** `_remove_item` runs for every one of the 6 markers, even within this one test.
   - **Why that text:** it's the thing that's special about the leftover (Pause 1), so the breakpoint stops only for the root.
5. Restart (Cmd+Shift+F5), which reruns the same single test.

**Understand the code (show how you know):** how does cleanup start, and how does it travel? I read the two classes
from the Find All References hits:
| I read / click / see | So I know |
|---|---|
| `_MultipleClassMarker.__init__`: `self.contents = {weakref.ref(item, self._remove_item) for item in classes}` | It holds the class through a **weak reference** (doesn't keep it alive), with `_remove_item` passed as a callback |
| The test does `del f1` then `gc_collect()`, and the red dot in `_remove_item` is hit **during** that `gc_collect()` line (the test frame at the bottom of the CALL STACK) | When the class is garbage collected, Python calls that callback. **That's what starts cleanup** |
| `_MultipleClassMarker._remove_item`: `self.contents.discard(ref)`, then `if not self.contents:` → `_registries.discard(self)` → `if self.on_remove: self.on_remove()` | It drops the dead class. Once empty, it leaves `_registries` and calls `on_remove` |
| Who sets `on_remove`? Cmd+click `_MultipleClassMarker` in `_ModuleMarker.add_class`: `_MultipleClassMarker([cls], on_remove=lambda: self._remove_item(name))` | `on_remove` tells the **module marker** that holds it to remove that name |
| `_ModuleMarker.__init__(self, name, parent)` with `self.parent = parent`, and the root was made with `parent=None` (in `_add_class`, Pause 1) | Each module marker knows its parent, and the root has none |
| `_ModuleMarker._remove_item` (where I am): `self.contents.pop(name, None)`, then `if not self.contents and self.parent is not None:` → `self.parent._remove_item(self.name)` and `_registries.discard(self)` | An emptied module marker tells its parent and leaves the set, so cleanup climbs the tree. **But both steps need a parent** |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Is this the leftover? | VARIABLES → `self` → `name` | in VARIABLES | `'_sa_module_registry'` |
| Is it empty after the pop? | F10, then VARIABLES → `self.contents` | stepping | `{}` |
| Which way does the `if` go? | `not self.contents and self.parent is not None` | copied from the `if` I'm on | **`False`** |
| Does it discard itself? | F10 | stepping | it **skips** `_registries.discard(self)` |

**Answer:** two things were merged into one condition: "I'm empty" and "tell my parent". So a marker with no parent
(the root) never discards itself. The sibling class `_MultipleClassMarker` shows the intended pattern: discard
whenever it's empty.

**Next question (the fix):** separate them. The `parent is not None` check should only guard the call to the parent.

**Say:** "This is the decision line. The `parent is not None` check should only guard the call to the parent, not the discard."

### How the code works (what the investigation taught us)
**The path:**
1. **`_add_class("Foo", cls, registry)`** registers the class by name, and also under a tree of **module markers**, so it
   can be found by partial paths. For module `foo.bar` it builds (checked by printing `_registries` after the call):
   ```
   root '_sa_module_registry'  (parent None)
   ├── foo
   │   └── bar ── Foo  (_MultipleClassMarker)
   └── bar     ── Foo  (_MultipleClassMarker)      ← so "bar.Foo" works too
   ```
   That's 4 `_ModuleMarker`s + 2 `_MultipleClassMarker`s = **6**, and every one adds itself to `_registries` in
   `__init__` (Pause 1).
2. **`_MultipleClassMarker`** holds the class through a **weak reference** with a callback. When the class is garbage
   collected, Python calls its `_remove_item`. That marker is now empty, so it discards itself from `_registries` and
   calls `on_remove`, which tells the module marker that holds it (Pause 2).
3. **`_ModuleMarker._remove_item(name)`** removes that child. If the module marker is now empty, it removes itself
   from `_registries` and tells its parent. This repeats up the tree: `bar` → `foo` → root (Pause 2).

**What should happen for this test:** after `del f1` + `gc_collect()`, cleanup goes from the bottom up. Both class
markers empty, both `bar`s empty, `foo` empties, and finally the root empties. All 6 leave `_registries`, so the count is 0.

**Where it goes off:** step 3, at the very **top**. The root is the only marker with no parent, and the `if` that guards
"remove myself" also requires a parent. So the root empties but never removes itself, and 1 is left.

**Say:** "Adding a class builds a small tree of markers, from the root through each module name down to the class, and
every marker is tracked in `_registries`. The class is held by a weak reference, so when it's garbage collected the
bottom marker is told. Each marker that becomes empty removes itself and tells its parent, so cleanup runs up the tree
to the root."

### The bug, explained
**In one sentence:** when a module marker becomes empty it's supposed to remove itself from `_registries` and tell its
parent. But both steps sit behind one `if` that also requires a parent, so the **root** marker (which has no parent)
never removes itself.

**Connecting the pieces:**
1. **Symptom:** `assert 1 == 0`. After the class is deleted and garbage collected, one tracking object is still in `_registries`.
2. **Step 2:** adding one class (`foo.bar.Foo`) creates **6** markers:
   - 2 `_MultipleClassMarker`s for `Foo`
   - `_ModuleMarker`s for `foo`, `bar` under `foo`, and a second `bar` directly under the root
   - the root `_ModuleMarker` `'_sa_module_registry'`

   When the class goes away, they should all go.
3. **Pause 1:** the leftover is the **root** `_ModuleMarker`: `name = '_sa_module_registry'`, `contents = {}` (empty), and
   `parent = None`. Everything under it was cleaned up, so the cleanup ran, but it stopped one step short at the top.
4. **Pause 2:** Find All References on `_registries` shows two `discard`s.
   - `_MultipleClassMarker` discards whenever it's empty.
   - `_ModuleMarker` only discards inside `if not self.contents and self.parent is not None:`.

   With the conditional breakpoint `self.parent is None`: `contents` became `{}`, the `if` was `False`, and the discard was skipped.

**Why this line is wrong:** the `if` mixes two separate questions into one:
| question | needed for |
|---|---|
| "am I empty?" | removing myself from `_registries` |
| "do I have a parent?" | telling the parent to remove me |

Every marker except the root has a parent, so they all clean up correctly. The root is the one case where "empty" is
true and "has a parent" is false, and the combined `if` skips **both** steps, including the discard it should still do.

**Say:** "Cleanup goes bottom-up: each empty marker removes itself and tells its parent. The root has no parent, and the
`if` requires one before it does anything, so the root never removes itself. The parent check should only guard the
call to the parent."

### The fix, explained
```python
# before
self.contents.pop(name, None)
if not self.contents and self.parent is not None:
    self.parent._remove_item(self.name)
    _registries.discard(self)
# after
self.contents.pop(name, None)
if not self.contents:                          # am I empty?
    if self.parent is not None:                # do I have a parent?
        self.parent._remove_item(self.name)    #   then tell it
    _registries.discard(self)                  # either way, remove myself
```
**What each part does:**
- `if not self.contents:` is the one condition both steps need: only clean up once empty.
- `if self.parent is not None:` now guards **only** the parent call. That's the only step that needs a parent, because
  you can't call `_remove_item` on `None`.
- `_registries.discard(self)` moves out of the parent check, so it runs for every empty marker, the root included.
  It matches `_MultipleClassMarker._remove_item`, which already discards whenever it's empty.

**Before vs after:**
| marker | before | after |
|---|---|---|
| `foo`, both `bar`s (have parents) | discarded, parent told | same |
| root `_sa_module_registry` (`parent = None`) | **left in `_registries`** ❌ | discarded ✅ |
| `len(_registries)` after gc | `1` | `0` |

**Why this fixes both tests:** `test_dupe_classes_cleanout` fails the same way: the root is left behind after each
loop. Verified: `test_clsregistry.py` → **21 passed**.

**What it doesn't change:** markers with a parent behave exactly as before (same two steps, same order of effect).
Non-empty markers still do nothing.

**Prove it (same breakpoint):** F10 past the `if`, and `_registries.discard(self)` now runs. Then at the test's line 250,
`len(clsregistry._registries)` is `0`.

### Part 3 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | What's left over? | traceback `test_clsregistry.py:250` | root `_ModuleMarker`, empty, `parent = None` | who removes markers? |
| 2 | Why isn't it removed? | Cmd+click `_registries` → Find All References → conditional bp `self.parent is None` | `if not contents and parent is not None` skips the discard | split the condition |

## Summary (both parts)
| Part | Tests | Decision line | Fix |
|---|---|---|---|
| 2 (Issue #2) | 21 MySQL `UNSIGNED` tests | `mysql/base.py` `_extend_numeric` | add the `type_.unsigned` check before zerofill |
| 3 (Issue #3) | 2 `cleanout` tests | `clsregistry._ModuleMarker._remove_item` | always discard when empty, and only call the parent if there is one |
