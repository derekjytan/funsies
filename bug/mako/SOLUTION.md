# Mako bug squash: walkthrough and solution

Three planted bugs, **11 failing tests**. Every output below is real: it comes from a copy of this
project with all three bugs put back. The flow follows [../README.md](../README.md): debugger only,
every breakpoint comes from something already on screen, and you say why at each step.

> **State of this folder:** all three fixes are in place (`414 passed`). At each fix site there's a
> `# BUG N` comment with the original buggy code commented out, how it was found, and why the fix works.

## Setup (interview: a fresh clone opened on its own)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r bugsquash-requirements.txt      # includes "-e ." (installs mako from this folder)
```
Select `venv` as the interpreter. To debug: open the test file and run **Python: Debug Current Test File**.
Fallback: `python -m pytest <node id> --pdb`.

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
**Say:** "Eleven failures, but they fall into three groups by file and error: one AST test, two lookup
tests, and eight `commented_blank_control` tests. That probably means three bugs. I'll start with the clearest crash."

---

## Bug 1: Looking up a directory crashes (`test_directory_lookup`)

### Step 1: Read the traceback (bottom up)
```
E   IsADirectoryError: [Errno 21] Is a directory: '.../test/templates/subdir'
mako/util.py:384        fp = open(path, mode)
mako/template.py:412    _compile_from_file
mako/lookup.py:329      _load
mako/lookup.py:269      return self._load(srcfile, uri)      ← in get_template
test/test_lookup.py:42  self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
Above that is `KeyError: '/subdir'` at lookup.py:248, printed as "during handling of the above exception". That's
**normal**: it's a cache miss that sends the code into the `except KeyError:` branch to search the directories.

**Say:** "It tried to `open()` a folder as a file. The test expects asking for `/subdir`, which is a folder,
to raise TopLevelLookupException ('not found'). So somewhere we decided a folder was a template."

### Step 2: Read the test
```python
def test_directory_lookup(self):
    """test that hitting an existent directory still raises LookupError."""
    self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
The docstring is the spec: **a directory must count as "not found"**.

### Pause 1: Where did we decide to load it?
**Do:** open `mako/lookup.py` at line 269 (from the traceback). Click left of the line number on
`return self._load(srcfile, uri)` to add a breakpoint. Right-click it → Edit Breakpoint → `uri == '/subdir'`
(the whole test file runs, and this line is hit by other tests). Open `test/test_lookup.py` → Debug Current Test File.

**You see:**
- CALL STACK: `get_template` (lookup.py) ← `test_directory_lookup`
- VARIABLES: `uri = '/subdir'`, `srcfile = '.../test/templates/subdir'`
- The line just above: `if os.path.exists(srcfile):`

**DEBUG CONSOLE** (testing the condition on the line above):
```
>>> os.path.exists(srcfile)
True
>>> os.path.isdir(srcfile)
True
>>> os.path.isfile(srcfile)
False
```
**What it tells you:** `exists` is true for folders too. The decision line accepts a folder as a template.

**Say:** "This `if` is where the decision is made, and `exists` doesn't tell files from folders. It should only accept files."

### Fix (one word)
```python
if os.path.isfile(srcfile):          # was: os.path.exists(srcfile)
    return self._load(srcfile, uri)
```
**Why it works:** for a folder, `isfile` is False, so the loop moves to the next directory. When none
match, it reaches the `raise exceptions.TopLevelLookupException(...)` below it, which is exactly what the test expects.
The same fix covers `test_multi_directory_lookup_with_conflicting_names`: there, `subdir/foo.html`
is a folder, so we skip it and find the real `othersubdir/foo.html`.
(`if os.path.isdir(srcfile): continue` before the `exists` check also works. `isfile` is the one-word version and is what's in the code now.)

Prove it: breakpoint on the new line, check that it's skipped for `/subdir`, then rerun both lookup tests.

---

## Bug 2: A comment inside `% if` gives an IndentationError (`test_commented_blank_control_*`)

### Step 1: Read the traceback
```
test/test_template.py:924   self._do_memory_test(
mako/template.py:320        __init__
    text = '\n            % if True:\n            ## comment\n            % endif\n            '
mako/template.py:711        code = compile(source, cid, 'exec')
E     File "memory:0x1042b0200", line 22
E       __M_writer('            ')
E   IndentationError: expected an indented block after 'if' statement on line 21
```
**Say:** "The template is about five lines, but the error is on line 22 of `memory:...`, and that line is
Python I didn't write. So Mako *generated* Python from the template, and the generated code is broken."

### Step 2: Read the test
The 8 failing tests share one name, `commented_blank_control`. The template is
`% if True:` / `## comment` / `% endif`: an `if` whose body is **only a comment**.

### Pause 1: See the generated code
**Do:** breakpoint at `mako/template.py:711` (from the traceback): `code = compile(source, cid, 'exec')`.
Debug `test/test_template.py`. (Add the condition `'## comment' in source` if other tests stop here first.)

**You see:** VARIABLES `source` (a long string). **DEBUG CONSOLE:**
```
>>> print(source)
...
20         __M_writer('\n')
21         if True:
22         __M_writer('            ')
23         return ''
```
**What it tells you:** `if True:` has no body. Python needs at least `pass` there, because the comment produced no code.

### Pause 2: Who decides when to write `pass`?
**Do:** in the frame you're paused in (`_compile_text`), the line above calls `_compile(...)`. Cmd+click
`_compile`, which shows `source = codegen.compile(node, ...)`. Cmd+click `compile` to open `mako/codegen.py`. The template
line `% if True:` is a control line, so Cmd+F `ControlLine` → `def visitControlLine`. Its comment says
*"this covers the two situations where we want to insert a pass"*. Put a breakpoint on the
`if (not children or ...` line under that comment and debug the test again.

**You see (VARIABLES):** `node.text = 'if True:'`, `children = [Comment, ControlLine]` (expand them: the
`## comment` and the `% endif`).

**DEBUG CONSOLE** (copying the condition's pieces):
```
>>> [isinstance(c, parsetree.ControlLine) for c in children]
[False, True]
```
**What it tells you:** the rule is "write `pass` if every child is a control line". The **Comment** breaks
that rule, even though a comment produces no code. So no `pass` is written.

**Say:** "Comments generate no Python, so they should count as empty, just like the end tag. The check doesn't allow for them."

### Fix
```python
if (not children or
        compat.all(isinstance(c, (parsetree.ControlLine, parsetree.Comment))
                   for c in children) and
        compat.all((node.is_ternary(c.keyword) or c.isend)
                   for c in children if isinstance(c, parsetree.ControlLine))):
    self.printer.writeline("pass")
```
**Why it works:** comments now count as "no code", and the second check (only else/elif/end tags) only looks
at ControlLines, because a Comment has no `.keyword`. So `if True:` with only a comment gets `pass`.
Prove it: `print(source)` at the same breakpoint shows `pass` under `if True:`. Then all 8 tests pass.

---

## Bug 3: Lambda arguments disappear (`test_expr_generate`): wrong output, no crash

### Step 1: Read the failure
```
E   AssertionError: 'repr(lambda x, y: (x + y))' != 'repr(lambda , : (x + y))'
```
Line them up:
```
expected:  repr(lambda x, y: (x + y))
actual:    repr(lambda , : (x + y))
```
**Say:** "Nothing crashed. The output is wrong. Only the lambda's **argument names** are missing. The commas are
there, and `x + y` in the body is fine. So names in general work, and only *arguments* are dropped."

### Step 2: Read the test
```python
astnode = pyparser.parse(code)                          # text → syntax tree
newcode = pyparser.ExpressionGenerator(astnode).value()  # tree → text
if "lambda" in code:
    eq_(code, newcode)
```
The earlier expressions in the loop passed. The commas survived, so the parser saw two args. **Suspect the tree → text step.**

### Pause 1: Inside the code that writes the arguments
**Do:** Cmd+click `ExpressionGenerator` (where it's *used* in the test) → `pyparser.py`. It uses
`_ast_util.SourceGenerator`, so Cmd+click `SourceGenerator` → `_ast_util.py`. Cmd+F `visit_Lambda`: it calls
`self.signature(node.args)`. Cmd+click `signature`. The loop does `write_comma()` and then `self.visit(arg)`.
Breakpoint on **`self.visit(arg)`**, then debug `test/test_ast.py`.

**You see (VARIABLES):** `arg = <ast.arg>`. Expand it: `arg = 'x'`, `annotation = None`.
**Say:** "The name is in the tree, in `arg.arg`. The comma was just written. Now `visit` should write `x`."

### Pause 2: Step into `visit`
**Do:** Step Into (F11). In `visit`: `f = self.get_visitor(node)`. Step Over (F10).

**You see (VARIABLES):** `f = None`. **DEBUG CONSOLE** (copying `get_visitor`'s line):
```
>>> 'visit_' + node.__class__.__name__
'visit_arg'
>>> hasattr(self, 'visit_arg')
False
```
Step Over again, and it goes to `self.generic_visit(node)`. Its loop only visits fields that are `AST` nodes,
and `arg.arg` is a plain string, so **nothing is written**.

**Say:** "There's no `visit_arg`, so it falls back to `generic_visit`, which only goes into child nodes. The name is a
string, so it's skipped. That's why only commas come out."

### Fix (add the missing visitor, next to `visit_Name`)
```python
def visit_arg(self, node):
    self.write(node.arg)
```
**Why it works:** `get_visitor` now finds `visit_arg` and writes `node.arg` (`'x'`, `'y'`). Prove it: same breakpoint,
Step Into, and `f` is now `visit_arg`. Then rerun the test.

---

## Summary

| Bug | Symptom | Where the decision is | Fix |
|---|---|---|---|
| 1 | IsADirectoryError | `lookup.py` `get_template`: `os.path.exists(srcfile)` | `isfile` |
| 2 | IndentationError in generated code | `codegen.py` `visitControlLine`: the `pass` rule ignores Comments | count `Comment` as empty |
| 3 | lambda args missing | `_ast_util.py`: no `visit_arg` → `generic_visit` writes nothing | add `visit_arg` |

| Kind | Where to start |
|---|---|
| Crash (1, 2) | the bottom of the traceback, then up to the decision line |
| Wrong output (3) | the expected vs actual diff, then follow the code that produces the wrong part |
