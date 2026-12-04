# Go starter

Requires Go 1.22 or newer. All dependencies are in the standard library.

From this directory, run:

```sh
go run .
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example with your solution
when your interviewer provides the task.

Use [net/http](https://pkg.go.dev/net/http) for HTTP and
[encoding/json](https://pkg.go.dev/encoding/json) for JSON, or choose your
preferred libraries. Add imports as needed; Go rejects unused imports.
`token` reads the `BEST_DEAL_TOKEN` environment variable; see the
[setup instructions](../README.md#api-access).
