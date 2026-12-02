# Ruby starter

Requires Ruby 3.2 or newer with its bundled `json` and `net-http` gems.
No additional gems are needed.

From this directory, run:

```sh
ruby main.rb
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example with your solution
when your interviewer provides the task.

Use [Net::HTTP](https://ruby-doc.org/stdlib-3.1.0/libdoc/net/http/rdoc/Net/HTTP.html)
for HTTP and [JSON](https://ruby-doc.org/stdlib-3.1.0/libdoc/json/rdoc/JSON.html)
for JSON, or choose your preferred libraries. `TOKEN` reads the
`BEST_DEAL_TOKEN` environment variable; see the
[setup instructions](../README.md#api-access).
