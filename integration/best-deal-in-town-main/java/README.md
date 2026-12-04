# Java starter

Requires JDK 17 or newer and Maven 3.8 or newer. Maven downloads Gson on the
first run; HTTP support is built into the JDK.

From this directory, run:

```sh
mvn -q compile exec:java
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
buylist JSON string into a record and does not call the API. Replace that example in
`src/main/java/com/stripe/interview/BestDeal.java` with your solution when
your interviewer provides the task.

Use [HttpClient](https://docs.oracle.com/en/java/javase/17/docs/api/java.net.http/java/net/http/HttpClient.html)
for HTTP and [Gson](https://google.github.io/gson/UserGuide.html) for JSON, or
choose your preferred libraries. `TOKEN` reads the `BEST_DEAL_TOKEN`
environment variable; see the [setup instructions](../README.md#api-access).

Java records are provided for the collection and API payloads. `Card` lives in
`com.stripe.interview`; all API records live in `com.stripe.interview.response`.

| Record | Data |
| --- | --- |
| `Card` | CSV row: `cardId`, `name`, `condition`, `qtyOwned` |
| `CardDetails` | Card database entry, including the collector number as a string |
| `CardSearchResponse` | Card database search's `results` |
| `BuylistListing` | `condition`, `offer`, `want` |
| `SaleListing` | `condition`, `price`, `stock` |
| `BuylistResponse` | A/B buylist response, or one C buylist result |
| `SearchResponse` | A/B selling response, or one C selling result |
| `VendorCBuylistResponse` | C buylist's `results` |
| `VendorCSearchResponse` | C selling search's `results` |

Construct a collection row with `new Card(cardId, name, condition, qtyOwned)`.
Record fields are accessed with methods such as `card.cardId()` and
`listing.offer()`. CSV reading and writing are left to your solution.

After checking an HTTP response's status, parse its successful JSON body using
the record for that endpoint. For example, for A/B buylist:

```java
import com.google.gson.Gson;
import com.stripe.interview.response.*;

Gson gson = new Gson();
BuylistResponse quote = gson.fromJson(response.body(), BuylistResponse.class);
```

For the other endpoints, use the corresponding class:

```java
SearchResponse selling = gson.fromJson(response.body(), SearchResponse.class);
VendorCBuylistResponse cBuylist = gson.fromJson(response.body(), VendorCBuylistResponse.class);
VendorCSearchResponse cSelling = gson.fromJson(response.body(), VendorCSearchResponse.class);
CardDetails details = gson.fromJson(response.body(), CardDetails.class);
CardSearchResponse cards = gson.fromJson(response.body(), CardSearchResponse.class);
```

JSON field annotations map names such as `set_code` to `setCode()`.
`listings` remains `null` when the API returns `"listings": null`.
`relevanceScore()` is populated for C results and is `null` for A/B.
Prices use `Double`, so missing values remain `null` and numeric zero remains
zero. Choose a consistent rounding policy when calculating or displaying money.
