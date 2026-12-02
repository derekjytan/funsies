# Python starter

Requires Python 3.10 or newer. This starter uses `requests` for HTTP and the
standard library's `json` module for JSON.

From this directory, create a virtual environment and install the dependency:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 main.py
```

On Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example with your solution
when your interviewer provides the task.

Use [requests](https://requests.readthedocs.io/) for
HTTP and [json](https://docs.python.org/3/library/json.html) for JSON, or choose
your preferred libraries. `TOKEN` reads the `BEST_DEAL_TOKEN` environment
variable; see the [setup instructions](../README.md#api-access).

The starting collection is `../collection.csv` when running from this directory.
After setting your token, use the [API access check](../README.md#check-api-access)
from the repository root before beginning the task.

If you use the standard library's `urllib.request` instead, replace the unused
`requests` import; you do not need to install `requests`. Existing
standard-library clients continue to work.

### Certificate setup

If Python reports `certificate verify failed: unable to get local issuer
certificate`, check the trusted CA setup for the Python installation you are
using. On macOS with the python.org installer, run the bundled
`Install Certificates.command` for that Python version, then retry. For other
installations, follow their documented CA setup or ask your interviewer for
setup help. Keep certificate verification enabled; do not use `verify=False`
or an unverified SSL context.
