# JavaScript starter

Requires Node.js 22 or newer. No npm packages are needed.

From this directory, run:

```sh
node main.js
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example with your solution
when your interviewer provides the task.

Use built-in [fetch](https://nodejs.org/api/globals.html#fetch) for HTTP and
[JSON](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/JSON)
for JSON, or choose your preferred libraries. `TOKEN` reads the
`BEST_DEAL_TOKEN` environment variable; see the
[setup instructions](../README.md#api-access).

Resolve endpoint paths against the trailing-slash `BASE_URL`, for example
`new URL("vendor-a/buylist", BASE_URL)`. Keep the relative path free of a leading
`/` so the exercise path is preserved. See the [API reference](../API_REFERENCE.md)
for query parameters and authentication.
