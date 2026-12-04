# Best Deal in Town Integration Interview

You are building a tool for a card trader using card and vendor data from the Best Deal in Town API.

Work on a part when your interviewer introduces it, and keep extending the same program as you progress.

## Get started

1. Clone this repository and choose a language starter below. You may use your own setup and libraries if you prefer.
2. Follow that starter's README and run it to check your environment. Each starter prints `Best Deal in Town starter is ready.` using a small local JSON example. Running it does not make an API request or require a token.
3. Ask your interviewer for your exercise token and the first part to work on.

The starting collection is in [collection.csv](collection.csv). If anything in the setup is getting in your way, let your interviewer know.

## Language starters

| Language | Starter | HTTP | JSON |
| --- | --- | --- | --- |
| C++ | [cpp](cpp/) | CPR | nlohmann/json |
| C# | [csharp](csharp/) | HttpClient | System.Text.Json |
| Go | [go](go/) | net/http | encoding/json |
| Java | [java](java/) | java.net.http | Gson |
| JavaScript | [javascript](javascript/) | Built-in fetch | Built-in JSON |
| Kotlin | [kotlin](kotlin/) | java.net.http | Gson |
| Python | [python](python/) | urllib.request | json |
| Ruby | [ruby](ruby/) | Net::HTTP | JSON |
| Rust | [rust](rust/) | reqwest | serde_json |
| Scala | [scala](scala/) | java.net.http | ujson |

## API access

The API base URL is:

```text
https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/
```

Set `BEST_DEAL_TOKEN` in the terminal where you run your program. Replace the placeholder with the token your interviewer provides.

**macOS / Linux (bash or zsh)**

```sh
export BEST_DEAL_TOKEN='<provided by your interviewer>'
```

**Windows (PowerShell)**

```powershell
$env:BEST_DEAL_TOKEN = '<provided by your interviewer>'
```

The starters define the base URL and read this variable. Include the token in the header on every API request:

```http
Authorization: Bearer <exercise-token>
```

Keep using the same token throughout the exercise. Tokens expire after 65 minutes; ask your interviewer for a replacement if it expires. A missing, expired, or invalid token returns `401`.

Prices, stock, and want quantities stay stable for your token and may differ between tokens. If your token is replaced, fetch fresh quotes before comparing results.

## Reference and tasks

Use [API_REFERENCE.md](API_REFERENCE.md) as a lookup guide for request formats, responses, and errors.

When your interviewer asks you to begin, open [Part 1: Estimate your collection's value with Vendor A](https://github.com/stripe-interview/best-deal-in-town/issues/1).

Continue with the next part when your interviewer introduces it. Wait for each subsection of Part 2 before starting it.

| Part | Question |
| --- | --- |
| 1 | [Estimate your collection's value with Vendor A](https://github.com/stripe-interview/best-deal-in-town/issues/1) |
| 2a / 2b | [Compare Vendor B, then write the buylist CSV](https://github.com/stripe-interview/best-deal-in-town/issues/5) |
| 3 | [Find the best price to buy cards](https://github.com/stripe-interview/best-deal-in-town/issues/2) |
| 4a / 4b | [Identify arbitrage opportunities](https://github.com/stripe-interview/best-deal-in-town/issues/3) |
