# Mako bug squash: walkthrough and solution

Three planted bugs, **11 failing tests**. Every output below is real: it comes from a copy of this project
with the bugs put back. It follows the rules in [../README.md](../README.md).
- Every location is reached from the **traceback**, a **Call Stack frame**, a **Cmd+click**, or **stepping**.
  No Ctrl+G, and no line numbers from memory.
- **Every pause starts with a question** and says why we're asking it.
- Every expression says where it came from.
- Every pause has **Understand the code (show how you know)**: each fact about the code comes with what you read,
  clicked or saw that tells you it. Each bug then has **How the code works** (the story, built only from those facts)
  before **The bug, explained** and **The fix, explained**.

> **State of this folder:** the three bugs are in place (`11 failed`), ready to practise. The fixed version, with
> `# BUG N` notes at each fix site, is in git commit `dfef2ef`.
> Line numbers below are from the buggy run. In your copy, use whatever **your** traceback prints.

## Setup (interview: unzip, open the folder on its own)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r bugsquash-requirements.txt      # includes "-e ." (installs mako from this folder)
which python                                   # must point into ./venv
```
Cmd+Shift+P → **Python: Select Interpreter** → `./venv`.

**Debug one test at a time (do this once):**
1. Cmd+Shift+P → **Python: Configure Tests** → **pytest** → `.` (root folder).
   It writes `.vscode/settings.json` with `"python.testing.pytestArgs": ["test"]`.
2. Open a test file. A green ▶ appears next to every `def test_...`.
3. To debug a failing test: **right-click the ▶ next to it → Debug Test**. Only that test runs, so red dots in shared code
   stop only for it.

Conditional breakpoints below are only used where a line runs **many times inside the one test** (a loop, or an
output function like `write`).

---

## Step 0: Run the whole suite and group the failures
**Why:** before debugging anything, I need the full list of what's broken. Several failures often share one bug,
and every test I debug later must come from this list, not from a guess.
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
**Why:** the bottom line says *what* went wrong. The frames above it are the path the code took to get there.
```bash
python -m pytest test/test_lookup.py::LookupTest::test_directory_lookup
```
```
E   IsADirectoryError: [Errno 21] Is a directory: '.../test/templates/subdir'
mako/util.py:384        fp = open(path, mode)
mako/template.py:412    _compile_from_file
mako/lookup.py:318      _load
mako/lookup.py:258      return self._load(srcfile, uri)       ← in get_template
test/test_lookup.py:42  self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
- **Bottom line:** it called `open()` on a **folder** (`subdir`).
- **Path:** test → `get_template` → `_load` → `open`. `util.py` and `template.py` just open whatever path they're given.
  `lookup.py:258` is where mako **chose** to load this path.
- There's also a `KeyError: '/subdir'` printed above it ("during handling of the above exception"), at
  `lookup.py:247`. I don't know yet what that lookup is. I'll find out when I read `get_template`, and I won't guess.

**Say:** "It tried to `open()` a folder as if it were a template file. The last place mako decided anything is
`lookup.py:258`, where it chose to load it."

### Step 2: Read the test (it's the spec)
**Why:** I need to know what *should* have happened before I can say what's wrong.

Cmd+click `test/test_lookup.py:42` in the terminal:
```python
def test_directory_lookup(self):
    """test that hitting an existent directory still raises LookupError."""
    self.assertRaises(exceptions.TopLevelLookupException, tl.get_template, "/subdir")
```
**Say:** "The docstring is the spec: asking for a folder must count as 'not found' (`TopLevelLookupException`),
not be opened. So somewhere the code decided this folder was a template. I want to find that decision."

### Pause 1: Why did it decide the folder was a template?
**Where we are:** mako opened a folder. The last mako line before loading is `lookup.py:258`.

**Question:** what check did this path pass to get loaded, and why did a folder pass it? If I find the check, I've
found the decision. Everything after it (`_load`, `open`) just does what it's told.

**Get there:**
1. Cmd+click `mako/lookup.py:258` in the terminal. It opens on `return self._load(srcfile, uri)`.
2. Look at the line **just above it**: `if os.path.exists(srcfile):`. That `if` is what let us reach the `return`, so
   it's the decision. Click left of the `if` line number (a red dot appears).
3. In `test/test_lookup.py`, **right-click the ▶ next to `def test_directory_lookup` → Debug Test**. No condition
   is needed, because only this test runs and it calls `get_template` once.

**Understand the code (show how you know):** I've never seen `get_template`, so I read it top to bottom while paused,
and click into anything I don't recognise:
| I read / click / see | So I know |
|---|---|
| Its docstring: *"Return a `Template` object corresponding to the given `uri`"* | Its job: turn a name like `"/subdir"` into a template |
| `try:` → `return self._collection[uri]` → `except KeyError:` | First it looks the name up in `self._collection`. Only if that raises `KeyError` does it run the code below. **That's the `KeyError: '/subdir'` from the traceback (`lookup.py:247`):** the lookup failing, not the bug |
| I don't know what `_collection` is, so Cmd+click it. It opens `__init__`: `self._collection = {}`, or `util.LRUCache(collection_size)` when a size is given | It's a dict. Cmd+click `LRUCache`: *"stores a limited number of items, discarding lesser used items"*. So it's some kind of store |
| What goes into it? Cmd+click `_load` on the `return` line: `self._collection[uri] = template = Template(...)` | After building a template, `_load` saves it under its name. **So `_collection` is a cache of loaded templates**, and the `KeyError` was a cache miss: nobody has loaded `/subdir` yet |
| Back in `get_template`: `u = re.sub(r'^\/+', '', uri)`, and VARIABLES → `u` | It strips the leading `/`: `"/subdir"` becomes `'subdir'` |
| `for dir in self.directories:`, and VARIABLES → `self` → `directories` | It searches a list of folders, in order. Here there's one: `.../test/templates` |
| `srcfile = posixpath.normpath(posixpath.join(dir, u))`, and VARIABLES → `srcfile` | The path is folder + name: `.../test/templates/subdir` |
| `if os.path.exists(srcfile): return self._load(srcfile, uri)` | If something is at that path, load it and stop. Otherwise go to the next folder |
| After the loop: `raise exceptions.TopLevelLookupException("Cant locate template for uri ...")` | If no folder matches, it raises "not found". **That's the exception the test expects** |

So this `if` is the only gate between "try the next folder" and "load this path".

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Who called us? | CALL STACK | always look here first | `get_template lookup.py` ← `test_directory_lookup test_lookup.py` |
| What path is it about to check? | VARIABLES → `srcfile` | it's in VARIABLES | `'.../test/templates/subdir'` |
| Which way will the `if` go? | `os.path.exists(srcfile)` | copied from the `if` I'm paused on | `True` |
| Is that path a file or a folder? | `os.path.isdir(srcfile)` | tests the suspicion from the error ("Is a directory") | `True` |

Then F10. The yellow line moves to `return self._load(srcfile, uri)`, so it went into the `if`.

**Answer:** the check is `exists()`, and `exists()` is also true for **folders**. So a folder passes as a template.

**Next question:** does the second lookup test fail for the same reason? If so, one fix covers both.

**Say:** "This `if` is the decision. It asks 'does something exist here?' when it should ask 'is there a *file* here?'"

### Pause 2: Same breakpoint, second test (`test_multi_directory_lookup_with_conflicting_names`)
**Where we are:** `exists()` lets folders through.

**Question:** this test name says "multi directory" and "conflicting names". Does the folder problem also stop it from
searching the second directory?

**Get there:**
1. Cmd+click the test's line in its traceback, and read it. It asks for `/foo.html`.
2. Keep the same red dot. **Right-click the ▶ next to `def test_multi_directory_lookup_with_conflicting_names` → Debug Test**.

**Understand the code (show how you know):**
| I read / click / see | So I know |
|---|---|
| The test builds its own `TemplateLookup(directories=[...subdir, ...othersubdir])`, with comments: *"Contains the directory `foo.html`"* and *"Contains the template file `foo.html`"* | Two folders. The first has a **folder** called `foo.html`, and the second has the real **file** |
| The test's docstring: *"a directory with the same name as the template does not result in a lookup failure when a template with the same name exists in another lookup directory"* | The spec: skip the folder, and find the file in the second directory |
| VARIABLES → `self` → `directories` at the red dot | Both folders are there, `subdir` first |
| The `for dir in self.directories:` loop I read in Pause 1 | It tries them in order and returns on the first match. So the first folder should only "win" if it really holds a template |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Which folder is it searching? | VARIABLES → `dir` | it's in VARIABLES | `'.../templates/subdir'` (the first of two) |
| Is the path a folder? | `os.path.isdir(srcfile)` | same check as Pause 1 | `True` |
| Does it reach the second folder? | F10, then F5 | stepping | F10 goes into `_load`, it crashes, and **F5 never pauses here again** |

**Answer:** in the first folder, `subdir/foo.html` is a **folder**. It's loaded, it crashes, and the loop never reaches
`othersubdir`, where the real `foo.html` is.

**Next question:** what should the check be? Something that is False for folders.

**Say:** "Same decision line. It crashes on the folder before it ever gets to the second directory."

### How the code works (what the investigation taught us)
**The path:**
1. **`TemplateLookup`** holds a list of folders to search (`directories`, seen in VARIABLES) and a cache of templates
   it has already loaded (`_collection`: Cmd+clicked in Pause 1, and `_load` stores into it).
2. **`get_template(uri)`** checks the cache. On a miss (the `KeyError` in the traceback) it searches each folder in
   order, joining folder + name into `srcfile` (read and checked in VARIABLES in Pause 1).
3. **The `if` on `srcfile`** decides "is there a template here?". If yes, it calls `_load`. If not, it moves to the next
   folder. If no folder matches, it raises `TopLevelLookupException` ("not found"), the `raise` after the loop.
4. **`_load(filename, uri)`** builds a `Template` from that path and saves it in `_collection` (Cmd+clicked in Pause 1).
5. **`Template` → `_compile_from_file` → `open(path)`** are the traceback frames below `_load`. They just open whatever
   path they're given. They don't decide anything (Step 1).

**What should happen for these tests:**
- `"/subdir"`: no folder contains a *file* called `subdir`, so every folder is skipped and it ends in
  `TopLevelLookupException`.
- `"/foo.html"`: `templates/subdir/foo.html` is a folder, so skip it. `othersubdir/foo.html` is a file, so load that.

**Where it goes off:** step 3. The `if` says "yes" for a folder, so a folder reaches `open()` in step 5.

**Say:** "`get_template` checks its cache, then searches its folders in order. For each one it builds a path and an
`if` decides whether to load it. Loading ends in `open()`. If nothing matches, it raises 'not found'. So the only
decision is that `if`, and everything after it just opens what it's given."

### The bug, explained
**In one sentence:** `get_template` loads anything that **exists** at the path, and a folder exists. So a folder with
the template's name gets opened like a file and crashes, and the search never gets to the other directories.

**Connecting the pieces:**
1. **Symptom:** `IsADirectoryError` from `open()` on `.../test/templates/subdir`. `open()` can't read a folder.
2. **Traceback:** `open` ← `_compile_from_file` ← `_load` ← `get_template` (`lookup.py:258`). Everything below
   `get_template` just opens whatever path it's given, so the choice was made in `get_template`.
3. **Pause 1:** the line before the `return self._load(...)` is `if os.path.exists(srcfile):`.
   - `srcfile` was the folder.
   - `os.path.exists(srcfile)` was `True`, and so was `os.path.isdir(srcfile)`.
   - F10 went straight into `_load`.

   That `if` is the only check, and the folder passed it.
4. **Pause 2:** in the conflicting-names test, the first directory has a **folder** called `foo.html`. It passes the
   same check, crashes, and the loop never reaches `othersubdir`, where the real `foo.html` file is.

**Why this line is wrong:** the question the code needs to ask is "is there a template **file** here?", but
`os.path.exists` answers "is there **anything** here?":
| path | `exists` | `isfile` | what should happen |
|---|---|---|---|
| `templates/subdir` (folder) | `True` → loads it ❌ | `False` | skip it |
| `subdir/foo.html` (folder) | `True` → loads it ❌ | `False` | skip it, try the next directory |
| `othersubdir/foo.html` (file) | `True` | `True` | load it |

**Say:** "The crash is in `open`, but the decision is this `if`. It uses `exists`, which is also true for folders, so a
folder gets treated as a template. It should only accept files. Then folders get skipped and the loop goes on to
the next directory."

### The fix, explained
Try it in the console first, while paused on the `if`: `os.path.isfile(srcfile)` gives `False`.
```python
if os.path.isfile(srcfile):          # was: os.path.exists(srcfile)
    return self._load(srcfile, uri)
```
**What it does:** `os.path.isfile` is `True` only for regular files. So a folder no longer passes the check, and
the `for dir in self.directories:` loop simply moves on to the next directory. That's the behaviour the loop was
always meant to have.

**Before vs after:**
| test | before | after |
|---|---|---|
| `test_directory_lookup` (`/subdir`) | `IsADirectoryError` ❌ | no directory has a *file* called `subdir`, so the loop ends and hits the existing `raise exceptions.TopLevelLookupException(...)`, which is what the test asserts ✅ |
| `..._with_conflicting_names` (`/foo.html`) | crashes on `subdir/foo.html` (a folder) ❌ | skips it, finds `othersubdir/foo.html` (a file), loads it ✅ |

**Why this fixes both tests:** both fail at the same check. One wants "not found" in the end, and the other wants the
search to keep going. Skipping folders gives both.

**What it doesn't change:** real template files load exactly as before (`isfile` is `True` for them, just like
`exists`). Paths that don't exist were already skipped.

**Prove it (same breakpoint):** debug `conflicting_names` again.
1. First pause, in `subdir`: F10 **skips** the load.
2. F5 now **pauses a second time**, with `dir = '.../othersubdir'`.
3. `os.path.isfile(srcfile)` is `True`, and F10 loads the real file.

That second pause is the proof that the loop now reaches the second folder. Then run both tests.

### Bug 1 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | Why was a folder loaded? | traceback `lookup.py:258` → the `if` right above | `exists()` is True for folders | same in the other test? |
| 2 | Does it block the second folder? | same red dot, Debug Test on this test | crashes in `subdir`, never pauses for `othersubdir` | what's False for folders? → `isfile` |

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
- **Bottom line:** Python's `compile()` says an `if` has no indented body.
- **The odd part:** the error is on "line 22" of a file called `memory:0x...`, and that line is `__M_writer(...)`.
  But the template (`text`, printed in the `__init__` frame) is only about 5 lines and has no `__M_writer` in it.

**Say:** "The template is about five lines, but the error is on line 22 of something in memory. So Mako turned the
template into Python, and that **generated** Python is what's broken."

### Step 2: Read the test
Cmd+click `test/test_template.py:924`. The template is `% if True:` / `## comment` / `% endif`, an
`if` whose body is **only a comment**. All 8 failures have `commented_blank_control` in their names.

**Say:** "An `if` with only a comment inside. A comment produces no output, so the generated `if` ends up with nothing under it."

### Pause 1: What Python did Mako generate?
**Where we are:** the crash is in `compile()`, but the bad thing is the generated code.

**Question:** what does the generated code actually look like? I want to see the empty `if` with my own eyes before
I go looking for who wrote it.

**Get there:**
1. Cmd+click `mako/template.py:711` in the terminal. It opens on `code = compile(source, cid, 'exec')`.
2. Click left of that line (red dot).
3. In `test/test_template.py`, **right-click the ▶ next to `def test_commented_blank_control_1` → Debug Test**.
   No condition is needed: this test compiles just one template.

**Understand the code (show how you know):** I'm in `_compile_text`, and I read the lines around the red dot:
| I read / click / see | So I know |
|---|---|
| VARIABLES → `text` | The input is my 5-line template, `% if True:` / `## comment` / `% endif` |
| Read up: `source, lexer = _compile(template, text, ...)` | `source` is **made from** `text` by `_compile` |
| The red-dot line: `code = compile(source, cid, 'exec')`. Hovering `compile` shows Python's built-in, not a Mako function | Python's built-in turns a string of Python source code into runnable code |
| Two lines down: `exec(code, module.__dict__, module.__dict__)` | Then it runs that code as a module |

So Mako turns a template into a **Python program**, and this line is where Python first reads it. That explains the
"line 22 of `memory:0x...`" in the error: it's the line number in the generated program, not in my template.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What's being compiled? | VARIABLES → `source` | the line I'm paused on compiles `source` | a long string |
| What's in it, readably? | `print(source)` | `source` is a long string, and printing shows the newlines | see below |

```
20         __M_writer('\n')
21         if True:
22         __M_writer('            ')
23         return ''
```
**Answer:** line 21 is `if True:` with **nothing indented under it**. The `## comment` produced no Python, and Python
needs at least `pass` in an empty block.

**Next question:** who writes these generated lines, and who should have added the `pass`?

**Say:** "Compiling is only where it crashed. The bad code was **generated** earlier, so I need to find what writes these lines."

### Pause 2: Who wrote the `if True:` line? (find the choke point)
**Where we are:** the generated code has `if True:` with no body.

**Question:** which code writes `if True:`? If I pause exactly when that line is written, the Call Stack shows me the
writer, and the decision about `pass` will be right there.

**Get there (follow the code that produced `source`):**
1. In the frame you're paused in (`_compile_text`), read upwards: `source, lexer = _compile(template, text, ...)`.
   **Why:** that's where `source` was made.
2. Cmd+click `_compile`. It does `node = lexer.parse()`, then `source = codegen.compile(node, ...)`, then
   `return source, lexer`.

   **Say:** "`source` comes from `codegen.compile`, so I'll Cmd+click that."
3. Cmd+click `compile`, which opens `codegen.py`. Read the docstring, then jump to the **bottom** of the function,
   because that's where it returns `source`:
   ```python
   """Generate module source code given a parsetree node,
     uri, and optional source filename"""
   ...
   buf = util.FastEncodingBuffer()
   printer = PythonPrinter(buf)
   _GenerateRenderMethod(printer, _CompileContext(...), node)
   return buf.getvalue()
   ```
   **This is the key moment.** Follow the return value backwards:
   - It returns `buf.getvalue()`, so the generated source is **whatever ends up in `buf`**.
   - The only thing that gets `buf` is `PythonPrinter(buf)`. `_GenerateRenderMethod` never sees `buf`; it gets the `printer`.
   - So **the `PythonPrinter` is what writes the source.**

   **Say:** "The function returns `buf.getvalue()`, so the generated source is whatever ends up in `buf`. The only
   thing handed `buf` is `PythonPrinter(buf)`, so the printer is what writes the source. I'll Cmd+click it."
4. Cmd+click `PythonPrinter`, which opens `pygen.py`.
   - The top of the file says *"utilities for generating and formatting literal Python code."*
   - In `__init__`: `self.stream = stream`, with the comment *"the stream we are writing to"*. That `stream` is our `buf`.

   **Say:** "This confirms it. The printer writes into `buf`, and `buf` becomes `source`."
5. Scroll down to its methods. `def writeline(self, line)`: *"print a line of python, indenting it according to the
   current indent level."* It ends with `self.stream.write(...)`, which writes into `buf`.
   **Every generated line goes through it**, including `if True:`.

   **Say:** "Every line goes through `writeline`. If I pause there when `line` is `if True:`, the Call Stack tells me
   who wrote it."
6. Click left of the **first line inside `writeline`** (red dot) → right-click it → Edit Breakpoint → `line == 'if True:'`.
   - **Why a condition here:** `writeline` runs for *every* generated line, even within this one test.
   - **Why that text:** it's copied from the `print(source)` output.
7. Remove the Pause 1 red dot and restart (Cmd+Shift+F5).

**Understand the code (show how you know):** what I learned from the clicks in "Get there":
| I read / click / see | So I know |
|---|---|
| In `_compile`: `node = lexer.parse()`, then `source = codegen.compile(node, ...)` | Two steps: turn the template into `node`, then turn `node` into Python |
| Cmd+click `compile` → `codegen.py`. Its docstring: *"Generate module source code given a parsetree node"* | `node` is a **parse tree** (the template split into pieces), and `codegen` writes Python from it |
| Bottom of `compile`: `printer = PythonPrinter(buf)` … `return buf.getvalue()` | The source is whatever lands in `buf`, and only the printer was given `buf` |
| Cmd+click `PythonPrinter` → `pygen.py`: *"utilities for generating and formatting literal Python code"*; `__init__` has `self.stream = stream  # the stream we are writing to` | The printer is what actually writes the Python text, into `buf` |
| `writeline`'s docstring: *"print a line of python, indenting it according to the current indent level … also adjusts the indentation counter"* | Every generated line goes through `writeline`, and it handles the indentation |
| Scroll down inside `writeline`: the comment *"see if this line should increase the indentation level"* above `if re.search(r":[ \t]*(?:#.*)?$", line):` | A line ending in `:` (like `if True:`) indents the lines after it. So the next line written is meant to be its body |

So whoever writes `if True:` is responsible for making sure something goes under it.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Is this the right line? | VARIABLES → `line` | it's in VARIABLES | `'if True:'` |
| Who's writing it? | CALL STACK | the whole point of this breakpoint | `writeline pygen.py` ← **`visitControlLine codegen.py`** ← `accept_visitor parsetree.py` ← `write_render_callable codegen.py` … |

Click the **`visitControlLine`** frame. The yellow line is `self.printer.writeline(text)`, and right below it:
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
**Answer:** `visitControlLine` writes `if True:`. Right after that, this `if` decides whether to add `pass`
(the comment above it even says so).

**Next question:** why did this `if` decide **not** to add `pass`?

**Say:** "This is where the `if` line is written, and the code right after it decides whether to add a `pass`. That's
the decision I care about."

### Pause 3: Why was no `pass` added?
**Where we are:** this `if` decides on `pass`, and it said no.

**Question:** what are the `children`, and which part of the condition is False?

**Get there:** click left of the `if (not children or` line (it's in the frame on screen, red dot), then F5.

**Understand the code (show how you know):** I read `visitControlLine` from the top, in the frame on screen:
| I read / click / see | So I know |
|---|---|
| Its name, and VARIABLES → `node`. Cmd+click `ControlLine`: *"defines a control line, a line-oriented python line or end tag. e.g. `% if foo:` … `% endif`"* | It handles each `%` line of the template. `node` is the `% if True:` line |
| `if node.isend:` → `self.printer.writeline(None)` | An **end** line (`% endif`) writes `None`. In `writeline` (read in Pause 2), `None` lowers the indent and then hits `if line is None: return`. So `% endif` writes nothing, and only closes the block |
| `else:` → `self.printer.writeline(text)` | Every other `%` line writes its own text. That's where `if True:` came from in Pause 2 |
| `children = node.get_children()`. Cmd+click may not jump (`node` has no type the editor knows), so: VARIABLES → `node` is a `ControlLine`, then Cmd+F `def get_children` in `parsetree.py` (open it by Cmd+clicking `parsetree.ControlLine` in the condition). It's `return self.nodes` | The nodes **inside** this block |
| The comment above the `if`: *"insert a pass: … a primary control line with nothing but its own ternary and end control lines"* | It adds `pass` when the block contains only control lines |
| I don't know "ternary" here, and I can't open `is_ternary`: Cmd+click doesn't jump (`node` has no type the editor knows), and F11 never reaches it, because the `and` stops early (the "all ControlLine?" part is already False). So I **ask the debugger** in the DEBUG CONSOLE, using `node` from VARIABLES: `node.is_ternary` → `<bound method ControlLine.is_ternary ...>`, and `help(node.is_ternary)` → *"return true if the given keyword is a ternary keyword for this ControlLine"*. Then I try it, since `node.keyword` is `'if'`: `node.is_ternary('else')` → `True`, `node.is_ternary('elif')` → `True`, `node.is_ternary('endif')` → `False` | "Ternary" means the in-between lines of a block, like `else`/`elif` for an `if`. So the rule is: add `pass` when the block holds only those and the end line, i.e. nothing that writes real Python |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What's inside the `if` block? | VARIABLES → expand `children` | it's in VARIABLES | `[0]` **Comment**, `[1]` **ControlLine** with `keyword = 'endif'` |
| Is it empty? | `not children` | copied from part 1 of the condition | `False` (there are 2 children) |
| Are all children control lines? | `compat.all(isinstance(c, parsetree.ControlLine) for c in children)` | copied from part 2 of the condition | **`False`** |
| Does it add `pass`? | F10 | stepping | it **skips** `self.printer.writeline("pass")` |

**Answer:** the rule is "add `pass` if every child is a control line (else/elif/endif)". The **Comment** breaks that
rule, even though a comment generates no code.

**Next question:** how do I make the rule allow for comments without breaking the `keyword` check (a Comment has no `.keyword`)?

**Say:** "A comment produces no Python, so it should count as empty, just like the `endif`. The check doesn't allow for comments."

### How the code works (what the investigation taught us)
**The path:**
1. **`Template(text)`** compiles the template once, when it's created (the `__init__` frame in the traceback).
2. **`_compile`** (Cmd+clicked in Pause 2) turns template text into Python source in two steps:
   - `lexer.parse()` turns the text into a **parse tree** of nodes. For this test, `% if True:` becomes a
     `ControlLine`, and its children are a `Comment` (`## comment`) and a `ControlLine` for `% endif` (seen in
     VARIABLES in Pause 3).
   - `codegen.compile(...)` walks the tree and writes Python. Its docstring: *"Generate module source code given a
     parsetree node"*.
3. **`visitControlLine`** (found with the `writeline` breakpoint, Pause 2) handles each `%` line. It writes `if True:`,
   then decides whether the block needs a `pass`. An `endif` writes nothing, and just closes the block.
4. **`PythonPrinter.writeline`** writes each line and keeps track of indentation.
5. **`compile(source, ...)`** in `_compile_text` (Pause 1) hands the finished Python to Python itself. This is where a
   bad block is finally noticed.

**What should happen for this test:** `## comment` generates nothing, and `% endif` just closes the block. So
`visitControlLine` should see "nothing real inside" and write `pass` under `if True:`, giving valid Python.

**Where it goes off:** step 3. The "nothing real inside?" check only counts `else`/`elif`/`endif` lines as "nothing",
so the Comment makes it think the block has content. No `pass` is written, and step 5 rejects the empty `if`.

**Say:** "Mako compiles a template by parsing it into a tree of nodes, then walking that tree and writing Python.
`visitControlLine` writes the `if` line and is responsible for adding `pass` when the block will be empty. Python only
notices the problem at the end, in `compile`, but the decision was made in `visitControlLine`."

### The bug, explained
**In one sentence:** when Mako writes a Python block (`if`, `for`, `while`, `try`) whose body is only `## comments`, it
should add `pass` to it. But the "is this block empty?" check counts the comment as real content, so no `pass` is
written and the generated Python is invalid.

**Connecting the pieces:**
1. **Symptom:** `IndentationError: expected an indented block after 'if' statement`, in `memory:0x...`, which is
   Python that Mako generated from the template.
2. **Pause 1:** `print(source)` showed `if True:` with **nothing indented under it**. The `## comment` produced no
   Python (comments never do), so the `if` is empty, and Python requires at least `pass` there.
3. **Pause 2:** a conditional breakpoint in `writeline` for `'if True:'` put `visitControlLine` on the Call Stack.
   Right after writing the `if` line, it decides whether to add `pass`. The comment above that `if` says it's for
   blocks with "nothing but its own ternary and end control lines".
4. **Pause 3:** `children` was `[Comment, ControlLine(endif)]`. The part
   `compat.all(isinstance(c, parsetree.ControlLine) for c in children)` was `False`, because the Comment isn't a
   ControlLine. So the condition was False, and `writeline("pass")` was skipped.

**Why this line is wrong:** the check means "the block has nothing that produces code". It tests that by asking "is
every child a control line (`else`/`elif`/`endif`)?". A **Comment** also produces no code, but it fails that test:
| children of `% if True:` | "all ControlLine?" | `pass` added? | should it be? |
|---|---|---|---|
| `[ControlLine(endif)]` | `True` | yes | yes |
| `[Comment, ControlLine(endif)]` | **`False`** | **no** ❌ | yes, because the comment generates nothing |

**Say:** "The generated `if` has no body because the template's body is just a comment. Mako has a check that adds
`pass` to empty blocks, but it only counts control lines as 'empty', so a comment makes it think there's real content.
Comments should count as empty too."

### The fix, explained
```python
# before
if (not children or
        compat.all(isinstance(c, parsetree.ControlLine) for c in children) and
        compat.all((node.is_ternary(c.keyword) or c.isend) for c in children)):
# after
if (not children or
        compat.all(isinstance(c, (parsetree.ControlLine, parsetree.Comment))
                   for c in children) and
        compat.all((node.is_ternary(c.keyword) or c.isend)
                   for c in children if isinstance(c, parsetree.ControlLine))):
    self.printer.writeline("pass")
```
**What each part does:**
- `not children or`: an `if` with no children at all gets `pass` (unchanged).
- `isinstance(c, (parsetree.ControlLine, parsetree.Comment))`: `isinstance` accepts a **tuple** of types. Now each
  child may be a control line **or a comment**, and either way the block still counts as having nothing real inside.
- `... for c in children if isinstance(c, parsetree.ControlLine)`: the second check reads `c.keyword` and `c.isend`.
  A Comment has no `.keyword` (expand `children[0]` in VARIABLES at Pause 3: there's no `keyword` field), so without this filter it
  would crash with an AttributeError. The filter makes it look only at the control lines, which is all it was ever
  meant to check.

**Before vs after** (generated code for `test_commented_blank_control_1`, real):
```
before:  if True:            after:  if True:
                                         pass
```
**Why this fixes all 8 tests:** each one is a control block (`if`/`elif`/`else`, `for`, `while`, `try`/`except`) whose
body is only a `## comment`. They all go through this same `visitControlLine` check, so they all now get a `pass`.

**What it doesn't change:** a block with real content (text, `${...}`, other tags) still has a child that's neither a
ControlLine nor a Comment, so no `pass` is added, exactly as before.

**Prove it (same breakpoint):** F10 now goes **into** `writeline("pass")`. Then all 8 tests pass.

### Bug 2 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | What Python was generated? | traceback `template.py:711`, Debug Test | `if True:` with an empty body | who writes these lines? |
| 2 | Who wrote `if True:`? | Cmd+click `_compile` → `compile` → `PythonPrinter` → `writeline`, conditional bp | Call Stack: `visitControlLine`, with the `pass` check right after | why no `pass`? |
| 3 | Why no `pass`? | red dot on the `if` in that frame | `children` = [Comment, ControlLine], "all ControlLine" is False | allow Comment |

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
**Say:** "No crash, the output is wrong. Only the lambda's argument names are missing. The commas are there, and
`x + y` in the body is fine. With no crash site, I start where the test compares, line 367."

**Why this changes the approach:** with a crash, the traceback points at the crash site. With wrong output, it only
points at the comparison, so I have to work out **who wrote the wrong part** myself.

### Step 2: Read upwards from the failing line, and learn what an AST is from the code
**Why:** I don't know this code. Before setting any breakpoint, I want to know what produced `newcode`.

Cmd+click `test/test_ast.py:367`:
```python
astnode = pyparser.parse(code)                          # made from `code`
newcode = pyparser.ExpressionGenerator(astnode).value()  # made from `astnode`
if "lambda" in code:
    eq_(code, newcode)                                   # ← fails here
```
- Scroll up to the test's docstring: *"test the round trip of expressions to AST back to python source"*.
- I don't know what an AST is, so Cmd+click `parse`, which opens `pyparser.py`: *"Parse an expression into AST"*.
- Cmd+click `_ast_util.parse`, then read the docstring at the top of `_ast_util.py`: *"…process **trees** of the Python
  abstract syntax grammar…"*.
- So an **AST** is the Python code turned into a **tree of objects**: `parse` is code → tree, and `ExpressionGenerator` is tree → code.

**Say:** "I didn't know what an AST was, so I followed `parse` and read its docstrings. It's a tree version of the code.
The names get lost either going into the tree or coming back out."

### Pause 1: Is the tree OK? (cut the problem in half)
**Where we are:** code → tree → code, and the names are missing at the end.

**Question:** is the tree in the middle still holding `x` and `y`?
- If **yes**, the parsing half is fine, and the bug is in turning the tree back into code.
- If **no**, the parser lost them.

Checking the middle means I only have to dig into one half.

**Get there:**
1. Cmd+click `test/test_ast.py:367` in the terminal. Click left of `eq_(code, newcode)` (red dot).
2. Right-click the red dot → Edit Breakpoint → `"lambda" in code`.
   - **Why a condition here:** this test loops over many expressions, and only the lambda ones are compared.
   - **Why that text:** copied from the `if` right above the line.
3. In `test/test_ast.py`, **right-click the ▶ next to `def test_expr_generate` → Debug Test**.

**Understand the code (show how you know):**
| I read / click / see | So I know |
|---|---|
| The test's docstring (Step 2): *"test the round trip of expressions to AST back to python source"* | It's a **round trip**: code → tree → code, and the result should match the input |
| The three lines above the red dot: `astnode = parse(code)`, `newcode = ExpressionGenerator(astnode).value()`, `eq_(code, newcode)` | `code` is the input, `astnode` is the tree, `newcode` is the text rebuilt from the tree |
| VARIABLES → expand `astnode` | The tree is nested objects, with fields like `body`, `value` and `args`. Each object stands for one piece of the code |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Expected vs actual | VARIABLES → `code`, `newcode` | in VARIABLES | `'repr(lambda x, y: (x + y))'` vs `'repr(lambda , : (x + y))'` |
| Does the tree have the names? | VARIABLES → expand `astnode`: `body` → `[0]` → `value` (Call) → `args` → `[0]` (**Lambda**) → `args` → `args` | follow the labels: I'm looking for the lambda, then its args | `[0]` **`arg: 'x'`**, `[1]` **`arg: 'y'`** |

**Answer:** the tree still has `x` and `y`. Parsing is fine.

**Next question:** where in the tree → code half do the names get dropped?

**Say:** "The tree still has `x` and `y`, so parsing is fine. They're lost in the tree → code half, `ExpressionGenerator`."

### Pause 2: Who writes `lambda `? (choke point)
**Where we are:** the names are lost while turning the tree back into text.

**Question:** which code handles the lambda's arguments? The output is built from small pieces of text. If I pause when
`lambda ` is written (the piece right **before** the missing names), the Call Stack shows the lambda-writing code.

**Get there (find where text is written):**
1. Cmd+click `ExpressionGenerator` on the `newcode =` line. **Why:** `newcode` comes from it, so it's what made the
   wrong text. Read `__init__`, then `value()`, because that's what returns the text:
   ```python
   def __init__(self, astnode):
       self.generator = _ast_util.SourceGenerator(' ' * 4)
       self.generator.visit(astnode)

   def value(self):
       return ''.join(self.generator.result)
   ```
   **This is the key moment.** Follow the return value backwards:
   - `value()` returns `''.join(self.generator.result)`, so the output is **whatever ends up in `result`**.
   - `result` belongs to the `SourceGenerator`, so the `SourceGenerator` is what writes the output.

   **Say:** "`value()` just joins `self.generator.result`, so the output is whatever ends up in `result`. That list
   belongs to the `SourceGenerator`, so I'll Cmd+click it."
2. Cmd+click `SourceGenerator`, which opens `_ast_util.py`.
   - Its docstring: *"transform a well formed syntax tree into python sourcecode"*.
   - `__init__`: `self.result = []`. That's the list `value()` joins.
   - Just below is `def write(self, x)`, which ends with `self.result.append(x)`.

   **Say:** "This confirms it. `write` appends to `result`, and `result` becomes the output. So **every piece of
   output goes through `write`**. If I pause there when `x` is `'lambda '`, the Call Stack tells me who wrote it."
3. Click left of the **first line inside `write`** (red dot) → right-click it → Edit Breakpoint → `x == 'lambda '`.
   - **Why a condition here:** `write` runs for every piece of output.
   - **Why that text:** it's what appears in the output just before the missing names.
4. Remove the test's red dot, stop (Shift+F5), and Debug Test again on `test_expr_generate`.

**Understand the code (show how you know):** what the clicks in "Get there" taught me:
| I read / click / see | So I know |
|---|---|
| `ExpressionGenerator.__init__`: `self.generator = _ast_util.SourceGenerator(' ' * 4)`, then `self.generator.visit(astnode)` | Creating it walks the whole tree straight away |
| Its `value()`: `return ''.join(self.generator.result)` | The output is a list of pieces, joined at the end |
| `class SourceGenerator(NodeVisitor)`, docstring: *"transform a well formed syntax tree into python sourcecode"* | This is the tree → code half |
| `SourceGenerator.__init__`: `self.result = []`. `write(self, x)` ends with `self.result.append(x)` | `write` adds one piece to `result`, and `value()` only joins `result`. So **every piece of output goes through `write`** |
| Cmd+click `NodeVisitor`: *"Walks the abstract syntax tree and call visitor functions for every node found"* | `visit` walks the tree and calls some function for each node. (Which function exactly, I'll learn in Pause 4) |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Output so far | `''.join(self.result)` | copied from `value()` in step 1 | `'repr('` |
| Who's writing `lambda `? | CALL STACK | the point of this breakpoint | `write` ← **`visit_Lambda`** ← `visit` ← `visit_Call` … |

Click the **`visit_Lambda`** frame. It writes `'lambda '`, then calls **`self.signature(node.args)`**.

**Answer:** `visit_Lambda` writes `lambda `, then hands the arguments to `signature`.

**Next question:** does `signature` write the names?

**Say:** "`visit_Lambda` writes `lambda `, then `signature` writes the arguments. That's where the names go missing."

### Pause 3: Does `signature` write the names?
**Where we are:** `signature` is responsible for the arguments.

**Question:** when `signature` handles `x`, does anything get added to the output?

**Get there:**
1. WATCH panel → **+** → `''.join(self.result)`. **Why:** copied from `value()`. Watch updates on every step, so I can
   see the output being built.
2. Shift+F11 (out of `write`, back into `visit_Lambda`).
3. F10 until the yellow line is on `self.signature(node.args)`, then F11 (into it).
4. F10 until the yellow line is on **`self.visit(arg)`** (after `write_comma()`).

**Understand the code (show how you know):** I read `signature` while paused in it:
| I read / click / see | So I know |
|---|---|
| `for arg, default in zip(node.args, padding + node.defaults):` | It goes through each parameter, paired with its default value (`padding` is `None`s for the ones without a default) |
| `write_comma()`, defined at the top: it writes `', '` only if `want_comma` is already set, otherwise it just sets it | A comma goes before every parameter **except the first**. **That's where the commas in `lambda , :` come from** |
| `self.visit(arg)` | The only thing in the loop that could write the parameter's name |
| `if default is not None: self.write('=')` … | Defaults are written after the name |
| After the loop: `self.write('*' + arg_stringname(node.vararg))` | `*args` and `**kw` are written directly, with `write`, not with `visit` |

So the commas come from `write_comma()`, and the names have to come from `self.visit(arg)`.

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| What's being visited? | VARIABLES → `arg` | in VARIABLES | `<ast.arg object …>`, expand it → **`arg: 'x'`** |
| Output before | WATCH | set in step 1 | `'repr(lambda '` |
| Output after | F10 over `self.visit(arg)`, then WATCH | stepping | **unchanged**: `'repr(lambda '` |

**Answer:** `visit(arg)` ran and wrote **nothing**, even though the name `x` is right there in `arg.arg`.

**Next question:** why does `visit` do nothing for an `arg` node?

**Say:** "`visit(arg)` ran and wrote nothing, even though the name is in `arg.arg`."

### Pause 4: Why does `visit` write nothing?
**Where we are:** `visit(arg)` is the call that does nothing.

**Question:** what happens inside `visit` for an `arg` node?

**Get there:** F10 round the loop to the second `self.visit(arg)` (for `y`), then **F11** into `visit`:
```python
def visit(self, node):
    f = self.get_visitor(node)
    if f is not None:
        return f(node)
    return self.generic_visit(node)
```
F10 once.

**Understand the code (show how you know):**
| I read / click / see | So I know |
|---|---|
| `visit`: `f = self.get_visitor(node)`, then `if f is not None: return f(node)`, else `return self.generic_visit(node)` | It looks for a function for this node. If it finds one it calls it, otherwise it falls back to `generic_visit` |
| Cmd+click `get_visitor`: `method = 'visit_' + node.__class__.__name__`, then `return getattr(self, method, None)` | The function's name is `visit_` + the node's class name. If no such method exists, it returns `None` |
| Scroll up to `class NodeVisitor`'s docstring: *"the visitor functions for the nodes are `'visit_'` + class name of the node … If no visitor function exists for a node (return value `None`) the `generic_visit` visitor is used instead"* | The docstring confirms the rule: one `visit_<Type>` per node type, with `generic_visit` as the fallback |
| Cmd+click `generic_visit`: *"Called if no explicit visitor function exists for a node"*. It loops over the node's fields and calls `self.visit(...)` only on values that are `AST` nodes | The fallback **never calls `write`**. It only walks into child nodes |

**Look:**
| I want to know | Look at / type | Why I know to type that | You see |
|---|---|---|---|
| Did it find a visitor? | VARIABLES → `f` | in VARIABLES | **`None`** |
| What name does it look for? | Cmd+click `get_visitor`: `method = 'visit_' + node.__class__.__name__`, then type `'visit_' + node.__class__.__name__` | copied from `get_visitor` | `'visit_arg'` |
| Does `visit_arg` exist? | Cmd+F `def visit_arg` in this file | the name I just saw in the console | **no results** |
| What happens instead? | F10 → `return self.generic_visit(node)`, then F11 into it | stepping | it only visits fields that are `AST` nodes, and `arg` is the plain string `'y'`, so it's **skipped** |

**Compare with what works:** a few lines below in `signature`, `*args` is written with
`self.write('*' + arg_stringname(node.vararg))`. That's why `*arg` and `**kw` come out fine.

**Answer:** there's no `visit_arg`, so `visit` falls back to `generic_visit`, which never writes text.

**Next question (the fix):** what should `visit_arg` write? The name, which is in `node.arg`.

**Say:** "`visit` looks for `visit_arg`. There isn't one, so it falls back to `generic_visit`, which never writes text. That's the bug."

### How the code works (what the investigation taught us)
**The path:**
1. **`pyparser.parse(code)`** turns the Python text into an **AST**, a tree of objects with one node per piece of code.
   Learned from the docstrings in Step 2. For `lambda x, y: (x + y)` the tree has a `Lambda` node, and its
   `args.args` holds one `arg` node per parameter (`arg: 'x'`, `arg: 'y'`, seen in Pause 1).
2. **`ExpressionGenerator(astnode)`** walks the tree with `SourceGenerator`. `value()` joins the pieces it wrote.
3. **`SourceGenerator.visit(node)`** (`NodeVisitor`) dispatches by node type: `visit_Lambda` for a `Lambda`,
   `visit_Name` for a `Name`, and so on. With no matching method, it uses `generic_visit`, which only walks into child
   nodes and writes nothing itself (Pause 4).
4. **`visit_Lambda`** writes `lambda `, calls `signature(node.args)`, writes `: `, then visits the body (Pause 2).
5. **`signature`** writes the commas itself, and calls `self.visit(arg)` for each parameter name (Pause 3).
6. **`write`** appends each piece to `self.result`. It's the one place all output goes through.

**What should happen for this test:** for each parameter, `visit(arg)` should find a `visit_arg` method that writes the
name, giving `lambda x, y: (x + y)`.

**Where it goes off:** step 3. There's no `visit_arg`, so `arg` nodes go to `generic_visit`. Their name is a plain
string (`'x'`), not a child node, so nothing is written.

**Say:** "The code goes text → tree → text. Turning the tree back into text is a visitor: each node type has a
`visit_<Type>` method that writes its text, and unknown types fall back to `generic_visit`, which writes nothing.
`visit_Lambda` and `signature` write the `lambda` keyword and the commas, and hand each parameter to `visit`. So the
names depend on a `visit_arg` existing."

### The bug, explained
**In one sentence:** `SourceGenerator` turns each kind of tree node into text with a method called `visit_<NodeType>`.
There's no `visit_arg`, so the `arg` nodes that hold a lambda's parameter names are skipped, and the names vanish.

**Connecting the pieces:**
1. **Symptom:** `'repr(lambda x, y: (x + y))' != 'repr(lambda , : (x + y))'`. Only the parameter names are missing.
2. **Pause 1:** the tree (`astnode`) still has `arg: 'x'` and `arg: 'y'`, so parsing is fine. The names are lost when
   the tree is turned back into text.
3. **Pause 2:** every piece of output goes through `write`. Pausing on `x == 'lambda '` showed `visit_Lambda` writes
   `lambda `, then calls `signature` to write the parameters.
4. **Pause 3:** in `signature`, `self.visit(arg)` ran with `arg.arg = 'x'`, and the Watch on `''.join(self.result)`
   **didn't change**. So that call writes nothing.
5. **Pause 4:** inside `visit`, `f = self.get_visitor(node)` was `None`.
   - `get_visitor` looks for `'visit_' + node.__class__.__name__` = `'visit_arg'`.
   - Cmd+F `def visit_arg` finds nothing.
   - So `visit` falls back to `generic_visit`, which only visits child **nodes**. The name `'x'` is a plain
     **string**, so it's skipped.

**Why this is the problem:** it's a **missing method**, not a wrong line. The design is "one `visit_X` per node type"
(`visit_Name`, `visit_Lambda`, …). The `arg` type has none, so it gets the do-nothing fallback. The code right below
proves the names *should* come from `.arg`: `*args` and `**kw` are written with
`self.write('*' + arg_stringname(node.vararg))`, and they come out fine.

**Say:** "The tree has the names. When it's turned back into text, each node type is handled by a `visit_<type>` method,
and there's no `visit_arg`. So the parameter nodes fall back to `generic_visit`, which never writes text. I need to
add `visit_arg`, and it should write the node's name."

### The fix, explained
Check it first in the console, while paused in `visit`: `node.arg` gives `'y'`.
```python
def visit_arg(self, node):
    self.write(node.arg)
```
**What each part does:**
- `def visit_arg(self, node):` the name has to be exactly `visit_` + the class name `arg`, lowercase, because
  `get_visitor` builds that exact string. (`visit_Arg` wouldn't be found.)
- `self.write(node.arg)`: an `arg` node keeps the parameter's name in its `.arg` field (we saw `arg: 'x'` in VARIABLES).
  `write` adds it to the output, the same way every other visitor does.
- I put it next to `visit_Name`, the visitor for the similar "a plain name" case.

**Before vs after** (real):
| expression | before | after |
|---|---|---|
| `repr(lambda x, y: (x + y))` | `repr(lambda , : (x + y))` ❌ | `repr(lambda x, y: (x + y))` ✅ |
| `repr(lambda x=1, *a, **k: x)` | `x` missing before `=1` ❌ | `repr(lambda x=1, *a, **k: x)` ✅ |

**Why it fixes the test:** `get_visitor` now finds `visit_arg`, so each parameter name is written between the commas
that `signature` already writes.

**Side effect, say it out loud:** `signature` is also used by `visit_FunctionDef`, so `def f(a, b):` gets its parameter
names back too. That's a fix, not a risk. Type annotations (`x: int`) aren't written, but this generator never
wrote them, and no test needs them.

**Prove it (same breakpoint):** F10 over `self.visit(arg)`, and WATCH changes to `'repr(lambda x'`. Then the test passes.

### Bug 3 summary
| Pause | Question | How you got there | Answer | Next question |
|---|---|---|---|---|
| 1 | Is the tree OK? | traceback `test_ast.py:367` | `astnode` has `x`, `y` | who writes the text? |
| 2 | Who writes `lambda `? | Cmd+click `ExpressionGenerator` → `SourceGenerator` → `write`, conditional bp | Call Stack: `visit_Lambda` → `signature` | does `signature` write names? |
| 3 | Does `signature` write names? | Shift+F11, F10, F11 | WATCH unchanged after `visit(arg)` | why does `visit` do nothing? |
| 4 | Why does `visit` do nothing? | F11 into `visit` | `f = None`, no `visit_arg` | write `node.arg` |

---

## Overall
| Kind | Where to start |
|---|---|
| Crash (1, 2) | the traceback's last library line, then the `if` that decided |
| Wrong output (3) | the test's comparison, read upwards, then the output choke point |
