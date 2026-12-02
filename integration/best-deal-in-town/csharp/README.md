# C# starter

Requires the .NET 8 SDK. HTTP and JSON support are built into .NET; no
additional NuGet packages are needed.

From this directory, run:

```sh
dotnet run
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example in `Program.cs`
with your solution when your interviewer provides the task.

Use [HttpClient](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient)
for HTTP and [System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/use-dom)
for JSON, or choose your preferred libraries. `Token` reads the
`BEST_DEAL_TOKEN` environment variable; see the
[setup instructions](../README.md#api-access).
