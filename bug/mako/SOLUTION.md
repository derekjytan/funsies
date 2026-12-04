# Mako bug squash: walkthrough and solution

Three planted bugs, **11 failing tests**. Every output below is real: it comes from a copy of this project
with the bugs put back. It follows the rules in [../README.md](../README.md): every location is reached from
the **traceback**, a **Call Stack frame**, a **Cmd+click**, or **stepping**. No Ctrl+G, no line numbers from memory.

> **State of this folder:** all three fixes are in place (`414 passed`). At each fix site, a `# BUG N` comment
> keeps the original code. To practise, swap a fix back for the commented-out original.
> Line numbers below are from the buggy run. In your copy, use whatever **your** traceback prints.

## Setup (interview: unzip, open the folder on its own)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r bugsquash-requirements.txt      # includes "-e ." (installs mako from this folder)
```
Cmd+Shift+P → **Python: Select Interpreter** → `./venv`. Debug with **Python: Debug Current Test File**.

---

## Step 0: Run the whole suite and group the failures
```bash
python -m pytest -q
```
```
FAILED test/test_ast.py::AstParseTest::test_expr_generate - AssertionError
FAILED test/test_lookup.py::LookupTest::test_directory_lookup - IsADirectoryError
FAILED test/test_lookup.py::LookupTest::test_multi_directory_lookup_with_conflicting_names
FAILED test/test_template.py::ControlTest::test_commented_blank_control_1 - IndentationError
... _2 through _8 (same error)
11 failed, 403 passed, 52 skipped
```
**Say:** "Eleven failures in three groups: one AST test, two lookup tests, and eight `commented_blank_control` tests.
Probably three bugs. I'll start with the clearest crash, the directory lookup."

---

## Bug 1: Looking up a directory crashes (`test_directory_lookup`)

### Step 1: Read the traceback (bottom up)
```bash
python -m pytest test/test_lookup.py::LookupTest::test_directory_lookup
```
```
E   IsADirectoryError: [Errno 21] Is a directory: '.../test/templates/subdir'
mako/util.py:384        fp = open(path, mode)
mako/template.py:412    _compile_from_file
mako/lookup.py:329      _load
mako/lookup.py:269      return self._load(srcfile, uri)       ← in get_template
test/test_lookup.py:42  self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
The `KeyError: '/subdir'` printed above it ("during handling of the above exception") is just a cache miss.
It's what sends the code into the `except KeyError:` branch that searches the folders.

**Say:** "It tried to `open()` a folder as if it were a file."

### Step 2: Read the test
Cmd+click `test/test_lookup.py:42` in the terminal:
```python
def test_directory_lookup(self):
    """test that hitting an existent directory still raises LookupError."""
    self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
**Say:** "The docstring is the spec: asking for a folder must count as 'not found', not be opened. So
somewhere the code decided this folder was a template. `lookup.py:269` is the last mako line before it
started loading, so the decision is around there."

### Pause 1: The decision line
**Do:** Cmd+click `mako/lookup.py:269` in the terminal. That line is `return self._load(srcfile, uri)`, and
**the line just above it is the `if` that decided to load**: `if os.path.exists(srcfile):`. Click left of that
`if` (a red dot appears), then right-click → Edit Breakpoint → `uri == '/subdir'` (the uri from the test,
because other tests in the file use this line too). Open `test/test_lookup.py` → **Debug Current Test File**.

**You see:**
- CALL STACK: `get_template  lookup.py` ← `test_directory_lookup  test_lookup.py`
- VARIABLES: `uri = '/subdir'`, `dir = '.../test/templates'`, `srcfile = '.../test/templates/subdir'`

**DEBUG CONSOLE.** The first line is the `if` itself. The second tests the suspicion from the error message ("Is a directory"):
```
>>> os.path.exists(srcfile)
True
>>> os.path.isdir(srcfile)
True
```
**Do:** F10. The yellow line goes to `return self._load(srcfile, uri)`.

**What it tells you:** `exists` is true for folders too, so this `if` lets a folder through as a template.

**Say:** "This `if` is the decision. It asks 'does something exist here?' when it should ask 'is there a file here?'"

### Same breakpoint, second test: `test_multi_directory_lookup_with_conflicting_names`
Change the condition to `uri == '/foo.html'` and debug again. First pause: `dir = '.../templates/subdir'`,
`os.path.isdir(srcfile)` is `True`. F10 goes into `_load`, it crashes, and pressing **F5 never pauses here again**.
**Say:** "It never gets to the second folder, `othersubdir`, where the real `foo.html` is, because it crashed
on the folder first."

### Fix (one word, on the decision line)
```python
if os.path.isfile(srcfile):          # was: os.path.exists(srcfile)
    return self._load(srcfile, uri)
```
Try it first in the console: `os.path.isfile(srcfile)` gives `False`.

**Why it works:** for a folder, `isfile` is False, so the loop moves to the next directory. If none match, it
reaches `raise exceptions.TopLevelLookupException(...)` below the loop, which is what the test expects.

**Prove it (same breakpoint):** `conflicting_names`, first pause in `subdir`: F10 **skips** the load. F5 now
**pauses a second time** with `dir = '.../othersubdir'`, `os.path.isfile(srcfile)` is `True`, and F10 loads the
real file. That second pause is the proof.

---

## Bug 2: A comment inside `% if` gives an IndentationError (`test_commented_blank_control_*`)

### Step 1: Read the traceback
```bash
python -m pytest test/test_template.py -k commented_blank_control_1
```
```
test/test_template.py:924   self._do_memory_test(
mako/template.py:320        __init__
    text = '\n            % if True:\n            ## comment\n            % endif\n            '
mako/template.py:711        code = compile(source, cid, 'exec')
E     File "memory:0x1042b0200", line 22
E       __M_writer('            ')
E   IndentationError: expected an indented block after 'if' statement on line 21
```
**Say:** "The template (`text`) is about five lines, but the error is on line 22 of `memory:...`, and that
line, `__M_writer(...)`, isn't something in the template. So Mako generated Python from the template, and
the generated code is what's broken."

### Step 2: Read the test
Cmd+click `test/test_template.py:924`. The template is `% if True:` / `## comment` / `% endif`: an
`if` whose body is **only a comment**. All 8 failures have `commented_blank_control` in the name.

### Pause 1: See the generated code
**Do:** Cmd+click `mako/template.py:711` in the terminal. Add a breakpoint on
`code = compile(source, cid, 'exec')` with condition `'## comment' in text` (`text` is this function's
parameter, the template string from the traceback). Open `test/test_template.py` → **Debug Current Test File**.

**You see:** VARIABLES: `text` (the template) and `source` (a long string). This line compiles `source`,
so that's the generated Python. Long strings are easier to read printed:
```
>>> print(source)
...
20         __M_writer('\n')
21         if True:
22         __M_writer('            ')
23         return ''
```
**What it tells you:** `if True:` has nothing under it. The `## comment` produced no Python, so the `if` is
empty, and Python needs at least `pass` there.

**Say:** "Compiling is only where it crashed. The bad code was **generated** earlier. I need to find what writes
these lines."

### Pause 2: Find what writes the generated lines (choke point)
**Do:**
- Read upwards in the frame you're paused in (`_compile_text`): `source, lexer = _compile(template, text, ...)`.
- Cmd+click `_compile`. It does `node = lexer.parse()`, then `source = codegen.compile(node, ...)`.
- Cmd+click `compile`, which opens `codegen.py`. Its docstring says *"Generate module source code given a
  parsetree node"*, and the top of the file says *"rendering a parsetree … into module source code."*
- Inside it, `printer = PythonPrinter(buf)`. Cmd+click `PythonPrinter`, which opens `pygen.py`: *"utilities for
  generating and formatting literal Python code."*
- One of its methods is `def writeline(self, line)`: *"print a line of python."*

**Say:** "Every generated line goes through `writeline`. I'll stop it when it writes `if True:` and the Call Stack
will tell me who's responsible."

Click left of the **first line inside `writeline`** → Edit Breakpoint → `line == 'if True:'` (copied from the
`print(source)` output). Remove the Pause 1 breakpoint and restart (Cmd+Shift+F5).

**You see (CALL STACK):**
```
writeline              pygen.py
visitControlLine       codegen.py      ← click this
accept_visitor         parsetree.py
write_render_callable  codegen.py
...
```
Click `visitControlLine`. The yellow line is `self.printer.writeline(text)`, and right below it:
```python
children = node.get_children()
# this covers the two situations where we want to insert a pass:
#    1) a ternary control line with no children and
#    2) a primary control line with nothing but its own ternary
#          and end control lines
if (not children or
        compat.all(isinstance(c, parsetree.ControlLine) for c in children) and
        compat.all((node.is_ternary(c.keyword) or c.isend) for c in children)):
    self.printer.writeline("pass")
```
**Say:** "This is where the `if` line is written, and the code right after it decides whether to add a `pass`.
That's the decision I care about."

### Pause 3: Watch the decision
**Do:** breakpoint on that `if (not children or` line (it's in the frame on screen), F5.

**You see (VARIABLES):** `children`. Expand it to see `[0]` a **Comment** (the `## comment`) and `[1]` a
**ControlLine** with `keyword = 'endif'`. The condition's middle part, copied into the console:
```
>>> compat.all(isinstance(c, parsetree.ControlLine) for c in children)
False
```
F10: it **skips** `self.printer.writeline("pass")`.

**What it tells you:** the rule is "add `pass` if every child is a control line (else/elif/endif)". The
**Comment** breaks the rule, even though a comment generates no code.

**Say:** "A comment produces no Python, so it should count as empty, just like the `endif`. The check doesn't allow for comments."

### Fix
```python
if (not children or
        compat.all(isinstance(c, (parsetree.ControlLine, parsetree.Comment))
                   for c in children) and
        compat.all((node.is_ternary(c.keyword) or c.isend)
                   for c in children if isinstance(c, parsetree.ControlLine))):
    self.printer.writeline("pass")
```
**Why it works:** comments now pass the "nothing real inside" check. The keyword check only looks at
ControlLines, because a Comment has no `.keyword`. So `if True:` with only a comment gets a `pass`.

**Prove it (same breakpoint):** F10 now goes **into** `writeline("pass")`. Then the 8 tests pass.

---

## Bug 3: Lambda arguments disappear (`test_expr_generate`): wrong output, no crash

### Step 1: Read the failure
```bash
python -m pytest test/test_ast.py -k expr_generate
```
```
E   AssertionError: 'repr(lambda x, y: (x + y))' != 'repr(lambda , : (x + y))'
test/test_ast.py:367: AssertionError
```
Line them up:
```
expected:  repr(lambda x, y: (x + y))
actual:    repr(lambda , : (x + y))
```
**Say:** "No crash, the output is wrong. Only the lambda's argument names are missing. The commas are there and
`x + y` in the body is fine. There's no crash site, so I start where the test compares, line 367."

### Step 2: Read upwards from the failing line, and learn what an AST is from the code
Cmd+click `test/test_ast.py:367`:
```python
astnode = pyparser.parse(code)                          # made from `code`
newcode = pyparser.ExpressionGenerator(astnode).value()  # made from `astnode`
if "lambda" in code:
    eq_(code, newcode)                                   # ← fails here
```
Scroll up to the test's docstring: *"test the round trip of expressions to AST back to python source"*.
- Cmd+click `parse`, which opens `pyparser.py`: *"Parse an expression into AST"*. Cmd+click `_ast_util.parse`, then read the
  docstring at the top of `_ast_util.py`: *"…process **trees** of the Python abstract syntax grammar…"*.
- So an **AST** is the Python code turned into a **tree of objects**: `parse` is code → tree, and `ExpressionGenerator` is tree → code.

**Say:** "I didn't know what an AST was, so I followed `parse` and read its docstrings. It's a tree version of the code.
The names get lost either going into the tree or coming back out."

### Pause 1: Is the tree OK? (cut the problem in half)
**Do:** click left of **line 367** (`eq_(code, newcode)`) → Edit Breakpoint → `"lambda" in code`.
**Debug Current Test File** on `test/test_ast.py`.

**You see (VARIABLES):** `code = 'repr(lambda x, y: (x + y))'`, `newcode = 'repr(lambda , : (x + y))'`.
Expand **`astnode`**, following the labels: `body` → `[0]` → `value` (Call) → `args` → `[0]` (**Lambda**) → `args`
→ `args` → `[0]` **`arg: 'x'`**, `[1]` **`arg: 'y'`**.

**Say:** "The tree still has `x` and `y`, so parsing is fine. They're lost in the tree → code half, `ExpressionGenerator`."

### Pause 2: Who writes `lambda `? (choke point)
**Do:**
- Cmd+click `ExpressionGenerator` (on the `newcode =` line). It sets `self.generator = _ast_util.SourceGenerator(...)`, and
  its `value()` is `return ''.join(self.generator.result)`.
- Cmd+click `SourceGenerator`: *"transform a well formed syntax tree into python sourcecode"*. Just below is
  `def write(self, x)`, which ends with `self.result.append(x)`. **Every piece of output goes through `write`.**

Click left of the **first line inside `write`** → Edit Breakpoint → `x == 'lambda '` (the text that comes out right
before the missing names). Stop, remove the test breakpoint, and debug again.

**You see:**
- DEBUG CONSOLE, copied from `value()`: `''.join(self.result)` gives `'repr('`, the output so far.
- CALL STACK:
  ```
  write          _ast_util.py
  visit_Lambda   _ast_util.py     ← click this
  visit          _ast_util.py
  visit_Call     _ast_util.py
  ...
  ```
  Click `visit_Lambda`: it writes `'lambda '`, then calls **`self.signature(node.args)`**.

**Say:** "`visit_Lambda` writes `lambda `, then `signature` writes the arguments. That's where the names go missing."

### Pause 3: Inside `signature`, watch nothing get written
**Do:** in WATCH, click **+** → `''.join(self.result)` (copied from `value()`). Shift+F11 out of `write` into
`visit_Lambda`, F10 to `self.signature(node.args)`, then F11 into it. F10 until the yellow line is on
**`self.visit(arg)`** (after `write_comma()`).

**You see:**
- VARIABLES: `arg`. Its value is `<ast.arg object …>`. Expand it to see **`arg: 'x'`**. The name is right there.
- WATCH: `''.join(self.result)` = `'repr(lambda '`.

**Do:** F10 over `self.visit(arg)`. WATCH **doesn't change**.

**Say:** "`visit(arg)` ran and wrote nothing, even though the name is in `arg.arg`."

### Pause 4: Step into `visit` to see why
**Do:** F10 round the loop to the second `self.visit(arg)` (for `y`), then **F11** into `visit`:
```python
def visit(self, node):
    f = self.get_visitor(node)
    if f is not None:
        return f(node)
    return self.generic_visit(node)
```
F10 once. VARIABLES shows **`f = None`**. Cmd+click `get_visitor`: `method = 'visit_' + node.__class__.__name__`.
Copy it into the console:
```
>>> 'visit_' + node.__class__.__name__
'visit_arg'
```
Cmd+F `def visit_arg` in this file finds **no results**. F10: it goes to `return self.generic_visit(node)`. F11 into it:
it only visits fields that are `AST` nodes. `arg` is the plain string `'y'`, so it's **skipped** and nothing is written.

**Compare with what works:** a few lines below in `signature`, `*args` is written with
`self.write('*' + arg_stringname(node.vararg))`, which is why `*arg`/`**kw` come out fine.

**Say:** "`visit` looks for `visit_arg`. There isn't one, so it falls back to `generic_visit`, which never writes
text. That's the bug."

### Fix (add the missing visitor, next to `visit_Name`)
```python
def visit_arg(self, node):
    self.write(node.arg)
```
Check first in the console: `node.arg` gives `'y'`.

**Why it works:** `get_visitor` now finds `visit_arg`, which writes the name.

**Prove it (same breakpoint):** F10 over `self.visit(arg)` and WATCH changes to `'repr(lambda x'`. Then the test passes.

---

## Summary
| Bug | How you got to the decision line | Decision line | Fix |
|---|---|---|---|
| 1 | traceback `lookup.py:269` → the `if` above it | `if os.path.exists(srcfile)` | `isfile` |
| 2 | traceback `template.py:711` → `print(source)` → Cmd+click to `writeline` → conditional bp → Call Stack `visitControlLine` | the `pass` rule ignores Comments | count `Comment` as empty |
| 3 | test line 367 → read upwards → Cmd+click to `write` → conditional bp → Call Stack `visit_Lambda` → `signature` → `visit` | no `visit_arg`, so `generic_visit` writes nothing | add `visit_arg` |

| Kind | Where to start |
|---|---|
| Crash (1, 2) | the traceback's last library line, then the `if` that decided |
| Wrong output (3) | the test's comparison, read upwards, then the output choke point |
