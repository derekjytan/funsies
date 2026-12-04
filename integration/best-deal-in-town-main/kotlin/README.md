# Kotlin starter

Requires JDK 17. The included Gradle wrapper downloads Gradle 8.14.3, Kotlin,
and Gson on the first run; HTTP support is built into the JDK.

From this directory, run:

```sh
./gradlew --console=plain run
```

On Windows, use `gradlew.bat --console=plain run`.

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example in
`src/main/kotlin/com/stripe/interview/BestDeal.kt` with your solution when
your interviewer provides the task.

Use [HttpClient](https://docs.oracle.com/en/java/javase/17/docs/api/java.net.http/java/net/http/HttpClient.html)
for HTTP and [Gson](https://google.github.io/gson/UserGuide.html) for JSON, or
choose your preferred libraries. `TOKEN` reads the `BEST_DEAL_TOKEN`
environment variable; see the [setup instructions](../README.md#api-access).
