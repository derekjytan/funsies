# Scala starter

Requires JDK 17 and sbt. The project selects sbt 1.10.7 and Scala 2.13.16;
sbt downloads Scala and ujson on the first run. HTTP support is built into the JDK.

From this directory, run:

```sh
sbt run
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example in
`src/main/scala/com/stripe/interview/BestDeal.scala` with your solution when
your interviewer provides the task.

Use [HttpClient](https://docs.oracle.com/en/java/javase/17/docs/api/java.net.http/java/net/http/HttpClient.html)
for HTTP and [ujson](https://com-lihaoyi.github.io/upickle/#uJson) for JSON, or
choose your preferred libraries. `Token` reads the `BEST_DEAL_TOKEN`
environment variable; see the [setup instructions](../README.md#api-access).
