package com.stripe.interview

import com.google.gson.JsonParser
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse

const val BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
val TOKEN: String = System.getenv("BEST_DEAL_TOKEN") ?: ""

fun main() {
    // This local example checks that your starter runs. No API request is made.
    val example = JsonParser.parseString(
        """{"message": "Best Deal in Town starter is ready."}"""
    ).asJsonObject
    println(example.get("message").asString)

    // Begin your solution here when your interviewer provides the task.
}
