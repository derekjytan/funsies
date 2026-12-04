# Rust starter

Requires a current stable Rust toolchain, including Cargo. Cargo downloads the
HTTP and JSON dependencies on the first run. The HTTP client uses Rustls, so
you do not need to install OpenSSL development libraries.

From this directory, run:

```sh
cargo run
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example in `src/main.rs`
with your solution when your interviewer provides the task.

Use [reqwest::blocking](https://docs.rs/reqwest/latest/reqwest/blocking/) for
HTTP and [serde_json](https://docs.rs/serde_json/latest/serde_json/) for JSON,
or choose your preferred libraries. `token` reads the `BEST_DEAL_TOKEN`
environment variable; see the [setup instructions](../README.md#api-access).
