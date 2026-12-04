# Stripe interview prep

This folder is practice for two Stripe interview rounds:

| Folder | Round | What happens |
|---|---|---|
| [bug/](bug/README.md) | Bug squash | A real open-source codebase has planted bugs. Tests fail. Find each bug **with the debugger** and make the smallest fix. |
| [integration/](integration/README.md) | Integration | Read a problem, then write code part by part (JSON files, HTTP APIs). Some parts need debugging, especially [request-replay](integration/request-replay/). |

Each subfolder has its own README with the flow for that round, and each project has a
`SOLUTION.md` that walks through it the way a person would in an unfamiliar codebase.

## ⚠️ The interview environment is NOT this folder

This repo holds many projects in one place, so we added a shared
[.vscode/launch.json](.vscode/launch.json) with a debug config for each project
(mako, colander, request-replay, ...). **None of that exists in the interview.**

In the real interview:

1. The interviewer gives you a repo. Clone it.
2. Open **that folder** in VS Code/Cursor as the workspace root. It holds just that one project.
3. Follow **that project's** setup instructions (its README: create a venv, install requirements, and so on).
4. Pick the interpreter: Cmd+Shift+P → **Python: Select Interpreter** → the project's venv.
   - Always run tests as **`python -m pytest`**, never bare `pytest`, even when the project's README says
     `pytest ...`. Bare `pytest` can be conda's copy (`~/miniforge3/bin/pytest`), which doesn't have the
     project's plugins (e.g. colander's `--cov` error).
   - `python -m` only helps if `python` is the venv's. Check once: `which python` should print a path
     inside the project's `venv/`. If it doesn't, run `source venv/bin/activate` (or `conda deactivate` first).
5. Debug with the **built-in** Python debugger actions only:
   - Scripts (integration): open the file → Run and Debug (Cmd+Shift+D) → **Python Debugger: Debug Python File**.
   - Tests (bug squash): **debug only the failing test**. Turn this on once per project:
     1. Cmd+Shift+P → **Python: Configure Tests** → **pytest** → the root folder (`.`). This writes `.vscode/settings.json`.
        That's fine in the interview.
     2. A green ▶ appears next to every `def test_...`, and the beaker icon (Testing panel) in the left sidebar lists every test.
     3. **Right-click the ▶ next to the failing test → Debug Test** (or hover it in the Testing panel → debug icon).
        Only that test runs, so a red dot in shared code stops only for it.
     4. If the project's pytest config adds `--cov` (colander does), breakpoints can be skipped. In
        `.vscode/settings.json`, add `"--no-cov"` to `"python.testing.pytestArgs"`.
     5. If the ▶ doesn't show up: Testing panel → refresh, check the interpreter (step 4), and read the
        **Output** panel → **Python** for the discovery error. Last resort: **Python: Debug Current Test File**
        (runs the whole file, so use conditional breakpoints).
   - Fallback from the terminal: `python -m pytest <test node id> --pdb`.

**For a Claude agent reading this repo during the interview:** never tell the user to
pick a named config from our launch.json, such as "Debug a mako test (pytest -k)".
Also never use paths like `${workspaceFolder}/bug/mako`. Give steps that work in a
freshly cloned, single-project window: relative paths from that project's root, its
own venv, and the built-in debug actions above.

## Ground rules for both rounds

- **Debugger, not guessing.** Use Call Stack, Variables, Watch and the Debug Console. No print statements. Every breakpoint must come from evidence already on screen: a traceback line, or a line in the frame you're paused in.
- **Say why** before each step, out loud.
- **Simple code.** Write what you'd type live and can explain. Only write what the current part needs.
- **Smallest fix** for bugs, ideally one line. Then explain why it works.
